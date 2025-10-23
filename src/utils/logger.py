from loguru import logger
import sys

def setup_logger(log_file="logs/resistscan.log"):
    logger.remove()
    logger.add(sys.stdout, colorize=True)
    logger.add(log_file, rotation="10 MB")
    return logger
