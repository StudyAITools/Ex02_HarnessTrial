# toolchain: 호스트에 Node 없이 빌드·시험할 때 scripts/frontend.sh가 쓰는 단계(DESIGN 4절).
# 이미지 태그는 이 파일 한 곳에만 둔다. Dependabot이 올리면 시험 도구 이미지도 같이 올라간다.
FROM node:24.23.0-alpine3.24 AS toolchain
WORKDIR /workspace

# build: 정적 파일(dist/)을 만든다(compose 이미지용).
FROM toolchain AS build
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# runtime: compose의 web 서비스. React 정적 파일을 내주고 상태 확인 주소 하나만 백엔드로 보낸다.
FROM nginx:1.30.8-alpine3.24 AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/dist /usr/share/nginx/html
EXPOSE 80
