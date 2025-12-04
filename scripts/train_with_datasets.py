#!/usr/bin/env python3
"""
Script para entrenar modelos SVM usando datasets descargados/preparados
"""

import os
import sys
import pandas as pd
import numpy as np
import logging
from pathlib import Path

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def train_risk_from_dataset():
    """Entrena Risk Classifier desde dataset CSV"""
    try:
        from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
        
        dataset_path = Path('data/datasets/risk_dataset.csv')
        
        if not dataset_path.exists():
            logger.error(f"Dataset no encontrado: {dataset_path}")
            logger.info("Ejecuta: python scripts/download_datasets.py --create-synthetic")
            return False
        
        logger.info("=" * 60)
        logger.info("Entrenando Risk Classifier desde dataset")
        logger.info("=" * 60)
        
        # Cargar dataset
        df = pd.read_csv(dataset_path)
        logger.info(f"Dataset cargado: {len(df)} muestras")
        
        # Preparar características
        feature_cols = [
            'location_score', 'device_score', 'behavior_score', 
            'user_score', 'resource_score', 'hour', 'access_frequency',
            'location_changes', 'request_size', 'suspicious_headers'
        ]
        
        X = df[feature_cols].values
        
        # Normalizar hora y otros
        X[:, 5] = X[:, 5] / 23.0  # hora
        X[:, 6] = np.minimum(X[:, 6] / 100.0, 1.0)  # access_frequency
        X[:, 7] = np.minimum(X[:, 7] / 10.0, 1.0)  # location_changes
        X[:, 8] = np.minimum(X[:, 8] / 10000.0, 1.0)  # request_size
        X[:, 9] = np.minimum(X[:, 9] / 10.0, 1.0)  # suspicious_headers
        
        # Preparar etiquetas
        risk_levels = {'LOW': 0, 'MEDIUM': 1, 'HIGH': 2, 'CRITICAL': 3}
        y = df['risk_level'].map(risk_levels).values
        
        # Verificar distribución
        from collections import Counter
        counter = Counter(y)
        logger.info(f"Distribución: {dict(counter)}")
        
        # Entrenar
        classifier = SVMRiskClassifier(C=0.5, gamma='scale')
        results = classifier.train(X, y, test_size=0.2)
        
        logger.info(f"✓ Entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def train_attack_from_dataset():
    """Entrena Attack Classifier desde dataset CSV"""
    try:
        from edge_gateway.svm_attack_classifier import SVMAttackClassifier
        
        dataset_path = Path('data/datasets/attack_dataset.csv')
        
        if not dataset_path.exists():
            logger.error(f"Dataset no encontrado: {dataset_path}")
            logger.info("Ejecuta: python scripts/download_datasets.py --create-synthetic")
            return False
        
        logger.info("\n" + "=" * 60)
        logger.info("Entrenando Attack Classifier desde dataset")
        logger.info("=" * 60)
        
        # Cargar dataset
        df = pd.read_csv(dataset_path)
        logger.info(f"Dataset cargado: {len(df)} muestras")
        
        # Preparar datos
        X_text = df['payload'].tolist()
        
        X_numeric = df[[
            'payload_len', 'entropy', 'special_chars_ratio',
            'alnum_ratio', 'num_headers', 'query_len', 'num_params'
        ]].values
        
        # Normalizar
        X_numeric[:, 0] = X_numeric[:, 0] / 10000.0  # payload_len
        X_numeric[:, 1] = X_numeric[:, 1] / 8.0  # entropy
        X_numeric[:, 3] = X_numeric[:, 3]  # alnum_ratio (ya normalizado)
        X_numeric[:, 4] = X_numeric[:, 4] / 50.0  # num_headers
        X_numeric[:, 5] = X_numeric[:, 5] / 1000.0  # query_len
        X_numeric[:, 6] = X_numeric[:, 6] / 20.0  # num_params
        
        y = df['is_attack'].values
        
        # Verificar distribución
        from collections import Counter
        counter = Counter(y)
        logger.info(f"Distribución: Ataques={counter[1]}, Normales={counter[0]}")
        
        # Entrenar
        classifier = SVMAttackClassifier(C=0.1, gamma='scale')
        results = classifier.train(X_text, X_numeric, y, test_size=0.2)
        
        logger.info(f"✓ Entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def train_threat_from_dataset():
    """Entrena Threat Classifier desde dataset CSV"""
    try:
        from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
        
        dataset_path = Path('data/datasets/threat_dataset.csv')
        
        if not dataset_path.exists():
            logger.error(f"Dataset no encontrado: {dataset_path}")
            logger.info("Ejecuta: python scripts/download_datasets.py --create-synthetic")
            return False
        
        logger.info("\n" + "=" * 60)
        logger.info("Entrenando Threat Classifier desde dataset")
        logger.info("=" * 60)
        
        # Cargar dataset
        df = pd.read_csv(dataset_path)
        logger.info(f"Dataset cargado: {len(df)} muestras")
        
        # Preparar características
        feature_cols = [
            'payload_len', 'entropy', 'special_chars_ratio',
            'sql_score', 'xss_score', 'session_score',
            'method_value', 'num_params', 'headers_size', 'csrf_score'
        ]
        
        X = df[feature_cols].values
        
        # Normalizar
        X[:, 0] = X[:, 0] / 10000.0  # payload_len
        X[:, 1] = X[:, 1] / 8.0  # entropy
        
        y = df['threat_type'].tolist()
        
        # Verificar distribución
        from collections import Counter
        counter = Counter(y)
        logger.info(f"Distribución: {dict(counter)}")
        
        # Entrenar
        classifier = SVMThreatClassifier(C=0.5, gamma='scale')
        results = classifier.train(X, y, test_size=0.2)
        
        logger.info(f"✓ Entrenado - Accuracy: {results['accuracy']:.4f}")
        logger.info(f"  Train: {results['n_train_samples']}, Test: {results['n_test_samples']}")
        logger.info(f"  Threat types: {results['threat_types']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Entrenar modelos SVM desde datasets')
    parser.add_argument('--model', choices=['risk', 'attack', 'threat', 'all'],
                       default='all', help='Modelo a entrenar')
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("ENTRENAMIENTO DESDE DATASETS")
    logger.info("=" * 60)
    logger.info("")
    
    results = {}
    
    if args.model in ['risk', 'all']:
        results['risk'] = train_risk_from_dataset()
    
    if args.model in ['attack', 'all']:
        results['attack'] = train_attack_from_dataset()
    
    if args.model in ['threat', 'all']:
        results['threat'] = train_threat_from_dataset()
    
    logger.info("\n" + "=" * 60)
    if all(results.values()):
        logger.info("✓ Todos los modelos entrenados desde datasets")
    else:
        logger.warning("Algunos modelos no se pudieron entrenar")
        for model, success in results.items():
            status = "✓" if success else "✗"
            logger.info(f"{status} {model}")
    
    logger.info("=" * 60)

if __name__ == "__main__":
    main()


