#!/usr/bin/env python3
"""단계별 MCP 관문 훅 (PreToolUse: mcp__.*).

현재 phase에 허용되지 않은 MCP 도구 호출을 이유와 함께 막는다(4-6 단계별 표, D70, D109).
허용 = config "mcp_by_phase"[phase] (없으면 아래 기본표) + config "mcp_always"(기본 빈 목록).
표에 없는 phase(idle 등)는 제한하지 않는다. config.json이나 state.json이 없으면 아무것도 하지 않는다.
서버 이름은 도구 이름 mcp__<서버>__<도구>의 <서버>이고, 비교할 때 대소문자를 무시한다.
Serena는 단계와 상관없이 읽기 도구(SERENA_READ_TOOLS)만 허용한다(D134).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import deny, load_config, load_json, project_root  # noqa: E402

# 4-6 표를 state.json phase 이름에 맞춘 기본값 (D104, D109)
DEFAULT_MCP_BY_PHASE = {
    "plan": [],
    "design": ["serena", "dbhub", "context7"],
    "design_approved": ["serena", "context7"],
    "implement": ["context7", "serena", "dbhub"],  # D144: 마이그레이션 뒤 스키마 확인(읽기 전용)
    "verify": ["dbhub", "playwright"],
    "local_deployed": ["playwright", "dbhub"],  # D144: 로컬 배포 뒤 데이터 확인
    "pr_open": [],
    "review": ["dbhub", "playwright"],
    "merged": [],
    "retro": ["notion"],
}
# Serena는 탐색만 쓴다(D134). 편집 도구는 gate_write·check_filelist가 보지 못하는 경로로 파일을 바꾸므로 단계와 상관없이 막는다.
# 1겹은 templates/serena-context.yml의 fixed_tools, 이 목록은 2겹이다.
SERENA_READ_TOOLS = {"get_symbols_overview", "find_symbol", "find_referencing_symbols", "find_implementations",
                     "find_declaration", "get_diagnostics_for_file"}


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    tool = payload.get("tool_name", "")
    if not tool.startswith("mcp__"):
        return
    server = (payload.get("mcp_server") or tool.split("__")[1]).lower()
    root = project_root(payload)
    if not (root / ".harness" / "config.json").is_file():
        return
    name = tool.split("__", 2)[2] if tool.count("__") >= 2 else ""
    if server == "serena" and name not in SERENA_READ_TOOLS:
        deny(f"Serena 도구 '{name}'는 쓰지 않는다. Serena는 코드 탐색(심볼·참조)만 쓰고, 파일은 Edit·Write로 고친다(D134). "
             "그래야 쓰기 관문·파일 목록 훅이 변경을 본다.")
    state = load_json(root / ".harness" / "state.json")
    if not isinstance(state, dict):
        return
    phase = state.get("phase", "idle")
    config = load_config(root)
    table = config.get("mcp_by_phase") or DEFAULT_MCP_BY_PHASE
    if phase not in table:
        return
    allowed = [str(s).lower() for s in (table.get(phase) or [])] + [str(s).lower() for s in (config.get("mcp_always") or [])]
    if server in allowed:
        return
    deny(
        f"지금 단계({phase})에서는 MCP 서버 '{server}'를 쓰지 않는다(4-6 단계별 표, D109). "
        f"이 단계에서 쓸 수 있는 서버: {', '.join(allowed) or '없음'}. "
        "꼭 필요하면 사용자에게 알리고, 단계표는 .harness/config.json의 mcp_by_phase·mcp_always에서 바꾼다."
    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        print(f"gate_mcp: {error}", file=sys.stderr)
