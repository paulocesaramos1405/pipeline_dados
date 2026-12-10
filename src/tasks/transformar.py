from pathlib import Path

import pandas as pd

from task import Task
from utils.excecoes import TransformacaoErro
from utils.logger import logger

COLUNAS = ["data", "valor", "serie"]


def limpar(df):
    df.columns = [coluna.strip().lower() for coluna in df.columns]
    faltando = [coluna for coluna in COLUNAS if coluna not in df.columns]
    if faltando:
        raise TransformacaoErro(f"Colunas ausentes no arquivo de entrada: {faltando}")

    df = df[COLUNAS].copy()
    df["serie"] = df["serie"].str.strip().str.lower()
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y", errors="coerce")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

    antes = len(df)
    df = df.dropna()
    nulos = antes - len(df)

    antes = len(df)
    df = df.drop_duplicates(subset=["serie", "data"], keep="last")
    duplicados = antes - len(df)

    logger.info(f"Transformar: {nulos} registros nulos ou inválidos removidos, {duplicados} duplicados removidos")
    return df


def calcular_indicadores(df):
    df = df.copy()
    selic = df["serie"] == "selic"
    df.loc[selic, "valor"] = ((1 + df.loc[selic, "valor"] / 100) ** 252 - 1) * 100
    df["mes"] = df["data"].dt.strftime("%Y-%m")

    mensal = df.pivot_table(index="mes", columns="serie", values="valor", aggfunc="mean")
    mensal = mensal.rename(
        columns={"dolar": "dolar_medio", "euro": "euro_medio", "selic": "selic_aa", "ipca": "ipca_mes"}
    )

    mensal["dolar_variacao"] = (mensal["dolar_medio"] / mensal["dolar_medio"].shift(1) - 1) * 100
    fator_ipca = 1 + mensal["ipca_mes"] / 100
    mensal["ipca_12m"] = (fator_ipca.rolling(12).apply(lambda x: x.prod(), raw=True) - 1) * 100
    mensal["juro_real"] = ((1 + mensal["selic_aa"] / 100) / (1 + mensal["ipca_12m"] / 100) - 1) * 100

    colunas = ["dolar_medio", "dolar_variacao", "euro_medio", "selic_aa", "ipca_mes", "ipca_12m", "juro_real"]
    return mensal[colunas].round(4).reset_index()


class TransformarTask(Task):
    def __init__(self, entrada, saida):
        super().__init__("Transformar")
        self.entrada = Path(entrada)
        self.saida = Path(saida)

    def executar(self):
        if not self.entrada.exists():
            raise TransformacaoErro(f"Arquivo {self.entrada} não encontrado. Execute a extração primeiro.")

        try:
            df = pd.read_csv(self.entrada, dtype=str)
        except pd.errors.EmptyDataError:
            raise TransformacaoErro(f"O arquivo {self.entrada} está vazio")

        df = limpar(df)
        if df.empty:
            raise TransformacaoErro("Nenhum registro válido após a limpeza")

        mensal = calcular_indicadores(df)
        mensal.to_csv(self.saida, index=False)
        logger.info(f"Transformar: {len(mensal)} meses gerados em {self.saida.name}")
        return len(df)
