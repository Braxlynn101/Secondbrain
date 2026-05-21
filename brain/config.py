"""Config management — reads from ~/.brain/config.json, falls back to env vars."""
import json
import os
from pathlib import Path


BRAIN_DIR = Path.home() / ".brain"
CONFIG_FILE = BRAIN_DIR / "config.json"

DEFAULTS = {
    "vault": str(Path.home() / "secondbrain"),
    "editor": os.environ.get("EDITOR", "nano"),
    "ai_model": "claude-sonnet-4-6",
    "anthropic_api_key": "",
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        with CONFIG_FILE.open() as f:
            cfg.update(json.load(f))
    if not cfg["anthropic_api_key"]:
        cfg["anthropic_api_key"] = os.environ.get("ANTHROPIC_API_KEY", "")
    return cfg


def save(cfg: dict) -> None:
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    safe = {k: v for k, v in cfg.items() if k != "anthropic_api_key" or v}
    with CONFIG_FILE.open("w") as f:
        json.dump(safe, f, indent=2)


def vault_path() -> Path:
    return Path(load()["vault"])
