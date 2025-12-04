#!/usr/bin/env python3
"""
Dashboard Web - Panel de Visualización de Accesos y Alertas
Visualización en tiempo real de riesgos, accesos, sesiones y alertas
"""

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from urllib.parse import urlparse, parse_qs

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DashboardDataCollector:
    """Recolector de datos para el dashboard"""
    
    def __init__(self):
        self.services = {
            'policy_engine': 'http://localhost:8001',
            'risk_evaluator': 'http://localhost:8002',
            'idp_connector': 'http://localhost:8003',
            'audit_logger': 'http://localhost:8004',
            'edge_gateway': 'http://localhost:8080'
        }
        self.cache = {}
        self.cache_ttl = 5  # 5 segundos
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas del sistema"""
        try:
            metrics = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'services': {},
                'total_requests': 0,
                'active_sessions': 0,
                'high_risk_alerts': 0,
                'system_health': 'HEALTHY'
            }
            
            # Verificar salud de servicios (con timeout más corto)
            for service_name, url in self.services.items():
                try:
                    response = requests.get(f"{url}/health", timeout=1)
                    metrics['services'][service_name] = {
                        'status': 'UP' if response.status_code == 200 else 'DOWN',
                        'response_time': response.elapsed.total_seconds()
                    }
                except:
                    metrics['services'][service_name] = {'status': 'DOWN'}
                    metrics['system_health'] = 'DEGRADED'
            
            # Obtener métricas de Risk Evaluator (con timeout más corto)
            try:
                response = requests.get("http://localhost:8002/stats", timeout=1)
                if response.status_code == 200:
                    data = response.json()
                    stats = data.get('statistics', {})
                    metrics['high_risk_alerts'] = stats.get('pending_alerts', 0)
            except:
                pass
            
            # Obtener sesiones activas de IdP (con timeout más corto)
            try:
                response = requests.get("http://localhost:8003/sessions", timeout=1)
                if response.status_code == 200:
                    data = response.json()
                    metrics['active_sessions'] = len(data.get('sessions', []))
            except:
                pass
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error obteniendo métricas: {e}")
            return {'error': str(e)}
    
    def get_recent_accesses(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Obtiene accesos recientes"""
        try:
            # Obtener desde Audit Logger usando /search (con timeout más corto)
            response = requests.get(f"http://localhost:8004/search?limit={limit}", timeout=1)
            if response.status_code == 200:
                data = response.json()
                return data.get('events', [])
            return []
        except:
            return []
    
    def get_risk_distribution(self) -> Dict[str, Any]:
        """Obtiene distribución de riesgo"""
        try:
            # Obtener desde Risk Evaluator usando /stats (con timeout más corto)
            response = requests.get("http://localhost:8002/stats", timeout=1)
            if response.status_code == 200:
                data = response.json()
                stats = data.get('statistics', {})
                risk_dist = stats.get('risk_level_distribution', {})
                return {
                    'low': risk_dist.get('LOW', 0),
                    'medium': risk_dist.get('MEDIUM', 0),
                    'high': risk_dist.get('HIGH', 0),
                    'critical': risk_dist.get('CRITICAL', 0)
                }
            return {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        except:
            return {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    
    def get_alerts(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Obtiene alertas recientes"""
        try:
            # Obtener desde Audit Logger eventos de alto riesgo (con timeout más corto)
            response = requests.get(f"http://localhost:8004/search?severity=HIGH&limit={limit}", timeout=1)
            if response.status_code == 200:
                data = response.json()
                events = data.get('events', [])
                # Convertir eventos a formato de alertas
                alerts = []
                for event in events:
                    if event.get('severity') in ['HIGH', 'CRITICAL']:
                        alerts.append({
                            'type': event.get('event_type', 'ALERT'),
                            'message': event.get('description', 'Alerta de alto riesgo'),
                            'timestamp': event.get('timestamp', ''),
                            'severity': event.get('severity', 'HIGH')
                        })
                return alerts
            return []
        except:
            return []


class DashboardHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el Dashboard"""
    
    collector = DashboardDataCollector()
    
    def do_GET(self):
        """Maneja requests GET"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == "/" or path == "/index.html":
            self._serve_dashboard()
        elif path == "/api/metrics":
            self._handle_metrics()
        elif path == "/api/accesses":
            self._handle_accesses()
        elif path == "/api/risk":
            self._handle_risk()
        elif path == "/api/alerts":
            self._handle_alerts()
        elif path == "/health":
            self._handle_health()
        else:
            self.send_error(404, "Not Found")
    
    def _serve_dashboard(self):
        """Sirve el dashboard HTML"""
        html_content = self._generate_dashboard_html()
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-XSS-Protection', '1; mode=block')
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))
    
    def _generate_dashboard_html(self) -> str:
        """Genera el HTML del dashboard"""
        return """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ZTNA Dashboard - Panel de Monitoreo</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        .header {
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header h1 {
            color: #667eea;
            margin-bottom: 10px;
        }
        .status-badge {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: bold;
        }
        .status-healthy { background: #10b981; color: white; }
        .status-degraded { background: #f59e0b; color: white; }
        .status-down { background: #ef4444; color: white; }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .metric-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .metric-card h3 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 14px;
            text-transform: uppercase;
        }
        .metric-value {
            font-size: 36px;
            font-weight: bold;
            color: #333;
        }
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .chart-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .chart-card h3 {
            color: #667eea;
            margin-bottom: 15px;
        }
        .alerts-section {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .alerts-section h3 {
            color: #667eea;
            margin-bottom: 15px;
        }
        .alert-item {
            padding: 10px;
            margin-bottom: 10px;
            border-left: 4px solid #ef4444;
            background: #fef2f2;
            border-radius: 4px;
        }
        .alert-item.medium {
            border-left-color: #f59e0b;
            background: #fffbeb;
        }
        .alert-item.low {
            border-left-color: #10b981;
            background: #f0fdf4;
        }
        .access-item {
            padding: 10px;
            margin-bottom: 5px;
            background: #f9fafb;
            border-radius: 4px;
            font-size: 12px;
        }
        .refresh-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            margin-top: 10px;
        }
        .refresh-btn:hover {
            background: #5568d3;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🛡️ ZTNA Dashboard - Panel de Monitoreo</h1>
            <p>Sistema de Control de Acceso Basado en Confianza Cero</p>
            <span id="system-status" class="status-badge status-healthy">Cargando...</span>
            <span id="last-update" style="margin-left: 10px; color: #666;">Última actualización: -</span>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <h3>Sesiones Activas</h3>
                <div class="metric-value" id="active-sessions">-</div>
            </div>
            <div class="metric-card">
                <h3>Alertas de Alto Riesgo</h3>
                <div class="metric-value" id="high-risk-alerts">-</div>
            </div>
            <div class="metric-card">
                <h3>Total de Accesos (24h)</h3>
                <div class="metric-value" id="total-accesses">-</div>
            </div>
            <div class="metric-card">
                <h3>Estado del Sistema</h3>
                <div class="metric-value" id="system-health" style="font-size: 24px;">-</div>
            </div>
        </div>
        
        <div class="charts-grid">
            <div class="chart-card">
                <h3>Distribución de Riesgo</h3>
                <canvas id="riskChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>Accesos por Hora (Últimas 24h)</h3>
                <canvas id="accessChart"></canvas>
            </div>
        </div>
        
        <div class="alerts-section">
            <h3>🚨 Alertas Recientes</h3>
            <div id="alerts-container"></div>
            <button class="refresh-btn" onclick="loadData()">🔄 Actualizar</button>
        </div>
        
        <div class="alerts-section" style="margin-top: 20px;">
            <h3>📊 Accesos Recientes</h3>
            <div id="accesses-container"></div>
        </div>
    </div>
    
    <script>
        let riskChart, accessChart;
        
        function initCharts() {
            // Gráfico de distribución de riesgo
            const riskCtx = document.getElementById('riskChart').getContext('2d');
            riskChart = new Chart(riskCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Bajo', 'Medio', 'Alto', 'Crítico'],
                    datasets: [{
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#10b981', '#f59e0b', '#ef4444', '#991b1b']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true
                }
            });
            
            // Gráfico de accesos por hora
            const accessCtx = document.getElementById('accessChart').getContext('2d');
            accessChart = new Chart(accessCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Accesos',
                        data: [],
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    scales: {
                        y: { beginAtZero: true }
                    }
                }
            });
        }
        
        async function loadData() {
            try {
                // Cargar métricas
                const metricsRes = await fetch('/api/metrics');
                const metrics = await metricsRes.json();
                
                document.getElementById('active-sessions').textContent = metrics.active_sessions || 0;
                document.getElementById('high-risk-alerts').textContent = metrics.high_risk_alerts || 0;
                document.getElementById('total-accesses').textContent = metrics.total_accesses || 0;
                
                const healthStatus = metrics.system_health || 'UNKNOWN';
                const statusEl = document.getElementById('system-status');
                statusEl.textContent = healthStatus;
                statusEl.className = 'status-badge status-' + healthStatus.toLowerCase();
                
                document.getElementById('system-health').textContent = healthStatus;
                document.getElementById('last-update').textContent = 
                    'Última actualización: ' + new Date().toLocaleTimeString();
                
                // Cargar distribución de riesgo
                const riskRes = await fetch('/api/risk');
                const risk = await riskRes.json();
                
                riskChart.data.datasets[0].data = [
                    risk.low || 0,
                    risk.medium || 0,
                    risk.high || 0,
                    risk.critical || 0
                ];
                riskChart.update();
                
                // Cargar alertas
                const alertsRes = await fetch('/api/alerts');
                const alerts = await alertsRes.json();
                
                const alertsContainer = document.getElementById('alerts-container');
                alertsContainer.innerHTML = '';
                
                if (alerts.length === 0) {
                    alertsContainer.innerHTML = '<p style="color: #666;">No hay alertas recientes</p>';
                } else {
                    alerts.forEach(alert => {
                        const alertEl = document.createElement('div');
                        alertEl.className = 'alert-item ' + (alert.severity || 'high').toLowerCase();
                        alertEl.innerHTML = `
                            <strong>${alert.type || 'Alerta'}</strong><br>
                            ${alert.message || ''}<br>
                            <small>${alert.timestamp || ''}</small>
                        `;
                        alertsContainer.appendChild(alertEl);
                    });
                }
                
                // Cargar accesos recientes
                const accessesRes = await fetch('/api/accesses');
                const accesses = await accessesRes.json();
                
                const accessesContainer = document.getElementById('accesses-container');
                accessesContainer.innerHTML = '';
                
                if (accesses.length === 0) {
                    accessesContainer.innerHTML = '<p style="color: #666;">No hay accesos recientes</p>';
                } else {
                    accesses.slice(0, 10).forEach(access => {
                        const accessEl = document.createElement('div');
                        accessEl.className = 'access-item';
                        accessEl.innerHTML = `
                            <strong>${access.user_id || 'Unknown'}</strong> → 
                            ${access.resource || 'N/A'} | 
                            Riesgo: ${access.risk_score || 0} | 
                            ${access.timestamp || ''}
                        `;
                        accessesContainer.appendChild(accessEl);
                    });
                }
                
            } catch (error) {
                console.error('Error cargando datos:', error);
            }
        }
        
        // Inicializar
        initCharts();
        loadData();
        setInterval(loadData, 10000); // Actualizar cada 10 segundos
    </script>
</body>
</html>"""
    
    def _handle_metrics(self):
        """Maneja request de métricas"""
        metrics = self.collector.get_system_metrics()
        metrics['total_accesses'] = len(self.collector.get_recent_accesses(1000))
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(json.dumps(metrics).encode())
    
    def _handle_accesses(self):
        """Maneja request de accesos"""
        accesses = self.collector.get_recent_accesses(50)
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(json.dumps(accesses).encode())
    
    def _handle_risk(self):
        """Maneja request de distribución de riesgo"""
        risk = self.collector.get_risk_distribution()
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(json.dumps(risk).encode())
    
    def _handle_alerts(self):
        """Maneja request de alertas"""
        alerts = self.collector.get_alerts(20)
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(json.dumps(alerts).encode())
    
    def _handle_health(self):
        """Maneja health check"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = {
            'status': 'healthy',
            'service': 'Dashboard',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        """Override para logging personalizado"""
        logger.info(f"{self.address_string()} - {format % args}")


def main():
    """Función principal"""
    host = '0.0.0.0'
    port = 8007
    
    logger.info("=" * 60)
    logger.info("ZTNA Dashboard - Panel de Visualización Web")
    logger.info("=" * 60)
    logger.info(f"Iniciando servidor en {host}:{port}")
    
    server = HTTPServer((host, port), DashboardHandler)
    
    logger.info(f"✅ Dashboard iniciado en http://{host}:{port}")
    logger.info("Accede al dashboard en: http://localhost:8007")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("\n🛑 Deteniendo Dashboard...")
        server.shutdown()
        logger.info("✅ Dashboard detenido")


if __name__ == "__main__":
    main()

