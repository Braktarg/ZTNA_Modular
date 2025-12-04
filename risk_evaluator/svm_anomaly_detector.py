#!/usr/bin/env python3
"""
SVM Anomaly Detector - Detector de anomalías usando One-Class SVM
Detecta comportamientos que se desvían del baseline del usuario
"""

import numpy as np
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import joblib
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from collections import defaultdict

logger = logging.getLogger(__name__)

class SVMAnomalyDetector:
    """
    Detector de anomalías usando One-Class SVM
    Detecta comportamientos que se desvían del baseline del usuario
    """
    
    def __init__(self, models_dir: str = 'data/models/anomaly_detectors'):
        self.models_dir = models_dir
        self.scaler = StandardScaler()
        self.user_baselines = {}  # Baseline por usuario
        self.user_models = {}  # Modelo SVM por usuario
        self.user_scalers = {}  # Scaler por usuario
        self.is_trained = False
        
        # Parámetros del modelo
        self.nu = 0.1  # Proporción esperada de outliers
        self.gamma = 'scale'
        
        # Cargar modelos existentes
        self._load_models()
    
    def extract_behavior_features(self, context: Dict[str, Any], 
                                 user_history: List[Dict] = None) -> np.ndarray:
        """
        Extrae características comportamentales:
        1. Hora promedio de acceso (normalizada)
        2. Desviación de hora promedio
        3. Frecuencia de acceso (requests/hora)
        4. Ratio de recursos accedidos
        5. Patrón de días de la semana
        6. Velocidad de navegación (requests/segundo)
        7. Tamaño promedio de requests
        8. Diversidad de recursos accedidos
        """
        try:
            user_history = user_history or []
            
            # Calcular estadísticas del historial
            if user_history:
                hours = []
                resources = []
                request_sizes = []
                timestamps = []
                
                for event in user_history:
                    if 'timestamp' in event:
                        try:
                            ts = datetime.fromisoformat(event['timestamp'].replace('Z', '+00:00'))
                            hours.append(ts.hour)
                            timestamps.append(ts.timestamp())
                        except:
                            pass
                    
                    if 'resource' in event:
                        resources.append(str(event['resource']))
                    
                    if 'request_data' in event:
                        request_sizes.append(len(str(event['request_data'])))
                
                # Características basadas en historial
                avg_hour = np.mean(hours) if hours else 12.0
                hour_std = np.std(hours) if len(hours) > 1 else 0.0
                
                current_hour = datetime.now().hour
                hour_deviation = abs(current_hour - avg_hour) / 12.0
                
                # Frecuencia de acceso
                if len(timestamps) > 1:
                    time_span = max(timestamps) - min(timestamps)
                    access_frequency = len(user_history) / max(time_span / 3600.0, 1.0)
                else:
                    access_frequency = 0.0
                
                # Diversidad de recursos
                unique_resources = len(set(resources)) if resources else 0
                total_resources = len(resources) if resources else 1
                resource_diversity = unique_resources / total_resources
                
                # Tamaño promedio de requests
                avg_request_size = np.mean(request_sizes) if request_sizes else 0.0
                
                # Velocidad de navegación
                if len(timestamps) > 1:
                    time_diffs = np.diff(sorted(timestamps))
                    avg_time_between_requests = np.mean(time_diffs) if len(time_diffs) > 0 else 60.0
                    navigation_speed = 1.0 / max(avg_time_between_requests, 1.0)
                else:
                    navigation_speed = 0.0
                
                # Día de la semana (0=Lunes, 6=Domingo)
                day_of_week = datetime.now().weekday() / 6.0
                
            else:
                # Sin historial, usar valores por defecto
                avg_hour = 12.0
                hour_deviation = 0.5
                access_frequency = context.get('access_frequency', 0) / 100.0
                resource_diversity = 0.5
                avg_request_size = len(str(context.get('request_data', ''))) / 1000.0
                navigation_speed = 0.0
                day_of_week = datetime.now().weekday() / 6.0
            
            # Características actuales del contexto
            current_access_frequency = min(context.get('access_frequency', 0) / 100.0, 1.0)
            location_changes = min(context.get('location_changes', 0) / 10.0, 1.0)
            
            features = np.array([
                avg_hour / 23.0,
                hour_deviation,
                current_access_frequency,
                resource_diversity,
                day_of_week,
                navigation_speed,
                min(avg_request_size / 10000.0, 1.0),
                location_changes
            ]).reshape(1, -1)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extrayendo características comportamentales: {e}")
            return np.zeros((1, 8))
    
    def detect_anomaly(self, features: np.ndarray, user_id: str) -> Dict[str, Any]:
        """
        Detecta si el comportamiento es anómalo
        """
        if user_id not in self.user_models:
            return {
                'is_anomaly': False,
                'confidence': 0.0,
                'reason': 'no_baseline',
                'anomaly_score': 0.0,
                'method': 'no_model'
            }
        
        try:
            model = self.user_models[user_id]
            scaler = self.user_scalers[user_id]
            
            # Escalar características
            features_scaled = scaler.transform(features)
            
            # Predecir
            prediction = model.predict(features_scaled)[0]
            decision_score = model.decision_function(features_scaled)[0]
            
            # prediction: 1 = normal, -1 = anomalía
            is_anomaly = prediction == -1
            confidence = abs(decision_score)  # Mayor valor = más confianza
            
            return {
                'is_anomaly': bool(is_anomaly),
                'confidence': float(confidence),
                'anomaly_score': float(decision_score),
                'method': 'svm_oneclass',
                'user_id': user_id
            }
        except Exception as e:
            logger.error(f"Error detectando anomalía: {e}")
            return {
                'is_anomaly': False,
                'confidence': 0.0,
                'reason': f'error: {str(e)}',
                'method': 'error'
            }
    
    def train_user_model(self, user_id: str, X: np.ndarray) -> Dict[str, Any]:
        """
        Entrena un modelo One-Class SVM para un usuario específico
        
        Args:
            user_id: ID del usuario
            X: Características comportamentales históricas (n_samples, n_features)
        """
        try:
            if len(X) < 10:
                logger.warning(f"Insuficientes datos para entrenar modelo de {user_id} ({len(X)} muestras)")
                return {'success': False, 'reason': 'insufficient_data'}
            
            # Escalar características
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Crear y entrenar modelo
            model = OneClassSVM(
                kernel='rbf',
                nu=self.nu,
                gamma=self.gamma
            )
            
            logger.info(f"Entrenando modelo de anomalías para usuario {user_id} con {len(X)} muestras...")
            model.fit(X_scaled)
            
            # Guardar modelo y scaler
            self.user_models[user_id] = model
            self.user_scalers[user_id] = scaler
            self.user_baselines[user_id] = {
                'n_samples': len(X),
                'trained_at': datetime.now().isoformat()
            }
            
            self.is_trained = True
            
            # Guardar en disco
            self._save_user_model(user_id, model, scaler)
            
            return {
                'success': True,
                'user_id': user_id,
                'n_samples': len(X),
                'model_path': self._get_model_path(user_id)
            }
            
        except Exception as e:
            logger.error(f"Error entrenando modelo de usuario {user_id}: {e}")
            return {'success': False, 'reason': str(e)}
    
    def _get_model_path(self, user_id: str) -> str:
        """Obtiene la ruta del modelo para un usuario"""
        safe_user_id = user_id.replace('/', '_').replace('\\', '_')
        return os.path.join(self.models_dir, f'anomaly_detector_{safe_user_id}.joblib')
    
    def _get_scaler_path(self, user_id: str) -> str:
        """Obtiene la ruta del scaler para un usuario"""
        safe_user_id = user_id.replace('/', '_').replace('\\', '_')
        return os.path.join(self.models_dir, f'anomaly_scaler_{safe_user_id}.joblib')
    
    def _save_user_model(self, user_id: str, model: OneClassSVM, scaler: StandardScaler):
        """Guarda el modelo y scaler de un usuario"""
        try:
            os.makedirs(self.models_dir, exist_ok=True)
            
            model_path = self._get_model_path(user_id)
            scaler_path = self._get_scaler_path(user_id)
            
            joblib.dump(model, model_path)
            joblib.dump(scaler, scaler_path)
            
            logger.info(f"Modelo de anomalías guardado para usuario {user_id}")
        except Exception as e:
            logger.error(f"Error guardando modelo de usuario {user_id}: {e}")
    
    def _load_models(self):
        """Carga todos los modelos de anomalías guardados"""
        try:
            if not os.path.exists(self.models_dir):
                return
            
            for filename in os.listdir(self.models_dir):
                if filename.startswith('anomaly_detector_') and filename.endswith('.joblib'):
                    # Extraer user_id del nombre de archivo
                    user_id = filename.replace('anomaly_detector_', '').replace('.joblib', '')
                    user_id = user_id.replace('_', '/')  # Restaurar caracteres originales
                    
                    model_path = os.path.join(self.models_dir, filename)
                    scaler_path = self._get_scaler_path(user_id)
                    
                    if os.path.exists(scaler_path):
                        try:
                            model = joblib.load(model_path)
                            scaler = joblib.load(scaler_path)
                            
                            self.user_models[user_id] = model
                            self.user_scalers[user_id] = scaler
                            
                            logger.info(f"Modelo de anomalías cargado para usuario {user_id}")
                        except Exception as e:
                            logger.warning(f"Error cargando modelo de {user_id}: {e}")
            
            if self.user_models:
                self.is_trained = True
                logger.info(f"Cargados {len(self.user_models)} modelos de anomalías")
                
        except Exception as e:
            logger.warning(f"Error cargando modelos: {e}")


