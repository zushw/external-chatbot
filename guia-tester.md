# Guia Rápido — Uso da API no PythonAnywhere

> **Resumo:** este guia mostra, passo a passo, como autenticar, ler mensagens, enviar mensagens como atendente e processar a fila (outbox), usando apenas chamadas HTTP no deploy do PythonAnywhere.

---

## Endpoints principais

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/v1/auth/login` | Login e obtenção de **access_token (JWT)** |
| `POST` | `/v1/message/search` | Busca paginada de mensagens (filtros e ordenação) |
| `POST` | `/v1/message/send` | Enfileira mensagem **outbound** do atendente |
| `POST`/`PATCH` | `/v1/message/process` | Processa a outbox (envia para o canal) |
| `POST` | `/webhooks/telegram/{secret}` | **Webhook do Telegram** (usado pelo Telegram; não chame manualmente) |

**Header padrão autenticado** (use nos endpoints protegidos):  
`Authorization: Bearer <access_token>`  
`Content-Type: application/json`

---

## Passo a passo (do zero)

### 1) Login e obtenha o token
`POST https://murilocgalina.pythonanywhere.com/v1/auth/login`

**Body (JSON):**
```json
{
  "username": "tester",
  "password": "s3nh@Forte"
}
```

**Resposta (200):**
```json
{
  "access_token": "<JWT>",
  "token_type": "bearer",
  "expires_in": 3600
}
```
> Copie o valor de **`access_token`** — você usará nos próximos passos.

---

### 2) Envie uma mensagem para o bot no Telegram
1. Abra o bot `https://t.me/MurilocgalinaBot`.
2. Envie uma mensagem de texto, ex.: **"Olá"**.  
   - O webhook do Telegram criará o **Contact** (com `external_id = chat_id`) e salvará a mensagem **inbound**.

---

### 3) Descubra o `contact_id`
`POST https://murilocgalina.pythonanywhere.com/v1/message/search`

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Body (JSON) — exemplo filtrando por trecho do corpo:**
```json
{
  "page": 1,
  "size": 20,
  "sort": {"id": "asc"},
  "filters": {"search": "olá"}
}
```

**Resposta (200) — exemplo resumido:**
```json
{
  "data": [
    {
      "id": 15,
      "contact_id": 3,
      "user_id": null,
      "direction": "inbound",
      "status": "received",
      "body": "Olá",
      "created_at": "2025-08-21T06:34:12Z"
    }
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total_pages": 1,
    "total_items": 1
  }
}
```
> Anote o **`contact_id`** (no exemplo, `3`).

---

### 4) Envie uma mensagem como atendente
`POST https://murilocgalina.pythonanywhere.com/v1/message/send`

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Body (JSON):**
```json
{
  "contact_id": 3,
  "body": "Olá! Como posso ajudar?"
}
```

**Resposta (202):**
```json
{
  "message_id": 42
}
```
> A mensagem foi **enfileirada** (status `queued`). Falta processar a **outbox** para realmente enviar ao canal (ex.: Telegram).

---

### 5) Processe a outbox
`POST/PATCH https://murilocgalina.pythonanywhere.com/v1/message/process`

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Body (opcional):**
```json
{
  "limit": 100
}
```

**Resposta (200):**
```json
{
  "processed": 1
}
```
> Se `processed` for `1`, sua mensagem foi enviada ao canal. No Telegram, você verá a resposta do atendente no chat.

---

### 6) Verifique o status da mensagem
Repita o **Passo 3** (search) para o mesmo `contact_id`, ordenando por `-id`:
```json
{
  "page": 1,
  "size": 10,
  "sort": {"id": "desc"},
  "filters": {"contact_id": 3}
}
```
Procure a mensagem outbound:  
- `direction = "outbound"`  
- `status` deverá ter evoluído para `"sent"`  
- `channel_message_id` deverá estar preenchido

---

## Exemplos `curl`

> Substitua o token e valores conforme necessário.

**Login:**
```bash
curl -sS -X POST "https://murilocgalina.pythonanywhere.com/v1/auth/login"   -H "Content-Type: application/json"   -d '{"username":"tester","password":"s3nh@Forte"}'
```

**Search (mensagens do contato 3):**
```bash
curl -sS -X POST "https://murilocgalina.pythonanywhere.com/v1/message/search"   -H "Authorization: Bearer <JWT>"   -H "Content-Type: application/json"   -d '{"page":1,"size":10,"sort":{"id":"desc"},"filters":{"contact_id":3}}'
```

**Send (mensagem do atendente):**
```bash
curl -sS -X POST "https://murilocgalina.pythonanywhere.com/v1/message/send"   -H "Authorization: Bearer <JWT>"   -H "Content-Type: application/json"   -d '{"contact_id":3,"body":"Olá! Como posso ajudar?"}'
```

**Process outbox:**
```bash
curl -sS -X POST "https://murilocgalina.pythonanywhere.com/v1/message/process"   -H "Authorization: Bearer <JWT)"   -H "Content-Type: application/json"   -d '{"limit":100}'
```

---

## Por que não há automação (background) no PythonAnywhere Free?

- O plano gratuito não permite **processos em segundo plano** (como **Celery/Redis** ou **workers** persistentes).
- Por isso, **o envio é manual** (chamando `/v1/message/process`).  
