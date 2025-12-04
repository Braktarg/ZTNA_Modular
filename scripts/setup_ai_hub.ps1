# Script de Configuración del AI Intelligence Hub
# Configura la API key de OpenAI como variable de entorno

Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "CONFIGURACIÓN DEL AI INTELLIGENCE HUB" -ForegroundColor Cyan
Write-Host "=" * 60
Write-Host ""

# Verificar si ya está configurada
$existingKey = [System.Environment]::GetEnvironmentVariable('OPENAI_API_KEY', 'User')

if ($existingKey) {
    Write-Host "⚠ API Key ya está configurada (oculta por seguridad)" -ForegroundColor Yellow
    $overwrite = Read-Host "¿Deseas sobrescribirla? (s/n)"
    if ($overwrite -ne 's' -and $overwrite -ne 'S') {
        Write-Host "Operación cancelada" -ForegroundColor Yellow
        exit 0
    }
}

Write-Host "Para obtener tu API Key:" -ForegroundColor White
Write-Host "  1. Visita: https://platform.openai.com/api-keys" -ForegroundColor Cyan
Write-Host "  2. Inicia sesión o crea una cuenta" -ForegroundColor Cyan
Write-Host "  3. Crea una nueva secret key" -ForegroundColor Cyan
Write-Host "  4. Copia la key (empieza con sk-proj- o sk-)" -ForegroundColor Cyan
Write-Host ""

$apiKey = Read-Host "Ingresa tu API Key de OpenAI" -AsSecureString

if ($apiKey.Length -eq 0) {
    Write-Host "❌ No se ingresó API Key" -ForegroundColor Red
    exit 1
}

# Convertir SecureString a String
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($apiKey)
$plainApiKey = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)

# Validar formato básico
if (-not $plainApiKey.StartsWith('sk-')) {
    Write-Host "⚠ Advertencia: La API Key debería empezar con 'sk-'" -ForegroundColor Yellow
    $continue = Read-Host "¿Continuar de todas formas? (s/n)"
    if ($continue -ne 's' -and $continue -ne 'S') {
        exit 1
    }
}

# Configurar variable de entorno permanente
try {
    [System.Environment]::SetEnvironmentVariable('OPENAI_API_KEY', $plainApiKey, 'User')
    Write-Host ""
    Write-Host "✅ API Key configurada exitosamente" -ForegroundColor Green
    Write-Host ""
    Write-Host "IMPORTANTE:" -ForegroundColor Yellow
    Write-Host "  - La variable se configuró para tu usuario" -ForegroundColor White
    Write-Host "  - Debes REINICIAR PowerShell para que tome efecto" -ForegroundColor White
    Write-Host "  - O ejecuta: `$env:OPENAI_API_KEY = 'TU_KEY'` para la sesión actual" -ForegroundColor White
    Write-Host ""
    Write-Host "Para verificar:" -ForegroundColor Cyan
    Write-Host "  echo `$env:OPENAI_API_KEY" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Para iniciar el servicio:" -ForegroundColor Cyan
    Write-Host "  python ai_intelligence_hub/main.py" -ForegroundColor Gray
    Write-Host ""
} catch {
    Write-Host "❌ Error configurando API Key: $_" -ForegroundColor Red
    exit 1
}


