import sys
from pathlib import Path

from pipeline import Pipeline
from tasks.carregar import CarregarTask
from tasks.extrair import ExtrairTask
from tasks.transformar import TransformarTask
from utils.logger import configurar_log

PASTA = Path(__file__).resolve().parent.parent
DADOS = PASTA / "data"


def main():
    configurar_log(PASTA / "logs" / "execucao.log")
    DADOS.mkdir(exist_ok=True)

    pipeline = Pipeline()
    pipeline.adicionar(ExtrairTask(DADOS / "input.csv"))
    pipeline.adicionar(TransformarTask(DADOS / "input.csv", DADOS / "stage.csv"))
    pipeline.adicionar(CarregarTask(DADOS / "stage.csv", DADOS / "output.csv", DADOS / "indicadores.db"))

    sucesso = pipeline.executar()
    return 0 if sucesso else 1


if __name__ == "__main__":
    sys.exit(main())
