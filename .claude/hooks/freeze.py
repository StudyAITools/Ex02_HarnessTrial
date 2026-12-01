#!/usr/bin/env python3
"""편집 범위 제한 훅 (PreToolUse: Write|Edit|MultiEdit|NotebookEdit).

참고: garrytan/gstack freeze (MIT, e6dd567)의 "정한 폴더 밖 편집 막기". 원본 셸 스크립트는 복사하지 않고 새로 썼다(4-7).
경계는 /freeze 커맨드 대신 .harness/config.json의 "freeze" 경로 목록으로 정한다(D108, 기본 빈 목록).
목록이 비어 있거나 config.json이 없으면 아무것도 하지 않는다. specs/·INTENT.md·.harness/는 freeze와 상관없이 쓸 수 있다.
Bash 쓰기는 보지 않는다(원본과 같음). 승인 전 Bash 쓰기는 gate_write.py가 막는다.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import deny, is_within, load_config, project_root  # noqa: E402

ALWAYS_ALLOWED = ("specs/", ".harness/")


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    root = project_root(payload)
    if not (root / ".harness" / "config.json").is_file():
        return
    freeze = [f for f in (load_config(root).get("freeze") or []) if str(f).strip()]
    if not freeze:
        return
    raw = tool_input.get("notebook_path") if tool == "NotebookEdit" else tool_input.get("file_path")
    if not raw:
        return
    target = Path(os.path.realpath(os.path.join(str(root), os.path.expanduser(str(raw)))))
    if not is_within(target, root):
        return  # 레포 밖은 gate_write.py가 막는다
    rel = target.relative_to(root).as_posix()
    if rel == "INTENT.md" or any(rel.startswith(p) for p in ALWAYS_ALLOWED):
        return
    for entry in freeze:
        base = Path(os.path.realpath(root / str(entry)))
        if target == base or is_within(target, base):
            return
    deny(
        f"freeze 경계 밖 편집 차단: {rel}\n"
        f"지금 편집할 수 있는 곳: {', '.join(map(str, freeze))} (.harness/config.json의 freeze, D108). "
        "경계를 바꿔야 하면 사용자에게 묻는다."
    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        print(f"freeze: {error}", file=sys.stderr)
