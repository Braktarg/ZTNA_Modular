# Guía de Despliegue del Sistema ZTNA Modular
## Versión: 1.0

## 📋 Tabla de Contenidos

1. [Requisitos Previos](#requisitos-previos)
2. [Instalación Local](#instalación-local)
3. [Despliegue con Docker](#despliegue-con-docker)
4. [Despliegue en Producción](#despliegue-en-producción)
5. [Configuración de Red](#configuración-de-red)
6. [Configuración de Seguridad](#configuración-de-seguridad)
7. [Monitoreo y Logging](#monitoreo-y-logging)
8. [Respaldo y Recuperación](#respaldo-y-recuperación)
9. [Escalabilidad](#escalabilidad)
10. [Troubleshooting](#troubleshooting)

---

## 🚀 Requisitos Previos

### Requisitos del Sistema
- **Sistema Operativo**: Linux (Ubuntu 20.04+), macOS 10.15+, Windows 10/11
- **Python**: 3.8 o superior
- **Memoria RAM**: Mínimo 4GB, Recomendado 8GB+
- **Almacenamiento**: Mínimo 10GB de espacio libre
- **Red**: Acceso a internet para descargar dependencias

### Software Requerido
- **Docker**: 20.10+ (para despliegue en contenedores)
- **Docker Compose**: 2.0+ (para orquestación)
- **Git**: Para clonar el repositorio
- **OpenSSL**: Para generar certificados SSL

### Requisitos de Red
- **Puertos**: 80, 443, 8080-8004
- **Firewall**: Configurado para permitir tráfico HTTP/HTTPS
- **DNS**: Resolución de nombres configurada
- **Proxy**: Configurado si es necesario

---

## 💻 Instalación Local

### 1. Clonar el Repositorio
```bash
git clone <repository-url>
cd ztna-modular
```

### 2. Configurar Entorno Virtual
```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
# o
venv\Scripts\activate     # Windows
```

### 3. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar Variables de Entorno
```bash
cp .env.example .env
# Editar .env con valores apropiados
```

### 5. Inicializar el Sistema
```bash
python scripts/init_system.py
```

### 6. Ejecutar Pruebas
```bash
python -m pytest tests/
```

---

## 🐳 Despliegue con Docker

### 1. Construir Imágenes
```bash
# Construir todas las imágenes
docker-compose build

# O construir individualmente
docker-compose build edge-gateway
docker-compose build policy-engine
docker-compose build risk-evaluator
docker-compose build idp-connector
docker-compose build audit-logger
```

### 2. Generar Certificados SSL
```bash
# Generar certificados autofirmados
chmod +x ssl/generate_certs.sh
./ssl/generate_certs.sh

# O para un dominio específico
./ssl/generate_certs.sh -d example.com -o ssl/
```

### 3. Iniciar Servicios
```bash
# Iniciar todos los servicios
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f

# Ver logs de un servicio específico
docker-compose logs -f edge-gateway
```

### 4. Verificar Estado
```bash
# Verificar estado de los servicios
docker-compose ps

# Verificar salud de los servicios
curl http://localhost:8080/health
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

---

## 🏭 Despliegue en Producción

### 1. Preparación del Entorno
```bash
# Crear directorio de producción
mkdir -p /opt/ztna
cd /opt/ztna

# Clonar repositorio
git clone <repository-url> .
git checkout production

# Configurar permisos
chown -R ztna:ztna /opt/ztna
chmod -R 755 /opt/ztna
```

### 2. Configuración de Producción
```bash
# Copiar configuración de producción
cp config/production.env .env

# Configurar variables críticas
export ZTNA_ENVIRONMENT=production
export ZTNA_SECRET_KEY=$(openssl rand -hex 32)
export ZTNA_DATABASE_URL=postgresql://user:pass@host:5432/ztna
```

### 3. Configuración de Base de Datos
```bash
# Instalar PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# Crear base de datos
sudo -u postgres createdb ztna
sudo -u postgres createuser ztna_user
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ztna TO ztna_user;"
```

### 4. Configuración de SSL
```bash
# Generar certificados de producción
./ssl/generate_certs.sh -d yourdomain.com -k 4096 -y 730

# O usar Let's Encrypt
sudo apt-get install certbot
sudo certbot certonly --standalone -d yourdomain.com
```

### 5. Configuración de Servicios del Sistema
```bash
# Crear usuario del sistema
sudo useradd -r -s /bin/false ztna

# Crear archivo de servicio systemd
sudo tee /etc/systemd/system/ztna.service << EOF
[Unit]
Description=ZTNA System
After=network.target postgresql.service

[Service]
Type=simple
User=ztna
Group=ztna
WorkingDirectory=/opt/ztna
ExecStart=/opt/ztna/venv/bin/python scripts/start_ztna.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Habilitar y iniciar servicio
sudo systemctl enable ztna
sudo systemctl start ztna
```

---

## 🌐 Configuración de Red

### 1. Configuración de Firewall
```bash
# Configurar UFW (Ubuntu)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8080/tcp
sudo ufw allow 8001:8004/tcp

# O configurar iptables
sudo iptables -A INPUT -p tcp --dport 80 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 8001:8004 -j ACCEPT
```

### 2. Configuración de Nginx
```bash
# Instalar Nginx
sudo apt-get install nginx

# Copiar configuración
sudo cp nginx/nginx.conf /etc/nginx/nginx.conf

# Verificar configuración
sudo nginx -t

# Reiniciar Nginx
sudo systemctl restart nginx
```

### 3. Configuración de DNS
```bash
# Agregar registros A
# A    ztna.yourdomain.com    YOUR_SERVER_IP

# Agregar registros CNAME
# CNAME www.ztna.yourdomain.com    ztna.yourdomain.com
```

---

## 🔒 Configuración de Seguridad

### 1. Configuración de Usuarios
```bash
# Crear usuarios del sistema
sudo useradd -m -s /bin/bash ztna_admin
sudo usermod -aG sudo ztna_admin

# Configurar SSH
sudo nano /etc/ssh/sshd_config
# Permitir solo autenticación por clave
# Permitir solo usuarios específicos
```

### 2. Configuración de Certificados
```bash
# Configurar renovación automática de Let's Encrypt
sudo crontab -e
# 0 12 * * * /usr/bin/certbot renew --quiet

# Verificar certificados
sudo certbot certificates
```

### 3. Configuración de Auditoría
```bash
# Habilitar auditoría del sistema
sudo apt-get install auditd
sudo systemctl enable auditd
sudo systemctl start auditd

# Configurar reglas de auditoría
sudo tee /etc/audit/rules.d/ztna.rules << EOF
-w /opt/ztna -p wa -k ztna_changes
-w /etc/ztna -p wa -k ztna_config
-w /var/log/ztna -p wa -k ztna_logs
EOF
```

---

## 📊 Monitoreo y Logging

### 1. Configuración de Logs
```bash
# Configurar rotación de logs
sudo tee /etc/logrotate.d/ztna << EOF
/opt/ztna/logs/*/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 ztna ztna
    postrotate
        systemctl reload ztna
    endscript
}
EOF
```

### 2. Configuración de Monitoreo
```bash
# Instalar herramientas de monitoreo
sudo apt-get install htop iotop nethogs

# Configurar monitoreo del sistema
sudo tee /etc/systemd/system/ztna-monitor.service << EOF
[Unit]
Description=ZTNA System Monitor
After=ztna.service

[Service]
Type=simple
User=ztna
Group=ztna
WorkingDirectory=/opt/ztna
ExecStart=/opt/ztna/venv/bin/python scripts/monitor_system.py --continuous
Restart=always

[Install]
WantedBy=multi-user.target
EOF
```

### 3. Configuración de Alertas
```bash
# Configurar envío de emails
sudo apt-get install postfix
sudo nano /etc/postfix/main.cf

# Configurar monit para alertas
sudo apt-get install monit
sudo tee /etc/monit/conf.d/ztna << EOF
check process ztna with pidfile /opt/ztna/ztna.pid
    start program = "/bin/systemctl start ztna"
    stop program = "/bin/systemctl stop ztna"
    if failed host 127.0.0.1 port 8080 then restart
    if 5 restarts within 5 cycles then timeout
EOF
```

---

## 💾 Respaldo y Recuperación

### 1. Configuración de Respaldo
```bash
# Crear script de respaldo
sudo tee /opt/ztna/scripts/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/ztna/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="ztna_backup_$DATE.tar.gz"

mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/$BACKUP_NAME \
    --exclude=venv \
    --exclude=*.pyc \
    --exclude=__pycache__ \
    --exclude=logs \
    --exclude=temp \
    /opt/ztna

# Limpiar respaldos antiguos (mantener últimos 30 días)
find $BACKUP_DIR -name "ztna_backup_*.tar.gz" -mtime +30 -delete

echo "Backup completado: $BACKUP_NAME"
EOF

chmod +x /opt/ztna/scripts/backup.sh
```

### 2. Configuración de Respaldo Automático
```bash
# Configurar cron para respaldos automáticos
sudo crontab -e
# 0 2 * * * /opt/ztna/scripts/backup.sh

# Configurar respaldo de base de datos
sudo tee /opt/ztna/scripts/db_backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/ztna/backups/db"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="ztna_db_$DATE.sql"

mkdir -p $BACKUP_DIR
pg_dump -U ztna_user -h localhost ztna > $BACKUP_DIR/$BACKUP_NAME

# Comprimir
gzip $BACKUP_DIR/$BACKUP_NAME

# Limpiar respaldos antiguos
find $BACKUP_DIR -name "ztna_db_*.sql.gz" -mtime +30 -delete

echo "Backup de BD completado: $BACKUP_NAME.gz"
EOF

chmod +x /opt/ztna/scripts/db_backup.sh
```

### 3. Procedimiento de Recuperación
```bash
# Recuperar desde respaldo
cd /opt/ztna
tar -xzf backups/ztna_backup_YYYYMMDD_HHMMSS.tar.gz

# Recuperar base de datos
psql -U ztna_user -h localhost ztna < backups/db/ztna_db_YYYYMMDD_HHMMSS.sql

# Reiniciar servicios
sudo systemctl restart ztna
sudo systemctl restart nginx
```

---

## 📈 Escalabilidad

### 1. Escalado Horizontal
```bash
# Configurar balanceador de carga
sudo apt-get install haproxy

# Configurar HAProxy
sudo tee /etc/haproxy/haproxy.cfg << EOF
global
    daemon
    maxconn 4096

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms

frontend ztna_frontend
    bind *:80
    bind *:443 ssl crt /etc/ssl/ztna/cert.pem
    redirect scheme https if !{ ssl_fc }
    default_backend ztna_backend

backend ztna_backend
    balance roundrobin
    server ztna1 127.0.0.1:8080 check
    server ztna2 127.0.0.1:8081 check
    server ztna3 127.0.0.1:8082 check
EOF
```

### 2. Escalado Vertical
```bash
# Configurar límites de recursos
sudo tee /etc/systemd/system/ztna.service << EOF
[Unit]
Description=ZTNA System
After=network.target

[Service]
Type=simple
User=ztna
Group=ztna
WorkingDirectory=/opt/ztna
ExecStart=/opt/ztna/venv/bin/python scripts/start_ztna.py
Restart=always
LimitNOFILE=65536
LimitNPROC=4096
MemoryMax=2G
CPUQuota=200%

[Install]
WantedBy=multi-user.target
EOF
```

### 3. Configuración de Clúster
```bash
# Configurar Redis para sesiones compartidas
sudo apt-get install redis-server

# Configurar Redis
sudo tee /etc/redis/redis.conf << EOF
bind 127.0.0.1
port 6379
maxmemory 256mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
EOF

# Habilitar Redis
sudo systemctl enable redis-server
sudo systemctl start redis-server
```

---

## 🔧 Troubleshooting

### 1. Problemas Comunes

#### Servicio no inicia
```bash
# Verificar logs
sudo journalctl -u ztna -f

# Verificar estado
sudo systemctl status ztna

# Verificar puertos
sudo netstat -tlnp | grep :8080
```

#### Problemas de conectividad
```bash
# Verificar firewall
sudo ufw status

# Verificar DNS
nslookup yourdomain.com

# Verificar certificados SSL
openssl s_client -connect yourdomain.com:443 -servername yourdomain.com
```

#### Problemas de base de datos
```bash
# Verificar conexión
psql -U ztna_user -h localhost -d ztna -c "SELECT version();"

# Verificar logs de PostgreSQL
sudo tail -f /var/log/postgresql/postgresql-*.log

# Verificar espacio en disco
df -h
```

### 2. Comandos de Diagnóstico
```bash
# Verificar estado del sistema
python scripts/monitor_system.py --single

# Verificar salud de servicios
curl -s http://localhost:8080/health | jq
curl -s http://localhost:8001/health | jq
curl -s http://localhost:8002/health | jq
curl -s http://localhost:8003/health | jq
curl -s http://localhost:8004/health | jq

# Verificar logs en tiempo real
tail -f logs/*/*.log

# Verificar uso de recursos
htop
iotop
nethogs
```

### 3. Recuperación de Emergencia
```bash
# Reiniciar todos los servicios
sudo systemctl restart ztna
sudo systemctl restart nginx
sudo systemctl restart postgresql

# Verificar estado
sudo systemctl status ztna nginx postgresql

# Si persisten problemas, reiniciar sistema
sudo reboot
```

---

## 📚 Recursos Adicionales

### Documentación
- [README.md](../README.md) - Documentación principal del proyecto
- [API Documentation](api_docs.md) - Documentación de la API
- [Security Guide](security_guide.md) - Guía de seguridad

### Soporte
- [Issues](https://github.com/your-repo/issues) - Reportar problemas
- [Wiki](https://github.com/your-repo/wiki) - Documentación adicional
- [Discussions](https://github.com/your-repo/discussions) - Foro de discusión

### Herramientas de Desarrollo
- [Development Guide](development_guide.md) - Guía para desarrolladores
- [Testing Guide](testing_guide.md) - Guía de pruebas
- [CI/CD Guide](ci_cd_guide.md) - Guía de integración continua

---

## 🎯 Conclusión

Esta guía proporciona una ruta completa para desplegar el sistema ZTNA modular en diferentes entornos. Recuerda:

1. **Siempre probar en un entorno de desarrollo antes de producción**
2. **Mantener respaldos regulares y verificar su integridad**
3. **Monitorear constantemente el sistema y configurar alertas**
4. **Mantener actualizado el sistema y aplicar parches de seguridad**
5. **Documentar cualquier cambio en la configuración**

Para obtener ayuda adicional o reportar problemas, consulta la sección de soporte o crea un issue en el repositorio del proyecto.
