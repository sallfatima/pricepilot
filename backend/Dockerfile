FROM python:3.11-slim

# Métadonnées
LABEL maintainer="GPU Agent Team"
LABEL version="3.0.0"
LABEL description="Autonomous GPU Price Analysis Agent"

# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    libpq-dev \
    # Pour Playwright
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Créer le répertoire de travail
WORKDIR /app

# Copier les fichiers de requirements
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Installer Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

# Copier le code de l'application
COPY app/ app/

# Créer les répertoires nécessaires
RUN mkdir -p /tmp/gpu_charts /tmp/gpu_reports logs

# Exposer le port
EXPOSE 8000

# Sanity check
RUN python -c "import fastapi; import langchain; import anthropic; print('✅ All packages imported successfully')"

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Commande de démarrage
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
