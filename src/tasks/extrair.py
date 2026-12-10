from datetime import date
from pathlib import Path

import pandas as pd
import requests

from task import Task
from utils.decorators import retry
from utils.excecoes import ExtracaoErro
from utils.logger import logger

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados"
SERIES = {"dolar": 1, "euro": 21619, "selic": 11, "ipca": 433}
MINIMO_REGISTROS = 10000


def gerar_periodos(inicio, fim, anos=10):
    periodos = []
    atual = inicio
    while atual <= fim:
        limite = min(date(atual.year + anos - 1, 12, 31), fim)
        periodos.append((atual, limite))
        atual = date(limite.year + 1, 1, 1)
    return periodos


@retry(tentativas=3, intervalo=2, excecoes=(requests.RequestException,))
def buscar(codigo, inicio, fim):
    parametros = {
        "formato": "json",
        "dataInicial": inicio.strftime("%d/%m/%Y"),
        "dataFinal": fim.strftime("%d/%m/%Y"),
    }
    resposta = requests.get(
        URL.format(codigo),
        params=parametros,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    if resposta.status_code == 404:
        return []
    resposta.raise_for_status()
    return resposta.json()


class ExtrairTask(Task):
    def __init__(self, saida, inicio=date(2000, 1, 1), fim=None):
        super().__init__("Extrair")
        self.saida = Path(saida)
        self.inicio = inicio
        self.fim = fim or date.today()

    def executar(self):
        try:
            df = self.baixar_series()
        except requests.RequestException as erro:
            return self.usar_ultima_extracao(erro)

        if len(df) < MINIMO_REGISTROS:
            raise ExtracaoErro(f"Foram extraídos {len(df)} registros, o mínimo é {MINIMO_REGISTROS}")

        self.saida.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(self.saida, index=False)
        return len(df)

    def baixar_series(self):
        tabelas = []
        for nome, codigo in SERIES.items():
            dados = []
            for inicio, fim in gerar_periodos(self.inicio, self.fim):
                dados += buscar(codigo, inicio, fim)
            if not dados:
                raise ExtracaoErro(f"A série {nome} ({codigo}) não retornou dados")
            df = pd.DataFrame(dados)
            if not {"data", "valor"}.issubset(df.columns):
                raise ExtracaoErro(f"A série {nome} veio sem as colunas data e valor")
            df["serie"] = nome
            logger.info(f"Série {nome} ({codigo}): {len(df)} registros")
            tabelas.append(df)
        return pd.concat(tabelas, ignore_index=True)

    def usar_ultima_extracao(self, erro):
        if not self.saida.exists():
            raise ExtracaoErro(
                f"API do Banco Central indisponível ({type(erro).__name__}) e não existe extração anterior"
            )
        logger.warning(f"API indisponível ({erro}), usando a última extração salva em {self.saida}")
        print("API indisponível. Usando a última extração salva.")
        return len(pd.read_csv(self.saida))
