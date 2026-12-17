# test_config.py
"""Unit tests for :mod:`firewheel.config` (config location and ``minimega.managed``)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from firewheel.config import CONFIG_PATH_ENV_VAR, Config


@pytest.fixture
def config_path(tmp_path):
    """Return the path of a (not yet existing) FIREWHEEL config file."""
    return tmp_path / "firewheel.yaml"


@pytest.fixture
def fw_config(config_path):
    """Return a FIREWHEEL config generated from the defaults in a temporary file."""
    return Config(config_path=str(config_path))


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


def test_template_default_is_managed(fw_config) -> None:
    """Verify new configurations default to a FIREWHEEL-managed minimega."""
    assert fw_config.get_config()["minimega"]["managed"] is True
    assert fw_config.minimega_managed()


def test_missing_managed_key_is_managed(fw_config) -> None:
    """Verify configurations created before ``minimega.managed`` keep the old behavior."""
    del fw_config.config["minimega"]["managed"]
    assert fw_config.minimega_managed()


@pytest.mark.parametrize(
    ("value", "expected"),
    [(False, False), (True, True), ("False", False), ("false", False), ("True", True)],
)
def test_minimega_managed_values(fw_config, value, expected) -> None:
    """Verify booleans and strings (``config set`` on a missing key) are both handled."""
    fw_config.config["minimega"]["managed"] = value
    assert fw_config.minimega_managed() is expected


@pytest.mark.parametrize("value", [False, "False"])
def test_unmanaged_minimega_config_untouched(fw_config, value) -> None:
    """Verify an externally managed minimega's configuration is never read or rewritten."""
    fw_config.config["minimega"]["managed"] = value
    with patch("firewheel.config._config.dotenv_values") as mock_dotenv:
        fw_config.check_minimega_config()
    mock_dotenv.assert_not_called()


def test_managed_minimega_config_checked(fw_config) -> None:
    """Verify a FIREWHEEL-managed minimega's configuration is still synchronized."""
    with patch(
        "firewheel.config._config.dotenv_values", return_value={}
    ) as mock_dotenv:
        fw_config.check_minimega_config()
    mock_dotenv.assert_called_once()
