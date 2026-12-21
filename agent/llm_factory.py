"""
Fábrica de clientes LLM com padrão OpenAI-compatible.

Suporta dois provedores:
- Ollama: LLM local, sem custo, sem internet (base_url aponta para localhost)
- Groq:   LLM em nuvem via API rápida, requer chave API

Ambos usam langchain_openai.ChatOpenAI com base_url customizada,
seguindo o padrão da API OpenAI para máxima compatibilidade.
"""

import sys
from pathlib import Path
from typing import Literal

from langchain_openai import ChatOpenAI

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import GROQ_API_KEY, GROQ_BASE_URL, OLLAMA_BASE_URL

# Modelos padrão por provedor
MODELOS_PADRAO = {
    "ollama": "llama3",
    "groq": "llama3-70b-8192",
}

Provedor = Literal["ollama", "groq"]


def criar_llm(
    provedor: Provedor,
    modelo: str | None = None,
    temperatura: float = 0.3,
    streaming: bool = False,
) -> ChatOpenAI:
    """
    Cria instância ChatOpenAI compatível com o provedor selecionado.

    Parâmetros:
        provedor: "ollama" (local) ou "groq" (API em nuvem)
        modelo: nome do modelo; usa padrão do provedor se não informado
        temperatura: criatividade das respostas (0.0 = determinístico, 1.0 = criativo)
        streaming: habilita streaming de tokens para exibição progressiva

    Retorna instância ChatOpenAI configurada.

    Exceções:
        ValueError: provedor inválido ou GROQ_API_KEY ausente ao usar Groq
    """
    nome_modelo = modelo or MODELOS_PADRAO.get(provedor, "")

    if provedor == "ollama":
        return ChatOpenAI(
            model=nome_modelo,
            base_url=OLLAMA_BASE_URL,
            api_key="ollama",  # Ollama não exige chave real, mas o campo é obrigatório
            temperature=temperatura,
            streaming=streaming,
        )

    elif provedor == "groq":
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY não configurada. "
                "Adicione a chave no arquivo .env ou informe na interface."
            )
        return ChatOpenAI(
            model=nome_modelo,
            base_url=GROQ_BASE_URL,
            api_key=GROQ_API_KEY,
            temperature=temperatura,
            streaming=streaming,
        )

    else:
        raise ValueError(
            f"Provedor '{provedor}' não suportado. Use 'ollama' ou 'groq'."
        )
