#!/usr/bin/env bash
# 호스트에 Node 없이 frontend/ 명령을 Docker 안에서 실행한다(DESIGN 4·6절).
#   예) scripts/frontend.sh npm run check
# - frontend/Dockerfile의 toolchain 단계 이미지를 쓴다(태그는 Dockerfile 한 곳).
# - 호스트 uid·gid로 실행해 산출물이 root 소유가 되지 않게 하고, npm 캐시는 레포 안 .cache/npm에 둔다(git 제외).
# - node_modules가 없거나 package-lock.json보다 오래됐으면 먼저 npm ci를 실행한다.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "사용법: scripts/frontend.sh <명령> (예: scripts/frontend.sh npm run check)" >&2
  exit 2
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
frontend_dir="$repo_root/frontend"
image="ex02-frontend-toolchain"

mkdir -p "$repo_root/.cache/npm" "$repo_root/.cache/home"

# 이미지 빌드 출력(buildx가 없을 때의 legacy builder 경고 포함)은 실패할 때만 보여 준다.
if ! build_log="$(docker build --quiet --target toolchain --tag "$image" "$frontend_dir" 2>&1)"; then
  echo "시험 도구 이미지 빌드 실패:" >&2
  echo "$build_log" >&2
  exit 1
fi

tty_flags=()
if [ -t 0 ] && [ -t 1 ]; then
  tty_flags=(-it)
fi

run_in_toolchain() {
  docker run --rm "${tty_flags[@]}" \
    --user "$(id -u):$(id -g)" \
    --volume "$repo_root:$repo_root" \
    --workdir "$frontend_dir" \
    --env "HOME=$repo_root/.cache/home" \
    --env "npm_config_cache=$repo_root/.cache/npm" \
    --env "npm_config_update_notifier=false" \
    "$image" "$@"
}

lock_file="$frontend_dir/package-lock.json"
installed_marker="$frontend_dir/node_modules/.package-lock.json"
if [ -f "$lock_file" ] && { [ ! -f "$installed_marker" ] || [ "$lock_file" -nt "$installed_marker" ]; }; then
  run_in_toolchain npm ci --prefer-offline --no-audit --no-fund
fi

run_in_toolchain "$@"
