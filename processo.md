# Processo de Desenvolvimento e Decisões de Arquitetura

> **Resumo em rápido**  
> - Arquitetura **Hexagonal (Ports & Adapters)** com **use cases puros** no `core` e integrações no `apps/infra`.  
> - Django + DRF para API, **Outbox Pattern** para envio assíncrono, **JWT** simples para autenticação de agentes.  
> - Integração com **Telegram** (webhook + envio) e **paginação** genérica e tipada.  
> - **Celery/Redis** prontos para automações (limpeza e envio), mas **no PythonAnywhere** usamos *crontab* e SQLite (limitações de serviço).  
> - Testes unitários cobrindo toda a aplicação.  
> - Documentado e conteinerizado (**Docker Compose**) para ambiente local completo (web + db + redis + worker + beat).

---

## 1) Padrões e Arquitetura

### Hexagonal (Ports & Adapters)
- **Objetivo**: separar regra de negócio (núcleo) das integrações (infraestrutura).
- **Camadas**:
  - `src/core`: **puro** (sem ORM). Contém **use cases**, **ports** (interfaces), **DTOs tipados** e **modelos puros**.
  - `src/apps/infra`: adapters que falam com **Django ORM**, **Telegram**, **Redis/Cache**, **Outbox**, etc.
  - `src/apps/agents_api`: views/serializers/routers (DRF), **autenticação** e **services**.
  - `src/apps/webhooks`: endpoints de webhook (ex.: Telegram) chamando **use cases do core**.
- **Benefícios**: fácil teste, substituição de provedores (ex.: trocar Telegram por WhatsApp), **baixo acoplamento**.

### Decisões de estilo
- **DTOs fortemente tipados** (dataclasses e `Literal`) para padronizar contratos entre camadas.
- **Comentários e código em inglês** (requisito de padrão interno), mas a **documentação** em português.
- **Outbox Pattern** para confiabilidade de envios a canais externos.

---

## 2) Requisitos (funcionais e não-funcionais)

### Funcionais
- Cadastro/Login de agente; emissão de **JWT**.
- Recebimento de mensagens via **webhook** do Telegram; persistência com **idempotência**.
- Envio de mensagens pelo agente (autenticado); fila de processamento (**outbox**).
- Listagem paginada e filtrada das mensagens.
- Rotina de **limpeza** de mensagens antigas (30+ dias).
- Bootstrapping: canal Telegram, usuário admin, FAQs.

### Não-funcionais
- Separação de responsabilidades (hexagonal).
- Testabilidade: uso de ports/adapters + DTOs.
- Desempenho simples com possibilidade de escalar (Celery/Redis).
- Deploy simples (Docker Compose local; **PythonAnywhere** sem Docker).

---

## 3) Estrutura de Banco
- **Simplificada** pelo tempo, mas com índices essenciais.  
- Diagrama mantido em **DBML** (ver `document/` e seção *Database Schema* do README).  
- Tabelas principais: `user`, `channel`, `contact`, `message`, `webhook_event`, `outbox_event`, `faq_entry`.

---

## 4) Persistência dos Agentes
- Modelo `User` (infra) e **signup/login** via DRF.
- Senhas **hash** (Django), campo `active` e índices por `username`.

---

## 5) Autenticação
- **JWT** minimalista (PyJWT): `sub` = id do usuário, `exp`, `iat`, `iss`.
- Middleware/permission do DRF injeta `request.user` como `AgentPrincipal` tipado.
- **Por quê**: simples, independente de sessões, adequado a APIs e testes.

---

## 6) Fila de Mensagens e Processamento (Outbox)
- Ao enviar mensagem, criamos `OutboxEvent` (`OutboundMessageQueued`).  
- **Dispatcher** (_adapter_ em `infra.adapters.brokers.outbox_dispatcher`) resolve o client (ex.: Telegram), envia e **marca** `message.status` (`SENT`/`FAILED`).  
- **Sem Celery**: endpoint `/v1/message/process` ou comando `process_outbox` processa em lote.
- **Com Celery**: tarefas `outbox.process_once` / `outbox.drain` e *beat* para agendamento.

---

## 7) Envio do Agente
- Endpoint `POST /v1/message/send` (JWT requerido).  
- Use case `send_agent_message.handle` valida, salva `Message(OUTBOUND/QUEUED)` e enfileira `OutboxEvent`.

---

## 8) Paginação Genérica (+ filtros/ordenação)
- Utilitário `apps.infra.adapters.utils.paged` com **contrato padronizado**:  
  `{"page","size","sort":{"campo":"asc|desc"},"filters":{...}}`
- **Whitelist de campos** e mapeamentos (`filter_map`, `sort_map`) para segurança e clareza.
- **Serializers** validam/normalizam entrada; **DTOs** tipados representam saída.

---

## 9) Search de Mensagens
- `POST /v1/message/search` usando a paginação genérica.  
- Suporta filtros (`contact_id`, `user_id`, `direction`, `status`, intervalo `created_at`, `search` por `body`).  
- Saída com `data[]` (linhas tipadas) + `pagination` (objeto tipado).

---

## 10) Integração Telegram
- **Recebimento**: `apps/webhooks/views/telegram.py` (View) → mapper (`mappers.telegram`) → **use case** `inbound_message.handle`.
- **Envio**: client configurável (ex.: `TelegramClientPTB`) via provider em `infra/dependencies.channel_client_provider`.
- **Webhook**: gerenciado por `bootstrap_app.py` e comando `telegram_tools.py`.

---

## 11) Token/secret do Canal
- `Channel.settings` guarda `bot_token` e `webhook_secret`.  
- `bootstrap_app.py` garante existência do canal Telegram e **atualiza o webhook** quando necessário.

---

## 12) Testes Automatizados
- Testes para: **webhook Telegram**, **envio do agente**, **outbox**, **search paginado**, **limpeza** (Celery) e **auth**.  
- Estratégia: **APITestCase/Client** + fakes/mocks para clients externos; validações tipadas com **DTOs** de resposta.

---

## 13) Limpeza de Mensagens (Celery)
- Tarefa `maintenance.purge_old_messages` remove mensagens **mais antigas que N dias** (configurável).  
- Local: `apps/infra/tasks/maintenance.py` e `services/cleanup.py`.  
- Em produção sem Celery (ex. PythonAnywhere): usar **scheduled task** chamando o comando de limpeza.

---

## 14) Docker/Docker Compose
- Serviços: **web**, **db (Postgres)**, **redis**, **worker (Celery)**, **beat (Celery Beat)**.  
- `entrypoint.sh` aplica migrações, coleta estáticos e inicia Gunicorn.  
- **Bootstrap** automático (`python manage.py bootstrap_app`) cria canal/usuário/FAQs e configura webhook (se variáveis presentes).

---

## 15) Automação (Celery)
- `outbox.drain` a cada minuto/10s (ambiente local).  -> (Gostaria de fazer com mensageria)
- `maintenance.purge_old_messages` 1x/dia.  
- **Fila** única “celery” por simplicidade (pode separar por *queue* no futuro).

---

## 16) Banco + Redis no Docker
- **Local**: Postgres e Redis pela *stack* do Compose.  
- **PythonAnywhere**: **sem Docker**; usa **SQLite** e *scheduled tasks* (sem Redis/Celery).

---

## 17) Auto-reply (FAQ) com Cache (Inacabado)
- **Mínimo viável**: busca naive por sobreposição de tokens, threshold e **cooldown** por contato/pergunta usando **cache** (Redis via `django.core.cache` localmente).  
- Porte de repositório e cache tipados no `core`.  
- Próximos passos: melhorar o *matcher*, curadoria e painel administrativo.

---

## 18–20) Itens pendentes (não feitos)
- Integração com plataforma de atendimento real.  
- Segundo canal (ex.: WhatsApp, Email).  
- Teste de carga + observabilidade (metrics/logs/tracing).