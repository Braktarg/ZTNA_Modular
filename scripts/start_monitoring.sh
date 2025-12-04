#!/bin/bash
# Script para iniciar Grafana y Prometheus

echo "🚀 Iniciando Grafana y Prometheus..."
docker-compose -f docker-compose.monitoring.yml up -d

echo "⏳ Esperando que los servicios estén listos..."
sleep 5

echo "✅ Servicios iniciados:"
echo "   - Grafana: http://localhost:3000 (admin/admin123)"
echo "   - Prometheus: http://localhost:9090"
echo ""
echo "📊 Verifica el estado con:"
echo "   docker ps | grep -E 'prometheus|grafana'"


