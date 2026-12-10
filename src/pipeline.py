from task import Task
from utils.excecoes import PipelineErro
from utils.logger import logger


class Pipeline:
    def __init__(self):
        self.tarefas = []

    def adicionar(self, tarefa):
        if not isinstance(tarefa, Task):
            raise TypeError("Só é possível adicionar objetos do tipo Task")
        self.tarefas.append(tarefa)
        return self

    def executar(self):
        for tarefa in self.tarefas:
            try:
                tarefa.rodar()
                tarefa.status = "OK"
            except PipelineErro as erro:
                tarefa.status = "ERRO"
                logger.error(f"Pipeline interrompido na tarefa {tarefa.nome}")
                print(f"Pipeline interrompido: {erro}")
                return False
        print("Pipeline executado com sucesso!")
        return True
