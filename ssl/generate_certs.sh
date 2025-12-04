#!/bin/bash
# Script para generar certificados SSL autofirmados para el sistema ZTNA
# Versión: 1.0

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Función para imprimir mensajes con colores
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Función para mostrar ayuda
show_help() {
    echo "Uso: $0 [OPCIONES]"
    echo ""
    echo "Opciones:"
    echo "  -h, --help          Mostrar esta ayuda"
    echo "  -d, --domain DOMAIN Especificar dominio (default: localhost)"
    echo "  -o, --output DIR    Directorio de salida (default: ./ssl)"
    echo "  -k, --key-size SIZE Tamaño de clave RSA (default: 2048)"
    echo "  -y, --days DAYS     Días de validez (default: 365)"
    echo "  -f, --force         Sobrescribir certificados existentes"
    echo ""
    echo "Ejemplos:"
    echo "  $0                                    # Generar para localhost"
    echo "  $0 -d example.com                    # Generar para dominio específico"
    echo "  $0 -d example.com -o /etc/ssl/ztna   # Directorio personalizado"
    echo "  $0 -d example.com -k 4096 -y 730     # Clave 4096 bits, válido 2 años"
}

# Variables por defecto
DOMAIN="localhost"
OUTPUT_DIR="./ssl"
KEY_SIZE=2048
VALIDITY_DAYS=365
FORCE_OVERWRITE=false

# Parsear argumentos de línea de comandos
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -d|--domain)
            DOMAIN="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        -k|--key-size)
            KEY_SIZE="$2"
            shift 2
            ;;
        -y|--days)
            VALIDITY_DAYS="$2"
            shift 2
            ;;
        -f|--force)
            FORCE_OVERWRITE=true
            shift
            ;;
        *)
            print_error "Opción desconocida: $1"
            show_help
            exit 1
            ;;
    esac
done

# Validar parámetros
if [[ ! "$KEY_SIZE" =~ ^(1024|2048|4096)$ ]]; then
    print_error "Tamaño de clave inválido. Debe ser 1024, 2048 o 4096."
    exit 1
fi

if [[ ! "$VALIDITY_DAYS" =~ ^[0-9]+$ ]] || [ "$VALIDITY_DAYS" -lt 1 ]; then
    print_error "Días de validez inválidos. Debe ser un número positivo."
    exit 1
fi

# Crear directorio de salida si no existe
if [ ! -d "$OUTPUT_DIR" ]; then
    print_status "Creando directorio de salida: $OUTPUT_DIR"
    mkdir -p "$OUTPUT_DIR"
fi

# Verificar si los certificados ya existen
CERT_FILE="$OUTPUT_DIR/cert.pem"
KEY_FILE="$OUTPUT_DIR/key.pem"
CSR_FILE="$OUTPUT_DIR/cert.csr"
CONFIG_FILE="$OUTPUT_DIR/openssl.conf"

if [ -f "$CERT_FILE" ] && [ -f "$KEY_FILE" ] && [ "$FORCE_OVERWRITE" != true ]; then
    print_warning "Los certificados ya existen en $OUTPUT_DIR"
    echo "Use -f para sobrescribir o especifique un directorio diferente con -o"
    exit 1
fi

# Crear archivo de configuración OpenSSL
print_status "Creando configuración OpenSSL..."
cat > "$CONFIG_FILE" << EOF
[req]
default_bits = $KEY_SIZE
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req
x509_extensions = v3_req

[dn]
C = ES
ST = Madrid
L = Madrid
O = ZTNA System
OU = IT Security
CN = $DOMAIN
emailAddress = admin@$DOMAIN

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = $DOMAIN
DNS.2 = *.$DOMAIN
DNS.3 = localhost
IP.1 = 127.0.0.1
IP.2 = ::1
EOF

print_success "Configuración OpenSSL creada: $CONFIG_FILE"

# Generar clave privada
print_status "Generando clave privada RSA de $KEY_SIZE bits..."
openssl genrsa -out "$KEY_FILE" "$KEY_SIZE"
print_success "Clave privada generada: $KEY_FILE"

# Generar certificado autofirmado
print_status "Generando certificado autofirmado válido por $VALIDITY_DAYS días..."
openssl req -new -x509 -key "$KEY_FILE" -out "$CERT_FILE" -days "$VALIDITY_DAYS" -config "$CONFIG_FILE"
print_success "Certificado autofirmado generado: $CERT_FILE"

# Generar CSR (Certificate Signing Request) para uso futuro
print_status "Generando CSR para firma futura..."
openssl req -new -key "$KEY_FILE" -out "$CSR_FILE" -config "$CONFIG_FILE"
print_success "CSR generado: $CSR_FILE"

# Verificar certificado
print_status "Verificando certificado generado..."
openssl x509 -in "$CERT_FILE" -text -noout | head -20

# Mostrar información del certificado
print_status "Información del certificado:"
echo "  Dominio: $DOMAIN"
echo "  Tamaño de clave: $KEY_SIZE bits"
echo "  Válido hasta: $(openssl x509 -in "$CERT_FILE" -noout -enddate | cut -d= -f2)"
echo "  Archivos generados:"
echo "    - Certificado: $CERT_FILE"
echo "    - Clave privada: $KEY_FILE"
echo "    - CSR: $CSR_FILE"
echo "    - Configuración: $CONFIG_FILE"

# Configurar permisos
print_status "Configurando permisos de seguridad..."
chmod 600 "$KEY_FILE"
chmod 644 "$CERT_FILE"
chmod 644 "$CSR_FILE"
chmod 644 "$CONFIG_FILE"
print_success "Permisos configurados correctamente"

# Crear archivo de información
INFO_FILE="$OUTPUT_DIR/cert_info.txt"
cat > "$INFO_FILE" << EOF
Información del Certificado SSL ZTNA
====================================

Fecha de generación: $(date)
Dominio: $DOMAIN
Tamaño de clave: $KEY_SIZE bits
Válido por: $VALIDITY_DAYS días

Archivos generados:
- cert.pem: Certificado público
- key.pem: Clave privada
- cert.csr: Certificate Signing Request
- openssl.conf: Configuración OpenSSL

Para usar con Nginx:
ssl_certificate /path/to/ssl/cert.pem;
ssl_certificate_key /path/to/ssl/key.pem;

Para usar con Docker:
- Montar el directorio ssl como volumen
- Referenciar en nginx.conf

IMPORTANTE:
- Este es un certificado autofirmado
- Solo para desarrollo/pruebas
- Para producción, usar certificados de CA confiable
- Mantener la clave privada segura
EOF

print_success "Información del certificado guardada en: $INFO_FILE"

# Verificar que todos los archivos existen
print_status "Verificando archivos generados..."
for file in "$CERT_FILE" "$KEY_FILE" "$CSR_FILE" "$CONFIG_FILE" "$INFO_FILE"; do
    if [ -f "$file" ]; then
        print_success "✓ $file"
    else
        print_error "✗ $file - NO ENCONTRADO"
        exit 1
    fi
done

print_success "🎉 Certificados SSL generados exitosamente!"
echo ""
echo "Para usar con el sistema ZTNA:"
echo "1. Copiar los archivos a tu directorio de configuración"
echo "2. Actualizar nginx.conf con las rutas correctas"
echo "3. Reiniciar Nginx: docker-compose restart nginx"
echo ""
echo "Para verificar la instalación:"
echo "  openssl x509 -in $CERT_FILE -text -noout"
echo ""
echo "Documentación completa en: $INFO_FILE"
