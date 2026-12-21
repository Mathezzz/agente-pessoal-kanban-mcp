# Agente Pessoal Kanban

Assistente de IA para gerenciamento de demandas, tarefas e e-mails.  
Interface de chat via Streamlit, integração com Trello e Outlook, agente LangChain com ferramentas MCP.

---

## Arquitetura

```
┌─────────────────────────────────────────────────┐
│                  Streamlit UI                   │
│  (chat + troca de provedor + indicador visual)  │
└───────────────────┬─────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────┐
│            Agente LangChain (ReAct)             │
│  LLM via OpenAI-compatible API (Ollama / Groq)  │
└───────────────────┬─────────────────────────────┘
                    │ ferramentas
┌───────────────────▼─────────────────────────────┐
│              MCP Client (stdio)                 │
│        converte ferramentas MCP → LangChain     │
└───────────────────┬─────────────────────────────┘
                    │ subprocess + stdio
┌───────────────────▼─────────────────────────────┐
│              MCP Server (FastMCP)               │
│  ┌──────────────┐  ┌──────────────────────────┐ │
│  │ Email Tools  │  │      Trello Tools        │ │
│  │ (Graph API)  │  │  (REST API - py-requests) │ │
│  └──────────────┘  └──────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

---

## Pré-requisitos

- Python 3.11+
- Conta Microsoft 365 (para acesso ao Outlook)
- Conta Trello com API Key e Token
- Conta Groq (opcional, para usar Groq em vez de Ollama)
- Ollama instalado localmente (opcional, para rodar LLMs sem internet)

---

## Configuração

### 1. Clone e instale dependências

```bash
git clone <url-do-repositorio>
cd agente_pessoal_kanban_python
pip install -r requirements.txt
```

### 2. Crie o arquivo `.env`

```bash
cp .env.example .env
```

Edite `.env` com suas credenciais (instruções abaixo para cada serviço).

---

### 3. Configuração do Trello

1. Acesse [trello.com/app-key](https://trello.com/app-key) e copie sua **API Key**
2. Gere um **Token** clicando em "Token" na mesma página (autorize acesso de leitura e escrita)
3. Preencha no `.env`:
   ```env
   TRELLO_API_KEY=sua_api_key
   TRELLO_TOKEN=seu_token
   ```

---

### 4. Configuração do Outlook (Microsoft Graph)

O Microsoft Graph API é **gratuito** para contas Microsoft 365 pessoais e empresariais.

#### 4.1 Registrar aplicativo no Azure AD

1. Acesse [portal.azure.com](https://portal.azure.com) e faça login
2. Vá em **Azure Active Directory** → **Registros de aplicativo** → **Novo registro**
3. Preencha:
   - Nome: `AgentePersonalLocal` (ou qualquer nome)
   - Tipo de conta: *Contas em qualquer diretório organizacional e contas pessoais da Microsoft*
   - URI de Redirecionamento: selecione **Aplicativo móvel e de área de trabalho** → `https://login.microsoftonline.com/common/oauth2/nativeclient`
4. Clique em **Registrar**
5. Copie o **ID do Aplicativo (cliente)** → cole em `AZURE_CLIENT_ID` no `.env`
6. Copie o **ID do Diretório (locatário)** → cole em `AZURE_TENANT_ID` no `.env`  
   *(ou use `common` para contas pessoais)*

#### 4.2 Adicionar permissões de e-mail

1. Na página do app registrado, vá em **Permissões de API** → **Adicionar uma permissão**
2. Selecione **Microsoft Graph** → **Permissões delegadas**
3. Busque e selecione `Mail.Read`
4. Clique em **Adicionar permissões**
5. *(Opcional)* Clique em **Conceder consentimento do administrador** se sua conta for de organização

#### 4.3 Autenticar pela primeira vez

```bash
python auth_outlook.py
```

Siga as instruções no terminal: acesse a URL exibida, insira o código e faça login com sua conta Microsoft.  
O token é salvo em `~/.agente_pessoal/token_cache.json` e renovado automaticamente.

---

### 5. Configuração do Groq (opcional)

1. Crie uma conta em [console.groq.com](https://console.groq.com)
2. Gere uma API Key em **API Keys**
3. Preencha no `.env`:
   ```env
   GROQ_API_KEY=sua_chave_groq
   ```

---

### 6. Configuração do Ollama (opcional)

1. Instale o Ollama: [ollama.com/download](https://ollama.com/download)
2. Baixe um modelo:
   ```bash
   ollama pull llama3
   ```
3. O Ollama roda automaticamente em `http://localhost:11434` — nenhuma configuração adicional necessária.

---

## Como rodar

### Iniciar a interface de chat

```bash
streamlit run app.py
```

Acesse `http://localhost:8501` no navegador.

### Na interface:

1. Selecione o **provedor** (Ollama ou Groq) na barra lateral
2. Confirme ou altere o **modelo**
3. Se usar Groq, informe a **API Key**
4. Clique em **Iniciar Agente**
5. Comece a conversar!

---

## Exemplos de uso

- `"Quais são minhas pendências?"` — consolida e-mails não lidos + cards do Trello
- `"Leia meus últimos 5 e-mails"` — lista e-mails recentes
- `"Resuma o e-mail com assunto X"` — obtém e resume um e-mail específico
- `"Quais cards estão em 'Em andamento' no board Trabalho?"` — filtra cards por lista
- `"Crie um card 'Revisar proposta' na lista 'A fazer' do board Trabalho"` — cria card
- `"Adicione o comentário 'Aprovado pela equipe' no card Y"` — comenta em card
- `"Mova o card X para a lista 'Concluído'"` — edita card

---

## Estrutura do projeto

```
agente_pessoal_kanban_python/
├── app.py                    # Interface Streamlit
├── auth_outlook.py           # Script de autenticação inicial do Outlook
├── config.py                 # Carregamento de variáveis de ambiente
├── requirements.txt
├── .env.example
│
├── agent/
│   ├── llm_factory.py        # Cria LLM (Ollama/Groq) via OpenAI-compatible API
│   └── langchain_agent.py    # Agente ReAct com ferramentas MCP
│
├── mcp_server/
│   ├── server.py             # Servidor MCP (FastMCP, transporte stdio)
│   ├── email_tools.py        # Ferramentas de e-mail via Microsoft Graph
│   └── trello_tools.py       # Ferramentas do Trello via REST API
│
└── mcp_client/
    └── client.py             # Cliente MCP síncrono com bridge para LangChain
```

---

## Solução de problemas

| Problema | Solução |
|---|---|
| `Outlook não autenticado` | Execute `python auth_outlook.py` |
| `GROQ_API_KEY não configurada` | Adicione a chave no `.env` ou na interface |
| `Connection refused` (Ollama) | Verifique se o Ollama está rodando: `ollama serve` |
| Agente não responde | Clique em **Reiniciar Agente** na barra lateral |
| Erro no Trello `401 Unauthorized` | Verifique `TRELLO_API_KEY` e `TRELLO_TOKEN` no `.env` |
