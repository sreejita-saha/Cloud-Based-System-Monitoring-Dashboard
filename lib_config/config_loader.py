import json
from pathlib import Path
from typing import Any, Dict


def load_config(config_path: str | Path = "config.json") -> Dict[str, Any]:
    """
    Load configuration from a JSON file.

    If the file does not exist or is invalid, a helpful error is raised.
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found at: {path.resolve()}")

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

