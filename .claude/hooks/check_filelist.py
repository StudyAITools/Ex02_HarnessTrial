#!/usr/bin/env python3
"""파일 목록 검사 훅 (PostToolUse: Write|Edit|MultiEdit|NotebookEdit|Bash).

승인 뒤(design_approved ~ review) 바뀐 파일이 명세의 "## 만들 파일" 목록에 없으면 알려서,
되돌리거나 명세를 고치자고 제안하게 한다(4-1, 2-2 공통 원칙 3). PostToolUse라서 막지는 못하고 알리기만 한다.
목록: /feature·/infra는 state.json design(DESIGN.md), /tweak은 plan(PLAN.md). 한 줄에 경로 하나, `/`로 끝나면 폴더.
Bash 뒤에는 `git status`로 바뀐 파일을 본다. specs/·.harness/·INTENT.md는 검사하지 않는다.
코드 파일이 바뀔 때마다 state.json의 last_write_at을 기록한다(gate_stop.py의 근거 검사용, D111).
config.json·state.json이 없거나 승인 전이면 아무것도 하지 않는다.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import is_within, load_json, project_root, save_state  # noqa: E402

CHECK_PHASES = {"design_approved", "implement", "verify", "local_deployed", "pr_open", "review"}
SKIP_PREFIXES = ("specs/", ".harness/")
# 도구가 자동으로 만드는 폴더(빌드·캐시 산출물)는 명세 대상이 아니다(M5 sandbox에서 __pycache__ 오탐)
GENERATED_PARTS = {"__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", "dist", "build", ".next",
                   "coverage", "target", ".mypy_cache", ".ruff_cache"}


def file_list(root: Path, state):
    doc = state.get("plan") if state.get("level") == "tweak" else state.get("design")
    if not doc:
        return None
    try:
        text = (root / doc).read_text(encoding="utf-8")
    except OSError:
        return None
    entries, in_section = [], False
    for line in text.splitlines():
        if line.startswith("#"):
            in_section = re.match(r"^##\s*만들 파일", line) is not None
            continue
        line = re.sub(r"<!--.*?-->", "", line).strip()
        if in_section and line and not line.startswith("```"):
            entries.append(line.lstrip("-* ").strip("`").strip())
    return [e for e in entries if e]


def listed(rel: str, entries) -> bool:
    for entry in entries:
        entry = entry.lstrip("./")
        if rel == entry or (entry.endswith("/") and rel.startswith(entry)):
            return True
    return False


def changed_files(root: Path):
    out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
                         capture_output=True, text=True, check=False, timeout=10).stdout
    files = []
    for line in out.splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if path:
            files.append(path)
    return files


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    tool = payload.get("tool_name", "")
    root = project_root(payload)
    if not (root / ".harness" / "config.json").is_file():
        return
    state = load_json(root / ".harness" / "state.json")
    if not isinstance(state, dict) or state.get("phase") not in CHECK_PHASES:
        return

    if tool == "Bash":
        # 이번 명령이 도는 동안 바뀐 파일만 본다(앞서 알린 변경을 매번 다시 알리지 않도록)
        since = datetime.now().timestamp() - (payload.get("duration_ms") or 0) / 1000 - 2
        candidates = [f for f in changed_files(root)
                      if (root / f).exists() and (root / f).stat().st_mtime >= since]
    else:
        tool_input = payload.get("tool_input") or {}
        raw = tool_input.get("notebook_path") if tool == "NotebookEdit" else tool_input.get("file_path")
        if not raw:
            return
        target = Path(os.path.realpath(os.path.join(str(root), str(raw))))
        if not is_within(target, root):
            return
        candidates = [target.relative_to(root).as_posix()]
    code_files = [f for f in candidates if f != "INTENT.md" and not f.startswith(SKIP_PREFIXES)
                  and not GENERATED_PARTS.intersection(Path(f).parts)]
    if not code_files:
        return
    state["last_write_at"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    save_state(root, state)

    entries = file_list(root, state)
    if entries is None:
        reason = ("명세의 '## 만들 파일' 목록을 찾을 수 없다(state.json의 design 또는 plan 문서). "
                  "목록 없이 파일을 바꾸고 있으니 사용자에게 알린다.")
    else:
        outside = [f for f in code_files if not listed(f, entries)]
        if not outside:
            return
        reason = ("명세의 '## 만들 파일' 목록에 없는 파일이 바뀌었다: " + ", ".join(outside) + "\n"
                  "되돌리거나(사용자 확인 후), 꼭 필요한 변경이면 명세 목록에 추가하자고 사용자에게 제안한다(2-2 원칙 3).")
    print(json.dumps({"decision": "block", "reason": reason,
                      "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": reason}},
                     ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        print(f"check_filelist: {error}", file=sys.stderr)
