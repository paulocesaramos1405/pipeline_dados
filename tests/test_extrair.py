from datetime import date

import pandas as pd
import pytest
import requests

from tasks import extrair
from tasks.extrair import ExtrairTask, gerar_periodos
from utils.decorators import retry
from utils.excecoes import ExtracaoErro


def resposta_falsa(quantidade):
    def buscar(codigo, inicio, fim):
        return [{"data": "02/01/2024", "valor": "1.0"} for _ in range(quantidade)]

    return buscar


def api_fora_do_ar(codigo, inicio, fim):
    raise requests.ConnectionError("sem conexão")


def test_periodos_de_no_maximo_10_anos():
    periodos = gerar_periodos(date(2000, 1, 1), date(2026, 12, 9))
    assert periodos == [
        (date(2000, 1, 1), date(2009, 12, 31)),
        (date(2010, 1, 1), date(2019, 12, 31)),
        (date(2020, 1, 1), date(2026, 12, 9)),
    ]


def test_extracao_salva_csv_com_minimo_de_registros(tmp_path, monkeypatch):
    monkeypatch.setattr(extrair, "buscar", resposta_falsa(1000))
    saida = tmp_path / "input.csv"

    registros = ExtrairTask(saida, fim=date(2026, 12, 9)).executar()

    df = pd.read_csv(saida)
    assert registros == len(df) == 12000
    assert registros >= 10000
    assert list(df.columns) == ["data", "valor", "serie"]
    assert set(df["serie"]) == {"dolar", "euro", "selic", "ipca"}


def test_extracao_abaixo_do_minimo_gera_erro(tmp_path, monkeypatch):
    monkeypatch.setattr(extrair, "buscar", resposta_falsa(10))
    with pytest.raises(ExtracaoErro, match="mínimo"):
        ExtrairTask(tmp_path / "input.csv").executar()


def test_serie_sem_colunas_esperadas(tmp_path, monkeypatch):
    monkeypatch.setattr(extrair, "buscar", lambda codigo, inicio, fim: [{"x": 1}])
    with pytest.raises(ExtracaoErro, match="colunas"):
        ExtrairTask(tmp_path / "input.csv").executar()


def test_api_fora_do_ar_usa_ultima_extracao(tmp_path, monkeypatch):
    saida = tmp_path / "input.csv"
    pd.DataFrame({"data": ["02/01/2024"] * 5, "valor": [1] * 5, "serie": ["dolar"] * 5}).to_csv(saida, index=False)
    monkeypatch.setattr(extrair, "buscar", api_fora_do_ar)

    assert ExtrairTask(saida).executar() == 5


def test_api_fora_do_ar_sem_extracao_anterior(tmp_path, monkeypatch):
    monkeypatch.setattr(extrair, "buscar", api_fora_do_ar)
    with pytest.raises(ExtracaoErro, match="indisponível"):
        ExtrairTask(tmp_path / "input.csv").executar()


def test_retry_tenta_novamente(monkeypatch):
    monkeypatch.setattr("utils.decorators.time.sleep", lambda segundos: None)
    chamadas = []

    @retry(tentativas=3, excecoes=(ConnectionError,))
    def conectar():
        chamadas.append(1)
        if len(chamadas) < 3:
            raise ConnectionError("falhou")
        return "ok"

    assert conectar() == "ok"
    assert len(chamadas) == 3


def test_retry_desiste_depois_das_tentativas(monkeypatch):
    monkeypatch.setattr("utils.decorators.time.sleep", lambda segundos: None)

    @retry(tentativas=2, excecoes=(ConnectionError,))
    def conectar():
        raise ConnectionError("falhou")

    with pytest.raises(ConnectionError):
        conectar()
