import os
from pathlib import Path
from string import Template

import yaml


def load_config(component: str):
    """Load the configuration for the specified component from the YAML file."""
    config_file = Path(os.getenv("CONFIG_PATH", "/app/config/local.yaml"))
    with open(config_file, "r") as f:
        config = yaml.safe_load(f)[component]
    return _resolve_environment(config)


def _resolve_environment(value):
    """Resolve environment references while preserving YAML value types."""
    if isinstance(value, dict):
        return {key: _resolve_environment(item) for key, item in value.items()}
    if isinstance(value, str):
        return Template(value).substitute(os.environ)
    return value
