FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libpq-dev build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY backend/requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy FastAPI app
COPY backend/app ./app

# Copy feature modules
COPY modules ./modules

# Create runtime directories
RUN mkdir -p /app/ml_models /app/logs /app/data /app/cache

# Add modules to Python path permanently via .pth file (most reliable method)
RUN echo "/app" > $(python -c "import site; print(site.getsitepackages()[0])")/reai_app.pth && \
    echo "/app/modules" >> $(python -c "import site; print(site.getsitepackages()[0])")/reai_app.pth

# Verify imports work at build time - catches errors before deployment
RUN python -c "
import sys
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/modules')
print('Testing imports...')
from app.core.config import settings
print(f'Config OK - env: {settings.ENVIRONMENT}')
from app.db.session import Base
print('DB session OK')
from app.api.v1.router import api_router
print('Router OK')
print('All imports successful!')
"

# Railway injects PORT at runtime
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
