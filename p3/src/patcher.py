from pathlib import Path
from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from ollama import ResponseError

import shutil, os

from p1.src.main import TARGET_PATH

from p2.src.config import OLLAMA_MODEL, ollama 
from p2.src.retriever import retrieve_context

from p3.src.parser import ProposedPatch
from p3.src.prompt import generate_prompt
from p3.src.sanity import sanity_check
from p3.src.operations import action
from p3.src.config import load_config, ConfigError
from p3.src.validation import run_validation
from p3.src.commit import generate_message, commit_patch

router = APIRouter()

MAX_ATTEMPTS = 3

PATCH_SYSTEM = """
You are a code-patching engine.
Return ONLY a JSON object of this exact shape:
{"summary": "<one line>", "files": [{"path": "<relative path>", "op": "create|modify|delete", "content": "<complete file after the change>"}]}
Rules:
- Change at most 3 files at a time. Include only files you actually change.
- "create": a file that does not exist yet. "modify": an existing file. "delete": set "content" to "".
- "content" is the ENTIRE file after the change, never a diff, snippet, or placeholder.
- Copy every unchanged line exactly as given: same order, formatting, comments and whitespace. Never write things like "// ... rest unchanged".
- Make the smallest change that fulfils the request.
"""


class PatchAttempt(BaseModel):

    success: bool = False
    log: str = ""
    proposed_patch: str | None = None
    summary: str | None = None


@router.post("/patch")
async def patch_loop(query: str, k: int = 5):

    print("Entering patch loop")

    # Obtain config
    try:
        cfg = load_config(TARGET_PATH)
    except ConfigError as e:
        print(e)
        return {"ok": False, "error": f"bad config: {e}"}
    print("Config obtained")

    attempts = []
    context = await run_in_threadpool(retrieve_context, query, k)
    print("Context obtained")

    for n in range(0, MAX_ATTEMPTS):

        print(f"Attempt {n + 1}")
        # Obtain LLM response
        attempts.append(PatchAttempt())
        try:
            if n == 0:
                prompt = generate_prompt(context, None)
            else:
                prompt = generate_prompt(context, attempts[n - 1].log)
            print(prompt)
            res = await ollama.chat(
                model=OLLAMA_MODEL,
                format="json",
                options={"temperature": 0.2},
                messages=[
                    {"role": "system", "content": PATCH_SYSTEM},
                    {"role": "user", "content": prompt},
                ],
            )
            attempts[n].proposed_patch = res["message"]["content"]
            print(attempts[n].proposed_patch)
        except ConnectionError:
            raise RuntimeError("Ollama server not reachable; is `ollama serve` running?")
        except ResponseError as e:
            raise RuntimeError(f"Ollama error ({e.status_code}): {e.error}")

        # Parse json response into FileEdit
        try:
            patch = ProposedPatch.model_validate_json(res["message"]["content"])
        except Exception as e:
            attempts[n].success = False; attempts[n].log = str(e); print(attempts[n].log); continue
        print(patch)
        attempts[n].summary = patch.summary

        # Sanity checks
        attempts[n].log = sanity_check(patch)
        if attempts[n].log:
            print(attempts[n].log); continue
        print("Passed sanity check")

        # Create snapshots 
        for f in patch.files:
            if f.op in ["modify", "delete"]:
                shutil.copy(f.path, f.path + ".snap")
            action(f)
        print("Snapshots created")

        # Validate
        attempts[n].success, attempts[n].log = run_validation(cfg)

        # If invalid, rollback and retry
        if not attempts[n].success:
            for f in patch.files:
                if f.op in ["create", "modify"]:
                    os.unlink(f.path)
                if f.op in ["modify", "delete"]:
                    shutil.copy(f.path + ".snap", f.path)
            print("Patch unsuccessful")
            print(attempts[n].log)
            continue
        else:
            print("Successfully validated"); break

    # Remove stagnant files
    for file in Path(TARGET_PATH).rglob('*.snap'):
        file.unlink()

    # Bonus: commit a validated patch (git: true in ioc.config.yml)
    applied = next((a for a in attempts if a.success), None)
    commit = None
    if applied is not None and cfg.git:
        message = await generate_message(ollama, OLLAMA_MODEL, applied.summary or "", query)
        commit = await run_in_threadpool(commit_patch, message)
        print(f"[commit] {commit}")

    return {
        "intent": query,
        "attempts": attempts,
        "hits": [{"path": h["path"], "start_line": h["start_line"]} for h in context.get("hits", [])],
        "commit": commit,
    }