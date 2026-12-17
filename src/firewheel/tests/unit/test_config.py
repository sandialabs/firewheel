# test_config.py
"""Unit tests for :mod:`firewheel.config` (config location)."""

from __future__ import annotations

import pytest

from firewheel.config import CONFIG_PATH_ENV_VAR, Config


@pytest.fixture
def config_path(tmp_path):
    """Return the path of a (not yet existing) FIREWHEEL config file."""
    return tmp_path / "firewheel.yaml"


def test_env_var_sets_config_path(config_path, monkeypatch) -> None:
    """Verify ``FIREWHEEL_CONFIG`` selects the config file and creates it from defaults."""
    monkeypatch.setenv(CONFIG_PATH_ENV_VAR, str(config_path))
    fw_config = Config()
    assert fw_config.config_path == config_path
    assert config_path.exists()
    assert "minimega" in fw_config.get_config()


def test_explicit_path_overrides_env_var(config_path, tmp_path, monkeypatch) -> None:
    """Verify an explicit ``config_path`` takes precedence over ``FIREWHEEL_CONFIG``."""
    other_path = tmp_path / "other.yaml"
    monkeypatch.setenv(CONFIG_PATH_ENV_VAR, str(config_path))
    fw_config = Config(config_path=str(other_path))
    assert fw_config.config_path == other_path
    assert not config_path.exists()


def test_empty_env_var_uses_default_path(monkeypatch) -> None:
    """Verify an empty ``FIREWHEEL_CONFIG`` falls back to the default location."""
    monkeypatch.setenv(CONFIG_PATH_ENV_VAR, "")
    # pylint: disable=protected-access
    assert Config().config_path == Config._default_config_path
