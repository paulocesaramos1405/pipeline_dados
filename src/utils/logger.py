import logging
from pathlib import Path

logger = logging.getLogger("pipeline")


def configurar_log(arquivo):
    Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
    logger.handlers.clear()
    handler = logging.FileHandler(arquivo, encoding="utf-8")
    handler.setFormatter(logging.Formatter("[%(asctime)s] %(message)s", "%Y-%m-%d %H:%M:%S"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
