# External Chatbot — README

Uma plataforma de mensageria multi‑canal (ex.: Telegram) com **Arquitetura Limpa**, **Outbox Pattern**, **webhooks**, **JWT**, **busca paginada**, **Celery** e **Docker**.  
O foco é separar **domínio** de **infraestrutura**, manter **tipagem forte** via DTOs e garantir um **pipeline confiável** de entrada/saída de mensagens.

---

## 🧭 Estrutura de pastas

```text
src/
  core/
    dto/                  # dataclasses/typing (sem ORM)
    domain/
      models.py           # modelos puros das tabelas (sem ORM)
      usecases/           # regras de negócio puras
    ports/                # interfaces (repositories, cache, clients, uow)
  apps/
    agents_api/
      v1/                 # views, serializers, routers e services
    infra/
      adapters/
        repositories/     # Django*Repo + UnitOfWork
        clients/          # Telegram client, fake client
        brokers/          # outbox_dispatcher
        cache/            # Redis/Django cache adapter
        utils/            # Funções reutilizáveis (ex: paged)
      mappers/            # Objetos e mappers (ex.: telegram -> Inbound DTO)
      tasks/              # Celery tasks: outbox, maintenance, auto_reply
      management/commands/
        bootstrap_app.py  # seed canal Telegram, admin e FAQs (+ webhook)
        telegram_tools.py # utilitários (set/delete webhook, get-me)
        process_outbox.py # processamento de mensagens pendentes
        channel_rotate... # alteração do secret de canais
      services/
        cleanup.py        # limpeza das mensagens antigas (30+ dias)
        telegram_webhook  # configuração da api do telegram
      migrations/         # migrações de banco (Django)
      dependencies.py     # fábricas/DI (UnitOfWork, clients, etc.)
      models.py           # ORM (User, Channel, Contact, Message, FAQEntry, OutboxEvent, WebhookEvent)
    webhooks/
      views/              # views para lógica de canais (ex: telegram)
      routers.py          # end-point de rotas dos canais
  config/
    settings.py
    urls.py
    celery_app.py
    auth.py
  tests/                  # Testes unitários de toda a aplicação
document/                 # Documentações do projeto
docker/                   # Dockerfiles e scripts de build/entrypoint
docker-compose.yml        # Orquestração dos serviços
poetry.lock
pyproject.toml
README.md                 # Este arquivo
```

### Sobre `apps/agents_api/v1` (API para atendentes)
Camada de interface REST para operadores humanos (atendentes):

- **views/** — Controladores de requisição/resposta DRF, com **tipagem explícita** usando DTOs do `core/dto` quando aplicável.  
  Exemplos:
  - `auth.py`: signup/login (gera JWT).  
  - `message_send.py`: fila mensagem OUTBOUND (retorna `202 queued`).  
  - `message_search.py`: busca paginada por mensagens (POST com `page/size/sort/filters`).  
  - `message_outbox_trigger.py`: endpoint manual para drenar a outbox.
- **serializers/** — Validação de entrada/saída (DRF), alinhados aos DTOs.
- **routers.py** — Registro das rotas `v1/*`.
- **services/** — Regras específicas de aplicação **fora** do domínio puro, ex.: composição de resposta de login/sign‑up (gera o token via provider, mapeia ORM → DTO).

> O `agents_api` não acessa o banco diretamente: ele **valida/transforma** requests, chama **use cases** do `core` e usa **adapters** da `infra` via `apps.infra.dependencies` (UoW, clients).

---

## 💡 Fluxo de mensagens

**Inbound (cliente → canal → webhook):**
1. Telegram chama `POST /webhooks/telegram/<secret>` (em `apps/webhooks/views`).
2. View valida **secret** com base no `Channel.settings.webhook_secret` (ORM).
3. Mapper (`apps/infra/mappers/telegram`) normaliza para `core.dto.inbound.InboundText`.
4. Use case `core.domain.usecases.inbound_message.handle`:
   - Idempotência via `WebhookEvent`.
   - Garante `Contact`.
   - Grava `Message(INBOUND, RECEIVED)`.
   - (Opcional) **Auto‑reply**: enfileira `auto_reply.try_answer`.

**Outbound (agente → API /v1/message/send):**
1. `agents_api/v1/views/message_send.py` valida payload (`contact_id`, `body`) e autenticação via JWT.
2. Chama `core.domain.usecases.send_agent_message.handle`:
   - Cria `Message(OUTBOUND, QUEUED)`
   - Enfileira `OutboxEvent(OutboundMessageQueued)`.
3. `outbox_dispatcher` (adapter) envia pelo cliente do canal (Telegram) e marca `Message` como `SENT`/`FAILED`.

**Processamento Outbox:**
- **Celery Beat** chama `outbox.drain` periodicamente (ou `PATCH /v1/message/process`).  
- Lê `OutboxEvent`s, instancia o **client** do canal, envia, confirma e marca `done` ou `error`.

---

## 🤖 Auto‑reply (FAQ)

- **DTOs/Ports (core)**: `core/dto/faq.py`, `core/ports/repositories/faq.py`, `core/ports/cache.py`.
- **Use case**: `core/domain/usecases/faq_autoreply.decide_auto_reply(inp, faq_repo, cache)` — aplica **cooldown** (Redis) e **threshold** de confiança.
- **Adapters (infra)**:
  - `DjangoFAQRepo`: busca ingênua (icontains + overlap de tokens) e `add_hit` (contabilização leve).  
  - `DjangoCacheAdapter`: empacota o cache do Django (Redis) com uma KV mínima.
- **Task**: `apps/infra/tasks/auto_reply.py` (`auto_reply.try_answer`) — dado um `message_id` inbound, tenta responder e **reusa** o pipeline outbound.

O comando `bootstrap_app` inclui **semente de FAQs** para teste.

---

## 🔐 Autenticação (JWT)

Endpoints:
- `POST /v1/auth/signup` → cria usuário (ORM de `apps.infra.models`) e retorna `access_token`.
- `POST /v1/auth/login` → valida credenciais, retorna `access_token`.

Inclua `Authorization: Bearer <token>` nas rotas protegidas (ex.: `/v1/message/*`).  
As claims incluem `sub` (id do usuário), `exp`, `iat`, `iss`. TTL configurável via env.

---

## ✉️ Endpoints principais (resumo)

- **Enviar mensagem** — `POST /v1/message/send` (JWT)  
  Body: `{ "contact_id": 123, "body": "Olá!" }` → `202 { "message_id": 456, "status": "queued" }`

- **Buscar mensagens (paginado)** — `POST /v1/message/search` (JWT)  
  Body: `{ "page":1, "size":10, "sort":{"created_at":"desc"}, "filters":{...} }`  
  Retorna `{ data: [...], pagination: { page, size, total_pages, total_items } }`

- **Processar outbox** — `PATCH /v1/message/process?limit=100` (JWT)  
  Retorna `{ "processed": N }` — uso manual; em produção, Beat agenda `outbox.drain`.

- **Webhook Telegram** — `POST /webhooks/telegram/<secret>`  
  Somente payloads de **texto** geram `Message(INBOUND)`. Idempotência por `WebhookEvent`.

- **Atualizar token do canal** — `PATCH /v1/channel/<channel_id>/token` (JWT)  
  Permite rotacionar/atualizar credenciais do canal (ex.: Telegram bot token).

---

## 🐳 Subir com Docker

### 1) `.env` (exemplo mínimo)
```dotenv
# Django
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=change-me
ALLOWED_HOSTS=*

# DB
DATABASE_URL=postgres://postgres:postgres@db:5432/app

# Redis / Celery
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=${REDIS_URL}
CELERY_RESULT_BACKEND=redis://redis:6379/1
TZ=America/Sao_Paulo

# JWT
AUTH_JWT_SECRET=change-me
AUTH_JWT_ALGORITHM=HS256
AUTH_JWT_ISSUER=hexapp
AUTH_JWT_TTL_SECONDS=86400

# Telegram
PUBLIC_BASE_URL=https://seu-domino-ou-ngrok
TELEGRAM_BOT_TOKEN=123456:ABCDEF
TELEGRAM_SET_WEBHOOK=1
TELEGRAM_DROP_PENDING_UPDATES=1

# Mensageria
USE_FAKE_CHANNELS=0
SYSTEM_USER_ID=1       # autor das respostas automáticas
AUTO_REPLY_ENABLED=1   # habilita auto-reply no fluxo inbound
```

### 2) Subir
```bash
docker compose up -d --build
```

O entrypoint do `web` executa automaticamente:
- `python src/manage.py migrate --noinput`  
- `python src/manage.py collectstatic --noinput`  
- `python src/manage.py bootstrap_app --quiet`  
  - Garante canal **telegram** com `bot_token`/`webhook_secret`
  - **Seta o Webhook** (se `TELEGRAM_SET_WEBHOOK=1` e `PUBLIC_BASE_URL` definido)
  - Gera **usuário admin** inicial (definível via `ADMIN_*`)
  - Semear **FAQs** padrão

### 3) Logs
```bash
docker compose logs -f web worker beat
```

---

## ⏱️ Celery (worker/beat)

### Tarefas registradas
- `outbox.drain`, `outbox.process_once`
- `maintenance.purge_old_messages`
- `auto_reply.try_answer`

### Agendamento (em `config/settings.py`, variável `CELERY_BEAT_SCHEDULE`)
- `outbox.drain` (intervalo curto — ex.: 10s ou 60s)
- `maintenance.purge_old_messages` (diário, ex.: 03:00)

> **Importante:** use `CELERY_BEAT_SCHEDULE` nos **settings** (não sobrescreva via `app.conf.beat_schedule`).  
> Se optar por filas dedicadas, alinhe `options: {"queue": "..."}` **e** suba o worker com `-Q nome-da-fila`.

### Comandos úteis
```bash
# Ver tarefas
docker compose exec worker celery -A config.celery_app inspect registered
docker compose exec beat   celery -A config.celery_app inspect scheduled

# Invocar manualmente
docker compose exec worker celery -A config.celery_app call outbox.drain --kwargs='{"limit":100,"max_loops":5,"stop_on_idle":true}'
docker compose exec worker celery -A config.celery_app call maintenance.purge_old_messages --kwargs='{"older_than_days":30,"batch_size":1000}'
```

---

## 🧪 Testes

Rodar localmente (Poetry/venv):
```bash
poetry run python src/manage.py test tests
```

No container:
```bash
docker compose exec web python src/manage.py test tests
```

Cobertura (principais):
- Webhook Telegram (idempotência, secrets, payloads inválidos).
- Envio de mensagem pelo atendente (fila + outbox).
- Busca paginada com filtros e ordenação.
- Processamento de outbox (success/failure).
- Fluxo de autenticação (signup/login + JWT).
- Tarefas de manutenção (purga de mensagens antigas).

---

## 🔧 Manutenção & utilitários

```bash
# Ver engine do banco em runtime
docker compose exec web python src/manage.py shell -c "from django.db import connection; print('vendor=', connection.vendor); print('engine=', connection.settings_dict['ENGINE'])"

# Rodar migrações manualmente (já roda no entrypoint)
docker compose exec web python src/manage.py migrate --noinput

# Webhook Telegram (manual)
docker compose exec web python src/manage.py telegram_tools set-webhook
docker compose exec web python src/manage.py telegram_tools delete-webhook
docker compose exec web python src/manage.py telegram_tools get-me

# Processar outbox (management command)
docker compose exec web python src/manage.py process_outbox --limit 100
```

---

## 🔒 Segurança

- Troque **todas** as secrets (`DJANGO_SECRET_KEY`, `AUTH_JWT_SECRET`, `TELEGRAM_BOT_TOKEN`, etc.).
- `DEBUG=0` em produção e `ALLOWED_HOSTS` restrito.
- Use HTTPS no `PUBLIC_BASE_URL`.