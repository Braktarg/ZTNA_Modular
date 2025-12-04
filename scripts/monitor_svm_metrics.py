#!/usr/bin/env python3
"""
Script de Monitoreo de Métricas SVM
Rastrea accuracy, precision, recall, F1, falsos positivos/negativos
"""

import os
import sys
import json
import sqlite3
import numpy as np
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict
from pathlib import Path

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SVMMetricsMonitor:
    """Monitor de métricas para modelos SVM"""
    
    def __init__(self, db_path: str = 'data/metrics/svm_metrics.db'):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Inicializa base de datos para métricas"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Tabla de predicciones
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS svm_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    predicted_label TEXT,
                    actual_label TEXT,
                    confidence REAL,
                    is_correct INTEGER,
                    context TEXT
                )
            ''')
            
            # Tabla de métricas diarias
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    accuracy REAL,
                    precision REAL,
                    recall REAL,
                    f1_score REAL,
                    true_positives INTEGER,
                    true_negatives INTEGER,
                    false_positives INTEGER,
                    false_negatives INTEGER,
                    total_predictions INTEGER,
                    UNIQUE(date, model_name)
                )
            ''')
            
            # Tabla de alertas
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    message TEXT,
                    severity TEXT,
                    resolved INTEGER DEFAULT 0
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Base de datos de métricas inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def record_prediction(self, model_name: str, predicted: Any, actual: Any = None, 
                         confidence: float = 0.0, context: Dict = None):
        """Registra una predicción del modelo"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            is_correct = None
            if actual is not None:
                is_correct = 1 if str(predicted) == str(actual) else 0
            
            cursor.execute('''
                INSERT INTO svm_predictions 
                (timestamp, model_name, predicted_label, actual_label, confidence, is_correct, context)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now(timezone.utc).isoformat(),
                model_name,
                str(predicted),
                str(actual) if actual is not None else None,
                confidence,
                is_correct,
                json.dumps(context) if context else None
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error registrando predicción: {e}")
    
    def calculate_metrics(self, model_name: str, date: Optional[str] = None) -> Dict[str, Any]:
        """Calcula métricas para un modelo"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if date:
                cursor.execute('''
                    SELECT predicted_label, actual_label, is_correct
                    FROM svm_predictions
                    WHERE model_name = ? AND date(timestamp) = ? AND actual_label IS NOT NULL
                ''', (model_name, date))
            else:
                # Últimas 24 horas
                cursor.execute('''
                    SELECT predicted_label, actual_label, is_correct
                    FROM svm_predictions
                    WHERE model_name = ? 
                    AND timestamp > datetime('now', '-1 day')
                    AND actual_label IS NOT NULL
                ''', (model_name,))
            
            rows = cursor.fetchall()
            
            if not rows:
                return {
                    'accuracy': 0.0,
                    'precision': 0.0,
                    'recall': 0.0,
                    'f1_score': 0.0,
                    'total_predictions': 0,
                    'true_positives': 0,
                    'true_negatives': 0,
                    'false_positives': 0,
                    'false_negatives': 0
                }
            
            # Calcular métricas
            correct = sum(1 for _, _, is_correct in rows if is_correct == 1)
            total = len(rows)
            accuracy = correct / total if total > 0 else 0.0
            
            # Para clasificación binaria o multi-clase
            # Contar TP, TN, FP, FN
            tp = 0
            tn = 0
            fp = 0
            fn = 0
            
            for predicted, actual, is_correct in rows:
                if is_correct == 1:
                    if predicted != 'NONE' and predicted != '0' and predicted.lower() != 'no_attack':
                        tp += 1
                    else:
                        tn += 1
                else:
                    if predicted != 'NONE' and predicted != '0' and predicted.lower() != 'no_attack':
                        fp += 1
                    else:
                        fn += 1
            
            # Calcular precision, recall, F1
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            
            metrics = {
                'accuracy': accuracy,
                'precision': precision,
                'recall': recall,
                'f1_score': f1_score,
                'total_predictions': total,
                'true_positives': tp,
                'true_negatives': tn,
                'false_positives': fp,
                'false_negatives': fn
            }
            
            conn.close()
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculando métricas: {e}")
            return {}
    
    def save_daily_metrics(self, model_name: str, date: Optional[str] = None):
        """Guarda métricas diarias"""
        try:
            if not date:
                date = datetime.now(timezone.utc).date().isoformat()
            
            metrics = self.calculate_metrics(model_name, date)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO daily_metrics
                (date, model_name, accuracy, precision, recall, f1_score,
                 true_positives, true_negatives, false_positives, false_negatives, total_predictions)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                date, model_name,
                metrics['accuracy'],
                metrics['precision'],
                metrics['recall'],
                metrics['f1_score'],
                metrics['true_positives'],
                metrics['true_negatives'],
                metrics['false_positives'],
                metrics['false_negatives'],
                metrics['total_predictions']
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Métricas diarias guardadas para {model_name} - {date}")
            
        except Exception as e:
            logger.error(f"Error guardando métricas diarias: {e}")
    
    def check_alerts(self, model_name: str, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Verifica si hay alertas basadas en métricas"""
        alerts = []
        
        # Umbrales de alerta
        thresholds = {
            'accuracy_min': 0.85,
            'precision_min': 0.80,
            'recall_min': 0.80,
            'f1_min': 0.80,
            'false_positive_rate_max': 0.10,
            'false_negative_rate_max': 0.05
        }
        
        if metrics['total_predictions'] < 10:
            return alerts  # No hay suficientes datos
        
        # Calcular tasas
        fp_rate = metrics['false_positives'] / metrics['total_predictions'] if metrics['total_predictions'] > 0 else 0
        fn_rate = metrics['false_negatives'] / metrics['total_predictions'] if metrics['total_predictions'] > 0 else 0
        
        # Verificar umbrales
        if metrics['accuracy'] < thresholds['accuracy_min']:
            alerts.append({
                'type': 'LOW_ACCURACY',
                'severity': 'HIGH',
                'message': f"Accuracy bajo: {metrics['accuracy']:.2%} (mínimo: {thresholds['accuracy_min']:.2%})"
            })
        
        if metrics['precision'] < thresholds['precision_min']:
            alerts.append({
                'type': 'LOW_PRECISION',
                'severity': 'MEDIUM',
                'message': f"Precision bajo: {metrics['precision']:.2%} (mínimo: {thresholds['precision_min']:.2%})"
            })
        
        if metrics['recall'] < thresholds['recall_min']:
            alerts.append({
                'type': 'LOW_RECALL',
                'severity': 'HIGH',
                'message': f"Recall bajo: {metrics['recall']:.2%} (mínimo: {thresholds['recall_min']:.2%}) - Puede estar perdiendo ataques"
            })
        
        if fp_rate > thresholds['false_positive_rate_max']:
            alerts.append({
                'type': 'HIGH_FALSE_POSITIVES',
                'severity': 'MEDIUM',
                'message': f"Tasa de falsos positivos alta: {fp_rate:.2%} (máximo: {thresholds['false_positive_rate_max']:.2%})"
            })
        
        if fn_rate > thresholds['false_negative_rate_max']:
            alerts.append({
                'type': 'HIGH_FALSE_NEGATIVES',
                'severity': 'CRITICAL',
                'message': f"Tasa de falsos negativos alta: {fn_rate:.2%} (máximo: {thresholds['false_negative_rate_max']:.2%}) - Ataques no detectados"
            })
        
        return alerts
    
    def save_alert(self, model_name: str, alert: Dict[str, Any]):
        """Guarda una alerta"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO alerts (timestamp, model_name, alert_type, message, severity)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                datetime.now(timezone.utc).isoformat(),
                model_name,
                alert['type'],
                alert['message'],
                alert['severity']
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error guardando alerta: {e}")
    
    def get_report(self, model_name: str, days: int = 7) -> Dict[str, Any]:
        """Genera reporte de métricas"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Obtener métricas diarias
            cursor.execute('''
                SELECT date, accuracy, precision, recall, f1_score, 
                       false_positives, false_negatives, total_predictions
                FROM daily_metrics
                WHERE model_name = ? AND date >= date('now', '-' || ? || ' days')
                ORDER BY date DESC
            ''', (model_name, days))
            
            daily_metrics = []
            for row in cursor.fetchall():
                daily_metrics.append({
                    'date': row[0],
                    'accuracy': row[1],
                    'precision': row[2],
                    'recall': row[3],
                    'f1_score': row[4],
                    'false_positives': row[5],
                    'false_negatives': row[6],
                    'total_predictions': row[7]
                })
            
            # Métricas actuales (últimas 24h)
            current_metrics = self.calculate_metrics(model_name)
            
            # Alertas no resueltas
            cursor.execute('''
                SELECT alert_type, message, severity, timestamp
                FROM alerts
                WHERE model_name = ? AND resolved = 0
                ORDER BY timestamp DESC
                LIMIT 10
            ''', (model_name,))
            
            alerts = []
            for row in cursor.fetchall():
                alerts.append({
                    'type': row[0],
                    'message': row[1],
                    'severity': row[2],
                    'timestamp': row[3]
                })
            
            conn.close()
            
            return {
                'model_name': model_name,
                'current_metrics': current_metrics,
                'daily_metrics': daily_metrics,
                'alerts': alerts,
                'report_date': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generando reporte: {e}")
            return {}

def main():
    """Función principal de monitoreo"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Monitor de métricas SVM')
    parser.add_argument('--model', choices=['risk', 'attack', 'threat', 'all'], 
                       default='all', help='Modelo a monitorear')
    parser.add_argument('--save-daily', action='store_true', 
                       help='Guardar métricas diarias')
    parser.add_argument('--check-alerts', action='store_true',
                       help='Verificar alertas')
    parser.add_argument('--report', action='store_true',
                       help='Generar reporte')
    parser.add_argument('--days', type=int, default=7,
                       help='Días para el reporte')
    
    args = parser.parse_args()
    
    monitor = SVMMetricsMonitor()
    
    models = {
        'risk': 'SVMRiskClassifier',
        'attack': 'SVMAttackClassifier',
        'threat': 'SVMThreatClassifier'
    }
    
    if args.model == 'all':
        model_list = list(models.values())
    else:
        model_list = [models[args.model]]
    
    if args.save_daily:
        logger.info("Guardando métricas diarias...")
        for model_name in model_list:
            monitor.save_daily_metrics(model_name)
    
    if args.check_alerts:
        logger.info("Verificando alertas...")
        for model_name in model_list:
            metrics = monitor.calculate_metrics(model_name)
            alerts = monitor.check_alerts(model_name, metrics)
            
            if alerts:
                logger.warning(f"Alertas para {model_name}:")
                for alert in alerts:
                    logger.warning(f"  [{alert['severity']}] {alert['message']}")
                    monitor.save_alert(model_name, alert)
            else:
                logger.info(f"✓ {model_name}: Sin alertas")
    
    if args.report:
        logger.info("Generando reportes...")
        for model_name in model_list:
            report = monitor.get_report(model_name, args.days)
            
            print(f"\n{'='*60}")
            print(f"REPORTE: {report['model_name']}")
            print(f"{'='*60}")
            
            if report['current_metrics']['total_predictions'] > 0:
                cm = report['current_metrics']
                print(f"\nMétricas Actuales (últimas 24h):")
                print(f"  Accuracy:  {cm['accuracy']:.2%}")
                print(f"  Precision: {cm['precision']:.2%}")
                print(f"  Recall:    {cm['recall']:.2%}")
                print(f"  F1 Score:  {cm['f1_score']:.2%}")
                print(f"  Total:     {cm['total_predictions']} predicciones")
                print(f"  TP: {cm['true_positives']}, TN: {cm['true_negatives']}")
                print(f"  FP: {cm['false_positives']}, FN: {cm['false_negatives']}")
            else:
                print("\n⚠ No hay suficientes datos para métricas actuales")
            
            if report['alerts']:
                print(f"\n⚠ Alertas Activas ({len(report['alerts'])}):")
                for alert in report['alerts']:
                    print(f"  [{alert['severity']}] {alert['message']}")
            else:
                print("\n✓ Sin alertas activas")
            
            if report['daily_metrics']:
                print(f"\nMétricas Diarias (últimos {args.days} días):")
                for dm in report['daily_metrics'][:7]:  # Mostrar últimos 7
                    print(f"  {dm['date']}: Acc={dm['accuracy']:.2%}, "
                          f"Prec={dm['precision']:.2%}, Rec={dm['recall']:.2%}, "
                          f"F1={dm['f1_score']:.2%}")
    
    if not any([args.save_daily, args.check_alerts, args.report]):
        # Modo por defecto: mostrar reporte
        args.report = True
        main()

if __name__ == "__main__":
    main()


