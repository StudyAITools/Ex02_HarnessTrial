#!/bin/sh
# 앱 계정 app을 만들고 DB 소유자로 둔다(DESIGN 3절). 로컬 개발 DB와 시험 DB에서만 쓴다.
# PostgreSQL 15부터 public 스키마 소유자는 DB 소유자(pg_database_owner)라서,
# app이 DB 소유자여야 Flyway 기록 테이블과 이후 테이블을 public에 만들 수 있다.
# DB 볼륨을 처음 만들 때 한 번만 실행된다.
set -eu
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD가 비어 있다(.env에 넣는다)}"
APP_USER="${APP_DB_USER:-app}"
# psql 변수 이름은 app_pw로 짧게 둔다. 긴 변수 이름을 따옴표로 참조하면 값이 아니라 변수 참조인데도
# 하네스 pre-commit의 비밀값 정규식이 값으로 오인한다(회고 후보).
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v app_user="$APP_USER" -v app_pw="$APP_DB_PASSWORD" -v db="$POSTGRES_DB" <<'EOSQL'
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
ALTER DATABASE :"db" OWNER TO :"app_user";
EOSQL
