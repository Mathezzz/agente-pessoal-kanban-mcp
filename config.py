"""
Configurações globais do projeto.
Carrega variáveis de ambiente do arquivo .env.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega variáveis do .env usando path absoluto — funciona em subprocessos com CWD diferente
_ROOT = Path(__file__).parent
load_dotenv(_ROOT / ".env")


def _get_env(chave: str, obrigatorio: bool = False, padrao: str = "") -> str:
    """Obtém variável de ambiente com validação opcional."""
    valor = os.getenv(chave, padrao)
    if obrigatorio and not valor:
        raise EnvironmentError(
            f"Variável de ambiente obrigatória não configurada: {chave}\n"
            f"Copie .env.example para .env e preencha os valores."
        )
    return valor


# ── Groq ──────────────────────────────────────────────────────────────
GROQ_API_KEY = _get_env("GROQ_API_KEY")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# ── Ollama ────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = _get_env("OLLAMA_BASE_URL", padrao="http://localhost:11434/v1")

# ── Trello ────────────────────────────────────────────────────────────
TRELLO_API_KEY = _get_env("TRELLO_API_KEY")
TRELLO_TOKEN = _get_env("TRELLO_TOKEN")
TRELLO_BASE_URL = "https://api.trello.com/1"

# ── Microsoft Graph (Outlook) ─────────────────────────────────────────
AZURE_CLIENT_ID = _get_env("AZURE_CLIENT_ID")
AZURE_TENANT_ID = _get_env("AZURE_TENANT_ID", padrao="common")
# Scope com URL completa evita mismatch no cache do MSAL
GRAPH_SCOPES = ["https://graph.microsoft.com/Mail.Read"]
GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"

# Cache do token MSAL
TOKEN_CACHE_PATH = Path.home() / ".agente_pessoal" / "token_cache.json"
TOKEN_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
