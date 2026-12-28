"""Tests for the git-commit bonus: p3.src.commit.

Runs as a plain script (`python3 p3/src/test_commit.py`) or under pytest.
"""

import subprocess
from pathlib import Path

from p3.src.commit import clean_message, commit_patch


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(
        ("git", "-C", str(root), *args),
        capture_output=True, text=True, check=True,
    )
    return r.stdout.strip()


def _repo(tmp_path) -> Path:
    root = Path(tmp_path)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "T")
    _git(root, "config", "user.email", "t@t")
    (root / "a.cpp").write_text("int a() { return 1; }\n")
    _git(root, "add", "a.cpp")
    _git(root, "commit", "-qm", "seed")
    return root


def test_commits_tracked_changes(tmp_path):
    root = _repo(tmp_path)
    (root / "a.cpp").write_text("int a() { return 2; }\n")
    res = commit_patch("change a", root=root)
    assert res["committed"] is True and res["message"] == "change a"
    assert _git(root, "status", "--porcelain") == ""
    assert _git(root, "log", "--format=%s", "-1") == "change a"


def test_stages_deletions(tmp_path):
    root = _repo(tmp_path)
    (root / "a.cpp").unlink()
    res = commit_patch("drop a", root=root)
    assert res["committed"] is True
    assert "a.cpp" in _git(root, "show", "--diff-filter=D", "--name-only", "--format=")
    assert _git(root, "status", "--porcelain") == ""


def test_multiline_message_committed(tmp_path):
    root = _repo(tmp_path)
    (root / "a.cpp").write_text("int a() { return 3; }\n")
    assert commit_patch("subject\n\nbody line", root=root)["committed"]
    assert _git(root, "log", "--format=%b", "-1").strip() == "body line"


def test_nothing_to_commit_is_skipped(tmp_path):
    root = _repo(tmp_path)
    res = commit_patch("no-op", root=root)
    assert res["committed"] is False and "nothing to commit" in res["skipped"]


def test_not_a_repo_is_skipped(tmp_path):
    res = commit_patch("msg", root=Path(tmp_path))
    assert res["committed"] is False and "not a git repository" in res["skipped"]


def test_untracked_new_file_is_not_committed(tmp_path):
    # `git commit -am` only stages tracked files, so a patch that CREATES a
    # new file leaves it uncommitted. Documented behavior of the -a flag.
    root = _repo(tmp_path)
    (root / "brand_new.cpp").write_text("int n;\n")
    res = commit_patch("add brand_new", root=root)
    assert res["committed"] is False
    assert "untracked" in res["skipped"].lower()


def test_clean_message_strips_fences_and_prefixes():
    assert clean_message("```\nfeat: add healthcheck\n```") == "feat: add healthcheck"
    assert clean_message('Commit message: "fix parser"') == "fix parser"
    assert clean_message('"quoted subject"') == "quoted subject"


def test_clean_message_multiline_keeps_body():
    out = clean_message("feat: x\n\nBecause reasons\nAnd more.")
    assert out == "feat: x\n\nBecause reasons\nAnd more."


def test_clean_message_falls_back_to_summary():
    assert clean_message("", "add healthcheck route") == "patch: add healthcheck route"
    assert clean_message("```", "s") == "patch: s"


def test_clean_message_caps_subject():
    out = clean_message("x" * 200)
    assert len(out) == 72


if __name__ == "__main__":
    import inspect, tempfile

    passed = 0
    for name, fn in sorted(globals().items()):
        if not (name.startswith("test_") and callable(fn)):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            takes_arg = bool(inspect.signature(fn).parameters)
            try:
                fn(Path(tmp)) if takes_arg else fn()
            except Exception as e:
                print(f"FAIL {name}: {e}")
                raise SystemExit(1)
        passed += 1
        print(f"ok   {name}")
    print(f"{passed} tests passed")
