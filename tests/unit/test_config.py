"""Unit tests for the DWPA config module.

These tests isolate the config directory via monkeypatch so they never
touch the developer's real ~/.config/dwpa/config.json.
"""

import json
import os

import pytest

import dwpa_core.config as cfg


@pytest.fixture(autouse=True)
def isolated_config_dir(tmp_path, monkeypatch):
    """Point DWPA's config dir at a temp path for every test."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    cfg_dir = tmp_path / "xdg" / "dwpa"
    yield cfg_dir


class TestDefaults:
    def test_defaults_have_expected_keys(self):
        assert "output" in cfg.DEFAULTS
        assert "scan" in cfg.DEFAULTS
        assert "issues" in cfg.DEFAULTS
        assert cfg.DEFAULTS["output"]["format"] == "text"
        assert cfg.DEFAULTS["output"]["color"] is False
        assert cfg.DEFAULTS["issues"]["max_lines"] == 500

    def test_load_without_file_returns_defaults(self):
        loaded = cfg.load_config()
        assert loaded["output"]["format"] == "text"
        assert loaded["issues"]["max_lines"] == 500
        assert ".git" in loaded["scan"]["exclude"]


class TestPersistence:
    def test_save_then_load_roundtrip(self):
        cfg_obj = cfg.load_config()
        cfg_obj["output"]["format"] = "json"
        path = cfg.save_config(cfg_obj)
        assert os.path.exists(path)
        loaded = cfg.load_config()
        assert loaded["output"]["format"] == "json"

    def test_partial_config_merges_defaults(self, isolated_config_dir):
        # Write a config with only one key; missing keys fall back to defaults.
        os.makedirs(isolated_config_dir, exist_ok=True)
        with open(isolated_config_dir / "config.json", "w") as f:
            json.dump({"output": {"format": "html"}}, f)
        loaded = cfg.load_config()
        assert loaded["output"]["format"] == "html"
        assert loaded["output"]["color"] is False  # default preserved
        assert loaded["issues"]["max_lines"] == 500


class TestGetSet:
    def test_get_value_nested(self):
        cfg_obj = cfg.load_config()
        assert cfg.get_value(cfg_obj, "output.format") == "text"
        assert cfg.get_value(cfg_obj, "issues.max_lines") == 500

    def test_get_unknown_returns_none(self):
        cfg_obj = cfg.load_config()
        assert cfg.get_value(cfg_obj, "nope.missing") is None

    def test_set_value_valid_key(self):
        cfg_obj = cfg.load_config()
        assert cfg.set_value(cfg_obj, "output.format", "html") is True
        assert cfg_obj["output"]["format"] == "html"

    def test_set_unknown_key_rejected(self):
        cfg_obj = cfg.load_config()
        assert cfg.set_value(cfg_obj, "typo.key", "x") is False

    def test_set_list_key(self):
        cfg_obj = cfg.load_config()
        assert cfg.set_value(cfg_obj, "scan.exclude", [".git"]) is True
        assert cfg_obj["scan"]["exclude"] == [".git"]


class TestParseValue:
    def test_bool(self):
        assert cfg.parse_value("true") is True
        assert cfg.parse_value("false") is False

    def test_int(self):
        assert cfg.parse_value("42") == 42

    def test_float(self):
        assert cfg.parse_value("1.5") == 1.5

    def test_string(self):
        assert cfg.parse_value("json") == "json"


class TestReset:
    def test_reset_removes_file(self, isolated_config_dir):
        cfg_obj = cfg.load_config()
        cfg.save_config(cfg_obj)
        path = cfg.reset_config()
        assert not os.path.exists(path)


class TestFormat:
    def test_format_contains_keys(self):
        rendered = cfg.format_config(cfg.load_config())
        assert "output.format" in rendered
        assert "issues.max_lines" in rendered
        assert "Config file:" in rendered
