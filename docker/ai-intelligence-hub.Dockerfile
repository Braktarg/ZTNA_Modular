# Dockerfile para AI Intelligence Hub
FROM python:3.11-slim

# Crear directorio de trabajo
WORKDIR /app

# Copiar archivo de dependencias
COPY requirements.txt .

# Instalar dependencias de Python (versión compatible de OpenAI)
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir openai==1.51.0 httpx==0.27.2

# Copiar código del módulo
COPY ai_intelligence_hub/ ./ai_intelligence_hub/

# Crear directorios necesarios
RUN mkdir -p data/databases

# Exponer puerto
EXPOSE 8005

# Comando de inicio
CMD ["python", "-m", "ai_intelligence_hub.main"]

