#!/usr/bin/env python3
"""
Script de entrenamiento para todos los modelos SVM
Genera datasets sintéticos y entrena los modelos
"""

import sys
import os
import numpy as np
import logging
from typing import List, Dict, Any
from datetime import datetime, timezone

# Agregar paths al sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
from risk_evaluator.svm_anomaly_detector import SVMAnomalyDetector
from edge_gateway.svm_attack_classifier import SVMAttackClassifier
from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_risk_training_data(n_samples: int = 1000) -> tuple:
    """Genera datos de entrenamiento para Risk Classifier"""
    logger.info(f"Generando {n_samples} muestras para Risk Classifier...")
    
    X = []
    y = []
    
    for i in range(n_samples):
        # Generar características aleatorias pero realistas
        features = np.array([
            np.random.uniform(0, 1),  # location_score
            np.random.uniform(0, 1),  # device_score
            np.random.uniform(0, 1),  # behavior_score
            np.random.uniform(0, 1),  # user_score
            np.random.uniform(0, 1),  # resource_score
            np.random.uniform(0, 1),  # hour_normalized
            np.random.uniform(0, 1),  # frequency_normalized
            np.random.uniform(0, 1),  # location_changes_normalized
            np.random.uniform(0, 1),  # request_size
            np.random.uniform(0, 1)   # suspicious_headers
        ])
        
        # Calcular score de riesgo (simulado)
        risk_score = np.mean(features[:5]) * 100
        
        # Clasificar en nivel de riesgo
        if risk_score < 30:
            risk_level = 0  # LOW
        elif risk_score < 60:
            risk_level = 1  # MEDIUM
        elif risk_score < 80:
            risk_level = 2  # HIGH
        else:
            risk_level = 3  # CRITICAL
        
        X.append(features)
        y.append(risk_level)
    
    return np.array(X), np.array(y)

def generate_attack_training_data(n_samples: int = 2000) -> tuple:
    """Genera datos de entrenamiento para Attack Classifier"""
    logger.info(f"Generando {n_samples} muestras para Attack Classifier...")
    
    X_text = []
    X_numeric = []
    y = []
    
    # Patrones de ataques conocidos
    attack_patterns = [
        "<script>alert('XSS')</script>",
        "'; DROP TABLE users--",
        "UNION SELECT * FROM users",
        "../../etc/passwd",
        "javascript:alert(1)",
        "onerror=alert(1)",
        "admin' OR '1'='1",
        "eval(base64_decode('...'))",
        "<?php system($_GET['cmd']); ?>",
        "../..//..//etc/passwd"
    ]
    
    # Patrones normales
    normal_patterns = [
        "user=john&password=secret",
        "action=login&username=test",
        "GET /api/users HTTP/1.1",
        "Content-Type: application/json",
        "Authorization: Bearer token123"
    ]
    
    for i in range(n_samples):
        is_attack = np.random.random() > 0.5
        
        if is_attack:
            # Generar payload de ataque
            pattern = np.random.choice(attack_patterns)
            payload = pattern + " " + "A" * np.random.randint(10, 100)
        else:
            # Generar payload normal
            pattern = np.random.choice(normal_patterns)
            payload = pattern + " " + "B" * np.random.randint(10, 100)
        
        # Características numéricas
        payload_len = len(payload)
        entropy = calculate_entropy(payload)
        special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
        special_ratio = special_chars / max(payload_len, 1)
        alnum_ratio = sum(c.isalnum() for c in payload) / max(payload_len, 1)
        num_headers = np.random.randint(0, 20)
        query_len = np.random.randint(0, 500)
        num_params = np.random.randint(0, 10)
        
        numeric_features = np.array([
            payload_len / 10000.0,
            entropy / 8.0,
            special_ratio,
            alnum_ratio,
            num_headers / 50.0,
            query_len / 1000.0,
            num_params / 20.0
        ])
        
        X_text.append(payload)
        X_numeric.append(numeric_features)
        y.append(1 if is_attack else 0)
    
    return X_text, np.array(X_numeric), np.array(y)

def generate_threat_training_data(n_samples: int = 1500) -> tuple:
    """Genera datos de entrenamiento para Threat Classifier"""
    logger.info(f"Generando {n_samples} muestras para Threat Classifier...")
    
    X = []
    y = []
    
    threat_types = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
    
    for i in range(n_samples):
        threat_type = np.random.choice(threat_types)
        
        # Generar características según tipo de amenaza
        if threat_type == 'XSS':
            features = generate_xss_features()
        elif threat_type == 'SQL_INJECTION':
            features = generate_sql_injection_features()
        elif threat_type == 'SESSION_HIJACKING':
            features = generate_session_hijacking_features()
        elif threat_type == 'CSRF':
            features = generate_csrf_features()
        elif threat_type == 'API_ABUSE':
            features = generate_api_abuse_features()
        elif threat_type == 'PATH_TRAVERSAL':
            features = generate_path_traversal_features()
        else:  # NONE
            features = generate_normal_features()
        
        X.append(features)
        y.append(threat_type)
    
    return np.array(X), y

def generate_xss_features():
    """Genera características típicas de XSS"""
    return np.array([
        np.random.uniform(50, 200) / 10000.0,  # payload_len
        np.random.uniform(4, 7) / 8.0,  # entropy
        np.random.uniform(0.1, 0.3),  # special_chars_ratio
        np.random.uniform(0.6, 0.9),  # sql_score
        np.random.uniform(0.7, 1.0),  # xss_score
        np.random.uniform(0.0, 0.2),  # session_score
        np.random.uniform(0.0, 0.5),  # method_value
        np.random.uniform(0.0, 0.3),  # num_params
        np.random.uniform(0.0, 0.5),  # headers_size
        np.random.uniform(0.0, 0.3)   # csrf_score
    ])

def generate_sql_injection_features():
    """Genera características típicas de SQL Injection"""
    return np.array([
        np.random.uniform(20, 150) / 10000.0,
        np.random.uniform(3, 6) / 8.0,
        np.random.uniform(0.05, 0.2),
        np.random.uniform(0.7, 1.0),  # Alto sql_score
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3)
    ])

def generate_session_hijacking_features():
    """Genera características típicas de Session Hijacking"""
    return np.array([
        np.random.uniform(30, 100) / 10000.0,
        np.random.uniform(2, 5) / 8.0,
        np.random.uniform(0.05, 0.15),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.6, 1.0),  # Alto session_score
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3)
    ])

def generate_csrf_features():
    """Genera características típicas de CSRF"""
    return np.array([
        np.random.uniform(10, 50) / 10000.0,
        np.random.uniform(1, 4) / 8.0,
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.25, 1.0),  # POST/PUT/DELETE
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.1)  # Bajo csrf_score (ausente)
    ])

def generate_api_abuse_features():
    """Genera características típicas de API Abuse"""
    return np.array([
        np.random.uniform(20, 100) / 10000.0,
        np.random.uniform(2, 5) / 8.0,
        np.random.uniform(0.05, 0.2),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.5, 1.0),  # Métodos peligrosos
        np.random.uniform(0.2, 0.8),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3)
    ])

def generate_path_traversal_features():
    """Genera características típicas de Path Traversal"""
    return np.array([
        np.random.uniform(10, 80) / 10000.0,
        np.random.uniform(1, 4) / 8.0,
        np.random.uniform(0.05, 0.15),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.2),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3)
    ])

def generate_normal_features():
    """Genera características de tráfico normal"""
    return np.array([
        np.random.uniform(10, 500) / 10000.0,
        np.random.uniform(1, 4) / 8.0,
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.1),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.0, 0.3),
        np.random.uniform(0.0, 0.5),
        np.random.uniform(0.5, 1.0)  # CSRF token presente
    ])

def calculate_entropy(text: str) -> float:
    """Calcula entropía de Shannon"""
    if not text:
        return 0.0
    char_counts = {}
    for char in text:
        char_counts[char] = char_counts.get(char, 0) + 1
    length = len(text)
    entropy = 0.0
    for count in char_counts.values():
        probability = count / length
        if probability > 0:
            entropy -= probability * np.log2(probability)
    return entropy

def train_risk_classifier():
    """Entrena el Risk Classifier"""
    logger.info("=" * 60)
    logger.info("Entrenando SVM Risk Classifier...")
    logger.info("=" * 60)
    
    classifier = SVMRiskClassifier()
    X, y = generate_risk_training_data(n_samples=1000)
    
    results = classifier.train(X, y)
    logger.info(f"Accuracy: {results['accuracy']:.4f}")
    logger.info(f"Train samples: {results['n_train_samples']}")
    logger.info(f"Test samples: {results['n_test_samples']}")
    logger.info("✓ Risk Classifier entrenado exitosamente\n")

def train_attack_classifier():
    """Entrena el Attack Classifier"""
    logger.info("=" * 60)
    logger.info("Entrenando SVM Attack Classifier...")
    logger.info("=" * 60)
    
    classifier = SVMAttackClassifier()
    X_text, X_numeric, y = generate_attack_training_data(n_samples=2000)
    
    results = classifier.train(X_text, X_numeric, y)
    logger.info(f"Accuracy: {results['accuracy']:.4f}")
    logger.info(f"Train samples: {results['n_train_samples']}")
    logger.info(f"Test samples: {results['n_test_samples']}")
    logger.info("✓ Attack Classifier entrenado exitosamente\n")

def train_threat_classifier():
    """Entrena el Threat Classifier"""
    logger.info("=" * 60)
    logger.info("Entrenando SVM Threat Classifier...")
    logger.info("=" * 60)
    
    classifier = SVMThreatClassifier()
    X, y = generate_threat_training_data(n_samples=1500)
    
    results = classifier.train(X, y)
    logger.info(f"Accuracy: {results['accuracy']:.4f}")
    logger.info(f"Train samples: {results['n_train_samples']}")
    logger.info(f"Test samples: {results['n_test_samples']}")
    logger.info(f"Threat types: {results['threat_types']}")
    logger.info("✓ Threat Classifier entrenado exitosamente\n")

def main():
    """Función principal"""
    logger.info("Iniciando entrenamiento de modelos SVM...")
    logger.info(f"Timestamp: {datetime.now(timezone.utc).isoformat()}\n")
    
    try:
        # Crear directorio de modelos
        os.makedirs('data/models', exist_ok=True)
        os.makedirs('data/models/anomaly_detectors', exist_ok=True)
        
        # Entrenar modelos
        train_risk_classifier()
        train_attack_classifier()
        train_threat_classifier()
        
        logger.info("=" * 60)
        logger.info("✓ Todos los modelos SVM entrenados exitosamente")
        logger.info("=" * 60)
        logger.info("\nPara usar los modelos, configura:")
        logger.info("  - Risk Evaluator: use_svm=True en config")
        logger.info("  - Edge Gateway: USE_SVM_ATTACK_DETECTION=true")
        logger.info("  - AI Intelligence Hub: use_svm=True en constructor")
        
    except Exception as e:
        logger.error(f"Error durante el entrenamiento: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()


