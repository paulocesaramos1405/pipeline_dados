import sqlite3
from pathlib import Path

import pandas as pd

from task import Task
from utils.excecoes import CargaErro
from utils.logger import logger


def acumular(taxas):
    return ((1 + taxas.dropna() / 100).prod() - 1) * 100


def resumo_anual(mensal):
    mensal = mensal.copy()
    mensal["ano"] = mensal["mes"].str[:4].astype(int)
    anual = mensal.groupby("ano").agg(
        dolar_medio=("dolar_medio", "mean"),
        euro_medio=("euro_medio", "mean"),
        selic_aa=("selic_aa", "mean"),
        ipca_ano=("ipca_mes", acumular),
    )
    anual["juro_real"] = ((1 + anual["selic_aa"] / 100) / (1 + anual["ipca_ano"] / 100) - 1) * 100
    return anual.round(4).reset_index()


class CarregarTask(Task):
    def __init__(self, entrada, saida, banco):
        super().__init__("Carregar")
        self.entrada = Path(entrada)
        self.saida = Path(saida)
        self.banco = Path(banco)

    def executar(self):
        if not self.entrada.exists():
            raise CargaErro(f"Arquivo {self.entrada} não encontrado. Execute a transformação primeiro.")

        mensal = pd.read_csv(self.entrada)
        if mensal.empty or "mes" not in mensal.columns:
            raise CargaErro(f"O arquivo {self.entrada} não tem dados válidos")

        anual = resumo_anual(mensal)
        anual.to_csv(self.saida, index=False)

        try:
            conexao = sqlite3.connect(self.banco)
            mensal.to_sql("indicadores_mensais", conexao, if_exists="replace", index=False)
            anual.to_sql("resumo_anual", conexao, if_exists="replace", index=False)
            total = conexao.execute("SELECT COUNT(*) FROM indicadores_mensais").fetchone()[0]
            conexao.close()
        except sqlite3.Error as erro:
            raise CargaErro(f"Erro ao gravar no banco SQLite: {erro}")

        if total != len(mensal):
            raise CargaErro(f"O banco tem {total} linhas, mas o arquivo de stage tem {len(mensal)}")

        logger.info(f"Carregar: {len(anual)} anos em {self.saida.name}, {total} meses em {self.banco.name}")
        return len(mensal) + len(anual)
