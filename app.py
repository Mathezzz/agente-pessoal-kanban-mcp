"""
Interface de chat do Agente Pessoal — Streamlit UI.

Funcionalidades:
- Troca de provedor LLM (Ollama local / Groq API)
- Histórico de conversa na sessão
- Indicador visual "Pensando..." com st.status durante processamento
"""

import streamlit as st

from agent.langchain_agent import AgentePersonal
from agent.llm_factory import criar_llm, MODELOS_PADRAO
from mcp_client.client import MCPClientSync

# ── Configuração da página ────────────────────────────────────────────

st.set_page_config(
    page_title="Agente Pessoal",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Funções auxiliares ────────────────────────────────────────────────


def _inicializar_mcp() -> MCPClientSync:
    """Cria e conecta o cliente MCP."""
    cliente = MCPClientSync()
    cliente.conectar()
    return cliente


def _inicializar_agente(provedor: str, modelo: str, groq_key: str | None) -> AgentePersonal:
    """Cria o agente com LLM e ferramentas MCP."""
    if provedor == "groq" and groq_key:
        import config
        config.GROQ_API_KEY = groq_key

    llm = criar_llm(provedor=provedor, modelo=modelo)
    ferramentas = st.session_state.mcp_client.como_langchain_tools()
    return AgentePersonal(llm=llm, ferramentas=ferramentas)


def _adicionar_mensagem(papel: str, conteudo: str) -> None:
    """Adiciona mensagem ao histórico de sessão."""
    st.session_state.mensagens.append({"papel": papel, "conteudo": conteudo})


# ── Inicialização de estado da sessão ─────────────────────────────────

if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

if "mcp_client" not in st.session_state:
    st.session_state.mcp_client = None

if "agente" not in st.session_state:
    st.session_state.agente = None

if "provedor_atual" not in st.session_state:
    st.session_state.provedor_atual = None

# ── Sidebar ───────────────────────────────────────────────────────────

with st.sidebar:
    st.title("⚙️ Configurações")
    st.divider()

    provedor = st.selectbox(
        "Provedor LLM",
        options=["ollama", "groq"],
        format_func=lambda x: "🏠 Ollama (local)" if x == "ollama" else "☁️ Groq (API)",
        help="Ollama roda localmente; Groq usa a nuvem e é mais rápido.",
    )

    modelo_padrao = MODELOS_PADRAO.get(provedor, "")
    modelo = st.text_input(
        "Modelo",
        value=modelo_padrao,
        help="Nome do modelo (ex: gemma3:1b, qwen2.5:7b, llama-3.3-70b-versatile)",
    )

    groq_key = None
    if provedor == "groq":
        groq_key = st.text_input(
            "Groq API Key",
            type="password",
            help="Obtenha em https://console.groq.com",
        )

    st.divider()

    if st.button("🚀 Iniciar / Reiniciar Agente", use_container_width=True):
        with st.spinner("Conectando ao servidor MCP..."):
            try:
                if st.session_state.mcp_client:
                    try:
                        st.session_state.mcp_client.desconectar()
                    except Exception:
                        pass

                st.session_state.mcp_client = _inicializar_mcp()
                st.session_state.agente = _inicializar_agente(provedor, modelo, groq_key)
                st.session_state.provedor_atual = provedor
                st.success("Agente iniciado com sucesso!")

            except Exception as erro:
                st.error(f"Erro ao iniciar agente:\n\n{erro}")
                st.session_state.agente = None

    if st.session_state.agente:
        provedor_label = "🏠 Ollama" if st.session_state.provedor_atual == "ollama" else "☁️ Groq"
        st.success(f"Agente ativo — {provedor_label}")
    else:
        st.warning("Agente não iniciado")

    st.divider()

    if st.button("🗑️ Limpar conversa", use_container_width=True):
        st.session_state.mensagens = []
        st.rerun()

    with st.expander("ℹ️ Sobre"):
        st.markdown(
            "**Agente Pessoal** gerencia suas demandas via:\n"
            "- 📧 E-mails do Outlook\n"
            "- 📋 Cards no Trello\n\n"
            "Primeira execução: rode `python auth_outlook.py` para autenticar o Outlook."
        )

# ── Área principal ────────────────────────────────────────────────────

st.title("🤖 Agente Pessoal")
st.caption("Seu assistente para gerenciar demandas, e-mails e tarefas no Trello")

if not st.session_state.agente:
    st.info(
        "👋 Bem-vindo! Configure o provedor LLM na barra lateral e clique em **Iniciar Agente** para começar.",
        icon="ℹ️",
    )
    st.stop()

# ── Histórico de mensagens ────────────────────────────────────────────

for msg in st.session_state.mensagens:
    papel = "user" if msg["papel"] == "human" else "assistant"
    with st.chat_message(papel):
        st.markdown(msg["conteudo"])

# ── Input e processamento ─────────────────────────────────────────────

prompt = st.chat_input("Digite sua mensagem... (ex: Quais são minhas pendências?)")

if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    _adicionar_mensagem("human", prompt)

    with st.chat_message("assistant"):
        # st.status exibe indicador animado "Pensando..." enquanto processa
        # e colapsa automaticamente ao terminar
        with st.status("🤔 Pensando...", expanded=True) as status:
            try:
                resposta = st.session_state.agente.invocar(
                    mensagem=prompt,
                    historico=st.session_state.mensagens[:-1],
                )
                status.update(label="✅ Pronto", state="complete", expanded=False)
            except Exception as erro:
                resposta = f"Desculpe, ocorreu um erro: {erro}"
                status.update(label="❌ Erro", state="error", expanded=False)

        st.markdown(resposta)

    _adicionar_mensagem("assistant", resposta)
