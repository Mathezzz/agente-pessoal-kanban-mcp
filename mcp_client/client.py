"""
Cliente MCP síncrono para uso com LangChain e Streamlit.

Conecta ao servidor MCP via transporte stdio (subprocesso),
descobre as ferramentas disponíveis e as expõe como StructuredTools do LangChain.

O cliente gerencia seu próprio loop de eventos em uma thread separada para
permitir uso síncrono a partir do Streamlit (que não suporta asyncio direto).
"""

import asyncio
import sys
import threading
from pathlib import Path
from typing import Any, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, Field, create_model
from langchain_core.tools import StructuredTool

# Caminho absoluto do servidor MCP
_SERVER_PATH = str(Path(__file__).parent.parent / "mcp_server" / "server.py")


class MCPClientSync:
    """
    Cliente MCP com interface síncrona.

    Mantém uma sessão assíncrona em thread dedicada e expõe
    métodos síncronos compatíveis com Streamlit e LangChain.
    """

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._executar_loop, daemon=True)
        self._session: Optional[ClientSession] = None
        self._conectado = False
        self._thread.start()

    def _executar_loop(self) -> None:
        """Loop de eventos assíncrono em thread dedicada."""
        self._loop.run_forever()

    def _executar_async(self, corrotina) -> Any:
        """Executa corrotina assíncrona a partir de contexto síncrono."""
        future = asyncio.run_coroutine_threadsafe(corrotina, self._loop)
        return future.result(timeout=60)  # Timeout de 60s por operação

    def conectar(self) -> None:
        """Inicia conexão com o servidor MCP e inicializa a sessão."""
        self._executar_async(self._conectar_async())

    async def _conectar_async(self) -> None:
        """Estabelece conexão stdio com o servidor MCP."""
        params = StdioServerParameters(
            command=sys.executable,  # Usa o mesmo interpretador Python atual
            args=[_SERVER_PATH],
        )
        # Armazena context managers para manter conexão ativa
        self._cm_stdio = stdio_client(params)
        read, write = await self._cm_stdio.__aenter__()

        self._cm_session = ClientSession(read, write)
        self._session = await self._cm_session.__aenter__()

        await self._session.initialize()
        self._conectado = True

    def listar_ferramentas(self) -> list:
        """Retorna lista de ferramentas disponíveis no servidor MCP."""
        if not self._conectado:
            raise RuntimeError("Cliente MCP não conectado. Chame conectar() primeiro.")
        resultado = self._executar_async(self._session.list_tools())
        return resultado.tools

    def chamar_ferramenta(self, nome: str, argumentos: dict) -> Any:
        """
        Executa uma ferramenta do servidor MCP.

        Parâmetros:
            nome: nome da ferramenta
            argumentos: dicionário com os argumentos

        Retorna o conteúdo da resposta como texto.
        """
        if not self._conectado:
            raise RuntimeError("Cliente MCP não conectado. Chame conectar() primeiro.")

        resultado = self._executar_async(
            self._session.call_tool(nome, argumentos)
        )

        # Extrai texto do resultado MCP
        if resultado.content:
            partes = []
            for item in resultado.content:
                if hasattr(item, "text"):
                    partes.append(item.text)
                else:
                    partes.append(str(item))
            return "\n".join(partes)

        return "Ferramenta executada sem retorno."

    def como_langchain_tools(self) -> list[StructuredTool]:
        """
        Converte todas as ferramentas MCP em StructuredTools do LangChain.

        Permite que o agente LangChain utilize as ferramentas MCP
        sem conhecer o protocolo MCP diretamente.
        """
        ferramentas_mcp = self.listar_ferramentas()
        langchain_tools = []

        for ferramenta in ferramentas_mcp:
            tool = self._converter_ferramenta(ferramenta)
            langchain_tools.append(tool)

        return langchain_tools

    def _converter_ferramenta(self, ferramenta_mcp) -> StructuredTool:
        """Converte definição MCP de ferramenta em StructuredTool do LangChain."""
        schema = ferramenta_mcp.inputSchema or {}
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        # Mapa de tipos JSON Schema → Python
        mapa_tipos = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
        }

        campos = {}
        for campo, definicao in properties.items():
            tipo_python = mapa_tipos.get(definicao.get("type", "string"), str)
            descricao_campo = definicao.get("description", "")

            if campo in required:
                campos[campo] = (tipo_python, Field(description=descricao_campo))
            else:
                campos[campo] = (
                    Optional[tipo_python],
                    Field(default=None, description=descricao_campo),
                )

        # Cria modelo Pydantic dinamicamente a partir do schema
        if campos:
            ModeloEntrada = create_model(f"{ferramenta_mcp.name}_args", **campos)
        else:
            class ModeloEntrada(BaseModel):
                pass

        # Captura nome por valor para closure correta no loop
        nome_ferramenta = ferramenta_mcp.name
        cliente_ref = self

        def executar_ferramenta(**kwargs) -> str:
            # Remove valores None para não enviar parâmetros opcionais vazios
            args_limpos = {k: v for k, v in kwargs.items() if v is not None}
            return cliente_ref.chamar_ferramenta(nome_ferramenta, args_limpos)

        return StructuredTool(
            name=ferramenta_mcp.name,
            description=ferramenta_mcp.description or f"Ferramenta: {ferramenta_mcp.name}",
            args_schema=ModeloEntrada,
            func=executar_ferramenta,
        )

    def desconectar(self) -> None:
        """Encerra a sessão MCP e para o loop de eventos."""
        if self._conectado:
            try:
                self._executar_async(self._cm_session.__aexit__(None, None, None))
                self._executar_async(self._cm_stdio.__aexit__(None, None, None))
            except Exception:
                pass
            finally:
                self._conectado = False
        self._loop.call_soon_threadsafe(self._loop.stop)
