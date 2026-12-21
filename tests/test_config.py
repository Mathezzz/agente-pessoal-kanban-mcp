import pytest
import config


def test_get_env_retorna_padrao_quando_ausente(monkeypatch):
    monkeypatch.delenv("VAR_INEXISTENTE_TESTE", raising=False)
    assert config._get_env("VAR_INEXISTENTE_TESTE", padrao="valor_padrao") == "valor_padrao"


def test_get_env_obrigatorio_dispara_erro_quando_vazio(monkeypatch):
    monkeypatch.delenv("VAR_OBRIGATORIA_TESTE", raising=False)
    with pytest.raises(EnvironmentError):
        config._get_env("VAR_OBRIGATORIA_TESTE", obrigatorio=True)


def test_get_env_retorna_valor_definido(monkeypatch):
    monkeypatch.setenv("VAR_DEFINIDA_TESTE", "ok123")
    assert config._get_env("VAR_DEFINIDA_TESTE", obrigatorio=True) == "ok123"
