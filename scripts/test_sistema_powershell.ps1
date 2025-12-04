# Script de Prueba del Sistema ZTNA para PowerShell
# Basado en AQUIIII.md

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "PRUEBA DEL SISTEMA ZTNA" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Verificar Servicios
Write-Host "1. Verificando servicios..." -ForegroundColor Yellow
$services = @(
    @{Name="Policy Engine"; Port=8001},
    @{Name="Risk Evaluator"; Port=8002},
    @{Name="IdP Connector"; Port=8003},
    @{Name="Audit Logger"; Port=8004},
    @{Name="Edge Gateway"; Port=8000}
)

foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)/health" -TimeoutSec 2 -ErrorAction Stop
        Write-Host "  ✅ $($service.Name) (puerto $($service.Port)): OK" -ForegroundColor Green
    } catch {
        Write-Host "  ❌ $($service.Name) (puerto $($service.Port)): No responde" -ForegroundColor Red
    }
}

Write-Host ""

# 2. Autenticación
Write-Host "2. Probando autenticación..." -ForegroundColor Yellow
try {
    $authBody = @{
        action = "authenticate"
        username = "admin"
        password = "admin123"
    } | ConvertTo-Json

    $authResponse = Invoke-RestMethod -Uri "http://localhost:8003/" -Method POST -ContentType "application/json" -Body $authBody
    
    if ($authResponse.success) {
        Write-Host "  ✅ Autenticación exitosa" -ForegroundColor Green
        Write-Host "  User ID: $($authResponse.user_id)" -ForegroundColor Gray
        Write-Host "  Session ID: $($authResponse.session_id)" -ForegroundColor Gray
        
        $script:JWT_TOKEN = $authResponse.jwt_token
        $script:REFRESH_TOKEN = $authResponse.refresh_token
        $script:SESSION_ID = $authResponse.session_id
        
        Write-Host "  ✅ Tokens guardados" -ForegroundColor Green
    } else {
        Write-Host "  ❌ Autenticación fallida" -ForegroundColor Red
    }
} catch {
    Write-Host "  ❌ Error en autenticación: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 3. Acceso a Recurso Protegido
if ($script:JWT_TOKEN) {
    Write-Host "3. Probando acceso a recurso protegido..." -ForegroundColor Yellow
    try {
        $headers = @{
            "Authorization" = "Bearer $script:JWT_TOKEN"
        }
        
        $protectedResponse = Invoke-RestMethod -Uri "http://localhost:8000/protected" -Method GET -Headers $headers -ErrorAction Stop
        Write-Host "  ✅ Acceso concedido" -ForegroundColor Green
        Write-Host "  Status: $($protectedResponse.status)" -ForegroundColor Gray
        Write-Host "  Risk Score: $($protectedResponse.risk_score)" -ForegroundColor Gray
    } catch {
        Write-Host "  ❌ Error accediendo a recurso: $($_.Exception.Message)" -ForegroundColor Red
        if ($_.Exception.Response.StatusCode -eq 401) {
            Write-Host "  💡 Token inválido o expirado" -ForegroundColor Yellow
        } elseif ($_.Exception.Response.StatusCode -eq 403) {
            Write-Host "  💡 Acceso denegado por políticas" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "3. ⚠️  Saltando prueba de acceso (no hay token)" -ForegroundColor Yellow
}

Write-Host ""

# 4. Refresh Token
if ($script:REFRESH_TOKEN) {
    Write-Host "4. Probando renovación de token..." -ForegroundColor Yellow
    try {
        $refreshBody = @{
            action = "refresh_token"
            refresh_token = $script:REFRESH_TOKEN
        } | ConvertTo-Json
        
        $refreshResponse = Invoke-RestMethod -Uri "http://localhost:8003/" -Method POST -ContentType "application/json" -Body $refreshBody
        
        if ($refreshResponse.success) {
            Write-Host "  ✅ Token renovado exitosamente" -ForegroundColor Green
            $script:JWT_TOKEN = $refreshResponse.jwt_token
        } else {
            Write-Host "  ❌ Renovación fallida" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ❌ Error renovando token: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "4. ⚠️  Saltando renovación (no hay refresh token)" -ForegroundColor Yellow
}

Write-Host ""

# 5. Verificar Sesión
if ($script:SESSION_ID) {
    Write-Host "5. Verificando sesión..." -ForegroundColor Yellow
    try {
        $sessionBody = @{
            action = "validate_session"
            session_id = $script:SESSION_ID
        } | ConvertTo-Json
        
        $sessionResponse = Invoke-RestMethod -Uri "http://localhost:8003/" -Method POST -ContentType "application/json" -Body $sessionBody
        
        if ($sessionResponse.valid) {
            Write-Host "  ✅ Sesión válida" -ForegroundColor Green
        } else {
            Write-Host "  ❌ Sesión inválida" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ❌ Error verificando sesión: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "5. ⚠️  Saltando verificación (no hay session ID)" -ForegroundColor Yellow
}

Write-Host ""

# 6. HTTPS (si está configurado)
Write-Host "6. Probando HTTPS..." -ForegroundColor Yellow
try {
    # Ignorar errores de certificado autofirmado
    [System.Net.ServicePointManager]::ServerCertificateValidationCallback = {$true}
    
    $httpsResponse = Invoke-RestMethod -Uri "https://localhost:8000/health" -ErrorAction Stop
    Write-Host "  ✅ HTTPS funciona en Edge Gateway" -ForegroundColor Green
} catch {
    Write-Host "  ⚠️  HTTPS no disponible o no configurado" -ForegroundColor Yellow
}

try {
    $httpsResponse = Invoke-RestMethod -Uri "https://localhost:8003/health" -ErrorAction Stop
    Write-Host "  ✅ HTTPS funciona en IdP Connector" -ForegroundColor Green
} catch {
    Write-Host "  ⚠️  HTTPS no disponible o no configurado" -ForegroundColor Yellow
}

Write-Host ""

# Resumen
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "RESUMEN" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✅ Pruebas completadas" -ForegroundColor Green
Write-Host ""
Write-Host "Variables disponibles:" -ForegroundColor Yellow
Write-Host "  JWT_TOKEN: $($script:JWT_TOKEN.Substring(0, [Math]::Min(50, $script:JWT_TOKEN.Length)))..." -ForegroundColor Gray
Write-Host "  REFRESH_TOKEN: $($script:REFRESH_TOKEN.Substring(0, [Math]::Min(50, $script:REFRESH_TOKEN.Length)))..." -ForegroundColor Gray
Write-Host "  SESSION_ID: $script:SESSION_ID" -ForegroundColor Gray
Write-Host ""
Write-Host "Para usar estas variables en otras sesiones:" -ForegroundColor Yellow
Write-Host "  `$env:JWT_TOKEN = '$script:JWT_TOKEN'" -ForegroundColor Gray
Write-Host "  `$env:REFRESH_TOKEN = '$script:REFRESH_TOKEN'" -ForegroundColor Gray
Write-Host "  `$env:SESSION_ID = '$script:SESSION_ID'" -ForegroundColor Gray

