#!/usr/bin/env bash
# 기동 점검 S1~S8(DESIGN 시험 명세). `docker compose up -d --build` 뒤 레포 루트에서 실행한다.
# 하나라도 실패하면 0이 아닌 값으로 끝난다. S6은 db를 잠깐 멈췄다가 다시 띄운다.
# 호스트에는 docker와 curl만 있으면 된다. .env의 비밀값은 읽지 않는다(포트 두 개만 읽음).
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

readonly STARTUP_TIMEOUT_SECONDS=120
readonly DOWN_TIMEOUT_SECONDS=30
readonly RECOVERY_TIMEOUT_SECONDS=60
readonly UP_BODY='{"status":"UP"}'
readonly DOWN_BODY='{"status":"DOWN"}'

# .env에서 비밀값이 아닌 포트만 읽는다(source하지 않는다).
env_value() {
  local name="$1" default="$2" value=""
  if [ -f .env ]; then
    value="$(grep -E "^${name}=" .env | tail -n 1 | cut -d= -f2- || true)"
  fi
  echo "${value:-$default}"
}

web_port="$(env_value WEB_PORT 80)"
db_host_port="$(env_value DB_HOST_PORT 5432)"
base_url="http://localhost:${web_port}"
health_url="${base_url}/api/actuator/health"

failures=0
pass() { echo "  통과: $1"; }
fail() { echo "  실패: $1" >&2; failures=$((failures + 1)); }

# 상태 코드와 본문을 "코드 본문" 한 줄로 돌려준다. 연결 실패면 코드 000.
fetch() {
  local url="$1" body_file code
  body_file="$(mktemp)"
  code="$(curl -s -o "$body_file" -w '%{http_code}' --max-time 10 "$url" || true)"
  echo "${code:-000} $(tr -d '\n' < "$body_file")"
  rm -f "$body_file"
}

# 기대한 "코드 본문"이 나올 때까지 기다린다.
wait_for() {
  local url="$1" expected="$2" timeout="$3" waited=0 actual=""
  while [ "$waited" -lt "$timeout" ]; do
    actual="$(fetch "$url")"
    if [ "$actual" = "$expected" ]; then
      return 0
    fi
    sleep 2
    waited=$((waited + 2))
  done
  echo "    마지막 응답: $actual" >&2
  return 1
}

container_id() {
  docker compose ps -q "$1"
}

echo "S1 서버가 뜬다"
for service in db backend web; do
  state="$(docker compose ps --format '{{.State}}' "$service" 2>/dev/null || true)"
  if [ "$state" = "running" ]; then pass "$service running"; else fail "$service 상태: ${state:-없음}"; fi
done
db_health="$(docker inspect --format '{{.State.Health.Status}}' "$(container_id db)" 2>/dev/null || true)"
if [ "$db_health" = "healthy" ]; then pass "db healthy"; else fail "db health: ${db_health:-없음}"; fi

echo "S4 상태 확인 API (기동을 기다림, 최대 ${STARTUP_TIMEOUT_SECONDS}초)"
if wait_for "$health_url" "200 ${UP_BODY}" "$STARTUP_TIMEOUT_SECONDS"; then
  pass "${health_url} → 200 ${UP_BODY}"
else
  fail "${health_url}가 200 ${UP_BODY}를 돌려주지 않는다"
fi

echo "S2 마이그레이션 0개로 기동"
backend_logs="$(docker compose logs --no-color backend 2>/dev/null || true)"
if grep -q "Started Application" <<< "$backend_logs"; then pass "애플리케이션 시작 로그 있음"; else fail "애플리케이션 시작 로그 없음"; fi
if [ -z "$backend_logs" ]; then
  fail "backend 로그를 읽지 못했다"
elif grep -qE "APPLICATION FAILED TO START|FlywayException|FlywayValidateException" <<< "$backend_logs"; then
  fail "backend 로그에 시작 실패나 Flyway 오류가 있다"
else
  pass "backend 로그에 시작 실패·Flyway 오류 없음"
fi

echo "S3 첫 화면이 열린다"
index_headers="$(curl -s -D - -o /dev/null --max-time 10 "${base_url}/" || true)"
index_body="$(curl -s --max-time 10 "${base_url}/" || true)"
if grep -qE '^HTTP/[0-9.]+ 200' <<< "$index_headers"; then pass "/ → 200"; else fail "/ 상태 코드가 200이 아니다"; fi
if grep -qi '^content-type: text/html' <<< "$index_headers"; then pass "text/html"; else fail "Content-Type이 text/html이 아니다"; fi
if grep -q '<div id="root">' <<< "$index_body"; then pass '<div id="root"> 포함'; else fail '<div id="root">가 없다'; fi

echo "S5 다른 경로 차단"
for path in /api/actuator/info /api/actuator/env /api/actuator/health/db /api/anything; do
  code="$(fetch "${base_url}${path}" | cut -d' ' -f1)"
  if [ "$code" = "404" ]; then pass "${path} → 404"; else fail "${path} → ${code}"; fi
done

echo "S7 백엔드 비공개, db는 127.0.0.1에만"
backend_id="$(container_id backend 2>/dev/null || true)"
if [ -z "$backend_id" ]; then
  fail "backend 컨테이너가 없다"
else
  backend_ports="$(docker port "$backend_id" 2>/dev/null || true)"
  if [ -z "$backend_ports" ]; then pass "backend 호스트 포트 없음"; else fail "backend가 호스트에 열려 있다: ${backend_ports}"; fi
fi
db_ports="$(docker port "$(container_id db)" 5432 2>/dev/null || true)"
if [ "$db_ports" = "127.0.0.1:${db_host_port}" ]; then pass "db → ${db_ports}"; else fail "db 포트 공개: ${db_ports:-없음}"; fi

echo "S8 DBHub 읽기 전용 계정"
if docker compose exec -T db psql -U dbhub_ro -d app -tAc "SELECT 1" | grep -qx 1; then
  pass "dbhub_ro SELECT 1"
else
  fail "dbhub_ro로 SELECT 1이 안 된다"
fi
# 거부 오류가 나와야 통과다(시험 B4와 같은 기준: 권한 없음 42501 또는 읽기 전용 트랜잭션 25006).
# 접속 실패 같은 다른 실패는 통과로 치지 않는다.
create_output="$(docker compose exec -T db psql -U dbhub_ro -d app -v ON_ERROR_STOP=1 \
  -c "CREATE TABLE smoke_probe (id integer)" 2>&1 && echo CREATED || true)"
if grep -q "CREATED" <<< "$create_output"; then
  fail "dbhub_ro가 테이블을 만들 수 있다"
  docker compose exec -T db psql -U postgres -d app -c "DROP TABLE IF EXISTS smoke_probe" > /dev/null 2>&1 || true
elif grep -qE "permission denied|read-only transaction" <<< "$create_output"; then
  pass "dbhub_ro CREATE TABLE 거부($(grep -oE "permission denied|read-only transaction" <<< "$create_output" | head -n 1))"
else
  fail "dbhub_ro CREATE 확인 실패: $(head -n 1 <<< "$create_output")"
fi

echo "S6 DB 연결 판단 (db를 멈췄다가 다시 띄운다)"
if ! docker compose stop db > /dev/null 2>&1; then fail "db를 멈추지 못했다"; fi
if wait_for "$health_url" "503 ${DOWN_BODY}" "$DOWN_TIMEOUT_SECONDS"; then
  pass "db 정지 → 503 ${DOWN_BODY}"
else
  fail "db를 멈췄는데 503 ${DOWN_BODY}가 나오지 않는다"
fi
if ! docker compose start db > /dev/null 2>&1; then fail "db를 다시 띄우지 못했다"; fi
if wait_for "$health_url" "200 ${UP_BODY}" "$RECOVERY_TIMEOUT_SECONDS"; then
  pass "db 재시작 → ${RECOVERY_TIMEOUT_SECONDS}초 안에 200 ${UP_BODY}"
else
  fail "db를 다시 띄웠는데 ${RECOVERY_TIMEOUT_SECONDS}초 안에 UP으로 돌아오지 않는다"
fi

echo
if [ "$failures" -eq 0 ]; then
  echo "기동 점검 S1~S8 모두 통과"
else
  echo "기동 점검 실패 ${failures}건" >&2
  exit 1
fi
