from abc import ABC, abstractmethod

from utils.decorators import registrar_tarefa, temporizador


class Task(ABC):
    def __init__(self, nome):
        self.nome = nome
        self.status = "PENDENTE"
        self.tempo = 0.0
        self.registros = 0

    @abstractmethod
    def executar(self):
        pass

    @registrar_tarefa
    @temporizador
    def rodar(self):
        self.registros = self.executar()
        return self.registros
