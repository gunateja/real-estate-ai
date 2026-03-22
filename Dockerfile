FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libpq-dev build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY backend/app ./app
COPY modules ./modules

RUN mkdir -p /app/ml_models /app/logs /app/data /app/cache

# Add both paths permanently via site-packages .pth file
RUN python -c "import site; open(site.getsitepackages()[0]+'/reai.pth','w').write('/app\n/app/modules\n')"

# Verify imports work at build time
COPY test_imports.py .
RUN python test_imports.py && rm test_imports.py

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
