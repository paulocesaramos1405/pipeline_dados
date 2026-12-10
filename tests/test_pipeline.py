import sqlite3

import pandas as pd
import pytest

from pipeline import Pipeline
from task import Task
from tasks.carregar import CarregarTask
from tasks.transformar import TransformarTask
from utils.excecoes import CargaErro, ExtracaoErro
from utils.logger import configurar_log


class TarefaOk(Task):
    def executar(self):
        return 10


class TarefaComErro(Task):
    def executar(self):
        raise ExtracaoErro("falha simulada")


def test_task_nao_pode_ser_instanciada():
    with pytest.raises(TypeError):
        Task("abstrata")


def test_pipeline_executa_todas_as_tarefas(tmp_path):
    configurar_log(tmp_path / "execucao.log")
    tarefas = [TarefaOk("A"), TarefaOk("B")]
    pipeline = Pipeline()
    for tarefa in tarefas:
        pipeline.adicionar(tarefa)

    assert pipeline.executar() is True
    assert [t.status for t in tarefas] == ["OK", "OK"]
    assert [t.registros for t in tarefas] == [10, 10]

    log = (tmp_path / "execucao.log").read_text(encoding="utf-8")
    assert "A: OK - " in log
    assert "B: OK - " in log


def test_pipeline_para_quando_uma_tarefa_falha(tmp_path):
    configurar_log(tmp_path / "execucao.log")
    tarefas = [TarefaOk("A"), TarefaComErro("B"), TarefaOk("C")]
    pipeline = Pipeline()
    for tarefa in tarefas:
        pipeline.adicionar(tarefa)

    assert pipeline.executar() is False
    assert [t.status for t in tarefas] == ["OK", "ERRO", "PENDENTE"]
    assert "B: ERRO" in (tmp_path / "execucao.log").read_text(encoding="utf-8")


def test_pipeline_so_aceita_task():
    with pytest.raises(TypeError):
        Pipeline().adicionar("tarefa")


def test_saida_no_terminal(capsys):
    Pipeline().adicionar(TarefaOk("Extrair")).executar()
    saida = capsys.readouterr().out
    assert "Executando tarefa: Extrair" in saida
    assert "Tarefa Extrair finalizada com sucesso." in saida
    assert "Pipeline executado com sucesso!" in saida


def test_carga_usa_dados_da_transformacao(arquivo_input, tmp_path):
    stage = tmp_path / "stage.csv"
    output = tmp_path / "output.csv"
    banco = tmp_path / "indicadores.db"
    TransformarTask(arquivo_input, stage).executar()

    CarregarTask(stage, output, banco).executar()

    anual = pd.read_csv(output)
    assert len(anual) == 1
    assert anual["ipca_ano"].iloc[0] == pytest.approx((1.005**12 - 1) * 100, abs=0.001)

    conexao = sqlite3.connect(banco)
    meses = conexao.execute("SELECT COUNT(*) FROM indicadores_mensais").fetchone()[0]
    conexao.close()
    assert meses == len(pd.read_csv(stage))


def test_carga_sem_stage_gera_erro(tmp_path):
    with pytest.raises(CargaErro, match="não encontrado"):
        CarregarTask(tmp_path / "stage.csv", tmp_path / "output.csv", tmp_path / "x.db").executar()
