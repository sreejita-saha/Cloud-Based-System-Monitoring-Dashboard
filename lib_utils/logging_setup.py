import logging
from pathlib import Path


class ColorFormatter(logging.Formatter):
    """
    Simple ANSI color formatter for console logs.

    Colors are applied only to the level name so file logs remain plain text.
    """

    COLORS = {
        "DEBUG": "\033[36m",  # cyan
        "INFO": "\033[32m",  # green
        "WARNING": "\033[33m",  # yellow
        "ERROR": "\033[31m",  # red
        "CRITICAL": "\033[1;31m",  # bold red
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        levelname = record.levelname
        color = self.COLORS.get(levelname, "")
        if color:
            record.levelname = f"{color}{levelname}{self.RESET}"
        try:
            return super().format(record)
        finally:
            # Restore original levelname so other handlers (e.g. file) are unaffected
            record.levelname = levelname


def setup_logging(log_dir: str | Path = "logs") -> None:
    """
    Configure logging:
      - File handler: full INFO+ log history, plain text in logs/app.log
      - Console handler: colored levels for easier reading
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    log_file = log_path / "app.log"

    # Root logger (base level)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Avoid adding duplicate handlers if setup_logging is called again
    if logger.handlers:
        return

    # File handler (no colors)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        )
    )

    # Console handler (colored levels)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(
        ColorFormatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        )
    )

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
