# 1. 빌드 스테이지
FROM python:3.13.3-slim as builder

WORKDIR /app

# Poetry가 가상환경을 프로젝트 폴더 내(.venv)에 만들도록 강제 설정
ENV POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=1 \
    POETRY_CREATE_VIRTUALENVS=1

# 빌드 필수 패키지 설치
RUN pip install poetry

# 의존성 파일 복사 및 설치
COPY pyproject.toml poetry.lock ./
# --no-root: 프로젝트 코드는 설치하지 않고 라이브러리만 설치
RUN poetry install --no-root --only main

# 2. 실행 스테이지
FROM python:3.13.3-slim

WORKDIR /app

# 실행 단계에서는 가상환경 경로를 PATH에 추가해두면
# /app/.venv/bin/gunicorn 대신 그냥 gunicorn만 써도 됨
ENV PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# 1번 스테이지에서 만든 가상환경(.venv)을 통째로 가져옴
COPY --from=builder /app/.venv /app/.venv

# 소스 코드 복사
COPY . .

# 정적 파일 모으기
RUN python manage.py collectstatic --noinput

# 실행 (PATH에 등록되었으므로 gunicorn만 써도 됨)
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
