"""Load config.toml (falls back to config.example.toml)."""

import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path=None):
    if path is None:
        path = os.environ.get("RADIOSHAMS_CONFIG")
    if path is None:
        path = ROOT / "config.toml"
        if not path.exists():
            path = ROOT / "config.example.toml"
    with open(path, "rb") as f:
        cfg = tomllib.load(f)
    obs = cfg["observing"]
    obs["data_dir"] = str(Path(obs["data_dir"]).expanduser())
    return cfg
