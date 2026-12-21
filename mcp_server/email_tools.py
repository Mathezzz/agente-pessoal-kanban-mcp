"""
Ferramentas de e-mail via Microsoft Graph API (Outlook).

Autenticação: MSAL com fluxo de código de dispositivo.
Token persistido em cache local (~/.agente_pessoal/token_cache.json).
Na primeira execução, rode `python auth_outlook.py` para autenticar.
"""

import sys
from pathlib import Path

import msal
import requests

# Adiciona raiz ao path para importar config
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    AZURE_CLIENT_ID,
    AZURE_TENANT_ID,
    GRAPH_SCOPES,
    GRAPH_BASE_URL,
    TOKEN_CACHE_PATH,
)


def _carregar_cache() -> msal.SerializableTokenCache:
    """Carrega o cache de tokens do disco."""
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_PATH.exists():
        cache.deserialize(TOKEN_CACHE_PATH.read_text(encoding="utf-8"))
    return cache


def _salvar_cache(cache: msal.SerializableTokenCache) -> None:
    """Persiste o cache de tokens no disco."""
    if cache.has_state_changed:
        TOKEN_CACHE_PATH.write_text(cache.serialize(), encoding="utf-8")


def _obter_token() -> str:
    """
    Obtém token de acesso válido para Microsoft Graph.
    Tenta usar token em cache; se expirado, renova silenciosamente.
    Levanta RuntimeError se não houver conta autenticada.
    """
    cache = _carregar_cache()
    app = msal.PublicClientApplication(
        client_id=AZURE_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{AZURE_TENANT_ID}",
        token_cache=cache,
    )

    contas = app.get_accounts()
    if not contas:
        raise RuntimeError(
            "Outlook não autenticado. Execute `python auth_outlook.py` "
            "para realizar a autenticação inicial."
        )

    resultado = app.acquire_token_silent(GRAPH_SCOPES, account=contas[0])
    _salvar_cache(cache)

    if not resultado or "access_token" not in resultado:
        raise RuntimeError(
            f"Falha ao renovar token: {resultado.get('error_description', 'erro desconhecido')}"
        )

    return resultado["access_token"]


def _headers() -> dict:
    """Retorna cabeçalhos HTTP com token de autorização."""
    return {"Authorization": f"Bearer {_obter_token()}"}


# ── Ferramentas expostas pelo MCP Server ─────────────────────────────


def ler_emails(quantidade: int = 10) -> list[dict]:
    """
    Lê os e-mails mais recentes da caixa de entrada do Outlook.

    Parâmetros:
        quantidade: número de e-mails a retornar (padrão 10)

    Retorna lista de dicts com: id, remetente, assunto, data, trecho do corpo.
    """
    url = (
        f"{GRAPH_BASE_URL}/me/messages"
        f"?$top={quantidade}"
        f"&$select=id,from,subject,receivedDateTime,bodyPreview,isRead"
        f"&$orderby=receivedDateTime desc"
    )
    resp = requests.get(url, headers=_headers(), timeout=15)
    resp.raise_for_status()

    emails = []
    for msg in resp.json().get("value", []):
        emails.append({
            "id": msg["id"],
            "remetente": msg["from"]["emailAddress"]["address"],
            "nome_remetente": msg["from"]["emailAddress"].get("name", ""),
            "assunto": msg.get("subject", "(sem assunto)"),
            "data": msg.get("receivedDateTime", ""),
            "trecho": msg.get("bodyPreview", ""),
            "lido": msg.get("isRead", True),
        })

    return emails


def obter_corpo_email(email_id: str) -> dict:
    """
    Obtém o conteúdo completo de um e-mail pelo seu ID.

    Parâmetros:
        email_id: ID do e-mail (obtido via ler_emails)

    Retorna dict com: assunto, remetente, data, corpo completo (texto).
    """
    url = f"{GRAPH_BASE_URL}/me/messages/{email_id}?$select=subject,from,receivedDateTime,body"
    resp = requests.get(url, headers=_headers(), timeout=15)
    resp.raise_for_status()

    msg = resp.json()
    corpo = msg.get("body", {})

    return {
        "id": email_id,
        "assunto": msg.get("subject", "(sem assunto)"),
        "remetente": msg["from"]["emailAddress"]["address"],
        "data": msg.get("receivedDateTime", ""),
        "corpo": corpo.get("content", ""),
        "tipo_corpo": corpo.get("contentType", "text"),
    }
