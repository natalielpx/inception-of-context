from p3.src.config import IocConfig
from p3.src.validation import run_validation


def test_all_pass(tmp_path):
    ok, log = run_validation(IocConfig(validate=["true", "true"]), tmp_path)
    assert ok and log == ""


def test_stops_at_first_failure(tmp_path):
    cfg = IocConfig(validate=["echo one", "echo boom >&2; exit 2", "touch ran_third"])
    ok, log = run_validation(cfg, tmp_path)
    assert not ok
    assert "exit 2" in log and "boom" in log          # failing command and its output
    assert not (tmp_path / "ran_third").exists()      # later commands never run


def test_timeout(tmp_path):
    ok, log = run_validation(IocConfig(validate="sleep 5", timeout_s=1), tmp_path)
    assert not ok and "timed out" in log
