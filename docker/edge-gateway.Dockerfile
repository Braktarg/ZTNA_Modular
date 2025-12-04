FROM python:3.11-slim

# Metadatos
LABEL maintainer="ZTNA Team"
LABEL description="Edge Gateway para sistema ZTNA modular"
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
COPY edge_gateway/ ./edge_gateway/

# Crear directorios necesarios
RUN mkdir -p /app/logs /app/data /app/policies

# Establecer permisos
RUN chmod +x /app/edge_gateway/main.py

# Exponer puerto
EXPOSE 8080

# Comando de inicio
CMD ["python", "edge_gateway/main.py"]
