#!/usr/bin/env python3
"""종료 관문 훅 (Stop).

참고: turningpoint2026/agent-harness hooks/turn_end_gate.py (MIT, a367a00)의 "근거 없는 완료 주장 막기" 발상.
원본은 복사하지 않고 python3 표준 라이브러리로 새로 썼다(4-7). 원본의 대화 기록 분석 대신 state.json의 기록만 본다.

규칙 (4-1, D55, D110):
  - stop_hook_active가 true면(이 훅이 한 번 막은 뒤 다시 들어온 것) 막지 않는다 → 무한 반복 방지
  - implement·verify·review: last_test.passed가 true가 아니면 종료를 막고 테스트 실행을 요구한다
      단, test_fail_count가 실패 허용 횟수(config test_fail_limit, 기본 3) 이상이면 테스트 대신 원인 보고를 요구한다
  - implement·verify: 응답이 "완료·통과" 같은 주장을 하는데, 테스트 기록이 없거나 마지막 코드 쓰기(last_write_at)보다
    오래됐으면 종료를 막는다
last_test·last_write_at은 훅(record_test.py, check_filelist.py)만 쓴다. config.json·state.json이 없으면 아무것도 하지 않는다.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import load_config, load_json, project_root  # noqa: E402

TEST_PHASES = {"implement", "verify", "review"}
CLAIM_PHASES = {"implement", "verify"}
CLAIM = re.compile(r"(완료|다 됐|끝났|끝냈|통과(했|합니다|됨|함)|성공(했|합니다)|\bdone\b|\bpassed\b|\ball tests pass)", re.I)
CAUSE = re.compile(r"원인|cause", re.I)


def block(reason: str):
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    sys.exit(0)


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    if payload.get("stop_hook_active"):
        return
    root = project_root(payload)
    if not (root / ".harness" / "config.json").is_file():
        return
    state = load_json(root / ".harness" / "state.json")
    if not isinstance(state, dict):
        return
    phase = state.get("phase")
    message = str(payload.get("last_assistant_message") or "")
    last_test = state.get("last_test") or {}
    limit = int(load_config(root).get("test_fail_limit") or 3)

    if phase in TEST_PHASES:
        if (state.get("test_fail_count") or 0) >= limit:
            if not CAUSE.search(message):
                block(f"같은 테스트가 {state.get('test_fail_count')}번 실패했다(허용 {limit}번). 더 고치지 말고 멈춰서, "
                      "실패한 테스트·시도한 방법·원인 추정을 사용자에게 보고한다.")
            return
        if last_test.get("passed") is not True:
            what = "테스트 실행 기록이 없다" if not last_test else (
                "마지막 테스트가 실패했다" if last_test.get("passed") is False else "마지막 테스트 결과를 알 수 없다(파이프 등)")
            block(f"{phase} 단계에서는 테스트가 통과해야 끝낼 수 있다: {what}. "
                  "테스트를 실제로 실행하고(파이프 없이), 결과를 보고한다(2-2 원칙 4).")
    if phase in CLAIM_PHASES and CLAIM.search(message):
        written, tested = state.get("last_write_at"), last_test.get("at")
        if not tested or (written and written > tested):
            block("응답이 완료·통과를 말하는데, 마지막 코드 변경 뒤에 실행한 테스트 기록이 없다. "
                  "테스트를 실제로 실행한 뒤 그 결과로 보고한다(D55).")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        print(f"gate_stop: {error}", file=sys.stderr)
