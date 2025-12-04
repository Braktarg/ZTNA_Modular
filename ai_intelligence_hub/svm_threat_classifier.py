#!/usr/bin/env python3
"""
SVM Threat Classifier - Clasificador multi-clase SVM para tipos de amenazas
Clasifica: XSS, SQL Injection, Session Hijacking, CSRF, API Abuse, etc.
"""

import numpy as np
import logging
from typing import Dict, Any, List, Optional
import os
import joblib
from sklearn.svm import SVC
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

logger = logging.getLogger(__name__)

class SVMThreatClassifier:
    """
    Clasificador multi-clase SVM para tipos de amenazas
    Clasifica: XSS, SQL Injection, Session Hijacking, CSRF, API Abuse, etc.
    """
    
    def __init__(self, model_path: Optional[str] = None, C: float = 0.5, gamma: str = 'scale'):
        """
        Inicializa el clasificador SVM
        
        Args:
            model_path: Ruta para guardar/cargar el modelo
            C: Parámetro de regularización
            gamma: Parámetro del kernel
        """
        # One-vs-Rest para clasificación multi-clase
        self.model = OneVsRestClassifier(
            SVC(
                kernel='rbf',
                C=C,  # Regularización para evitar overfitting
                gamma=gamma,
                probability=True,
                random_state=42,
                class_weight='balanced'  # Balancear clases automáticamente
            )
        )
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.is_trained = False
        
        # Tipos de amenazas conocidos
        self.threat_types = [
            'XSS',
            'SQL_INJECTION',
            'SESSION_HIJACKING',
            'CSRF',
            'API_ABUSE',
            'PATH_TRAVERSAL',
            'PRIVILEGE_ESCALATION',
            'NONE'
        ]
        
        self.model_path = model_path or 'data/models/svm_threat_classifier.joblib'
        self.scaler_path = model_path.replace('.joblib', '_scaler.joblib') if model_path else 'data/models/svm_threat_classifier_scaler.joblib'
        self.label_encoder_path = model_path.replace('.joblib', '_label_encoder.joblib') if model_path else 'data/models/svm_threat_classifier_label_encoder.joblib'
        
        # Cargar modelo si existe
        self._load_model()
    
    def extract_threat_features(self, request_data: Dict[str, Any]) -> np.ndarray:
        """
        Extrae características para clasificación de tipo de amenaza:
        1. Longitud del payload
        2. Entropía del payload
        3. Ratio de caracteres especiales
        4. Presencia de palabras clave SQL
        5. Presencia de tags HTML/JavaScript
        6. Presencia de patrones de sesión
        7. Método HTTP
        8. Número de parámetros
        9. Tamaño de headers
        10. Presencia de tokens CSRF
        """
        try:
            payload = str(request_data.get('payload', ''))
            headers = request_data.get('headers', {})
            method = str(request_data.get('method', 'GET')).upper()
            query_string = str(request_data.get('query_string', ''))
            
            # Características básicas
            payload_len = len(payload)
            entropy = self._calculate_entropy(payload)
            special_chars_ratio = len([c for c in payload if not (c.isalnum() or c.isspace())]) / max(payload_len, 1)
            
            # Detección de patrones SQL
            sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'UNION', 'DROP', 'EXEC', '--', ';']
            sql_score = sum(1 for keyword in sql_keywords if keyword.upper() in payload.upper()) / len(sql_keywords)
            
            # Detección de patrones XSS
            xss_patterns = ['<script', 'javascript:', 'onerror=', 'onclick=', '<iframe', 'eval(']
            xss_score = sum(1 for pattern in xss_patterns if pattern.lower() in payload.lower()) / len(xss_patterns)
            
            # Detección de patrones de sesión
            session_patterns = ['session', 'cookie', 'token', 'auth', 'bearer']
            session_score = sum(1 for pattern in session_patterns if pattern.lower() in payload.lower()) / len(session_patterns)
            
            # Método HTTP (codificado)
            method_encoding = {
                'GET': 0.0,
                'POST': 0.25,
                'PUT': 0.5,
                'DELETE': 0.75,
                'PATCH': 1.0
            }
            method_value = method_encoding.get(method, 0.0)
            
            # Número de parámetros
            num_params = len(query_string.split('&')) if query_string else 0
            
            # Tamaño de headers
            headers_size = sum(len(str(v)) for v in headers.values())
            
            # Presencia de tokens CSRF
            csrf_token_present = 'csrf-token' in headers or 'x-csrf-token' in headers
            csrf_score = 1.0 if csrf_token_present else 0.0
            
            features = np.array([
                payload_len / 10000.0,  # Normalizar
                entropy / 8.0,  # Normalizar (entropía máxima ~8 bits)
                special_chars_ratio,
                sql_score,
                xss_score,
                session_score,
                method_value,
                min(num_params / 20.0, 1.0),  # Normalizar
                min(headers_size / 5000.0, 1.0),  # Normalizar
                csrf_score
            ]).reshape(1, -1)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extrayendo características de amenaza: {e}")
            return np.zeros((1, 10))
    
    def _calculate_entropy(self, text: str) -> float:
        """Calcula la entropía de Shannon del texto"""
        if not text:
            return 0.0
        
        try:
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
        except:
            return 0.0
    
    def predict_threat_type(self, features: np.ndarray) -> Dict[str, Any]:
        """
        Predice el tipo de amenaza
        """
        if not self.is_trained:
            return {
                'threat_type': 'UNKNOWN',
                'confidence': 0.0,
                'all_probabilities': {threat: 0.0 for threat in self.threat_types}
            }
        
        try:
            # Escalar características
            features_scaled = self.scaler.transform(features)
            
            # Predecir
            prediction = self.model.predict(features_scaled)[0]
            probabilities = self.model.predict_proba(features_scaled)[0]
            
            # Decodificar etiqueta
            threat_type = self.label_encoder.inverse_transform([prediction])[0]
            confidence = probabilities[prediction]
            
            # Obtener todas las probabilidades
            all_probs = {}
            for i, threat in enumerate(self.label_encoder.classes_):
                if i < len(probabilities):
                    all_probs[threat] = float(probabilities[i])
            
            return {
                'threat_type': str(threat_type),
                'confidence': float(confidence),
                'all_probabilities': all_probs,
                'method': 'svm_multiclass'
            }
        except Exception as e:
            logger.error(f"Error en predicción de tipo de amenaza: {e}")
            return {
                'threat_type': 'UNKNOWN',
                'confidence': 0.0,
                'all_probabilities': {threat: 0.0 for threat in self.threat_types}
            }
    
    def train(self, X: np.ndarray, y: List[str], test_size: float = 0.2) -> Dict[str, Any]:
        """
        Entrena el modelo SVM multi-clase
        
        Args:
            X: Características (n_samples, n_features)
            y: Etiquetas de tipo de amenaza (n_samples,) - strings
            test_size: Proporción de datos de prueba
        """
        try:
            # Codificar etiquetas
            y_encoded = self.label_encoder.fit_transform(y)
            
            # Dividir datos
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_encoded, test_size=test_size, random_state=42, stratify=y_encoded
            )
            
            # Escalar características
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Entrenar modelo
            logger.info(f"Entrenando SVM multi-clase con {len(X_train)} muestras...")
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluar
            y_pred = self.model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            # Reporte de clasificación
            class_names = self.label_encoder.classes_
            class_report = classification_report(
                y_test, y_pred,
                target_names=class_names,
                output_dict=True
            )
            
            self.is_trained = True
            
            # Guardar modelo
            self._save_model()
            
            return {
                'accuracy': float(accuracy),
                'classification_report': class_report,
                'n_train_samples': len(X_train),
                'n_test_samples': len(X_test),
                'threat_types': list(class_names)
            }
            
        except Exception as e:
            logger.error(f"Error entrenando modelo: {e}")
            raise
    
    def _save_model(self):
        """Guarda el modelo, scaler y label encoder"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            joblib.dump(self.label_encoder, self.label_encoder_path)
            
            logger.info(f"Modelo de clasificación de amenazas guardado en {self.model_path}")
        except Exception as e:
            logger.error(f"Error guardando modelo: {e}")
    
    def _load_model(self):
        """Carga el modelo, scaler y label encoder si existen"""
        try:
            if (os.path.exists(self.model_path) and 
                os.path.exists(self.scaler_path) and
                os.path.exists(self.label_encoder_path)):
                
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                self.label_encoder = joblib.load(self.label_encoder_path)
                self.is_trained = True
                logger.info(f"Modelo de clasificación de amenazas cargado desde {self.model_path}")
        except Exception as e:
            logger.warning(f"No se pudo cargar modelo de clasificación de amenazas: {e}. Se usará modelo sin entrenar.")
            self.is_trained = False

