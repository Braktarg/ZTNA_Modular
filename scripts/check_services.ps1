# Script PowerShell para verificar servicios ZTNA

Write-Host "Verificando servicios ZTNA..." -ForegroundColor Cyan
Write-Host "=" * 50

$services = @(
    @{Name="Policy Engine"; Port=8001; URL="http://localhost:8001/health"},
    @{Name="Risk Evaluator"; Port=8002; URL="http://localhost:8002/health"},
    @{Name="IdP Connector"; Port=8003; URL="http://localhost:8003/health"},
    @{Name="Audit Logger"; Port=8004; URL="http://localhost:8004/health"},
    @{Name="AI Intelligence Hub"; Port=8005; URL="http://localhost:8005/health"},
    @{Name="Edge Gateway"; Port=8080; URL="http://localhost:8080/health"}
)

foreach ($service in $services) {
    Write-Host "`n$($service.Name) (Puerto $($service.Port)):" -ForegroundColor Yellow
    
    # Verificar si el puerto está en uso
    $portInUse = Get-NetTCPConnection -LocalPort $service.Port -ErrorAction SilentlyContinue
    if ($portInUse) {
        Write-Host "  ✓ Puerto en uso" -ForegroundColor Green
        
        # Intentar hacer request HTTP
        try {
            $response = Invoke-WebRequest -Uri $service.URL -TimeoutSec 2 -ErrorAction Stop
            Write-Host "  ✓ Servicio responde (Status: $($response.StatusCode))" -ForegroundColor Green
        } catch {
            Write-Host "  ⚠ Puerto en uso pero servicio no responde HTTP" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  ✗ Puerto no está en uso" -ForegroundColor Red
    }
}

Write-Host "`n" + ("=" * 50)


