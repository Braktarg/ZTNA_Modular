#!/usr/bin/env python3
"""
Test directo de los modelos mejorados entrenados
"""

import os
import sys
import numpy as np
import logging

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_risk_classifier():
    """Test del Risk Classifier mejorado"""
    logger.info("=" * 60)
    logger.info("TEST: SVMRiskClassifier Mejorado")
    logger.info("=" * 60)
    
    from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
    
    classifier = SVMRiskClassifier()
    
    if not classifier.is_trained:
        logger.error("Modelo no entrenado")
        return False
    
    # Test con casos realistas
    test_cases = [
        {
            'name': 'LOW RISK',
            'context': {
                'location': {'score': 0.1},
                'device': {'score': 0.1},
                'behavior': {'score': 0.1},
                'user': {'score': 0.1},
                'resource': {'score': 0.1}
            },
            'expected': 'LOW'
        },
        {
            'name': 'CRITICAL RISK',
            'context': {
                'location': {'score': 0.9},
                'device': {'score': 0.9},
                'behavior': {'score': 0.9},
                'user': {'score': 0.9},
                'resource': {'score': 0.9}
            },
            'expected': 'CRITICAL'
        }
    ]
    
    correct = 0
    for test in test_cases:
        features = classifier.extract_features(test['context'], test['context'])
        result = classifier.predict_risk_level(features)
        predicted = result['risk_level']
        
        if predicted == test['expected']:
            correct += 1
            logger.info(f"✓ {test['name']}: Predijo {predicted} (esperado: {test['expected']})")
        else:
            logger.warning(f"✗ {test['name']}: Predijo {predicted} (esperado: {test['expected']})")
    
    logger.info(f"Precisión en casos de test: {correct}/{len(test_cases)}")
    return correct == len(test_cases)

def test_attack_classifier():
    """Test del Attack Classifier mejorado"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST: SVMAttackClassifier Mejorado")
    logger.info("=" * 60)
    
    from edge_gateway.svm_attack_classifier import SVMAttackClassifier
    
    classifier = SVMAttackClassifier()
    
    if not classifier.is_trained:
        logger.error("Modelo no entrenado")
        return False
    
    # Test con casos reales
    test_cases = [
        {
            'name': 'XSS Attack',
            'request': {
                'payload': "<script>alert('XSS')</script>",
                'query_string': '',
                'headers': {}
            },
            'expected': True
        },
        {
            'name': 'SQL Injection',
            'request': {
                'payload': "'; DROP TABLE users--",
                'query_string': '',
                'headers': {}
            },
            'expected': True
        },
        {
            'name': 'Normal Request',
            'request': {
                'payload': "user=john&password=secret123",
                'query_string': '',
                'headers': {}
            },
            'expected': False
        }
    ]
    
    correct = 0
    for test in test_cases:
        features = classifier.extract_request_features(test['request'])
        result = classifier.predict_attack(features)
        predicted = result['is_attack']
        
        if predicted == test['expected']:
            correct += 1
            logger.info(f"✓ {test['name']}: Predijo {'ATAQUE' if predicted else 'NO_ATAQUE'} (esperado: {'ATAQUE' if test['expected'] else 'NO_ATAQUE'})")
        else:
            logger.warning(f"✗ {test['name']}: Predijo {'ATAQUE' if predicted else 'NO_ATAQUE'} (esperado: {'ATAQUE' if test['expected'] else 'NO_ATAQUE'})")
    
    logger.info(f"Precisión en casos de test: {correct}/{len(test_cases)}")
    return correct == len(test_cases)

def test_threat_classifier():
    """Test del Threat Classifier mejorado"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST: SVMThreatClassifier Mejorado")
    logger.info("=" * 60)
    
    from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
    
    classifier = SVMThreatClassifier()
    
    if not classifier.is_trained:
        logger.error("Modelo no entrenado")
        return False
    
    # Test con casos que deberían ser discriminativos
    test_cases = [
        {
            'name': 'XSS Pattern',
            'request': {
                'payload': "<script>alert(1)</script>",
                'headers': {},
                'method': 'GET',
                'query_string': ''
            },
            'expected': 'XSS'
        },
        {
            'name': 'SQL Injection Pattern',
            'request': {
                'payload': "' OR '1'='1",
                'headers': {},
                'method': 'POST',
                'query_string': ''
            },
            'expected': 'SQL_INJECTION'
        },
        {
            'name': 'Normal Request',
            'request': {
                'payload': "action=login&username=test",
                'headers': {'csrf-token': 'abc123'},
                'method': 'POST',
                'query_string': ''
            },
            'expected': 'NONE'
        }
    ]
    
    correct = 0
    for test in test_cases:
        features = classifier.extract_threat_features(test['request'])
        result = classifier.predict_threat_type(features)
        predicted = result['threat_type']
        confidence = result['confidence']
        
        if predicted == test['expected']:
            correct += 1
            logger.info(f"✓ {test['name']}: Predijo {predicted} (confianza: {confidence:.2f})")
        else:
            logger.warning(f"✗ {test['name']}: Predijo {predicted} (esperado: {test['expected']}, confianza: {confidence:.2f})")
            # Mostrar probabilidades
            if 'all_probabilities' in result:
                top3 = sorted(result['all_probabilities'].items(), key=lambda x: x[1], reverse=True)[:3]
                logger.info(f"  Top 3: {top3}")
    
    logger.info(f"Precisión en casos de test: {correct}/{len(test_cases)}")
    return correct >= len(test_cases) * 0.5  # Al menos 50% correcto

def main():
    """Función principal"""
    logger.info("TEST DE MODELOS MEJORADOS")
    logger.info("=" * 60)
    
    results = {
        'risk': test_risk_classifier(),
        'attack': test_attack_classifier(),
        'threat': test_threat_classifier()
    }
    
    logger.info("\n" + "=" * 60)
    logger.info("RESUMEN")
    logger.info("=" * 60)
    
    for model, passed in results.items():
        status = "✓" if passed else "⚠"
        logger.info(f"{status} {model}")
    
    if all(results.values()):
        logger.info("\n✓ Todos los modelos pasaron los tests básicos")
    else:
        logger.warning("\n⚠ Algunos modelos necesitan ajustes")

if __name__ == "__main__":
    main()


