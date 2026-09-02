"""Journalisation centralisee avec loguru (logs console + fichier)."""
import sys

from loguru import logger

_LOG_FILE = "logs/datalensai.log"

logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{name}</cyan> | <level>{message}</level>")
logger.add(_LOG_FILE, level="DEBUG", rotation="5 MB", retention="7 days", encoding="utf-8")

log = logger
