#!/bin/sh
# 로컬 개발 DB(Postgres)에 DBHub용 읽기 전용 계정을 만든다(D143). 운영 DB에는 쓰지 않는다.
# 앱 레포에서 docker/db-init/ 같은 폴더로 복사하고, compose의 DB 서비스에 다음을 넣는다:
#   volumes:     - ./docker/db-init:/docker-entrypoint-initdb.d:ro
#   environment: DBHUB_RO_PASSWORD: ${DBHUB_RO_PASSWORD}   (값은 .env, 커밋하지 않음)
# 그리고 .env에 DBHUB_DSN=postgres://dbhub_ro:<같은 비밀번호>@127.0.0.1:<포트>/<DB>?sslmode=disable 를 적는다.
# DB 볼륨이 처음 만들어질 때 한 번만 실행된다(이미 있는 볼륨이면 지우고 다시 띄워야 적용된다).
set -eu
: "${DBHUB_RO_PASSWORD:?DBHUB_RO_PASSWORD가 비어 있다(.env에 넣는다)}"
RO_USER="${DBHUB_RO_USER:-dbhub_ro}"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v ro_user="$RO_USER" -v ro_password="$DBHUB_RO_PASSWORD" -v db="$POSTGRES_DB" <<'EOSQL'
CREATE ROLE :"ro_user" LOGIN PASSWORD :'ro_password';
GRANT CONNECT ON DATABASE :"db" TO :"ro_user";
GRANT USAGE ON SCHEMA public TO :"ro_user";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO :"ro_user";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO :"ro_user";
ALTER ROLE :"ro_user" SET default_transaction_read_only = on;
EOSQL
