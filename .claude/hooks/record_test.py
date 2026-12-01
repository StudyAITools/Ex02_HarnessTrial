#!/usr/bin/env python3
"""테스트 실행 기록 훅 (PostToolUse·PostToolUseFailure: Bash).

실제로 실행된 테스트 명령과 결과를 state.json의 last_test({command, passed, at})와 test_fail_count에 기록한다.
모델은 이 필드를 쓰지 못한다(gate_write.py가 막음). 그래서 "테스트 통과"의 근거는 이 기록뿐이다(4-1, D55).
  성공(PostToolUse)        → passed: true, test_fail_count: 0
  실패(PostToolUseFailure) → passed: false, 같은 명령이 연달아 실패하면 test_fail_count + 1 (다른 명령이면 1)
  파이프(| tail 등)로 종료 코드가 가려지면 성공으로 치지 않는다 → passed: null, 파이프 없이 다시 실행하라고 알림
테스트 명령 = .harness/commands.md의 테스트 명령(D47) 또는 흔한 테스트 실행기(pytest, npm test, go test 등).
config.json·state.json이 없으면 아무것도 하지 않는다.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import load_json, matches_prefix, parse_command, project_root, save_state, strip_prefix, test_commands  # noqa: E402

KNOWN_RUNNERS = [
    r"^(python3?\s+-m\s+)?pytest\b", r"^python3?\s+(-\w+\s+)*-m\s+unittest\b", r"^(npm|pnpm|yarn|bun)\s+(run\s+)?test\b",
    r"^npx\s+(jest|vitest|playwright\s+test)\b", r"^(jest|vitest|mocha|rspec|phpunit)\b", r"^bundle\s+exec\s+rspec\b",
    r"^go\s+test\b", r"^cargo\s+test\b", r"^(mvn|\./mvnw)\b.*\btest\b", r"^(gradle|\./gradlew)\b.*\btest\b",
    r"^dotnet\s+test\b", r"^uv\s+run\s+pytest\b",
]


def is_test(segment_text: str, listed) -> bool:
    return matches_prefix(segment_text, listed) or any(re.search(p, segment_text) for p in KNOWN_RUNNERS)


def emit(event: str, context: str):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}},
                     ensure_ascii=False))


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    if payload.get("tool_name") != "Bash":
        return
    if payload.get("agent_id"):
        return  # 서브에이전트(reviewer 등)가 돌린 실행은 기록하지 않는다(M5 sandbox: 파이프 실행이 기록을 덮어씀)
    event = payload.get("hook_event_name") or "PostToolUse"
    failed = event == "PostToolUseFailure"
    command = str((payload.get("tool_input") or {}).get("command", ""))
    root = project_root(payload)
    if not (root / ".harness" / "config.json").is_file():
        return
    state = load_json(root / ".harness" / "state.json")
    if not isinstance(state, dict):
        return
    listed = test_commands(root)
    segments = parse_command(command)
    if segments is None:
        return
    texts = [" ".join(strip_prefix(words)) for words, _ in segments]
    test_index = next((i for i, t in enumerate(texts) if t and is_test(t, listed)), None)
    if test_index is None:
        return
    response = payload.get("tool_response")
    if isinstance(response, dict):
        code = next((response.get(k) for k in ("exitCode", "exit_code", "returncode", "code") if k in response), None)
        if isinstance(code, int) and code != 0:
            failed = True
    piped = re.search(r"(?<![|])\|(?![|])", command) is not None and not failed
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    previous = state.get("last_test") or {}
    if piped:
        state["last_test"] = {"command": command, "passed": None, "at": now}
        save_state(root, state)
        emit(event, "[record_test] 테스트 명령이 파이프(|)와 함께 실행돼 종료 코드가 가려졌다. 통과로 기록하지 않았다. "
             "파이프 없이 다시 실행해 결과를 남긴다.")
        return
    state["last_test"] = {"command": command, "passed": not failed, "at": now}
    if failed:
        same = previous.get("command") == command and previous.get("passed") is False
        state["test_fail_count"] = (state.get("test_fail_count") or 0) + 1 if same else 1
    else:
        state["test_fail_count"] = 0
    save_state(root, state)
    if failed:
        emit(event, f"[record_test] 테스트 실패 기록(연속 {state['test_fail_count']}회): {command}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        print(f"record_test: {error}", file=sys.stderr)
