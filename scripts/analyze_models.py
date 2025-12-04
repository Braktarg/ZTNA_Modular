#!/usr/bin/env python3
"""
Script para analizar la calidad de los modelos SVM entrenados
Verifica overfitting, distribución de clases, y métricas detalladas
"""

import os
import sys
import numpy as np
import logging
from pathlib import Path

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def analyze_risk_model():
    """Analiza el modelo de riesgo"""
    try:
        from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
        from sklearn.model_selection import cross_val_score
        
        logger.info("=" * 60)
        logger.info("ANÁLISIS: SVMRiskClassifier")
        logger.info("=" * 60)
        
        classifier = SVMRiskClassifier()
        
        # Generar datos de prueba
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
        
        # Verificar distribución de clases
        unique, counts = np.unique(y, return_counts=True)
        logger.info("Distribución de clases:")
        for level, count in zip(unique, counts):
            level_name = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'][level]
            percentage = (count / len(y)) * 100
            logger.info(f"  {level_name}: {count} ({percentage:.1f}%)")
        
        # Validación cruzada
        if classifier.is_trained:
            logger.info("\nModelo ya entrenado. Cargando...")
        else:
            logger.info("\nEntrenando modelo para análisis...")
            classifier.train(X, y, test_size=0.2)
        
        # Validación cruzada con 5 folds
        logger.info("\nValidación cruzada (5 folds):")
        cv_scores = cross_val_score(classifier.model, classifier.scaler.transform(X), y, cv=5, scoring='accuracy')
        logger.info(f"  Accuracy promedio: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
        logger.info(f"  Scores por fold: {cv_scores}")
        
        # Verificar overfitting
        if cv_scores.std() > 0.1:
            logger.warning("⚠ Alta varianza en validación cruzada - posible overfitting")
        else:
            logger.info("✓ Varianza aceptable")
        
        return True
        
    except Exception as e:
        logger.error(f"Error analizando modelo de riesgo: {e}")
        import traceback
        traceback.print_exc()
        return False

def analyze_attack_model():
    """Analiza el modelo de detección de ataques"""
    try:
        from edge_gateway.svm_attack_classifier import SVMAttackClassifier
        from sklearn.model_selection import cross_val_score
        
        logger.info("\n" + "=" * 60)
        logger.info("ANÁLISIS: SVMAttackClassifier")
        logger.info("=" * 60)
        
        classifier = SVMAttackClassifier()
        
        # Generar datos de prueba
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
        
        # Verificar distribución de clases
        unique, counts = np.unique(y, return_counts=True)
        logger.info("Distribución de clases:")
        for label, count in zip(unique, counts):
            label_name = 'ATAQUE' if label == 1 else 'NO_ATAQUE'
            percentage = (count / len(y)) * 100
            logger.info(f"  {label_name}: {count} ({percentage:.1f}%)")
        
        # Entrenar si no está entrenado
        if not classifier.is_trained:
            logger.info("\nEntrenando modelo para análisis...")
            classifier.train(X_text, X_numeric, y, test_size=0.2)
        
        # Validación cruzada
        X_combined = np.hstack([X_numeric, classifier.vectorizer.transform(X_text).toarray()])
        logger.info("\nValidación cruzada (5 folds):")
        cv_scores = cross_val_score(
            classifier.model, 
            classifier.scaler.transform(X_combined), 
            y, 
            cv=5, 
            scoring='accuracy'
        )
        logger.info(f"  Accuracy promedio: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
        logger.info(f"  Scores por fold: {cv_scores}")
        
        # Verificar overfitting
        if cv_scores.mean() > 0.99 and cv_scores.std() < 0.01:
            logger.warning("⚠ Accuracy perfecta (100%) - posible overfitting con datos sintéticos")
            logger.warning("  Se recomienda validar con datos reales")
        elif cv_scores.std() > 0.1:
            logger.warning("⚠ Alta varianza - posible overfitting")
        else:
            logger.info("✓ Rendimiento estable")
        
        return True
        
    except Exception as e:
        logger.error(f"Error analizando modelo de ataque: {e}")
        import traceback
        traceback.print_exc()
        return False

def analyze_threat_model():
    """Analiza el modelo de clasificación de amenazas"""
    try:
        from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
        from sklearn.model_selection import cross_val_score
        import pandas as pd
        from pathlib import Path
        
        logger.info("\n" + "=" * 60)
        logger.info("ANÁLISIS: SVMThreatClassifier")
        logger.info("=" * 60)
        
        classifier = SVMThreatClassifier()
        
        # Intentar cargar datos del dataset real
        dataset_path = Path('data/datasets/threat_dataset.csv')
        
        if dataset_path.exists():
            # Usar datos reales del dataset de entrenamiento
            logger.info("Cargando datos del dataset de entrenamiento...")
            df = pd.read_csv(dataset_path)
            
            feature_cols = [
                'payload_len', 'entropy', 'special_chars_ratio',
                'sql_score', 'xss_score', 'session_score',
                'method_value', 'num_params', 'headers_size', 'csrf_score'
            ]
            
            X = df[feature_cols].values
            # Normalizar igual que en train_with_datasets.py
            X[:, 0] = X[:, 0] / 10000.0  # payload_len
            X[:, 1] = X[:, 1] / 8.0  # entropy
            
            y_list = df['threat_type'].tolist()
            
            logger.info(f"Datos cargados: {len(X)} muestras del dataset real")
        else:
            # Fallback: generar datos con reglas correctas (no aleatorios)
            logger.info("Dataset no encontrado. Generando datos con reglas correctas...")
            n_samples = 1500
            X_list = []
            y_list = []
            
            threat_types = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
            samples_per_class = n_samples // len(threat_types)
            
            for threat_type in threat_types:
                for i in range(samples_per_class):
                    if threat_type == 'XSS':
                        features = np.array([
                            np.random.uniform(0.005, 0.03),  # payload_len
                            np.random.uniform(0.5, 0.875),  # entropy (4-7)
                            np.random.uniform(0.15, 0.35),   # special_chars_ratio
                            np.random.uniform(0.0, 0.2),     # sql_score - BAJO
                            np.random.uniform(0.7, 1.0),    # xss_score - ALTO
                            np.random.uniform(0.0, 0.2),    # session_score - BAJO
                            np.random.uniform(0.0, 0.5),    # method_value
                            np.random.uniform(0.0, 0.3),    # num_params
                            np.random.uniform(0.0, 0.4),    # headers_size
                            np.random.uniform(0.0, 0.3)     # csrf_score
                        ])
                    elif threat_type == 'SQL_INJECTION':
                        features = np.array([
                            np.random.uniform(0.002, 0.015),  # payload_len
                            np.random.uniform(0.375, 0.75),   # entropy (3-6)
                            np.random.uniform(0.05, 0.25),    # special_chars_ratio
                            np.random.uniform(0.7, 1.0),      # sql_score - ALTO
                            np.random.uniform(0.0, 0.2),      # xss_score - BAJO
                            np.random.uniform(0.0, 0.2),     # session_score - BAJO
                            np.random.uniform(0.0, 0.5),     # method_value
                            np.random.uniform(0.0, 0.3),     # num_params
                            np.random.uniform(0.0, 0.4),     # headers_size
                            np.random.uniform(0.0, 0.3)       # csrf_score
                        ])
                    elif threat_type == 'SESSION_HIJACKING':
                        features = np.array([
                            np.random.uniform(0.003, 0.012),  # payload_len
                            np.random.uniform(0.25, 0.625),   # entropy (2-5)
                            np.random.uniform(0.05, 0.15),    # special_chars_ratio
                            np.random.uniform(0.0, 0.2),      # sql_score - BAJO
                            np.random.uniform(0.0, 0.2),      # xss_score - BAJO
                            np.random.uniform(0.6, 1.0),      # session_score - ALTO
                            np.random.uniform(0.0, 0.5),      # method_value
                            np.random.uniform(0.0, 0.3),      # num_params
                            np.random.uniform(0.3, 0.7),      # headers_size
                            np.random.uniform(0.0, 0.3)       # csrf_score
                        ])
                    elif threat_type == 'CSRF':
                        features = np.array([
                            np.random.uniform(0.001, 0.008),  # payload_len
                            np.random.uniform(0.125, 0.5),    # entropy (1-4)
                            np.random.uniform(0.0, 0.1),      # special_chars_ratio
                            np.random.uniform(0.0, 0.1),       # sql_score - BAJO
                            np.random.uniform(0.0, 0.1),      # xss_score - BAJO
                            np.random.uniform(0.0, 0.2),      # session_score - BAJO
                            np.random.uniform(0.25, 1.0),     # method_value - POST/PUT/DELETE
                            np.random.uniform(0.0, 0.2),     # num_params
                            np.random.uniform(0.0, 0.3),     # headers_size
                            np.random.uniform(0.0, 0.1)      # csrf_score - BAJO (token ausente)
                        ])
                    elif threat_type == 'API_ABUSE':
                        features = np.array([
                            np.random.uniform(0.003, 0.02),   # payload_len
                            np.random.uniform(0.25, 0.625),   # entropy (2-5)
                            np.random.uniform(0.05, 0.2),     # special_chars_ratio
                            np.random.uniform(0.0, 0.3),      # sql_score
                            np.random.uniform(0.0, 0.3),      # xss_score
                            np.random.uniform(0.0, 0.3),      # session_score
                            np.random.uniform(0.5, 1.0),      # method_value - Métodos peligrosos
                            np.random.uniform(0.2, 0.8),     # num_params
                            np.random.uniform(0.0, 0.5),      # headers_size
                            np.random.uniform(0.0, 0.3)       # csrf_score
                        ])
                    elif threat_type == 'PATH_TRAVERSAL':
                        features = np.array([
                            np.random.uniform(0.001, 0.01),   # payload_len
                            np.random.uniform(0.125, 0.5),    # entropy (1-4)
                            np.random.uniform(0.05, 0.2),     # special_chars_ratio
                            np.random.uniform(0.0, 0.2),      # sql_score - BAJO
                            np.random.uniform(0.0, 0.2),      # xss_score - BAJO
                            np.random.uniform(0.0, 0.2),      # session_score - BAJO
                            np.random.uniform(0.0, 0.5),      # method_value
                            np.random.uniform(0.0, 0.3),     # num_params
                            np.random.uniform(0.0, 0.4),     # headers_size
                            np.random.uniform(0.0, 0.3)      # csrf_score
                        ])
                    else:  # NONE
                        features = np.array([
                            np.random.uniform(0.002, 0.05),   # payload_len
                            np.random.uniform(0.125, 0.5),    # entropy (1-4)
                            np.random.uniform(0.0, 0.1),      # special_chars_ratio
                            np.random.uniform(0.0, 0.1),      # sql_score - BAJO
                            np.random.uniform(0.0, 0.1),      # xss_score - BAJO
                            np.random.uniform(0.0, 0.1),      # session_score - BAJO
                            np.random.uniform(0.0, 0.5),      # method_value
                            np.random.uniform(0.0, 0.3),     # num_params
                            np.random.uniform(0.0, 0.4),     # headers_size
                            np.random.uniform(0.5, 1.0)      # csrf_score - ALTO (token presente)
                        ])
                    
                    X_list.append(features)
                    y_list.append(threat_type)
            
            X = np.array(X_list)
        
        # Verificar distribución de clases
        unique, counts = np.unique(y_list, return_counts=True)
        logger.info("Distribución de clases:")
        for threat_type, count in zip(unique, counts):
            percentage = (count / len(y_list)) * 100
            logger.info(f"  {threat_type}: {count} ({percentage:.1f}%)")
        
        # Entrenar si no está entrenado
        if not classifier.is_trained:
            logger.info("\nEntrenando modelo para análisis...")
            classifier.train(X, y_list, test_size=0.2)
        
        # Validación cruzada
        y_encoded = classifier.label_encoder.transform(y_list)
        logger.info("\nValidación cruzada (5 folds):")
        cv_scores = cross_val_score(
            classifier.model,
            classifier.scaler.transform(X),
            y_encoded,
            cv=5,
            scoring='accuracy'
        )
        logger.info(f"  Accuracy promedio: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
        logger.info(f"  Scores por fold: {cv_scores}")
        
        # Análisis de rendimiento
        threat_types_list = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
        baseline_accuracy = 1.0 / len(threat_types_list)  # Random guessing
        logger.info(f"\nBaseline (random guessing): {baseline_accuracy:.4f} ({1/len(threat_types_list)*100:.1f}%)")
        
        if cv_scores.mean() < baseline_accuracy:
            logger.error(f"✗ Accuracy ({cv_scores.mean():.4f}) peor que random guessing ({baseline_accuracy:.4f})")
            logger.error("  El modelo NO está aprendiendo correctamente")
        elif cv_scores.mean() < 0.3:
            logger.warning(f"⚠ Accuracy muy baja ({cv_scores.mean():.4f})")
            logger.warning("  Posibles causas:")
            logger.warning("    - Datos sintéticos no representativos")
            logger.warning("    - Características no discriminativas")
            logger.warning("    - Clases desbalanceadas")
            logger.warning("  Se recomienda:")
            logger.warning("    - Usar datos reales")
            logger.warning("    - Mejorar extracción de características")
            logger.warning("    - Balancear clases")
        else:
            logger.info("✓ Rendimiento aceptable (mejorable con datos reales)")
        
        return True
        
    except Exception as e:
        logger.error(f"Error analizando modelo de amenazas: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal"""
    logger.info("ANÁLISIS DE CALIDAD DE MODELOS SVM")
    logger.info("=" * 60)
    logger.info("Este análisis verifica:")
    logger.info("  - Distribución de clases")
    logger.info("  - Validación cruzada")
    logger.info("  - Posible overfitting")
    logger.info("  - Calidad general del modelo")
    logger.info("=" * 60)
    logger.info("")
    
    results = {
        'risk': analyze_risk_model(),
        'attack': analyze_attack_model(),
        'threat': analyze_threat_model()
    }
    
    logger.info("\n" + "=" * 60)
    logger.info("RESUMEN DEL ANÁLISIS")
    logger.info("=" * 60)
    
    for model_name, success in results.items():
        status = "✓" if success else "✗"
        logger.info(f"{status} {model_name}")
    
    logger.info("\n" + "=" * 60)
    logger.info("RECOMENDACIONES:")
    logger.info("=" * 60)
    logger.info("1. Los modelos con datos sintéticos son solo para inicio")
    logger.info("2. Re-entrenar con datos reales es CRÍTICO para producción")
    logger.info("3. Monitorear métricas en producción")
    logger.info("4. Ajustar hiperparámetros según resultados reales")

if __name__ == "__main__":
    main()

