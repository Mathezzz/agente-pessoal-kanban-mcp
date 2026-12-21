"""
Servidor MCP (Model Context Protocol) do Agente Pessoal.

Expõe ferramentas de e-mail (Outlook) e Trello via protocolo MCP com
transporte stdio. Este processo é iniciado como subprocesso pelo cliente MCP.

Uso direto para teste:
    python mcp_server/server.py
"""

import sys
from pathlib import Path

# Garante que a raiz do projeto esteja no path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp.server.fastmcp import FastMCP
from mcp_server.email_tools import ler_emails, obter_corpo_email
from mcp_server.trello_tools import (
    listar_boards,
    listar_listas,
    listar_cards,
    criar_card,
    editar_card,
    comentar_card,
)

# Instância do servidor MCP
mcp = FastMCP(
    name="agente-pessoal",
    instructions=(
        "Servidor de ferramentas para gerenciamento pessoal. "
        "Acessa e-mails do Outlook e gerencia cards no Trello."
    ),
)


# ── Ferramentas de E-mail ─────────────────────────────────────────────


@mcp.tool()
def ler_emails_recentes(quantidade: int = 10) -> str:
    """
    Lê os e-mails mais recentes da caixa de entrada do Outlook.

    Args:
        quantidade: Número de e-mails a retornar (padrão: 10)
    """
    try:
        return str(ler_emails(quantidade))
    except RuntimeError as e:
        # Retorna mensagem de erro como texto — o agente lê e informa o usuário
        return f"ERRO_OUTLOOK: {e}"
    except Exception as e:
        return f"ERRO_OUTLOOK: {e}"


@mcp.tool()
def obter_email_completo(email_id: str) -> str:
    """
    Obtém o conteúdo completo de um e-mail para leitura ou resumo.

    Args:
        email_id: ID do e-mail (obtido via ler_emails_recentes)
    """
    try:
        return str(obter_corpo_email(email_id))
    except RuntimeError as e:
        return f"ERRO_OUTLOOK: {e}"
    except Exception as e:
        return f"ERRO_OUTLOOK: {e}"


# ── Ferramentas do Trello ─────────────────────────────────────────────


@mcp.tool()
def listar_meus_boards() -> list[dict]:
    """Lista todos os boards (quadros) ativos do usuário no Trello."""
    return listar_boards()


@mcp.tool()
def listar_listas_board(board_id: str) -> list[dict]:
    """
    Lista as colunas (listas) de um board do Trello.

    Args:
        board_id: ID do board (obtido via listar_meus_boards)
    """
    return listar_listas(board_id)


@mcp.tool()
def listar_cards_board(board_id: str, nome_lista: str = "") -> list[dict]:
    """
    Lista os cards de um board, com filtro opcional por coluna.

    Args:
        board_id: ID do board no Trello
        nome_lista: Nome da lista para filtrar (ex: "Em andamento"). Deixe vazio para todos.
    """
    filtro = nome_lista if nome_lista.strip() else None
    return listar_cards(board_id, filtro)


@mcp.tool()
def criar_novo_card(
    id_lista: str,
    nome: str,
    descricao: str = "",
    vencimento: str = "",
) -> dict:
    """
    Cria um novo card em uma lista do Trello.

    Args:
        id_lista: ID da lista onde criar o card (obtido via listar_listas_board)
        nome: Título do card
        descricao: Descrição detalhada do card (opcional)
        vencimento: Data de vencimento no formato ISO 8601 (opcional), ex: "2024-12-31T18:00:00.000Z"
    """
    return criar_card(id_lista, nome, descricao, vencimento or None)


@mcp.tool()
def editar_card_existente(
    card_id: str,
    nome: str = "",
    descricao: str = "",
    vencimento: str = "",
    id_lista_destino: str = "",
) -> dict:
    """
    Edita título, descrição, data de vencimento ou move um card para outra lista.

    Args:
        card_id: ID do card a editar
        nome: Novo título (deixe vazio para não alterar)
        descricao: Nova descrição (deixe vazio para não alterar)
        vencimento: Nova data de vencimento ISO 8601 (deixe vazio para não alterar)
        id_lista_destino: ID da lista de destino para mover o card (deixe vazio para não mover)
    """
    return editar_card(
        card_id,
        nome=nome or None,
        descricao=descricao or None,
        vencimento=vencimento or None,
        id_lista_destino=id_lista_destino or None,
    )


@mcp.tool()
def adicionar_comentario_card(card_id: str, texto: str) -> dict:
    """
    Adiciona um comentário em um card do Trello.

    Args:
        card_id: ID do card
        texto: Texto do comentário
    """
    return comentar_card(card_id, texto)


@mcp.tool()
def resumir_pendencias() -> dict:
    """
    Consolida um resumo de todas as pendências do usuário:
    e-mails não lidos e cards em aberto no primeiro board ativo do Trello.
    """
    resumo: dict = {"emails_nao_lidos": [], "cards_pendentes": []}

    # E-mails não lidos
    try:
        todos_emails = ler_emails(20)
        resumo["emails_nao_lidos"] = [
            e for e in todos_emails if not e.get("lido", True)
        ]
    except Exception as erro:
        resumo["erro_email"] = str(erro)

    # Cards do Trello (primeiro board ativo)
    try:
        boards = listar_boards()
        if boards:
            primeiro_board = boards[0]
            cards = listar_cards(primeiro_board["id"])
            resumo["cards_pendentes"] = cards
            resumo["board_nome"] = primeiro_board["nome"]
    except Exception as erro:
        resumo["erro_trello"] = str(erro)

    return resumo


# ── Ponto de entrada ──────────────────────────────────────────────────

if __name__ == "__main__":
    # Inicia o servidor MCP com transporte stdio
    mcp.run(transport="stdio")
