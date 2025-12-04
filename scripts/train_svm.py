#!/usr/bin/env python3
"""
Script de entrenamiento para modelos SVM del sistema ZTNA
Genera datasets y entrena los clasificadores de machine learning
"""

import os
import sys
import numpy as np
import logging
from datetime import datetime, timezone

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def train_risk_model():
    """Entrena el modelo de clasificación de riesgo"""
    try:
        from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
        
        logger.info("Entrenando modelo de riesgo...")
        classifier = SVMRiskClassifier()
        
        # Generar datos de entrenamiento
        n_samples = 1000
        X_list = []
        y_list = []
        
        for i in range(n_samples):
            features = np.array([
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1)
            ])
            
            risk_score = np.mean(features[:5]) * 100
            
            if risk_score < 30:
                risk_level = 0
            elif risk_score < 60:
                risk_level = 1
            elif risk_score < 80:
                risk_level = 2
            else:
                risk_level = 3
            
            X_list.append(features)
            y_list.append(risk_level)
        
        X = np.array(X_list)
        y = np.array(y_list)
        
        results = classifier.train(X, y)
        logger.info(f"Modelo de riesgo entrenado - Accuracy: {results['accuracy']:.4f}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de riesgo: {e}")
        return False

def train_attack_model():
    """Entrena el modelo de detección de ataques"""
    try:
        from edge_gateway.svm_attack_classifier import SVMAttackClassifier
        
        logger.info("Entrenando modelo de detección de ataques...")
        classifier = SVMAttackClassifier()
        
        # Generar datos de entrenamiento
        n_samples = 2000
        X_text = []
        X_numeric_list = []
        y_list = []
        
        attack_patterns = [
            "<script>alert('XSS')</script>",
            "'; DROP TABLE users--",
            "UNION SELECT * FROM users",
            "../../etc/passwd",
            "javascript:alert(1)"
        ]
        
        normal_patterns = [
            "user=john&password=secret",
            "action=login&username=test",
            "GET /api/users HTTP/1.1"
        ]
        
        for i in range(n_samples):
            is_attack = np.random.random() > 0.5
            
            if is_attack:
                pattern = np.random.choice(attack_patterns)
                payload = pattern + " " + "A" * np.random.randint(10, 100)
            else:
                pattern = np.random.choice(normal_patterns)
                payload = pattern + " " + "B" * np.random.randint(10, 100)
            
            payload_len = len(payload)
            special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
            
            numeric_features = np.array([
                payload_len / 10000.0,
                np.random.uniform(0, 1),
                special_chars / max(payload_len, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1)
            ])
            
            X_text.append(payload)
            X_numeric_list.append(numeric_features)
            y_list.append(1 if is_attack else 0)
        
        X_numeric = np.array(X_numeric_list)
        y = np.array(y_list)
        
        results = classifier.train(X_text, X_numeric, y)
        logger.info(f"Modelo de ataque entrenado - Accuracy: {results['accuracy']:.4f}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de ataque: {e}")
        return False

def train_threat_model():
    """Entrena el modelo de clasificación de tipos de amenazas"""
    try:
        from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
        
        logger.info("Entrenando modelo de clasificación de amenazas...")
        classifier = SVMThreatClassifier()
        
        # Generar datos de entrenamiento
        n_samples = 1500
        X_list = []
        y_list = []
        
        threat_types = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
        
        for i in range(n_samples):
            threat_type = np.random.choice(threat_types)
            
            features = np.array([
                np.random.uniform(0, 0.02),
                np.random.uniform(0, 1),
                np.random.uniform(0, 0.3),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 1),
                np.random.uniform(0, 0.3),
                np.random.uniform(0, 0.5),
                np.random.uniform(0, 1)
            ])
            
            X_list.append(features)
            y_list.append(threat_type)
        
        X = np.array(X_list)
        
        results = classifier.train(X, y_list)
        logger.info(f"Modelo de amenazas entrenado - Accuracy: {results['accuracy']:.4f}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de amenazas: {e}")
        return False

def main():
    """Función principal"""
    logger.info("Iniciando entrenamiento de modelos SVM")
    logger.info(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    
    # Crear directorios necesarios
    os.makedirs('data/models', exist_ok=True)
    os.makedirs('data/models/anomaly_detectors', exist_ok=True)
    
    results = {
        'risk': train_risk_model(),
        'attack': train_attack_model(),
        'threat': train_threat_model()
    }
    
    logger.info("=" * 60)
    if all(results.values()):
        logger.info("Todos los modelos entrenados exitosamente")
    else:
        logger.warning("Algunos modelos no se pudieron entrenar")
        for model, success in results.items():
            status = "✓" if success else "✗"
            logger.info(f"{status} {model}")
    
    logger.info("=" * 60)
    logger.info("Para usar los modelos:")
    logger.info("  - Risk Evaluator: use_svm=True en config")
    logger.info("  - Edge Gateway: USE_SVM_ATTACK_DETECTION=true")
    logger.info("  - AI Hub: use_svm=True en constructor")

if __name__ == "__main__":
    main()

