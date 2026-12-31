import logging
import sys


# Configure application-wide logging format
def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


# Get a named logger for any module (e.g., get_logger(__name__))
def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
