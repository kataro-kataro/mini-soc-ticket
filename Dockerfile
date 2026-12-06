# 5단계: 최소 이미지, 멀티스테이지, non-root
# 베이스 이미지는 태그로 적고 Dependabot(docker)이 갱신하게 한다.
# 더 엄격하게 하려면 태그 뒤에 @sha256:<digest> 를 붙여 고정한다.

# ---- build stage: 의존성 설치 (컴파일러 등 빌드 도구는 여기에만) ----
FROM python:3.11-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --target /deps -r requirements.txt

# ---- runtime stage: 셸·패키지 관리자 없는 distroless ----
# distroless python3-debian12 는 Python 3.11 이므로 build stage 도 3.11 을 쓴다.
FROM gcr.io/distroless/python3-debian12:nonroot
WORKDIR /app
COPY --from=build /deps /deps
COPY src/ /app/src/
ENV PYTHONPATH=/deps:/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
USER nonroot
EXPOSE 8080
HEALTHCHECK NONE
ENTRYPOINT ["python3", "-m", "uvicorn", "--factory", "app.main:create_app", "--host", "0.0.0.0", "--port", "8080"]
