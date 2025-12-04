# Script PowerShell para configurar SSL/TLS en el sistema ZTNA
# Genera certificados y configura variables de entorno

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "CONFIGURACIÓN SSL/TLS PARA SISTEMA ZTNA" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

# Verificar OpenSSL
Write-Host "Verificando OpenSSL..." -ForegroundColor Yellow
try {
    $opensslVersion = & openssl version 2>&1
    Write-Host "✅ OpenSSL encontrado: $opensslVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ OpenSSL no encontrado" -ForegroundColor Red
    Write-Host "   Instala OpenSSL desde: https://slproweb.com/products/Win32OpenSSL.html" -ForegroundColor Yellow
    Write-Host "   O usa Git Bash que incluye OpenSSL" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Crear directorio de certificados
$certDir = "ssl\certs"
if (-not (Test-Path $certDir)) {
    New-Item -ItemType Directory -Path $certDir -Force | Out-Null
}
Write-Host "📁 Directorio de certificados: $(Resolve-Path $certDir)" -ForegroundColor Cyan
Write-Host ""

# Función para generar certificado
function Generate-Certificate {
    param(
        [string]$Domain,
        [string]$CertDir,
        [int]$KeySize = 4096,
        [int]$Days = 365
    )
    
    $certPath = Join-Path $CertDir "$Domain.crt"
    $keyPath = Join-Path $CertDir "$Domain.key"
    $configPath = Join-Path $CertDir "$Domain.conf"
    
    if ((Test-Path $certPath) -and (Test-Path $keyPath)) {
        Write-Host "⚠️  Certificado para $Domain ya existe" -ForegroundColor Yellow
        $overwrite = Read-Host "¿Sobrescribir? (s/N)"
        if ($overwrite -ne "s") {
            return $true
        }
    }
    
    Write-Host "🔐 Generando certificado para $Domain..." -ForegroundColor Cyan
    
    # Crear configuración OpenSSL
    $configContent = @"
[req]
default_bits = $KeySize
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req
x509_extensions = v3_req

[dn]
C = CL
ST = Santiago
L = Santiago
O = ZTNA System
OU = IT Security
CN = $Domain
emailAddress = admin@$Domain

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = $Domain
DNS.2 = *.$Domain
DNS.3 = localhost
DNS.4 = *.localhost
IP.1 = 127.0.0.1
IP.2 = ::1
"@
    
    Set-Content -Path $configPath -Value $configContent
    
    # Generar clave privada
    try {
        & openssl genrsa -out $keyPath $KeySize 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "   ✅ Clave privada generada" -ForegroundColor Green
        } else {
            Write-Host "   ❌ Error generando clave" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host "   ❌ Error generando clave: $_" -ForegroundColor Red
        return $false
    }
    
    # Generar certificado
    try {
        & openssl req -new -x509 -key $keyPath -out $certPath -days $Days -config $configPath 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "   ✅ Certificado generado" -ForegroundColor Green
            return $true
        } else {
            Write-Host "   ❌ Error generando certificado" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host "   ❌ Error generando certificado: $_" -ForegroundColor Red
        return $false
    }
}

# Generar certificados para servicios principales
$services = @(
    @{Domain = "edge-gateway"; Name = "Edge Gateway"},
    @{Domain = "idp-connector"; Name = "IdP Connector"}
)

Write-Host "Generando certificados para servicios principales..." -ForegroundColor Cyan
Write-Host ""

$successCount = 0
foreach ($service in $services) {
    if (Generate-Certificate -Domain $service.Domain -CertDir $certDir) {
        $successCount++
    }
    Write-Host ""
}

if ($successCount -eq $services.Count) {
    Write-Host "==============================================================================" -ForegroundColor Green
    Write-Host "✅ $successCount/$($services.Count) certificados generados exitosamente" -ForegroundColor Green
    Write-Host "==============================================================================" -ForegroundColor Green
    Write-Host ""
    
    # Actualizar archivo .env
    Write-Host "Actualizando archivo .env..." -ForegroundColor Yellow
    $envFile = ".env"
    $sslDir = (Resolve-Path $certDir).Path
    
    $envVars = @{
        "EDGE_GATEWAY_SSL_ENABLED" = "true"
        "EDGE_GATEWAY_SSL_CERT" = "$sslDir\edge-gateway.crt"
        "EDGE_GATEWAY_SSL_KEY" = "$sslDir\edge-gateway.key"
        "EDGE_GATEWAY_PORT" = "8000"
        "IDP_CONNECTOR_SSL_ENABLED" = "true"
        "IDP_CONNECTOR_SSL_CERT" = "$sslDir\idp-connector.crt"
        "IDP_CONNECTOR_SSL_KEY" = "$sslDir\idp-connector.key"
        "FORCE_HTTPS" = "true"
    }
    
    # Leer .env existente o crear nuevo
    if (Test-Path $envFile) {
        $envContent = Get-Content $envFile
        $newContent = @()
        foreach ($line in $envContent) {
            $updated = $false
            foreach ($key in $envVars.Keys) {
                if ($line -match "^$key=") {
                    $newContent += "$key=$($envVars[$key])"
                    $updated = $true
                    break
                }
            }
            if (-not $updated) {
                $newContent += $line
            }
        }
        # Agregar variables nuevas
        foreach ($key in $envVars.Keys) {
            $exists = $false
            foreach ($line in $newContent) {
                if ($line -match "^$key=") {
                    $exists = $true
                    break
                }
            }
            if (-not $exists) {
                $newContent += "$key=$($envVars[$key])"
            }
        }
        Set-Content -Path $envFile -Value $newContent
    } else {
        # Crear nuevo .env
        $newContent = @()
        foreach ($key in $envVars.Keys) {
            $newContent += "$key=$($envVars[$key])"
        }
        Set-Content -Path $envFile -Value $newContent
    }
    
    Write-Host "✅ Archivo .env actualizado con configuración SSL" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "📋 PRÓXIMOS PASOS:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "1. Verificar que los certificados se generaron correctamente:" -ForegroundColor White
    Write-Host "   - $sslDir\edge-gateway.crt" -ForegroundColor Gray
    Write-Host "   - $sslDir\edge-gateway.key" -ForegroundColor Gray
    Write-Host "   - $sslDir\idp-connector.crt" -ForegroundColor Gray
    Write-Host "   - $sslDir\idp-connector.key" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. El archivo .env ha sido actualizado con la configuración SSL" -ForegroundColor White
    Write-Host ""
    Write-Host "3. Para habilitar HTTPS, reinicia los servicios:" -ForegroundColor White
    Write-Host "   docker-compose restart edge-gateway idp-connector" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "4. Verificar que HTTPS funciona:" -ForegroundColor White
    Write-Host "   curl -k https://localhost:8000/health" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "⚠️  NOTA: Estos son certificados autofirmados para desarrollo." -ForegroundColor Yellow
    Write-Host "   Para producción, usar certificados de Let's Encrypt o CA confiable." -ForegroundColor Yellow
    Write-Host ""
} else {
    Write-Host "❌ Error generando algunos certificados" -ForegroundColor Red
    exit 1
}

