import pandas as pd
import pytest

from tasks.transformar import TransformarTask, calcular_indicadores, limpar
from utils.excecoes import TransformacaoErro


def test_limpeza_remove_nulos_invalidos_e_duplicados(arquivo_input):
    df = pd.read_csv(arquivo_input, dtype=str)
    total = len(df)

    limpo = limpar(df)

    assert len(limpo) == total - 3
    assert not limpo.duplicated(subset=["serie", "data"]).any()
    assert limpo["valor"].dtype == float
    assert pd.api.types.is_datetime64_any_dtype(limpo["data"])


def test_padroniza_nome_das_colunas():
    df = pd.DataFrame({" Data ": ["02/01/2024"], "VALOR": ["5.0"], "Serie": ["Dolar"]})
    limpo = limpar(df)
    assert list(limpo.columns) == ["data", "valor", "serie"]
    assert limpo["serie"].iloc[0] == "dolar"


def test_coluna_faltando_gera_erro():
    with pytest.raises(TransformacaoErro, match="Colunas ausentes"):
        limpar(pd.DataFrame({"data": ["02/01/2024"], "valor": ["5"]}))


def test_indicadores_mensais(arquivo_input):
    df = limpar(pd.read_csv(arquivo_input, dtype=str))
    mensal = calcular_indicadores(df)

    assert len(mensal) == 12
    dezembro = mensal[mensal["mes"] == "2023-12"].iloc[0]
    assert dezembro["selic_aa"] == pytest.approx((1.0005**252 - 1) * 100, abs=0.001)
    assert dezembro["ipca_12m"] == pytest.approx((1.005**12 - 1) * 100, abs=0.001)
    assert dezembro["dolar_medio"] == 5.0
    assert mensal["ipca_12m"].iloc[:11].isna().all()


@pytest.mark.parametrize("valor, esperado", [("5.0", 5.0), ("abc", None), ("", None)])
def test_conversao_de_valores(valor, esperado):
    df = pd.DataFrame({"data": ["02/01/2024"], "valor": [valor], "serie": ["dolar"]})
    limpo = limpar(df)
    if esperado is None:
        assert limpo.empty
    else:
        assert limpo["valor"].iloc[0] == esperado


def test_transformacao_gera_stage(arquivo_input, tmp_path):
    saida = tmp_path / "stage.csv"
    registros = TransformarTask(arquivo_input, saida).executar()

    stage = pd.read_csv(saida)
    assert saida.exists()
    assert registros == len(pd.read_csv(arquivo_input)) - 3
    assert "juro_real" in stage.columns


def test_transformacao_sem_arquivo_de_entrada(tmp_path):
    with pytest.raises(TransformacaoErro, match="não encontrado"):
        TransformarTask(tmp_path / "nao_existe.csv", tmp_path / "stage.csv").executar()
