"""
Script de autenticação inicial do Outlook via Microsoft Graph.

Execute UMA VEZ antes de usar o agente:
    python auth_outlook.py

O token é salvo em cache local (~/.agente_pessoal/token_cache.json)
e renovado automaticamente pelo servidor MCP nas execuções seguintes.
"""

import sys
import msal
from config import AZURE_CLIENT_ID, AZURE_TENANT_ID, GRAPH_SCOPES, TOKEN_CACHE_PATH


def autenticar() -> bool:
    """
    Realiza autenticação via fluxo de código de dispositivo.

    O usuário receberá um URL e um código para inserir no navegador.
    Não requer redirect URI configurado no Azure — ideal para apps locais.

    Retorna True em caso de sucesso, False em caso de erro.
    """
    if not AZURE_CLIENT_ID:
        print("❌ AZURE_CLIENT_ID não configurado no .env")
        print("   Consulte o README.md → seção 'Configuração do Outlook'")
        return False

    # Carrega cache existente (se houver)
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_PATH.exists():
        cache.deserialize(TOKEN_CACHE_PATH.read_text(encoding="utf-8"))

    app = msal.PublicClientApplication(
        client_id=AZURE_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{AZURE_TENANT_ID}",
        token_cache=cache,
    )

    # Verifica se já há conta autenticada no cache
    contas = app.get_accounts()
    if contas:
        resultado = app.acquire_token_silent(GRAPH_SCOPES, account=contas[0])
        if resultado and "access_token" in resultado:
            print(f"✅ Já autenticado como: {contas[0].get('username', 'usuário')}")
            print("   Token válido — nenhuma ação necessária.")
            return True

    # Inicia fluxo de código de dispositivo
    print("\n🔐 Iniciando autenticação com Microsoft Graph...\n")
    flow = app.initiate_device_flow(scopes=GRAPH_SCOPES)

    if "user_code" not in flow:
        print(f"❌ Erro ao iniciar fluxo de autenticação: {flow.get('error_description', 'desconhecido')}")
        return False

    # Exibe instruções para o usuário
    print("=" * 60)
    print(flow["message"])
    print("=" * 60)
    print("\nAguardando autenticação no navegador...")

    # Aguarda o usuário concluir a autenticação (bloqueante)
    resultado = app.acquire_token_by_device_flow(flow)

    if "access_token" in resultado:
        # Persiste o token em cache
        if cache.has_state_changed:
            TOKEN_CACHE_PATH.write_text(cache.serialize(), encoding="utf-8")
            print(f"\n✅ Autenticado com sucesso!")
            print(f"   Token salvo em: {TOKEN_CACHE_PATH}")
        return True
    else:
        erro = resultado.get("error_description", "erro desconhecido")
        print(f"\n❌ Falha na autenticação: {erro}")
        return False


if __name__ == "__main__":
    sucesso = autenticar()
    sys.exit(0 if sucesso else 1)
