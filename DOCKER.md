# macOS ARM64 Docker 개발 환경

이 구성은 Apple Silicon Mac의 Docker Desktop에서 Ubuntu 22.04 기반 SKOJ 웹 애플리케이션과 MariaDB, Redis, Celery, Bridge, ARM64 DMOJ Judge를 함께 실행합니다. 로컬 개발용이므로 웹 서비스는 `127.0.0.1:8000`에만 공개되며 Nginx와 HTTPS는 포함하지 않습니다.

## 1. 준비

- Apple Silicon Mac
- Docker Desktop 최신 버전
- Docker Desktop 메모리 4GB 이상 권장

프로젝트 루트에서 환경 파일과 문제 저장 디렉터리를 준비합니다.

```sh
cp .env.docker.example .env.docker
mkdir -p problems
```

`.env.docker`에서 최소한 다음 값을 다른 문자열로 변경합니다.

- `SECRET_KEY`
- `DB_PASSWORD`
- `DB_ROOT_PASSWORD`
- `JUDGE_KEY`

`JUDGE_KEY`는 이후 `addjudge` 명령과 Judge 컨테이너가 동일하게 사용합니다. `.env.docker`는 Git에서 제외되므로 커밋하지 않습니다.

## 2. 이미지 빌드

```sh
docker compose --env-file .env.docker build
```

처음에는 Ubuntu 패키지, Python 라이브러리, DMOJ 런타임을 내려받으므로 시간이 걸릴 수 있습니다.

## 3. 데이터베이스 초기화

먼저 MariaDB와 Redis만 시작합니다.

```sh
docker compose --env-file .env.docker up -d db redis
```

마이그레이션과 정적 파일 수집을 실행합니다.

```sh
docker compose --env-file .env.docker run --rm web python manage.py migrate
docker compose --env-file .env.docker run --rm web python manage.py collectstatic --noinput
```

Bridge가 Judge를 인증할 수 있도록 `.env.docker`의 이름과 키로 채점기를 등록합니다. 같은 이름이 이미 등록되어 있다면 이 명령은 다시 실행하지 않습니다.

```sh
docker compose --env-file .env.docker run --rm web sh -c 'python manage.py addjudge "$JUDGE_NAME" "$JUDGE_KEY"'
```

관리자 페이지에 로그인할 Django 관리자를 생성합니다.

```sh
docker compose --env-file .env.docker run --rm web python manage.py createsuperuser
```

## 4. 전체 서비스 시작

```sh
docker compose --env-file .env.docker up -d
```

브라우저에서 <http://127.0.0.1:8000> 또는 <http://127.0.0.1:8000/admin>을 엽니다.

서비스 상태와 로그는 다음 명령으로 확인합니다.

```sh
docker compose --env-file .env.docker ps
docker compose --env-file .env.docker logs -f web bridge judge
```

Judge가 `online`이 되지 않으면 `JUDGE_NAME`과 `JUDGE_KEY`가 등록할 때 사용한 값과 같은지 먼저 확인합니다. `bridge`와 `judge` 로그에 인증 실패 또는 문제 디렉터리 오류가 있는지도 확인합니다.

## 5. 종료와 재시작

컨테이너를 종료하되 데이터베이스는 유지합니다.

```sh
docker compose --env-file .env.docker down
```

다시 시작할 때는 전체 서비스 시작 명령만 실행하면 됩니다. MariaDB와 Redis 데이터는 Docker named volume에 유지되고, 문제 데이터는 Mac의 `./problems` 디렉터리에 유지됩니다.

데이터를 완전히 초기화하려고 `down --volumes`를 실행하면 MariaDB와 Redis 데이터가 삭제됩니다. 필요한 데이터를 백업하기 전에는 사용하지 마세요.

## 구성 개요

- `web`: Django 개발 서버, Mac의 `127.0.0.1:8000`에만 공개
- `db`: MariaDB 10.11, Docker 내부 네트워크 전용
- `redis`: 캐시 및 Celery 브로커, Docker 내부 네트워크 전용
- `celery`: 비동기 작업 처리
- `bridge`: 웹 애플리케이션과 Judge 연결
- `judge`: ARM64 Tier 1 런타임 기반 DMOJ 채점기

웹 소스는 `./site`가 컨테이너에 마운트되므로 Python과 프론트엔드 파일 변경이 개발 서버에 반영됩니다. Docker 전용 설정은 추적 중인 `settings.example.py`를 기본값으로 사용하고 `docker/django/local_settings.py`에서 Linux 경로와 서비스 주소를 적용합니다.
