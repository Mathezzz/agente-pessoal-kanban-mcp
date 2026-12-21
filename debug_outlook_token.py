import json
from pathlib import Path

import msal

from config import AZURE_CLIENT_ID, AZURE_TENANT_ID, GRAPH_SCOPES, TOKEN_CACHE_PATH


def main() -> None:
    print("DEBUG: Outlook/MSAL token verification")
    print(f"AZURE_CLIENT_ID: {AZURE_CLIENT_ID}")
    print(f"AZURE_TENANT_ID: {AZURE_TENANT_ID}")
    print(f"TOKEN_CACHE_PATH: {TOKEN_CACHE_PATH}")
    print(f"Cache existe: {TOKEN_CACHE_PATH.exists()}")

    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_PATH.exists():
        cache_data = TOKEN_CACHE_PATH.read_text(encoding="utf-8")
        cache.deserialize(cache_data)
        print("Cache carregado com sucesso.")
        print(f"Cache raw size: {len(cache_data)} bytes")
    else:
        print("Cache não encontrado. Rode python auth_outlook.py primeiro.")

    app = msal.PublicClientApplication(
        client_id=AZURE_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{AZURE_TENANT_ID}",
        token_cache=cache,
    )

    contas = app.get_accounts()
    print(f"Contas no cache: {len(contas)}")
    for idx, conta in enumerate(contas, start=1):
        print(f"  Conta {idx}:")
        print(f"    username: {conta.get('username')}")
        print(f"    home_account_id: {conta.get('home_account_id')}")
        print(f"    environment: {conta.get('environment')}")

    if not contas:
        print("Nenhuma conta encontrada no cache. Autentique com python auth_outlook.py")
        return

    print("Tentando acquire_token_silent...")
    resultado = app.acquire_token_silent(GRAPH_SCOPES, account=contas[0])
    print("Resultado de acquire_token_silent:")
    if resultado is None:
        print("  Resultado: None")
        print("  O MSAL não conseguiu renovar o token silenciosamente.")
        return

    # Print selected response fields only.
    result_safe = {
        k: v for k, v in resultado.items() if k in ("access_token", "token_type", "expires_in", "expires_on", "error", "error_description")
    }
    print(json.dumps(result_safe, indent=2, ensure_ascii=False))

    if "access_token" in resultado:
        print("Access token obtido com sucesso.")
    else:
        print("Falha ao obter access token.")


if __name__ == "__main__":
    main()
