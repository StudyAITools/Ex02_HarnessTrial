#!/usr/bin/env python3
"""승인 기록 훅 (UserPromptExpansion, matcher: approve).

사람이 직접 /approve를 입력해 커맨드가 펼쳐질 때만 발동한다. 모델이 Skill 도구로 부르는 경로에서는
발동하지 않으므로 승인을 위조할 수 없다(D84, D90). 자연어 "승인"은 받지 않는다.

현재 단계의 승인을 .harness/state.json에 기록하고 phase를 넘긴다 (docs/harness-build.md 2-3, 4-1):
  /feature·/infra  design → design_approved   (설계 승인, design_approved_at)
  /tweak           plan   → design_approved   (PLAN 승인, design_approved_at)
  모든 단계        review → merged            (운영 배포 승인 = main 병합 허용, deploy_approved_at)
그 밖의 단계에서는 아무것도 바꾸지 않고 이유만 알린다.
승인할 문서가 state.json에 연결돼 있고 실제로 있어야 기록한다(D103): 설계 승인은 design·todo,
PLAN 승인은 plan, 운영 배포 승인은 release(RELEASE.md). 없으면 빠진 것을 알리고 거부한다.
.harness/config.json 또는 state.json이 없으면 아무것도 하지 않는다(D93).
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def emit(user_message: str, context: str):
    print(json.dumps({
        "systemMessage": user_message,
        "hookSpecificOutput": {"hookEventName": "UserPromptExpansion", "additionalContext": context},
    }, ensure_ascii=False))


def next_state(state):
    """(바꿀 필드, 새 phase, 승인 이름, 있어야 할 문서 필드) 또는 None."""
    phase, level = state.get("phase", "idle"), state.get("level")
    if phase == "design" and level in ("feature", "infra"):
        return "design_approved_at", "design_approved", "설계 승인", ("design", "todo")
    if phase == "plan" and level == "tweak":
        return "design_approved_at", "design_approved", "PLAN 승인", ("plan",)
    if phase == "review":
        return "deploy_approved_at", "merged", "운영 배포 승인", ("release",)
    return None


DOC_NAMES = {"plan": "PLAN.md", "design": "DESIGN.md", "todo": "TODO.md", "release": "RELEASE.md(출시 체크리스트)"}


def missing_documents(state, root: Path, fields):
    """승인할 문서가 state.json에 연결돼 있고 실제로 있는지(D103). 빠진 것의 설명 목록."""
    missing = []
    for field in fields:
        value = state.get(field)
        if not value:
            missing.append(f"{DOC_NAMES[field]} — state.json의 {field}가 비어 있음")
        elif not (root / value).is_file():
            missing.append(f"{DOC_NAMES[field]} — {value} 파일이 없음")
    return missing


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    if payload.get("command_name") != "approve" or payload.get("expansion_type", "slash_command") != "slash_command":
        return
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    state_path = root / ".harness" / "state.json"
    if not (root / ".harness" / "config.json").is_file() or not state_path.is_file():
        return
    state = json.loads(state_path.read_text(encoding="utf-8"))
    step = next_state(state)
    if step is None:
        phase = state.get("phase", "idle")
        emit(
            f"⏸ 승인할 것이 없음 (현재 단계: {phase}, 범위: {state.get('level')})",
            f"[capture_approval] /approve가 입력됐지만 현재 단계({phase})에는 승인할 항목이 없어 아무것도 기록하지 않았다. "
            "사용자에게 현재 단계와 다음에 할 일을 한 줄로 알린다.",
        )
        return
    field, new_phase, label, required = step
    old_phase = state.get("phase")
    missing = missing_documents(state, root, required)
    if missing:
        emit(
            f"⛔ {label} 거부: 승인할 문서가 없음 — " + "; ".join(missing),
            f"[capture_approval] /approve가 입력됐지만 {label}에 필요한 문서가 없어 기록하지 않았다(D103). "
            "빠진 것: " + "; ".join(missing) + ". 사용자에게 무엇이 빠졌는지 알리고, 문서를 만들어 state.json에 연결한 뒤 "
            "다시 /approve를 받는다.",
        )
        return
    state[field] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    state["phase"] = new_phase
    tmp = state_path.with_name(state_path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, state_path)
    emit(
        f"✅ {label} 기록: {old_phase} → {new_phase}",
        f"[capture_approval] 사람이 /approve를 입력해 {label}을 기록했다({field}={state[field]}). "
        f"phase: {old_phase} → {new_phase}. 다음 단계로 진행한다.",
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # 승인 기록에 실패해도 세션은 멈추지 않는다. 기록이 안 됐다는 사실만 알린다
        print(f"capture_approval: {error}", file=sys.stderr)
        emit("⚠️ 승인 기록 실패", f"[capture_approval] 승인 기록에 실패했다: {error}. 승인되지 않은 것으로 보고 사용자에게 알린다.")
