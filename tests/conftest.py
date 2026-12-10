import pandas as pd
import pytest

from utils.logger import configurar_log


@pytest.fixture(autouse=True)
def log_temporario(tmp_path):
    configurar_log(tmp_path / "teste.log")


@pytest.fixture
def arquivo_input(tmp_path):
    linhas = []
    for dia in pd.bdate_range("2023-01-02", "2023-12-29"):
        data = dia.strftime("%d/%m/%Y")
        linhas.append({"data": data, "valor": "5.0", "serie": "dolar"})
        linhas.append({"data": data, "valor": "5.5", "serie": "euro"})
        linhas.append({"data": data, "valor": "0.05", "serie": "selic"})
    for mes in range(1, 13):
        linhas.append({"data": f"01/{mes:02d}/2023", "valor": "0.5", "serie": "ipca"})

    linhas.append({"data": "02/01/2023", "valor": "5.0", "serie": "dolar"})
    linhas.append({"data": "03/01/2023", "valor": "", "serie": "euro"})
    linhas.append({"data": "data errada", "valor": "5.0", "serie": "dolar"})

    caminho = tmp_path / "input.csv"
    pd.DataFrame(linhas).to_csv(caminho, index=False)
    return caminho
