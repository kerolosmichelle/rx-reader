# روشتي - صورة تشغيل واحدة (FastAPI + الصفحة + قاعدة الأدوية جوه الريبو).
#
#   docker build -t roshtaty .
#   docker run --rm -p 8000:8000 --env-file .env roshtaty
#
# من غير --env-file الصورة بتقوم بالـ mock providers (MOCK_MODE=auto): المسار
# كله بيشتغل من غير أي مفتاح ولا شبكة.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY app ./app
COPY web ./web
COPY scripts ./scripts

# حدود بوابة الوضوء مصدرها الوحيد data/quality_gate.json، والـ/api/v1/health
# بيرجّعها للواجهة. من غير الملف ده السيرفر بيرد 500 على /health.
COPY data/quality_gate.json ./data/quality_gate.json

# مجلدات الكتابة وقت التشغيل (الجلسات والكاش) بتخصّ مستخدم غير root
RUN useradd --create-home --uid 10001 roshtaty \
    && mkdir -p /app/cache /app/app/data/sessions \
    && chown -R roshtaty:roshtaty /app/cache /app/app/data/sessions
USER roshtaty

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
