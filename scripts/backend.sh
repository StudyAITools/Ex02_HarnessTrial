#!/usr/bin/env bash
# 호스트에 JDK 없이 backend/ 명령을 Docker 안에서 실행한다(DESIGN 4·5·6절).
#   예) scripts/backend.sh ./gradlew check
# - backend/Dockerfile의 toolchain 단계 이미지를 쓴다(태그는 Dockerfile 한 곳).
# - 레포를 호스트와 같은 경로로 연결한다. 시험 DB 초기화 스크립트는 복사(withCopyFileToContainer)로 넘기므로
#   지금은 필수가 아니지만, 이후 시험이 bind 마운트를 쓰더라도 호스트 Docker가 같은 경로로 해석하게 둔다.
# - Docker 소켓을 연결해 Testcontainers가 호스트 Docker에 형제 컨테이너를 띄운다.
# - 호스트 uid·gid로 실행해 산출물이 root 소유가 되지 않게 하고, 캐시는 레포 안 .cache/에 둔다(git 제외).
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "사용법: scripts/backend.sh <명령> (예: scripts/backend.sh ./gradlew check)" >&2
  exit 2
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
docker_socket="/var/run/docker.sock"
image="ex02-backend-toolchain"

if [ ! -S "$docker_socket" ]; then
  echo "Docker 소켓($docker_socket)이 없다. Docker가 켜져 있는지 확인한다." >&2
  exit 1
fi

mkdir -p "$repo_root/.cache/gradle" "$repo_root/.cache/home"

# 이미지 빌드 출력(buildx가 없을 때의 legacy builder 경고 포함)은 실패할 때만 보여 준다.
if ! build_log="$(docker build --quiet --target toolchain --tag "$image" "$repo_root/backend" 2>&1)"; then
  echo "시험 도구 이미지 빌드 실패:" >&2
  echo "$build_log" >&2
  exit 1
fi

tty_flags=()
if [ -t 0 ] && [ -t 1 ]; then
  tty_flags=(-it)
fi

exec docker run --rm "${tty_flags[@]}" \
  --user "$(id -u):$(id -g)" \
  --group-add "$(stat -c %g "$docker_socket")" \
  --volume "$repo_root:$repo_root" \
  --workdir "$repo_root/backend" \
  --volume "$docker_socket:$docker_socket" \
  --add-host "host.docker.internal:host-gateway" \
  --env "HOME=$repo_root/.cache/home" \
  --env "GRADLE_USER_HOME=$repo_root/.cache/gradle" \
  --env "TESTCONTAINERS_HOST_OVERRIDE=host.docker.internal" \
  "$image" "$@"
