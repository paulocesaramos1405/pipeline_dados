import time
from functools import wraps

from utils.logger import logger


def temporizador(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        inicio = time.perf_counter()
        try:
            return func(self, *args, **kwargs)
        finally:
            self.tempo = time.perf_counter() - inicio

    return wrapper


def registrar_tarefa(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        print(f"Executando tarefa: {self.nome}")
        try:
            resultado = func(self, *args, **kwargs)
        except Exception as erro:
            logger.error(f"{self.nome}: ERRO - {self.tempo:.3f}s - {erro}")
            print(f"Erro na tarefa {self.nome}: {erro}\n")
            raise
        logger.info(f"{self.nome}: OK - {self.tempo:.3f}s - {self.registros} registros")
        print(f"Tarefa {self.nome} finalizada com sucesso.\n")
        return resultado

    return wrapper


def retry(tentativas=3, intervalo=2, excecoes=(Exception,)):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for tentativa in range(1, tentativas + 1):
                try:
                    return func(*args, **kwargs)
                except excecoes as erro:
                    logger.warning(f"Tentativa {tentativa} de {tentativas} falhou: {erro}")
                    if tentativa == tentativas:
                        raise
                    time.sleep(intervalo)

        return wrapper

    return decorator
