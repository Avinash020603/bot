"""Loads config.json from the current folder, creating it from defaults on first run."""

import json
from importlib.resources import files
from pathlib import Path


def defaults() -> dict:
    return json.loads(files("roulette_streak").joinpath("default_config.json").read_text(encoding="utf-8"))


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load(path: Path) -> dict:
    if not path.exists():
        save(path, defaults())
        print(f"Created {path} with default settings.")
    # Merge so settings added in newer versions always exist.
    return _merge(defaults(), json.loads(path.read_text(encoding="utf-8")))


def save(path: Path, cfg: dict) -> None:
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
