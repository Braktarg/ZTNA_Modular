#!/usr/bin/env python3
"""
SVM Attack Classifier - Clasificador SVM para detección de ataques
Complementa el sistema de 87 patrones
"""

import numpy as np
import logging
from typing import Dict, Any, List, Optional
import os
import joblib
from sklearn.svm import SVC
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

logger = logging.getLogger(__name__)

class SVMAttackClassifier:
    """
    Clasificador SVM para detección de ataques
    Complementa el sistema de 87 patrones
    """
    
    def __init__(self, model_path: Optional[str] = None, C: float = 0.1, gamma: str = 'scale'):
        """
        Inicializa el clasificador SVM
        
        Args:
            model_path: Ruta para guardar/cargar el modelo
            C: Parámetro de regularización (0.1 para reducir overfitting con datos sintéticos)
            gamma: Parámetro del kernel
        """
        self.model = SVC(
            kernel='rbf',
            C=C,  # C más bajo para reducir overfitting
            gamma=gamma,
            probability=True,
            random_state=42,
            class_weight='balanced'  # Balancear clases
        )
        self.vectorizer = TfidfVectorizer(
            max_features=100,
            ngram_range=(1, 3),  # Unigramas, bigramas, trigramas
            analyzer='char_wb',  # Análisis a nivel de caracteres
            lowercase=True
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self.model_path = model_path or 'data/models/svm_attack_classifier.joblib'
        self.vectorizer_path = model_path.replace('.joblib', '_vectorizer.joblib') if model_path else 'data/models/svm_attack_classifier_vectorizer.joblib'
        self.scaler_path = model_path.replace('.joblib', '_scaler.joblib') if model_path else 'data/models/svm_attack_classifier_scaler.joblib'
        
        # Cargar modelo si existe
        self._load_model()
    
    def extract_request_features(self, request_data: Dict[str, Any]) -> np.ndarray:
        """
        Extrae características del request:
        1. TF-IDF del payload (vectorizado)
        2. Longitud del payload
        3. Entropía del payload (medida de aleatoriedad)
        4. Número de caracteres especiales
        5. Ratio de caracteres alfanuméricos
        6. Número de headers
        7. Tamaño del query string
        8. Número de parámetros
        """
        try:
            payload = str(request_data.get('payload', ''))
            headers = request_data.get('headers', {})
            query_string = str(request_data.get('query_string', ''))
            
            # Características numéricas
            payload_len = len(payload)
            entropy = self._calculate_entropy(payload)
            special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
            special_chars_ratio = special_chars / max(payload_len, 1)
            alnum_ratio = sum(c.isalnum() for c in payload) / max(payload_len, 1)
            num_headers = len(headers)
            query_len = len(query_string)
            num_params = len(query_string.split('&')) if query_string else 0
            
            # TF-IDF del payload (requiere entrenamiento previo)
            tfidf_features = np.zeros(100)  # Default: 100 features
            if self.is_trained and payload:
                try:
                    tfidf_features = self.vectorizer.transform([payload]).toarray()[0]
                except:
                    pass
            
            # Combinar características
            numeric_features = np.array([
                payload_len / 10000.0,  # Normalizar
                entropy,
                special_chars_ratio,
                alnum_ratio,
                num_headers / 50.0,  # Normalizar
                query_len / 1000.0,  # Normalizar
                num_params / 20.0  # Normalizar
            ])
            
            features = np.concatenate([numeric_features, tfidf_features])
            return features.reshape(1, -1)
            
        except Exception as e:
            logger.error(f"Error extrayendo características de request: {e}")
            return np.zeros((1, 107))  # 7 numéricas + 100 TF-IDF
    
    def _calculate_entropy(self, text: str) -> float:
        """Calcula la entropía de Shannon del texto"""
        if not text:
            return 0.0
        
        try:
            # Contar frecuencias de caracteres
            char_counts = {}
            for char in text:
                char_counts[char] = char_counts.get(char, 0) + 1
            
            # Calcular entropía
            length = len(text)
            entropy = 0.0
            for count in char_counts.values():
                probability = count / length
                if probability > 0:
                    entropy -= probability * np.log2(probability)
            
            return entropy
        except:
            return 0.0
    
    def predict_attack(self, features: np.ndarray) -> Dict[str, Any]:
        """
        Predice si el request es un ataque
        """
        if not self.is_trained:
            return {
                'is_attack': False,
                'confidence': 0.5,
                'method': 'fallback',
                'attack_probability': 0.0
            }
        
        try:
            # Escalar características
            features_scaled = self.scaler.transform(features)
            
            # Predecir
            prediction = self.model.predict(features_scaled)[0]
            probabilities = self.model.predict_proba(features_scaled)[0]
            confidence = probabilities[prediction]
            
            # prediction: 0 = no ataque, 1 = ataque
            is_attack = bool(prediction)
            attack_probability = probabilities[1] if len(probabilities) > 1 else 0.0
            
            return {
                'is_attack': is_attack,
                'confidence': float(confidence),
                'method': 'svm',
                'attack_probability': float(attack_probability),
                'probabilities': {
                    'no_attack': float(probabilities[0]) if len(probabilities) > 0 else 0.0,
                    'attack': float(attack_probability)
                }
            }
        except Exception as e:
            logger.error(f"Error en predicción de ataque: {e}")
            return {
                'is_attack': False,
                'confidence': 0.5,
                'method': 'error_fallback',
                'attack_probability': 0.0
            }
    
    def train(self, X_text: List[str], X_numeric: np.ndarray, y: np.ndarray, 
              test_size: float = 0.2) -> Dict[str, Any]:
        """
        Entrena el modelo SVM
        
        Args:
            X_text: Lista de payloads (strings)
            X_numeric: Características numéricas (n_samples, n_numeric_features)
            y: Etiquetas (n_samples,) - 0=no ataque, 1=ataque
            test_size: Proporción de datos de prueba
        """
        try:
            # Vectorizar textos
            logger.info("Vectorizando textos con TF-IDF...")
            X_tfidf = self.vectorizer.fit_transform(X_text).toarray()
            
            # Combinar características
            X_combined = np.hstack([X_numeric, X_tfidf])
            
            # Dividir datos
            X_train, X_test, y_train, y_test = train_test_split(
                X_combined, y, test_size=test_size, random_state=42, stratify=y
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
            class_report = classification_report(
                y_test, y_pred,
                target_names=['No Attack', 'Attack'],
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
        """Guarda el modelo, vectorizer y scaler"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.vectorizer, self.vectorizer_path)
            joblib.dump(self.scaler, self.scaler_path)
            
            logger.info(f"Modelo de ataque guardado en {self.model_path}")
        except Exception as e:
            logger.error(f"Error guardando modelo: {e}")
    
    def _load_model(self):
        """Carga el modelo, vectorizer y scaler si existen"""
        try:
            if (os.path.exists(self.model_path) and 
                os.path.exists(self.vectorizer_path) and
                os.path.exists(self.scaler_path)):
                
                self.model = joblib.load(self.model_path)
                self.vectorizer = joblib.load(self.vectorizer_path)
                self.scaler = joblib.load(self.scaler_path)
                self.is_trained = True
                logger.info(f"Modelo de ataque cargado desde {self.model_path}")
        except Exception as e:
            logger.warning(f"No se pudo cargar modelo de ataque: {e}. Se usará modelo sin entrenar.")
            self.is_trained = False

