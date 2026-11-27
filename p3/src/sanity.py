from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from p1.src.main import TARGET_PATH
from p1.src.files import is_included_file

from p3.src.parser import FileEdit, ProposedPatch
from p3.src.prompt import MARKER_START, MARKER_END


MAX_FILES = 3
MAX_SHRINK = 0.6

EMPTY_SENTINELS = frozenset({"", "None", "null"})


@dataclass(frozen=True)
class SanityResult:
    check: str | None = None
    path: str | None = None
    reason: str | None = None


# --------------------------------------------------------------------------
# leaks retrieval markers into its content
# --------------------------------------------------------------------------
def check_retrieval_markers(f: FileEdit) -> SanityResult | None:
    if f.content is None:
        return None
    if any(m in f.content for m in [MARKER_START, MARKER_END]):
        return SanityResult(
            "retrieval_markers", f.path,
            f"content contains retrieval context markers"
            f"output only the file's source, without {MARKER_START} ...>>> / "
            f"{MARKER_END} wrappers or chunk metadata",
        )
    return None

# --------------------------------------------------------------------------
# tries to create a file that already exists
# --------------------------------------------------------------------------
def check_create_existing(f: FileEdit, target: Path) -> SanityResult | None:
    if f.op != "create" or not target.exists():
        return None
    return SanityResult(
        "create_existing", f.path,
        "file already exists: use op 'modify' with complete new file content",
    )

# --------------------------------------------------------------------------
# replaces a non-empty file with "", "None", or "null"
# --------------------------------------------------------------------------
def check_emptied_file(f: FileEdit) -> SanityResult | None:
    if f.op != "modify":
        return None
    if f.content.strip() not in EMPTY_SENTINELS:
        return None
    return SanityResult(
        "emptied_file", f.path,
        f"would replace a non-empty file with {f.content.strip()!r}"
        f"return complete file content, or use op 'delete' if removal is intended",
    )

# --------------------------------------------------------------------------
# defines a function whose body is only a stub
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# would shrink an existing file by more than 60 %
# --------------------------------------------------------------------------
def check_excessive_shrink(f: FileEdit, old: str | None) -> SanityResult | None:
    if f.op != "modify":
        return None
    if len(f.content.rstrip()) >= (1 - MAX_SHRINK) * len(old.rstrip()):
        return None
    return SanityResult(
        "excessive_shrink", f.path,
        f"file would shrink file more than maximum shrink limit ({MAX_SHRINK * 100}%)"
        f"return the COMPLETE file including unchanged code, not only the edited part",
    )

# --------------------------------------------------------------------------
# touches more than three files at once
# --------------------------------------------------------------------------
def check_too_many_files(patch: ProposedPatch) -> SanityResult | None:
    if len(patch.files) <= MAX_FILES:
        return None
    return SanityResult(
        "too_many_files", None,
        f"patch touches too many files"
        f"limit the change to at most {MAX_FILES} files",
    )


# --------------------------------------------------------------------------
# patch-level and path checks
# --------------------------------------------------------------------------

# def check_missing_target(f: FileEdit, target: Path) -> SanityResult | None:
#     """Fail when ``op`` is modify/delete and the path is not an existing file."""
#     if f.op not in ("modify", "delete"):
#         return None
#     if target.is_dir():
#         return SanityResult
#             "missing_target", f.path,
#             "path is a directory, not a file: target a single file",
#         )
#     if target.exists():
#         return None
#     return SanityResult
#         "missing_target", f.path,
#         f"cannot {f.op}: file does not exist, use op 'create' or fix the path",
#     )

# --------------------------------------------------------------------------
# orchestration
# --------------------------------------------------------------------------

def format_feedback(failures: list[SanityResult]) -> str:
    if not failures:
        return None
    return "\n".join(
        f"- [{fail.check}]{f' {fail.path}:' if fail.path else ''} {fail.reason}"
        for fail in failures
    )

def sanity_check(patch: ProposedPatch) -> str:

    failures: list[SanityResult] = []
    
    if too_many := check_too_many_files(patch):
        failures.append(too_many)
    
    for f in patch.files:

        root = os.path.realpath(TARGET_PATH)
        target = Path(os.path.join(root, f.path))
        if not is_included_file(root, target):
            failures.append(
                SanityResult(
                    "unsafe_path", f.path,
                    f"use a relative path inside target repository and outside excluded folders",
                )
            )
            continue

        old = None
        if f.op == "modify" and target.is_file():
            old = target.read_text("utf-8", errors="replace")
            # try except? read data then 

        results = [
            check_create_existing(f, target),
            # check_missing_target(f, target),
            check_retrieval_markers(f),
            check_emptied_file(f),
            check_excessive_shrink(f, old),
        ]
        failures.extend([r for r in results if r is not None])

    result = format_feedback(failures)
    return result