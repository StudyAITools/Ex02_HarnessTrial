---
description: "하네스 자체 점검: 현재 단계·승인 상태와 훅 연결·시험·파일·MCP·gh 로그인을 확인하고, 규칙 정리 후보와 Claude Code 공식 변경 이슈를 보여 준다. 고치지 않고 보고만 한다."
---
<!-- 참고: affaan-m/ECC commands/harness-audit.md (MIT, d2ef268)의 "결정적 점검 → 점수표". 점수 대신 살아 있음/끊김 목록으로 바꿈(4-4) -->

# /harness-status

**보고만 한다. 아무것도 고치지 않는다.** 끊긴 것은 무엇을 고칠지 알려 주고, 고치는 것은 사용자가 승인한 뒤 하네스 시험을 거친다(D58).

1. **단계**: `.harness/state.json`이 있으면 level, phase, name, 설계·운영 배포 승인 시각, 마지막 시험(`last_test`), 연속 실패 수를 한 줄씩.
2. **훅 연결**: `.claude/settings.json`의 훅마다 스크립트 파일이 있는지 확인한다.
   - 하네스 시험이 있는 레포(claude 레포)면 `python3 -B -m unittest discover -s .claude/hooks/tests`를 돌려 결과(통과·실패 수)를 붙인다. 기대 훅 목록과 다르면 시험이 실패한다.
   - 앱 레포면 다음 훅이 연결돼 있는지 본다: capture_approval, gate_write, careful, freeze, gate_mcp, check_filelist, record_test(PostToolUse와 PostToolUseFailure), gate_stop. 빠진 것을 적는다.
3. **파일**: `.claude/skills/h-*`, `.claude/commands/`, `.claude/agents/reviewer.md`, `.claude/templates/`, `.harness/config.json`이 있는지.
4. **MCP**: `claude mcp list`로 연결 상태를 보고, config `mcp_enabled`와 다른 점을 적는다.
5. **GitHub**: `gh auth status`(로그인, 토큰 범위). 원격이 있으면 열린 PR·이슈 수.
6. **규칙 정리 후보**(D75): `.claude/rules/`와 CLAUDE.md를 읽고 — 너무 긴 파일, 서로 겹치거나 부딪치는 규칙, 훅·린트가 이미 강제해 문장으로 둘 필요가 없는 규칙, 오래 쓰이지 않은 규칙. 빼거나 합치는 것은 사람이 승인한 뒤에만.
7. **Claude Code 공식 변경**(4-4-1): `gh issue list -R StudyAITools/ClaudeStudy --label claude-code-watch --state open`의 최신 이슈를 읽고, ⚑ 표시 항목 중 우리 하네스에서 고쳐야 할 곳 후보를 적는다.

결과는 "살아 있음 / 끊김 / 확인 못 함"으로 나눠 짧게 보고한다.
