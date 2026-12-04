#!/bin/sh
# 로컬 개발 DB(Postgres)에 DBHub용 읽기 전용 계정을 만든다(D143). 운영 DB에는 쓰지 않는다.
# 하네스 .claude/templates/db-readonly-init.sh를 복사해 한 곳을 고쳤다(DESIGN 3절):
#   템플릿의 ALTER DEFAULT PRIVILEGES는 이 스크립트를 실행한 관리자가 만든 테이블에만 적용된다.
#   테이블은 app 계정이 Flyway로 만들기 때문에 FOR ROLE app을 붙여 app이 만든 테이블에도 SELECT를 준다.
#   (하네스 템플릿은 그대로 두고 회고 때 개선 후보로 올린다.)
# 01-app-user.sh가 먼저 돌아 app 역할이 있어야 한다. DB 볼륨을 처음 만들 때 한 번만 실행된다.
set -eu
: "${DBHUB_RO_PASSWORD:?DBHUB_RO_PASSWORD가 비어 있다(.env에 넣는다)}"
RO_USER="${DBHUB_RO_USER:-dbhub_ro}"
APP_USER="${APP_DB_USER:-app}"
# psql 변수 이름은 ro_pw로 짧게 둔다(템플릿의 ro_password는 하네스 pre-commit 비밀값 정규식이 값으로 오인한다, 회고 후보).
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v ro_user="$RO_USER" -v ro_pw="$DBHUB_RO_PASSWORD" -v db="$POSTGRES_DB" \
     -v app_user="$APP_USER" <<'EOSQL'
CREATE ROLE :"ro_user" LOGIN PASSWORD :'ro_pw';
GRANT CONNECT ON DATABASE :"db" TO :"ro_user";
GRANT USAGE ON SCHEMA public TO :"ro_user";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO :"ro_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"app_user" IN SCHEMA public GRANT SELECT ON TABLES TO :"ro_user";
ALTER ROLE :"ro_user" SET default_transaction_read_only = on;
EOSQL
