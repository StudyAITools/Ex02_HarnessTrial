# 배포 설정

- 배포 프로필: `local`(config `deploy_profile`). 외부 배포는 없다. `deploy.yml`은 main push 때 시험만 돌고 외부 배포 job을 건너뛴다.
- 실행: `.env`를 채운 뒤 `docker compose up -d --build`. 끄기 `docker compose down`(`-v`는 DB 데이터 삭제).
- 상태 확인 주소: `http://localhost:${WEB_PORT}/api/actuator/health`(기본 `http://localhost/api/actuator/health`) → `{"status":"UP"}`
- 기동 점검: `scripts/smoke.sh`(S1~S8)
- 운영 시크릿: 없음(`REQUIRED_SECRETS` 비어 있음). 외부 배포로 바꿀 때는 h-finish "배포 프로필 바꾸기"를 따른다.
