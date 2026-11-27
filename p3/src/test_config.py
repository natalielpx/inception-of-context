import pytest

from config import IocConfig, ConfigError, load_config


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path)


def test_empty_file_gives_defaults(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("")
    cfg = load_config(tmp_path)
    assert cfg == IocConfig()
    assert ".git" in cfg.exclude


def test_user_excludes_are_added(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("exclude: [out]")
    assert {"out", ".git"} <= set(load_config(tmp_path).exclude)


def test_bad_value(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("timeout_s: -1")
    with pytest.raises(ConfigError):
        load_config(tmp_path)

def test_single_command_becomes_list(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("validate: make")
    assert load_config(tmp_path).validate_cmds == ["make"]


def test_command_list(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("validate: [make, make test]")
    assert load_config(tmp_path).validate_cmds == ["make", "make test"]


def test_empty_list_rejected(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("validate: []")
    with pytest.raises(ConfigError):
        load_config(tmp_path)


def test_empty_validate(tmp_path):
    (tmp_path / "ioc.config.yml").write_text("validate: '   '")
    with pytest.raises(ConfigError):
        load_config(tmp_path)