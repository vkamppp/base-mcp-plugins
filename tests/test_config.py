"""Tests for configuration loading."""

import tempfile
from pathlib import Path

import pytest
import yaml

from shared.config import PluginConfig, load_config


class TestPluginConfig:
    def test_defaults(self):
        config = PluginConfig()
        assert config.debug is False
        assert config.log_level == "INFO"
        assert config.extra == {}

    def test_get_with_extra(self):
        config = PluginConfig(extra={"my_key": "my_value"})
        assert config.get("my_key") == "my_value"
        assert config.get("missing", "default") == "default"


class TestLoadConfig:
    def test_load_yaml(self):
        data = {"debug": True, "log_level": "DEBUG", "custom_field": 42}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(data, f)
            f.flush()
            config = load_config(f.name)

        assert config.debug is True
        assert config.log_level == "DEBUG"
        assert config.extra["custom_field"] == 42
        Path(f.name).unlink()

    def test_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/config.yaml")
