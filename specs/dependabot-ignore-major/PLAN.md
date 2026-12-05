# PLAN: Dependabot 메이저 버전 업데이트 막기 (/tweak)

- 바꿀 파일·위치: `.github/dependabot.yml`의 `updates` 다섯 항목(gradle, npm, docker, github-actions, docker-compose)
- 바꿀 내용: 다섯 생태계 모두에 `allow: [{dependency-type: direct, update-types: [semver-minor, semver-patch]}]`를 넣는다(구현 때 `dependency-name: "*"` 대신 `dependency-type: direct`로 정함, 아래 "구현 때 확인한 것"). 그러면 메이저 버전 업데이트 PR은 열리지 않고, 보안 업데이트는 그대로 받는다(아래 결정 B, 사용자 결정 2026-12-05).
- 확인할 테스트:
  - 지금 확인: YAML 파싱, 그리고 PR의 Dependabot 설정 검사 체크(`.github/dependabot.yml`) 통과.
  - 병합 뒤 확인: Dependabot 다음 실행(월요일 09:00, 또는 Insights → Dependency graph → Dependabot → Check for updates)에서 메이저 PR이 다시 열리지 않는다. docker·github-actions·docker-compose에서도 마이너·패치 PR은 계속 열린다(예: #12를 닫은 뒤 nginx 1.31 PR).

## 만들 파일
.github/dependabot.yml

## 결정: `ignore` 대신 `allow`(B)를 쓴다 (사용자 결정)
GitHub 문서(2026-12-05 확인)에 따르면 두 방식은 보안 업데이트에 다르게 작용한다.

| 방식 | 설정 | 보안 업데이트에 미치는 영향 |
| --- | --- | --- |
| A. `ignore` (요청한 방식) | `ignore: [{dependency-name: "*", update-types: ["version-update:semver-major"]}]` | "Ignoring specific dependencies" 절: ignore는 "version updates and security updates" 둘 다에 적용된다. `update-types`가 붙은 ignore가 보안 업데이트에서도 적용되는지는 문서에 명시가 없다. 적용된다면, 메이저 버전에서만 고쳐진 취약점의 보안 PR도 막힌다(알림은 Security 탭에 남는다). |
| B. `allow` (추천) | `allow: [{dependency-name: "*", update-types: ["version-update:semver-minor", "version-update:semver-patch"]}]` | 문서에 명시: "`update-types` only affects *version* updates, not *security* updates. Security updates will always be created regardless of the `update-types` setting." |

- B를 골랐다. "보안 업데이트는 그대로"를 문서가 보장하는 쪽이다. 결과(메이저 버전 업데이트 PR이 열리지 않음)는 A와 같다.
- 구현 때 확인할 것: `allow`를 쓰면 기본 대상("매니페스트에 명시된 의존성")을 대신하게 된다. `dependency-name: "*"`만 주었을 때 대상 범위가 바뀌지 않는지 options reference에서 확인한다. 바뀐다면 `dependency-type: "direct"`를 함께 적는다.

## 구현 때 확인한 것
- options reference `allow` 절: allow가 없을 때 기본은 "All dependencies explicitly defined in a manifest are kept up to date by version updates." controlling-dependencies-updated 문서는 이것을 `direct` 의존성이라고 부른다.
- `dependency-name: "*"`만 주면 범위가 그대로인지는 문서에 없다. 그래서 기본 대상과 같은 `dependency-type: direct`를 쓰고 `update-types`로 메이저만 뺐다. 문서: "You can combine `update-types` with `dependency-name` or `dependency-type`."

- PR 리뷰에서 "docker·github-actions·docker-compose에서 direct가 아무것도 매칭하지 않아 업데이트가 모두 멈출 수 있다"는 위험이 나왔다. dependabot-core 소스(main f2e4dcc, 2026-12-04)로 확인했다.
  - `updater/lib/dependabot/job.rb`: `when "direct" then dependency.requirements.any?`. allow의 update-types는 `ignored_versions_from_allowed_update_types`에서 무시 범위로 바뀌는데, `return [] if security_updates_only?`라서 보안 업데이트에는 적용되지 않는다.
  - docker 공통 파서(`docker/lib/dependabot/shared/shared_file_parser.rb` `build_dependency`)와 github-actions 파서는 의존성마다 `requirements`를 채운다. docker-compose 파서는 파일을 찾지 못해 직접 보지 못했다(docker 공통 파서를 쓴다고 본다). 그래서 병합 뒤 실제 실행으로 확인한다.

## 열린 PR #11·#12·#13 (병합 뒤 닫을 이유)
- #11 postgres 17.12 → 19.0 (docker-compose): 메이저 버전 업데이트다. 이 설정으로 다시 열리지 않는다. 메이저 업그레이드는 데이터 볼륨이 호환되지 않아, 마이그레이션 계획과 함께 따로 해야 한다. B5 시험이 의도대로 CI를 실패시켰다.
- #13 typescript 6.0.3 → 7.0.2 (npm): 메이저 버전 업데이트다. 다시 열리지 않는다. typescript-eslint의 peer 범위(<6.1) 밖이기도 하다.
- #12 docker 묶음(eclipse-temurin 21 → 24, node 24 → 26, nginx 1.30 → 1.31): temurin·node는 메이저 버전 업데이트라 다시 열리지 않는다. **nginx 1.30 → 1.31은 마이너 업데이트라 이 설정으로 막히지 않는다.** #12를 닫으면 다음 실행에서 nginx 1.31만 든 docker PR이 새로 열릴 것으로 예상한다. 1.31은 nginx mainline(홀수) 계열이고 1.30은 stable이다. 막을지는 아래 "가정함" 참고.

## 가정함
- nginx mainline(홀수 마이너) 업데이트는 이번 범위 밖으로 둔다. 요청은 "메이저만 막기"다. 새 nginx PR이 오면 그때 닫거나, stable만 받도록 따로 /tweak 한다.
- Docker 이미지 태그(`21.0.13_9-jdk-noble`, `17.12-alpine3.24`, `24.23.0-alpine3.24`)의 메이저·마이너 판정이 숫자 앞부분 기준이라고 본다. 문서에 태그 판정 규칙이 없어서, 실제 판정은 병합 뒤 Dependabot 실행 결과로만 확인할 수 있다.
- 보안 업데이트(레포 설정에서 켬)와 취약점 알림은 이 파일과 별개로 계속 켜져 있다.
