import os
from pathlib import Path
from string import Template

import yaml


def load_config(component: str) -> dict:
    """Load a component's settings from the selected YAML configuration."""
    config_file = Path(os.getenv("CONFIG_FILE", "config/local.yaml"))
    with config_file.open(encoding="utf-8") as file:
        settings = yaml.safe_load(file)[component]
    return _resolve_environment(settings)


def _resolve_environment(value):
    """Resolve environment references while preserving YAML value types."""
    if isinstance(value, dict):
        return {key: _resolve_environment(item) for key, item in value.items()}
    if isinstance(value, str):
        return Template(value).substitute(os.environ)
    return value
