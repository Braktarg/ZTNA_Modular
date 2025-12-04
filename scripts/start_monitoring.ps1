# Script PowerShell para iniciar Grafana y Prometheus

Write-Host "🚀 Iniciando Grafana y Prometheus..." -ForegroundColor Green

docker-compose -f docker-compose.monitoring.yml up -d

Write-Host "⏳ Esperando que los servicios estén listos..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host "✅ Servicios iniciados:" -ForegroundColor Green
Write-Host "   - Grafana: http://localhost:3000 (admin/admin123)" -ForegroundColor Cyan
Write-Host "   - Prometheus: http://localhost:9090" -ForegroundColor Cyan
Write-Host ""
Write-Host "📊 Verifica el estado con:" -ForegroundColor Yellow
Write-Host "   docker ps | Select-String 'prometheus|grafana'" -ForegroundColor White


