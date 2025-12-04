#!/usr/bin/env python3
"""
Script de entrenamiento MEJORADO para modelos SVM del sistema ZTNA
Genera datasets más realistas, balanceados y con mejor variabilidad
"""

import os
import sys
import numpy as np
import logging
from datetime import datetime, timezone
from collections import Counter

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def generate_balanced_risk_data(n_samples: int = 2000) -> tuple:
    """Genera datos de riesgo balanceados y más realistas"""
    logger.info(f"Generando {n_samples} muestras balanceadas para Risk Classifier...")
    
    X_list = []
    y_list = []
    
    # Distribución balanceada: 25% cada clase
    samples_per_class = n_samples // 4
    
    # LOW RISK (0)
    for i in range(samples_per_class):
        # Características de bajo riesgo: valores bajos en todos los factores
        features = np.array([
            np.random.uniform(0, 0.3),      # location_score (red interna)
            np.random.uniform(0, 0.2),      # device_score (dispositivo seguro)
            np.random.uniform(0, 0.2),      # behavior_score (comportamiento normal)
            np.random.uniform(0, 0.2),      # user_score (usuario confiable)
            np.random.uniform(0, 0.2),      # resource_score (recurso público)
            np.random.uniform(8, 18) / 23.0,  # hour_normalized (horario laboral)
            np.random.uniform(0, 0.3),      # frequency_normalized (acceso normal)
            np.random.uniform(0, 0.2),      # location_changes (sin cambios)
            np.random.uniform(0, 0.3),      # request_size (tamaño normal)
            np.random.uniform(0, 0.1)       # suspicious_headers (sin headers sospechosos)
        ])
        X_list.append(features)
        y_list.append(0)  # LOW
    
    # MEDIUM RISK (1)
    for i in range(samples_per_class):
        # Características de riesgo medio: algunos factores elevados
        features = np.array([
            np.random.uniform(0.3, 0.6),    # location_score
            np.random.uniform(0.2, 0.5),    # device_score
            np.random.uniform(0.2, 0.5),    # behavior_score
            np.random.uniform(0.2, 0.4),    # user_score
            np.random.uniform(0.2, 0.5),    # resource_score
            np.random.uniform(6, 22) / 23.0,  # hour_normalized
            np.random.uniform(0.3, 0.7),    # frequency_normalized
            np.random.uniform(0.2, 0.5),    # location_changes
            np.random.uniform(0.3, 0.6),    # request_size
            np.random.uniform(0.1, 0.3)     # suspicious_headers
        ])
        X_list.append(features)
        y_list.append(1)  # MEDIUM
    
    # HIGH RISK (2)
    for i in range(samples_per_class):
        # Características de alto riesgo: múltiples factores elevados
        features = np.array([
            np.random.uniform(0.6, 0.9),    # location_score (IP externa)
            np.random.uniform(0.5, 0.8),    # device_score (dispositivo no seguro)
            np.random.uniform(0.5, 0.8),    # behavior_score (comportamiento sospechoso)
            np.random.uniform(0.4, 0.7),    # user_score (usuario con historial)
            np.random.uniform(0.5, 0.8),    # resource_score (recurso sensible)
            np.random.uniform(0, 6) / 23.0 + np.random.uniform(22, 23) / 23.0,  # hora fuera de horario
            np.random.uniform(0.7, 1.0),    # frequency_normalized (acceso frecuente)
            np.random.uniform(0.5, 0.8),    # location_changes (muchos cambios)
            np.random.uniform(0.6, 0.9),    # request_size (request grande)
            np.random.uniform(0.3, 0.6)     # suspicious_headers (headers sospechosos)
        ])
        X_list.append(features)
        y_list.append(2)  # HIGH
    
    # CRITICAL RISK (3)
    for i in range(samples_per_class):
        # Características de riesgo crítico: todos los factores muy elevados
        features = np.array([
            np.random.uniform(0.8, 1.0),    # location_score (país de alto riesgo)
            np.random.uniform(0.8, 1.0),    # device_score (dispositivo comprometido)
            np.random.uniform(0.8, 1.0),    # behavior_score (comportamiento muy sospechoso)
            np.random.uniform(0.7, 1.0),    # user_score (usuario de alto riesgo)
            np.random.uniform(0.8, 1.0),    # resource_score (recurso crítico)
            np.random.uniform(0, 5) / 23.0,  # hora muy fuera de horario
            np.random.uniform(0.9, 1.0),    # frequency_normalized (acceso masivo)
            np.random.uniform(0.8, 1.0),    # location_changes (muchos cambios)
            np.random.uniform(0.8, 1.0),    # request_size (request muy grande)
            np.random.uniform(0.6, 1.0)     # suspicious_headers (muchos headers sospechosos)
        ])
        X_list.append(features)
        y_list.append(3)  # CRITICAL
    
    # Mezclar datos
    indices = np.random.permutation(len(X_list))
    X_list = [X_list[i] for i in indices]
    y_list = [y_list[i] for i in indices]
    
    X = np.array(X_list)
    y = np.array(y_list)
    
    # Verificar balanceo
    counter = Counter(y_list)
    logger.info(f"Distribución de clases: {dict(counter)}")
    
    return X, y

def generate_realistic_attack_data(n_samples: int = 3000) -> tuple:
    """Genera datos de ataques más realistas y variados"""
    logger.info(f"Generando {n_samples} muestras realistas para Attack Classifier...")
    
    X_text = []
    X_numeric_list = []
    y_list = []
    
    # Patrones de ataques más variados y realistas
    attack_patterns = {
        'xss': [
            "<script>alert('XSS')</script>",
            "<img src=x onerror=alert(1)>",
            "javascript:alert(document.cookie)",
            "<svg onload=alert(1)>",
            "<iframe src=javascript:alert(1)>",
            "';alert(String.fromCharCode(88,83,83))//",
            "<body onload=alert('XSS')>"
        ],
        'sql': [
            "'; DROP TABLE users--",
            "' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM users--",
            "1' OR '1'='1",
            "'; EXEC xp_cmdshell('dir')--",
            "' AND 1=1--",
            "' OR 1=1--"
        ],
        'path': [
            "../../etc/passwd",
            "..\\..\\windows\\system32",
            "/etc/shadow",
            "....//....//etc/passwd",
            "..%2F..%2Fetc%2Fpasswd",
            "..%5C..%5Cwindows%5Csystem32"
        ],
        'command': [
            "; cat /etc/passwd",
            "| whoami",
            "& dir",
            "; ls -la",
            "`id`",
            "$(whoami)"
        ]
    }
    
    # Patrones normales más variados
    normal_patterns = [
        "user=john&password=secret123",
        "action=login&username=test&token=abc123",
        "GET /api/users HTTP/1.1",
        "POST /api/auth/login",
        "Content-Type: application/json",
        "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
        "Accept: application/json",
        "X-Requested-With: XMLHttpRequest"
    ]
    
    # 50% ataques, 50% normales
    n_attacks = n_samples // 2
    n_normal = n_samples - n_attacks
    
    # Generar ataques
    for i in range(n_attacks):
        attack_type = np.random.choice(list(attack_patterns.keys()))
        pattern = np.random.choice(attack_patterns[attack_type])
        
        # Variar el payload
        if np.random.random() > 0.5:
            # Agregar ruido antes/después
            noise_before = ''.join(np.random.choice(list('abcdefghijklmnopqrstuvwxyz0123456789'), 
                                                    size=np.random.randint(5, 20)))
            noise_after = ''.join(np.random.choice(list('abcdefghijklmnopqrstuvwxyz0123456789'), 
                                                   size=np.random.randint(5, 20)))
            payload = noise_before + pattern + noise_after
        else:
            payload = pattern + " " + "A" * np.random.randint(10, 50)
        
        # Características numéricas para ataques
        payload_len = len(payload)
        special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
        entropy = calculate_entropy(payload)
        
        numeric_features = np.array([
            payload_len / 10000.0,
            entropy / 8.0,  # Normalizar entropía
            special_chars / max(payload_len, 1),
            sum(c.isalnum() for c in payload) / max(payload_len, 1),
            np.random.uniform(0, 10) / 50.0,  # headers
            np.random.uniform(0, 200) / 1000.0,  # query_len
            np.random.uniform(0, 5) / 20.0  # num_params
        ])
        
        X_text.append(payload)
        X_numeric_list.append(numeric_features)
        y_list.append(1)  # ATAQUE
    
    # Generar normales
    for i in range(n_normal):
        pattern = np.random.choice(normal_patterns)
        
        # Variar payload normal
        if np.random.random() > 0.3:
            payload = pattern + "&param=" + str(np.random.randint(1, 1000))
        else:
            payload = pattern
        
        # Características numéricas para normales
        payload_len = len(payload)
        special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
        entropy = calculate_entropy(payload)
        
        numeric_features = np.array([
            payload_len / 10000.0,
            entropy / 8.0,
            special_chars / max(payload_len, 1),
            sum(c.isalnum() for c in payload) / max(payload_len, 1),
            np.random.uniform(5, 15) / 50.0,  # headers normales
            np.random.uniform(0, 100) / 1000.0,  # query_len
            np.random.uniform(1, 3) / 20.0  # num_params
        ])
        
        X_text.append(payload)
        X_numeric_list.append(numeric_features)
        y_list.append(0)  # NO_ATAQUE
    
    # Mezclar
    indices = np.random.permutation(len(X_text))
    X_text = [X_text[i] for i in indices]
    X_numeric_list = [X_numeric_list[i] for i in indices]
    y_list = [y_list[i] for i in indices]
    
    X_numeric = np.array(X_numeric_list)
    y = np.array(y_list)
    
    # Verificar balanceo
    counter = Counter(y_list)
    logger.info(f"Distribución: Ataques={counter[1]}, Normales={counter[0]}")
    
    return X_text, X_numeric, y

def generate_discriminative_threat_data(n_samples: int = 2500) -> tuple:
    """Genera datos de amenazas con características más discriminativas"""
    logger.info(f"Generando {n_samples} muestras discriminativas para Threat Classifier...")
    
    X_list = []
    y_list = []
    
    threat_types = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
    samples_per_class = n_samples // len(threat_types)
    
    for threat_type in threat_types:
        for i in range(samples_per_class):
            if threat_type == 'XSS':
                features = np.array([
                    np.random.uniform(50, 300) / 10000.0,  # payload_len (scripts son medianos)
                    np.random.uniform(4, 7) / 8.0,        # entropy (alta, código)
                    np.random.uniform(0.15, 0.35),        # special_chars_ratio (tags HTML)
                    np.random.uniform(0.0, 0.2),          # sql_score (bajo)
                    np.random.uniform(0.7, 1.0),          # xss_score (ALTO - discriminativo)
                    np.random.uniform(0.0, 0.2),          # session_score (bajo)
                    np.random.uniform(0.0, 0.5),          # method_value
                    np.random.uniform(0.0, 0.3),          # num_params
                    np.random.uniform(0.0, 0.4),          # headers_size
                    np.random.uniform(0.0, 0.3)           # csrf_score
                ])
            elif threat_type == 'SQL_INJECTION':
                features = np.array([
                    np.random.uniform(20, 150) / 10000.0,  # payload_len
                    np.random.uniform(3, 6) / 8.0,         # entropy
                    np.random.uniform(0.05, 0.25),        # special_chars_ratio
                    np.random.uniform(0.7, 1.0),          # sql_score (ALTO - discriminativo)
                    np.random.uniform(0.0, 0.2),          # xss_score (bajo)
                    np.random.uniform(0.0, 0.2),          # session_score (bajo)
                    np.random.uniform(0.0, 0.5),          # method_value
                    np.random.uniform(0.0, 0.3),          # num_params
                    np.random.uniform(0.0, 0.4),          # headers_size
                    np.random.uniform(0.0, 0.3)           # csrf_score
                ])
            elif threat_type == 'SESSION_HIJACKING':
                features = np.array([
                    np.random.uniform(30, 120) / 10000.0,  # payload_len
                    np.random.uniform(2, 5) / 8.0,         # entropy
                    np.random.uniform(0.05, 0.15),        # special_chars_ratio
                    np.random.uniform(0.0, 0.2),          # sql_score (bajo)
                    np.random.uniform(0.0, 0.2),          # xss_score (bajo)
                    np.random.uniform(0.6, 1.0),          # session_score (ALTO - discriminativo)
                    np.random.uniform(0.0, 0.5),          # method_value
                    np.random.uniform(0.0, 0.3),          # num_params
                    np.random.uniform(0.3, 0.7),          # headers_size (tokens en headers)
                    np.random.uniform(0.0, 0.3)           # csrf_score
                ])
            elif threat_type == 'CSRF':
                features = np.array([
                    np.random.uniform(10, 80) / 10000.0,  # payload_len
                    np.random.uniform(1, 4) / 8.0,         # entropy
                    np.random.uniform(0.0, 0.1),          # special_chars_ratio
                    np.random.uniform(0.0, 0.1),          # sql_score (bajo)
                    np.random.uniform(0.0, 0.1),          # xss_score (bajo)
                    np.random.uniform(0.0, 0.2),          # session_score (bajo)
                    np.random.uniform(0.25, 1.0),         # method_value (POST/PUT/DELETE)
                    np.random.uniform(0.0, 0.2),          # num_params
                    np.random.uniform(0.0, 0.3),          # headers_size
                    np.random.uniform(0.0, 0.1)           # csrf_score (BAJO - token ausente, discriminativo)
                ])
            elif threat_type == 'API_ABUSE':
                features = np.array([
                    np.random.uniform(30, 200) / 10000.0,  # payload_len
                    np.random.uniform(2, 5) / 8.0,         # entropy
                    np.random.uniform(0.05, 0.2),         # special_chars_ratio
                    np.random.uniform(0.0, 0.3),          # sql_score
                    np.random.uniform(0.0, 0.3),          # xss_score
                    np.random.uniform(0.0, 0.3),          # session_score
                    np.random.uniform(0.5, 1.0),         # method_value (métodos peligrosos)
                    np.random.uniform(0.2, 0.8),          # num_params (muchos parámetros)
                    np.random.uniform(0.0, 0.5),          # headers_size
                    np.random.uniform(0.0, 0.3)           # csrf_score
                ])
            elif threat_type == 'PATH_TRAVERSAL':
                features = np.array([
                    np.random.uniform(10, 100) / 10000.0,  # payload_len
                    np.random.uniform(1, 4) / 8.0,         # entropy
                    np.random.uniform(0.05, 0.2),         # special_chars_ratio (../)
                    np.random.uniform(0.0, 0.2),          # sql_score
                    np.random.uniform(0.0, 0.2),          # xss_score
                    np.random.uniform(0.0, 0.2),          # session_score
                    np.random.uniform(0.0, 0.5),          # method_value
                    np.random.uniform(0.0, 0.3),          # num_params
                    np.random.uniform(0.0, 0.4),          # headers_size
                    np.random.uniform(0.0, 0.3)            # csrf_score
                ])
            else:  # NONE
                features = np.array([
                    np.random.uniform(20, 500) / 10000.0,  # payload_len (variado)
                    np.random.uniform(1, 4) / 8.0,         # entropy (baja)
                    np.random.uniform(0.0, 0.1),          # special_chars_ratio (baja)
                    np.random.uniform(0.0, 0.1),          # sql_score (bajo)
                    np.random.uniform(0.0, 0.1),          # xss_score (bajo)
                    np.random.uniform(0.0, 0.1),          # session_score (bajo)
                    np.random.uniform(0.0, 0.5),          # method_value
                    np.random.uniform(0.0, 0.3),          # num_params
                    np.random.uniform(0.0, 0.4),          # headers_size
                    np.random.uniform(0.5, 1.0)           # csrf_score (ALTO - token presente, discriminativo)
                ])
            
            X_list.append(features)
            y_list.append(threat_type)
    
    # Mezclar
    indices = np.random.permutation(len(X_list))
    X_list = [X_list[i] for i in indices]
    y_list = [y_list[i] for i in indices]
    
    X = np.array(X_list)
    
    # Verificar balanceo
    counter = Counter(y_list)
    logger.info(f"Distribución de clases: {dict(counter)}")
    
    return X, y_list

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

def train_risk_model():
    """Entrena el modelo de clasificación de riesgo mejorado"""
    try:
        from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
        
        logger.info("=" * 60)
        logger.info("Entrenando modelo de riesgo MEJORADO...")
        logger.info("=" * 60)
        
        # Usar hiperparámetros ajustados para reducir overfitting
        classifier = SVMRiskClassifier(C=0.5, gamma='scale')
        X, y = generate_balanced_risk_data(n_samples=2000)
        
        results = classifier.train(X, y, test_size=0.2)
        logger.info(f"✓ Modelo de riesgo entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de riesgo: {e}")
        import traceback
        traceback.print_exc()
        return False

def train_attack_model():
    """Entrena el modelo de detección de ataques mejorado"""
    try:
        from edge_gateway.svm_attack_classifier import SVMAttackClassifier
        
        logger.info("\n" + "=" * 60)
        logger.info("Entrenando modelo de ataque MEJORADO...")
        logger.info("=" * 60)
        
        # Usar C más bajo para reducir overfitting (datos sintéticos)
        classifier = SVMAttackClassifier(C=0.1, gamma='scale')
        X_text, X_numeric, y = generate_realistic_attack_data(n_samples=3000)
        
        results = classifier.train(X_text, X_numeric, y, test_size=0.2)
        logger.info(f"✓ Modelo de ataque entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de ataque: {e}")
        import traceback
        traceback.print_exc()
        return False

def train_threat_model():
    """Entrena el modelo de clasificación de amenazas mejorado"""
    try:
        from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
        
        logger.info("\n" + "=" * 60)
        logger.info("Entrenando modelo de amenazas MEJORADO...")
        logger.info("=" * 60)
        
        # Usar hiperparámetros ajustados
        classifier = SVMThreatClassifier(C=0.5, gamma='scale')
        X, y = generate_discriminative_threat_data(n_samples=2500)
        
        results = classifier.train(X, y, test_size=0.2)
        logger.info(f"✓ Modelo de amenazas entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        logger.info(f"  Threat types: {results['threat_types']}")
        return True
        
    except Exception as e:
        logger.error(f"Error entrenando modelo de amenazas: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal"""
    logger.info("=" * 60)
    logger.info("ENTRENAMIENTO MEJORADO DE MODELOS SVM")
    logger.info("=" * 60)
    logger.info("Mejoras implementadas:")
    logger.info("  - Datos balanceados por clase")
    logger.info("  - Características más realistas")
    logger.info("  - Mayor variabilidad")
    logger.info("  - Características discriminativas para Threat Classifier")
    logger.info("=" * 60)
    logger.info(f"Timestamp: {datetime.now(timezone.utc).isoformat()}\n")
    
    # Crear directorios necesarios
    os.makedirs('data/models', exist_ok=True)
    os.makedirs('data/models/anomaly_detectors', exist_ok=True)
    
    results = {
        'risk': train_risk_model(),
        'attack': train_attack_model(),
        'threat': train_threat_model()
    }
    
    logger.info("\n" + "=" * 60)
    if all(results.values()):
        logger.info("✓ Todos los modelos entrenados exitosamente")
    else:
        logger.warning("Algunos modelos no se pudieron entrenar")
        for model, success in results.items():
            status = "✓" if success else "✗"
            logger.info(f"{status} {model}")
    
    logger.info("=" * 60)
    logger.info("\nRecomendación: Ejecutar análisis de calidad:")
    logger.info("  python scripts/analyze_models.py")

if __name__ == "__main__":
    main()

