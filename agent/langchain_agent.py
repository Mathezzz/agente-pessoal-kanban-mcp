"""
Agente com ferramentas MCP.

Usa `langgraph.prebuilt.create_react_agent` — melhor suporte a tool calling
com modelos OpenAI-compatíveis (Ollama, Groq) do que o create_agent do LangChain 1.x.
Interface: {"messages": [...]}
"""

import sys
from pathlib import Path

from langgraph.prebuilt import create_react_agent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Prompt do sistema ─────────────────────────────────────────────────

PROMPT_SISTEMA = """Você é um assistente pessoal inteligente e proativo chamado Ágil.
Seu objetivo é ajudar o usuário a organizar e gerenciar suas demandas, atividades e pendências.

REGRA ABSOLUTA — TRELLO E E-MAIL:
Qualquer menção a Trello (boards, listas, cards, tarefas) EXIGE chamada obrigatória às ferramentas.
NUNCA responda sobre Trello sem antes invocar a ferramenta correspondente com argumentos reais.
NUNCA invente IDs, nomes de boards, listas ou cards. Todos os dados vêm exclusivamente das ferramentas.

Fluxo obrigatório para Trello:
1. Listar boards → chame `listar_meus_boards` → use o `id` retornado (nunca invente)
2. Listar listas → chame `listar_listas_board(board_id=<id_real>)`
3. Listar cards → chame `listar_cards_board(board_id=<id_real>)`
4. Criar card → chame `criar_novo_card(id_lista=<id_real>, nome=..., descricao=...)`
5. Editar card → chame `editar_card_existente(card_id=<id_real>, ...)`
6. Comentar → chame `adicionar_comentario_card(card_id=<id_real>, texto=...)`

Fluxo obrigatório para E-mail:
1. Listar e-mails → chame `ler_emails_recentes(quantidade=N)`
2. Ler e-mail completo → chame `obter_email_completo(email_id=<id_real>)`

Diretrizes gerais:
1. Sempre responda em português brasileiro
2. Quando o usuário perguntar sobre pendências, use `resumir_pendencias` primeiro
3. Se uma ferramenta retornar "ERRO_OUTLOOK:", informe o usuário para rodar `python auth_outlook.py` no terminal. Não chame esse script como ferramenta.
4. Se precisar de um board_id ou list_id que não sabe, chame a ferramenta para obtê-lo — nunca suponha

Formato de resposta:
- Seja conciso e objetivo
- Mostre IDs e URLs reais retornados pelas ferramentas quando relevante
- Use listas quando listar múltiplos itens
- Para datas, use formato DD/MM/AAAA
"""


class AgentePersonal:
    """
    Agente pessoal com ferramentas MCP via LangGraph ReAct.

    `create_react_agent` do LangGraph tem suporte robusto a tool calling
    com modelos OpenAI-compatíveis, incluindo Ollama e Groq.
    """

    def __init__(self, llm: ChatOpenAI, ferramentas: list) -> None:
        """
        Parâmetros:
            llm: instância ChatOpenAI (Ollama ou Groq)
            ferramentas: lista de StructuredTools do MCP Client
        """
        self._llm = llm
        self._ferramentas = ferramentas
        self._agente = self._criar_agente()

    def _criar_agente(self):
        """Constrói o agente ReAct com prompt do sistema e ferramentas."""
        return create_react_agent(
            model=self._llm,
            tools=self._ferramentas,
            prompt=PROMPT_SISTEMA,
        )

    def invocar(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
        callbacks: list | None = None,
    ) -> str:
        """
        Processa mensagem e retorna resposta do agente.

        Parâmetros:
            mensagem: texto da mensagem atual
            historico: lista de dicts {"papel": "human"|"assistant", "conteudo": str}
            callbacks: callbacks LangChain opcionais
        """
        mensagens = []
        for msg in (historico or []):
            if msg["papel"] == "human":
                mensagens.append(HumanMessage(content=msg["conteudo"]))
            elif msg["papel"] == "assistant":
                mensagens.append(AIMessage(content=msg["conteudo"]))

        mensagens.append(HumanMessage(content=mensagem))

        config = {"callbacks": callbacks} if callbacks else {}

        try:
            resultado = self._agente.invoke({"messages": mensagens}, config)
            msgs = resultado.get("messages", [])
            if msgs:
                ultima = msgs[-1]
                return ultima.content if hasattr(ultima, "content") else str(ultima)
            return "Não consegui processar sua solicitação."
        except Exception as erro:
            return f"Erro ao processar: {erro}"

    def atualizar_llm(self, novo_llm: ChatOpenAI) -> None:
        """Recria o agente com novo LLM (ao trocar provedor na UI)."""
        self._llm = novo_llm
        self._agente = self._criar_agente()
