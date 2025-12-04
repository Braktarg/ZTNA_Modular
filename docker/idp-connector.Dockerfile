FROM python:3.11-slim

# Metadatos
LABEL maintainer="ZTNA Team"
LABEL description="IdP Connector para sistema ZTNA modular"
LABEL version="1.0.0"

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /app

# Copiar archivo de dependencias
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código del módulo
COPY idp_connector/ ./idp_connector/

# Crear directorios necesarios
RUN mkdir -p /app/logs /app/data

# Establecer permisos
RUN chmod +x /app/idp_connector/main.py

# Exponer puerto
EXPOSE 8003

# Comando de inicio
CMD ["python", "idp_connector/main.py"]
