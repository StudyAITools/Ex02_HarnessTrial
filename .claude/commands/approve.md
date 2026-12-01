---
description: 사람이 현재 단계를 승인한다(설계 승인, /tweak의 PLAN 승인, 운영 배포 승인). 사람이 직접 입력할 때만 승인이 기록된다.
disable-model-invocation: true
---

# /approve

승인 기록은 이 커맨드가 펼쳐질 때 `capture_approval.py` 훅이 이미 했다. 모델은 state.json의 승인 필드를 쓰지 않는다.

1. `.harness/state.json`을 읽고, 훅이 남긴 결과(무엇을 승인했는지, phase가 어떻게 바뀌었는지)를 한 줄로 알린다.
2. 승인할 것이 없었거나 거부됐다는 결과면(승인할 문서가 없음, D103) 현재 단계와 빠진 것을 알리고 멈춘다.
   - 설계 승인: DESIGN.md·TODO.md가 있고 state.json `design`·`todo`에 연결돼 있어야 한다
   - /tweak PLAN 승인: PLAN.md(`plan`)
   - 운영 배포 승인: 출시 체크리스트 RELEASE.md(`release`)
3. 승인됐으면 다음 단계로 진행한다.
   - `design_approved`: 설계 승인 뒤 절차(이슈 만들기 → 구현). 해당 스킬(h-design, h-implement)이 아직 없으면 그 사실을 알리고 멈춘다.
   - `merged`: 운영 배포 승인 뒤 절차(main 병합 → 자동 배포 확인). 해당 스킬(h-finish)이 아직 없으면 그 사실을 알리고 멈춘다.
