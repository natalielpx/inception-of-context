"""Bonus: git commit of a validated patch.

Enable with `git: true` in the target's ioc.config.yml. The commit message is
written by the local model from the patch summary, and the commit itself is a
plain `git commit -am "<message>"` run inside TARGET_PATH.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


TIMEOUT_S = 20

COMMIT_SYSTEM = (
    "You write git commit messages.\n"
    "Output ONLY the commit message: one imperative subject line of at most 72 characters.\n"
    "No markdown, no code fences, no quotes, no prefix such as 'Commit message:'."
)


# ==== commit message ====

def clean_message(raw: str, summary: str = "") -> str:
    """Strip fences/quotes/prefixes from the model output, cap its length."""

    lines = [
        line.rstrip()
        for line in (raw or "").splitlines()
        if not line.strip().startswith("```")
    ]
    text = "\n".join(lines).strip()
    for junk in ("Commit message:", "Commit:", "Message:"):
        if text.lower().startswith(junk.lower()):
            text = text[len(junk):].strip()
    text = text.strip("\"'")

    if not text:
        return f"patch: {(summary or 'apply validated patch').strip()}"[:72]

    subject, _, body = text.partition("\n\n")
    subject = subject.strip().splitlines()[0][:72]
    return f"{subject}\n\n{body.strip()[:300]}" if body.strip() else subject


async def generate_message(client, model: str, summary: str, intent: str) -> str:
    """Ask the local model for a commit message; fall back to the summary."""

    raw = ""
    try:
        res = await client.chat(
            model=model,
            options={"temperature": 0.2},
            messages=[
                {"role": "system", "content": COMMIT_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        f"Change summary: {summary}\n"
                        f"User intent: {intent}\n"
                        "Write the commit message."
                    ),
                },
            ],
        )
        raw = res["message"]["content"]
    except Exception as e:
        print(f"[commit] message model failed: {type(e).__name__}: {e}")
    return clean_message(raw, summary)


# ==== commit ====

def commit_patch(message: str, root: Path | None = None) -> dict:
    """`git commit -am <message>` in the target project.

    Anything git refuses (no repo, nothing to commit, missing identity) comes
    back as a `skipped` reason instead of raising.
    """

    root = Path(root) if root else Path(os.environ.get("TARGET_PATH", "/workspace"))
    try:
        r = subprocess.run(
            ["git", "commit", "-am", message],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
        )
    except FileNotFoundError:
        return {"committed": False, "error": "git is not installed"}
    except subprocess.TimeoutExpired:
        return {"committed": False, "error": f"git commit timed out after {TIMEOUT_S}s"}

    if r.returncode != 0:
        return {"committed": False, "skipped": (r.stdout + r.stderr).strip()[:400]}
    return {"committed": True, "message": message}
