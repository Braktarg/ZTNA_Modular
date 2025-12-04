#!/usr/bin/env python3
"""
SVM Risk Classifier - Clasificador SVM para evaluación de riesgo
Complementa el sistema de factores ponderados actual
"""

import numpy as np
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import joblib
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

logger = logging.getLogger(__name__)

class SVMRiskClassifier:
    """
    Clasificador SVM para evaluación de riesgo
    Complementa el sistema de factores ponderados actual
    """
    
    def __init__(self, model_path: Optional[str] = None, C: float = 0.5, gamma: str = 'scale'):
        """
        Inicializa el clasificador SVM
        
        Args:
            model_path: Ruta para guardar/cargar el modelo
            C: Parámetro de regularización (menor = más regularización, reduce overfitting)
            gamma: Parámetro del kernel ('scale', 'auto', o valor numérico)
        """
        self.model = SVC(
            kernel='rbf',  # RBF para datos no lineales
            C=C,           # Parámetro de regularización (0.5 para reducir overfitting)
            gamma=gamma,   # Parámetro del kernel
            probability=True,  # Para obtener probabilidades
            random_state=42,
            class_weight='balanced'  # Balancear clases automáticamente
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self.model_path = model_path or 'data/models/svm_risk_classifier.joblib'
        self.scaler_path = model_path.replace('.joblib', '_scaler.joblib') if model_path else 'data/models/svm_risk_classifier_scaler.joblib'
        
        # Cargar modelo si existe
        self._load_model()
    
    def extract_features(self, context: Dict[str, Any], factor_scores: Dict[str, Any]) -> np.ndarray:
        """
        Extrae características numéricas del contexto para el SVM
        
        Características:
        1. Score de ubicación (0-1)
        2. Score de dispositivo (0-1)
        3. Score de comportamiento (0-1)
        4. Score de usuario (0-1)
        5. Score de recurso (0-1)
        6. Hora del día (0-23 normalizado)
        7. Frecuencia de acceso (normalizado)
        8. Cambios de ubicación (normalizado)
        9. Tamaño del request (normalizado)
        10. Número de headers sospechosos
        """
        try:
            # Extraer scores de factores
            location_score = factor_scores.get('location', {}).get('score', 0.0) if isinstance(factor_scores.get('location'), dict) else factor_scores.get('location', 0.0)
            device_score = factor_scores.get('device', {}).get('score', 0.0) if isinstance(factor_scores.get('device'), dict) else factor_scores.get('device', 0.0)
            behavior_score = factor_scores.get('behavior', {}).get('score', 0.0) if isinstance(factor_scores.get('behavior'), dict) else factor_scores.get('behavior', 0.0)
            user_score = factor_scores.get('user', {}).get('score', 0.0) if isinstance(factor_scores.get('user'), dict) else factor_scores.get('user', 0.0)
            resource_score = factor_scores.get('resource', {}).get('score', 0.0) if isinstance(factor_scores.get('resource'), dict) else factor_scores.get('resource', 0.0)
            
            # Características temporales
            current_hour = datetime.now().hour
            hour_normalized = current_hour / 23.0
            
            # Características de comportamiento
            access_frequency = context.get('access_frequency', 0)
            frequency_normalized = min(access_frequency / 100.0, 1.0)
            
            location_changes = context.get('location_changes', 0)
            location_changes_normalized = min(location_changes / 10.0, 1.0)
            
            # Características del request
            request_data = str(context.get('request_data', ''))
            request_size = min(len(request_data) / 10000.0, 1.0)
            
            # Headers sospechosos
            headers = context.get('headers', {})
            suspicious_headers = len([h for h in headers.values() if self._is_suspicious_header(str(h))]) / 10.0
            
            features = np.array([
                float(location_score),
                float(device_score),
                float(behavior_score),
                float(user_score),
                float(resource_score),
                hour_normalized,
                frequency_normalized,
                location_changes_normalized,
                request_size,
                suspicious_headers
            ]).reshape(1, -1)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extrayendo características: {e}")
            # Retornar características por defecto
            return np.zeros((1, 10))
    
    def _is_suspicious_header(self, header_value: str) -> bool:
        """Verifica si un header es sospechoso"""
        suspicious_patterns = ['admin', 'root', 'system', 'bypass', 'hack']
        header_lower = header_value.lower()
        return any(pattern in header_lower for pattern in suspicious_patterns)
    
    def predict_risk_level(self, features: np.ndarray) -> Dict[str, Any]:
        """
        Predice nivel de riesgo usando SVM
        Retorna: {'risk_level': 'LOW'|'MEDIUM'|'HIGH'|'CRITICAL', 'confidence': float}
        """
        if not self.is_trained:
            return {
                'risk_level': 'MEDIUM',
                'confidence': 0.5,
                'method': 'fallback',
                'probabilities': {
                    'LOW': 0.25,
                    'MEDIUM': 0.25,
                    'HIGH': 0.25,
                    'CRITICAL': 0.25
                }
            }
        
        try:
            # Escalar características
            features_scaled = self.scaler.transform(features)
            
            # Predecir
            prediction = self.model.predict(features_scaled)[0]
            probabilities = self.model.predict_proba(features_scaled)[0]
            confidence = max(probabilities)
            
            # Mapear predicción a nivel de riesgo
            risk_levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
            risk_level = risk_levels[prediction] if prediction < len(risk_levels) else 'MEDIUM'
            
            return {
                'risk_level': risk_level,
                'confidence': float(confidence),
                'method': 'svm',
                'probabilities': {
                    level: float(prob) 
                    for level, prob in zip(risk_levels, probabilities[:len(risk_levels)])
                }
            }
        except Exception as e:
            logger.error(f"Error en predicción SVM: {e}")
            return {
                'risk_level': 'MEDIUM',
                'confidence': 0.5,
                'method': 'error_fallback'
            }
    
    def train(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.2) -> Dict[str, Any]:
        """
        Entrena el modelo SVM
        
        Args:
            X: Características (n_samples, n_features)
            y: Etiquetas (n_samples,) - 0=LOW, 1=MEDIUM, 2=HIGH, 3=CRITICAL
            test_size: Proporción de datos de prueba
        """
        try:
            # Dividir datos
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42, stratify=y
            )
            
            # Escalar características
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Entrenar modelo
            logger.info(f"Entrenando SVM con {len(X_train)} muestras...")
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluar
            y_pred = self.model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            # Reporte de clasificación
            risk_levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
            class_report = classification_report(
                y_test, y_pred,
                target_names=risk_levels[:len(np.unique(y))],
                output_dict=True
            )
            
            self.is_trained = True
            
            # Guardar modelo
            self._save_model()
            
            return {
                'accuracy': float(accuracy),
                'classification_report': class_report,
                'n_train_samples': len(X_train),
                'n_test_samples': len(X_test)
            }
            
        except Exception as e:
            logger.error(f"Error entrenando modelo: {e}")
            raise
    
    def _save_model(self):
        """Guarda el modelo y scaler"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            os.makedirs(os.path.dirname(self.scaler_path), exist_ok=True)
            
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            
            logger.info(f"Modelo guardado en {self.model_path}")
        except Exception as e:
            logger.error(f"Error guardando modelo: {e}")
    
    def _load_model(self):
        """Carga el modelo y scaler si existen"""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                self.is_trained = True
                logger.info(f"Modelo cargado desde {self.model_path}")
        except Exception as e:
            logger.warning(f"No se pudo cargar modelo: {e}. Se usará modelo sin entrenar.")
            self.is_trained = False
    
    def _risk_level_to_score(self, risk_level: str) -> float:
        """Convierte nivel de riesgo a score numérico"""
        mapping = {
            'LOW': 20.0,
            'MEDIUM': 50.0,
            'HIGH': 75.0,
            'CRITICAL': 95.0
        }
        return mapping.get(risk_level, 50.0)

