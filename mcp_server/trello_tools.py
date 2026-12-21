"""
Ferramentas de gerenciamento do Trello via API REST.

Operações suportadas: listar boards/cards, criar card,
editar card, adicionar comentário.
"""

import sys
from pathlib import Path

import requests

# Adiciona raiz ao path para importar config
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import TRELLO_API_KEY, TRELLO_TOKEN, TRELLO_BASE_URL


def _params_base() -> dict:
    """Parâmetros de autenticação obrigatórios em toda requisição Trello."""
    return {"key": TRELLO_API_KEY, "token": TRELLO_TOKEN}


# ── Ferramentas expostas pelo MCP Server ─────────────────────────────


def listar_boards() -> list[dict]:
    """
    Lista todos os boards (quadros) do usuário no Trello.

    Retorna lista de dicts com: id, nome, url.
    """
    url = f"{TRELLO_BASE_URL}/members/me/boards"
    params = {**_params_base(), "fields": "id,name,url,closed"}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()

    return [
        {"id": b["id"], "nome": b["name"], "url": b["url"], "arquivado": b.get("closed", False)}
        for b in resp.json()
        if not b.get("closed", False)  # Exclui boards arquivados
    ]


def listar_listas(board_id: str) -> list[dict]:
    """
    Lista todas as listas (colunas) de um board específico.

    Parâmetros:
        board_id: ID do board no Trello

    Retorna lista de dicts com: id, nome.
    """
    url = f"{TRELLO_BASE_URL}/boards/{board_id}/lists"
    params = {**_params_base(), "fields": "id,name"}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()

    return [{"id": lst["id"], "nome": lst["name"]} for lst in resp.json()]


def listar_cards(board_id: str, nome_lista: str | None = None) -> list[dict]:
    """
    Lista os cards de um board, com filtro opcional por nome de lista.

    Parâmetros:
        board_id: ID do board no Trello
        nome_lista: nome da lista para filtrar (opcional)

    Retorna lista de dicts com: id, nome, descrição, lista, vencimento, labels.
    """
    url = f"{TRELLO_BASE_URL}/boards/{board_id}/cards"
    params = {
        **_params_base(),
        "fields": "id,name,desc,idList,due,labels",
        "list": "open",
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()

    # Obtém mapa id_lista → nome para enriquecer resultado
    listas = {lst["id"]: lst["nome"] for lst in listar_listas(board_id)}

    cards = []
    for card in resp.json():
        nome_lista_card = listas.get(card.get("idList", ""), "")

        # Aplica filtro por lista se informado
        if nome_lista and nome_lista.lower() not in nome_lista_card.lower():
            continue

        cards.append({
            "id": card["id"],
            "nome": card["name"],
            "descricao": card.get("desc", ""),
            "lista": nome_lista_card,
            "id_lista": card.get("idList", ""),
            "vencimento": card.get("due"),
            "labels": [lbl["name"] for lbl in card.get("labels", [])],
        })

    return cards


def criar_card(
    id_lista: str,
    nome: str,
    descricao: str = "",
    vencimento: str | None = None,
) -> dict:
    """
    Cria um novo card em uma lista do Trello.

    Parâmetros:
        id_lista: ID da lista onde o card será criado
        nome: título do card
        descricao: descrição detalhada (opcional)
        vencimento: data de vencimento no formato ISO 8601 (opcional), ex: "2024-12-31T18:00:00.000Z"

    Retorna dict com id, nome e url do card criado.
    """
    url = f"{TRELLO_BASE_URL}/cards"
    params = {
        **_params_base(),
        "idList": id_lista,
        "name": nome,
        "desc": descricao,
    }
    if vencimento:
        params["due"] = vencimento

    resp = requests.post(url, params=params, timeout=15)
    resp.raise_for_status()

    card = resp.json()
    return {"id": card["id"], "nome": card["name"], "url": card.get("url", "")}


def editar_card(
    card_id: str,
    nome: str | None = None,
    descricao: str | None = None,
    vencimento: str | None = None,
    id_lista_destino: str | None = None,
) -> dict:
    """
    Edita campos de um card existente no Trello.

    Parâmetros:
        card_id: ID do card a editar
        nome: novo título (opcional)
        descricao: nova descrição (opcional)
        vencimento: nova data de vencimento ISO 8601 (opcional)
        id_lista_destino: mover card para outra lista (opcional)

    Retorna dict com id, nome e url do card atualizado.
    """
    url = f"{TRELLO_BASE_URL}/cards/{card_id}"
    params = _params_base()

    # Adiciona apenas campos fornecidos
    if nome is not None:
        params["name"] = nome
    if descricao is not None:
        params["desc"] = descricao
    if vencimento is not None:
        params["due"] = vencimento
    if id_lista_destino is not None:
        params["idList"] = id_lista_destino

    resp = requests.put(url, params=params, timeout=15)
    resp.raise_for_status()

    card = resp.json()
    return {"id": card["id"], "nome": card["name"], "url": card.get("url", "")}


def comentar_card(card_id: str, texto: str) -> dict:
    """
    Adiciona um comentário a um card do Trello.

    Parâmetros:
        card_id: ID do card
        texto: texto do comentário

    Retorna dict com id e data do comentário criado.
    """
    url = f"{TRELLO_BASE_URL}/cards/{card_id}/actions/comments"
    params = {**_params_base(), "text": texto}
    resp = requests.post(url, params=params, timeout=15)
    resp.raise_for_status()

    acao = resp.json()
    return {"id": acao["id"], "data": acao.get("date", "")}
