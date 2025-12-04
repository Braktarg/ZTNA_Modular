#!/usr/bin/env python3
"""
Script para descargar y preparar datasets públicos de seguridad
para entrenar y probar los modelos SVM
"""

import os
import sys
import requests
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Tuple
import zipfile
import json

# Agregar path del proyecto
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatasetDownloader:
    """Descargador y preparador de datasets"""
    
    def __init__(self, datasets_dir: str = 'data/datasets'):
        self.datasets_dir = Path(datasets_dir)
        self.datasets_dir.mkdir(parents=True, exist_ok=True)
    
    def download_file(self, url: str, filename: str) -> bool:
        """Descarga un archivo desde URL"""
        try:
            filepath = self.datasets_dir / filename
            
            if filepath.exists():
                logger.info(f"Archivo ya existe: {filename}")
                return True
            
            logger.info(f"Descargando {filename} desde {url}...")
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            percent = (downloaded / total_size) * 100
                            print(f"\r  Progreso: {percent:.1f}%", end='', flush=True)
            
            print()  # Nueva línea
            logger.info(f"✓ Descargado: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error descargando {filename}: {e}")
            return False
    
    def download_cicids2017(self):
        """Descarga dataset CICIDS2017 (Intrusion Detection)"""
        logger.info("=" * 60)
        logger.info("Dataset: CICIDS2017")
        logger.info("=" * 60)
        logger.info("Descripción: Dataset de detección de intrusiones con varios tipos de ataques")
        logger.info("URL: https://www.unb.ca/cic/datasets/ids-2017.html")
        logger.info("Tamaño: ~3GB")
        logger.info("")
        logger.info("⚠️  Este dataset es grande. Descarga manual recomendada:")
        logger.info("   1. Visita: https://www.unb.ca/cic/datasets/ids-2017.html")
        logger.info("   2. Descarga los archivos CSV")
        logger.info("   3. Colócalos en: data/datasets/cicids2017/")
        logger.info("")
        return False
    
    def download_kaggle_http_attacks(self):
        """Intenta descargar dataset de ataques HTTP desde Kaggle"""
        logger.info("=" * 60)
        logger.info("Dataset: HTTP Attack Dataset (Kaggle)")
        logger.info("=" * 60)
        logger.info("Descripción: Requests HTTP etiquetados como ataque o normal")
        logger.info("URL: https://www.kaggle.com/datasets")
        logger.info("")
        logger.info("⚠️  Requiere cuenta de Kaggle y API key:")
        logger.info("   1. Instalar: pip install kaggle")
        logger.info("   2. Configurar API key en ~/.kaggle/kaggle.json")
        logger.info("   3. Buscar: 'http attack dataset' o 'web attack dataset'")
        logger.info("")
        return False
    
    def create_synthetic_enhanced_dataset(self):
        """Crea un dataset sintético mejorado basado en patrones reales"""
        logger.info("=" * 60)
        logger.info("Creando Dataset Sintético Mejorado")
        logger.info("=" * 60)
        
        # Dataset para Risk Classifier
        self._create_risk_dataset()
        
        # Dataset para Attack Classifier
        self._create_attack_dataset()
        
        # Dataset para Threat Classifier
        self._create_threat_dataset()
        
        logger.info("✓ Datasets sintéticos mejorados creados")
        return True
    
    def _create_risk_dataset(self):
        """Crea dataset de riesgo más realista"""
        logger.info("Creando dataset de riesgo...")
        
        n_samples = 5000
        data = []
        
        # LOW RISK (25%)
        for i in range(n_samples // 4):
            data.append({
                'location_score': np.random.uniform(0, 0.3),
                'device_score': np.random.uniform(0, 0.2),
                'behavior_score': np.random.uniform(0, 0.2),
                'user_score': np.random.uniform(0, 0.2),
                'resource_score': np.random.uniform(0, 0.2),
                'hour': np.random.randint(8, 18),
                'access_frequency': np.random.randint(1, 20),
                'location_changes': 0,
                'request_size': np.random.randint(100, 1000),
                'suspicious_headers': 0,
                'risk_level': 'LOW'
            })
        
        # MEDIUM RISK (25%)
        for i in range(n_samples // 4):
            data.append({
                'location_score': np.random.uniform(0.3, 0.6),
                'device_score': np.random.uniform(0.2, 0.5),
                'behavior_score': np.random.uniform(0.2, 0.5),
                'user_score': np.random.uniform(0.2, 0.4),
                'resource_score': np.random.uniform(0.2, 0.5),
                'hour': np.random.choice([h for h in range(24) if h < 6 or h > 22] + list(range(8, 18))),
                'access_frequency': np.random.randint(20, 80),
                'location_changes': np.random.randint(0, 2),
                'request_size': np.random.randint(500, 2000),
                'suspicious_headers': np.random.randint(0, 2),
                'risk_level': 'MEDIUM'
            })
        
        # HIGH RISK (25%)
        for i in range(n_samples // 4):
            data.append({
                'location_score': np.random.uniform(0.6, 0.9),
                'device_score': np.random.uniform(0.5, 0.8),
                'behavior_score': np.random.uniform(0.5, 0.8),
                'user_score': np.random.uniform(0.4, 0.7),
                'resource_score': np.random.uniform(0.5, 0.8),
                'hour': np.random.choice([h for h in range(24) if h < 6 or h > 22]),
                'access_frequency': np.random.randint(80, 150),
                'location_changes': np.random.randint(2, 5),
                'request_size': np.random.randint(2000, 5000),
                'suspicious_headers': np.random.randint(2, 5),
                'risk_level': 'HIGH'
            })
        
        # CRITICAL RISK (25%)
        for i in range(n_samples // 4):
            data.append({
                'location_score': np.random.uniform(0.8, 1.0),
                'device_score': np.random.uniform(0.8, 1.0),
                'behavior_score': np.random.uniform(0.8, 1.0),
                'user_score': np.random.uniform(0.7, 1.0),
                'resource_score': np.random.uniform(0.8, 1.0),
                'hour': np.random.choice([h for h in range(24) if h < 5 or h > 23]),
                'access_frequency': np.random.randint(150, 300),
                'location_changes': np.random.randint(5, 10),
                'request_size': np.random.randint(5000, 10000),
                'suspicious_headers': np.random.randint(5, 10),
                'risk_level': 'CRITICAL'
            })
        
        df = pd.DataFrame(data)
        df = df.sample(frac=1).reset_index(drop=True)  # Mezclar
        
        output_path = self.datasets_dir / 'risk_dataset.csv'
        df.to_csv(output_path, index=False)
        logger.info(f"✓ Dataset de riesgo guardado: {output_path} ({len(df)} muestras)")
    
    def _create_attack_dataset(self):
        """Crea dataset de ataques más realista"""
        logger.info("Creando dataset de ataques...")
        
        n_samples = 10000
        data = []
        
        # Patrones de ataques reales
        attack_patterns = {
            'xss': [
                "<script>alert('XSS')</script>",
                "<img src=x onerror=alert(1)>",
                "javascript:alert(document.cookie)",
                "<svg onload=alert(1)>",
                "<iframe src=javascript:alert(1)>",
                "';alert(String.fromCharCode(88,83,83))//",
                "<body onload=alert('XSS')>",
                "<input onfocus=alert(1) autofocus>",
                "<select onfocus=alert(1) autofocus>",
                "<textarea onfocus=alert(1) autofocus>"
            ],
            'sql': [
                "' OR '1'='1",
                "'; DROP TABLE users--",
                "' UNION SELECT * FROM users--",
                "admin'--",
                "' OR 1=1--",
                "'; EXEC xp_cmdshell('dir')--",
                "' AND 1=1--",
                "1' OR '1'='1",
                "' OR 'a'='a",
                "admin' OR '1'='1'--"
            ],
            'path': [
                "../../etc/passwd",
                "..\\..\\windows\\system32",
                "/etc/shadow",
                "....//....//etc/passwd",
                "..%2F..%2Fetc%2Fpasswd",
                "..%5C..%5Cwindows%5Csystem32",
                "../../../etc/passwd",
                "..\\..\\..\\windows\\system32\\config\\sam"
            ],
            'command': [
                "; cat /etc/passwd",
                "| whoami",
                "& dir",
                "; ls -la",
                "`id`",
                "$(whoami)",
                "; uname -a",
                "| cat /etc/passwd"
            ]
        }
        
        normal_patterns = [
            "user=john&password=secret123",
            "action=login&username=test&token=abc123",
            "GET /api/users HTTP/1.1",
            "POST /api/auth/login",
            "Content-Type: application/json",
            "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
            "Accept: application/json",
            "X-Requested-With: XMLHttpRequest",
            "id=123&name=test",
            "page=1&limit=10"
        ]
        
        # Generar ataques (50%)
        for i in range(n_samples // 2):
            attack_type = np.random.choice(list(attack_patterns.keys()))
            pattern = np.random.choice(attack_patterns[attack_type])
            
            # Variar el payload
            if np.random.random() > 0.3:
                noise = ''.join(np.random.choice(list('abcdefghijklmnopqrstuvwxyz0123456789'), 
                                                 size=np.random.randint(5, 30)))
                payload = noise + pattern + noise
            else:
                payload = pattern + "&param=" + str(np.random.randint(1, 1000))
            
            payload_len = len(payload)
            special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
            entropy = self._calculate_entropy(payload)
            
            data.append({
                'payload': payload,
                'payload_len': payload_len,
                'entropy': entropy,
                'special_chars_ratio': special_chars / max(payload_len, 1),
                'alnum_ratio': sum(c.isalnum() for c in payload) / max(payload_len, 1),
                'num_headers': np.random.randint(5, 15),
                'query_len': np.random.randint(0, 200),
                'num_params': np.random.randint(1, 5),
                'is_attack': 1,
                'attack_type': attack_type
            })
        
        # Generar normales (50%)
        for i in range(n_samples // 2):
            pattern = np.random.choice(normal_patterns)
            payload = pattern + "&param=" + str(np.random.randint(1, 1000))
            
            payload_len = len(payload)
            special_chars = len([c for c in payload if not (c.isalnum() or c.isspace())])
            entropy = self._calculate_entropy(payload)
            
            data.append({
                'payload': payload,
                'payload_len': payload_len,
                'entropy': entropy,
                'special_chars_ratio': special_chars / max(payload_len, 1),
                'alnum_ratio': sum(c.isalnum() for c in payload) / max(payload_len, 1),
                'num_headers': np.random.randint(8, 20),
                'query_len': np.random.randint(0, 100),
                'num_params': np.random.randint(1, 3),
                'is_attack': 0,
                'attack_type': 'NONE'
            })
        
        df = pd.DataFrame(data)
        df = df.sample(frac=1).reset_index(drop=True)  # Mezclar
        
        output_path = self.datasets_dir / 'attack_dataset.csv'
        df.to_csv(output_path, index=False)
        logger.info(f"✓ Dataset de ataques guardado: {output_path} ({len(df)} muestras)")
    
    def _create_threat_dataset(self):
        """Crea dataset de tipos de amenazas más realista"""
        logger.info("Creando dataset de tipos de amenazas...")
        
        n_samples = 5000
        data = []
        
        threat_types = ['XSS', 'SQL_INJECTION', 'SESSION_HIJACKING', 'CSRF', 'API_ABUSE', 'PATH_TRAVERSAL', 'NONE']
        samples_per_class = n_samples // len(threat_types)
        
        for threat_type in threat_types:
            for i in range(samples_per_class):
                if threat_type == 'XSS':
                    features = {
                        'payload_len': np.random.randint(50, 300),
                        'entropy': np.random.uniform(4, 7),
                        'special_chars_ratio': np.random.uniform(0.15, 0.35),
                        'sql_score': np.random.uniform(0.0, 0.2),
                        'xss_score': np.random.uniform(0.7, 1.0),  # ALTO
                        'session_score': np.random.uniform(0.0, 0.2),
                        'method_value': np.random.uniform(0.0, 0.5),
                        'num_params': np.random.uniform(0.0, 0.3),
                        'headers_size': np.random.uniform(0.0, 0.4),
                        'csrf_score': np.random.uniform(0.0, 0.3),
                        'threat_type': threat_type
                    }
                elif threat_type == 'SQL_INJECTION':
                    features = {
                        'payload_len': np.random.randint(20, 150),
                        'entropy': np.random.uniform(3, 6),
                        'special_chars_ratio': np.random.uniform(0.05, 0.25),
                        'sql_score': np.random.uniform(0.7, 1.0),  # ALTO
                        'xss_score': np.random.uniform(0.0, 0.2),
                        'session_score': np.random.uniform(0.0, 0.2),
                        'method_value': np.random.uniform(0.0, 0.5),
                        'num_params': np.random.uniform(0.0, 0.3),
                        'headers_size': np.random.uniform(0.0, 0.4),
                        'csrf_score': np.random.uniform(0.0, 0.3),
                        'threat_type': threat_type
                    }
                elif threat_type == 'SESSION_HIJACKING':
                    features = {
                        'payload_len': np.random.randint(30, 120),
                        'entropy': np.random.uniform(2, 5),
                        'special_chars_ratio': np.random.uniform(0.05, 0.15),
                        'sql_score': np.random.uniform(0.0, 0.2),
                        'xss_score': np.random.uniform(0.0, 0.2),
                        'session_score': np.random.uniform(0.6, 1.0),  # ALTO
                        'method_value': np.random.uniform(0.0, 0.5),
                        'num_params': np.random.uniform(0.0, 0.3),
                        'headers_size': np.random.uniform(0.3, 0.7),
                        'csrf_score': np.random.uniform(0.0, 0.3),
                        'threat_type': threat_type
                    }
                elif threat_type == 'CSRF':
                    features = {
                        'payload_len': np.random.randint(10, 80),
                        'entropy': np.random.uniform(1, 4),
                        'special_chars_ratio': np.random.uniform(0.0, 0.1),
                        'sql_score': np.random.uniform(0.0, 0.1),
                        'xss_score': np.random.uniform(0.0, 0.1),
                        'session_score': np.random.uniform(0.0, 0.2),
                        'method_value': np.random.uniform(0.25, 1.0),  # POST/PUT/DELETE
                        'num_params': np.random.uniform(0.0, 0.2),
                        'headers_size': np.random.uniform(0.0, 0.3),
                        'csrf_score': np.random.uniform(0.0, 0.1),  # BAJO (token ausente)
                        'threat_type': threat_type
                    }
                elif threat_type == 'API_ABUSE':
                    features = {
                        'payload_len': np.random.randint(30, 200),
                        'entropy': np.random.uniform(2, 5),
                        'special_chars_ratio': np.random.uniform(0.05, 0.2),
                        'sql_score': np.random.uniform(0.0, 0.3),
                        'xss_score': np.random.uniform(0.0, 0.3),
                        'session_score': np.random.uniform(0.0, 0.3),
                        'method_value': np.random.uniform(0.5, 1.0),  # Métodos peligrosos
                        'num_params': np.random.uniform(0.2, 0.8),
                        'headers_size': np.random.uniform(0.0, 0.5),
                        'csrf_score': np.random.uniform(0.0, 0.3),
                        'threat_type': threat_type
                    }
                elif threat_type == 'PATH_TRAVERSAL':
                    features = {
                        'payload_len': np.random.randint(10, 100),
                        'entropy': np.random.uniform(1, 4),
                        'special_chars_ratio': np.random.uniform(0.05, 0.2),
                        'sql_score': np.random.uniform(0.0, 0.2),
                        'xss_score': np.random.uniform(0.0, 0.2),
                        'session_score': np.random.uniform(0.0, 0.2),
                        'method_value': np.random.uniform(0.0, 0.5),
                        'num_params': np.random.uniform(0.0, 0.3),
                        'headers_size': np.random.uniform(0.0, 0.4),
                        'csrf_score': np.random.uniform(0.0, 0.3),
                        'threat_type': threat_type
                    }
                else:  # NONE
                    features = {
                        'payload_len': np.random.randint(20, 500),
                        'entropy': np.random.uniform(1, 4),
                        'special_chars_ratio': np.random.uniform(0.0, 0.1),
                        'sql_score': np.random.uniform(0.0, 0.1),
                        'xss_score': np.random.uniform(0.0, 0.1),
                        'session_score': np.random.uniform(0.0, 0.1),
                        'method_value': np.random.uniform(0.0, 0.5),
                        'num_params': np.random.uniform(0.0, 0.3),
                        'headers_size': np.random.uniform(0.0, 0.4),
                        'csrf_score': np.random.uniform(0.5, 1.0),  # ALTO (token presente)
                        'threat_type': threat_type
                    }
                
                data.append(features)
        
        df = pd.DataFrame(data)
        df = df.sample(frac=1).reset_index(drop=True)  # Mezclar
        
        output_path = self.datasets_dir / 'threat_dataset.csv'
        df.to_csv(output_path, index=False)
        logger.info(f"✓ Dataset de amenazas guardado: {output_path} ({len(df)} muestras)")
    
    def _calculate_entropy(self, text: str) -> float:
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
    
    def list_available_datasets(self):
        """Lista datasets disponibles y sus URLs"""
        datasets_info = {
            'CICIDS2017': {
                'url': 'https://www.unb.ca/cic/datasets/ids-2017.html',
                'description': 'Dataset de detección de intrusiones con múltiples tipos de ataques',
                'size': '~3GB',
                'format': 'CSV',
                'download': 'manual'
            },
            'CICIDS2018': {
                'url': 'https://www.unb.ca/cic/datasets/ids-2018.html',
                'description': 'Dataset actualizado de detección de intrusiones',
                'size': '~5GB',
                'format': 'CSV',
                'download': 'manual'
            },
            'NSL-KDD': {
                'url': 'https://www.unb.ca/cic/datasets/nsl.html',
                'description': 'Dataset clásico de detección de intrusiones (versión mejorada de KDD99)',
                'size': '~50MB',
                'format': 'CSV',
                'download': 'manual'
            },
            'Kaggle HTTP Attacks': {
                'url': 'https://www.kaggle.com/datasets',
                'description': 'Varios datasets de ataques HTTP en Kaggle',
                'size': 'Variable',
                'format': 'CSV',
                'download': 'kaggle_api',
                'search_terms': ['http attack', 'web attack', 'sql injection dataset', 'xss dataset']
            },
            'OWASP ModSecurity Core Rule Set': {
                'url': 'https://github.com/coreruleset/coreruleset',
                'description': 'Reglas de ModSecurity con ejemplos de ataques',
                'size': 'Variable',
                'format': 'Text/Logs',
                'download': 'git'
            },
            'Web Application Attack Dataset (WAAD)': {
                'url': 'https://github.com/faizann24/Web-Attack-Dataset',
                'description': 'Dataset de ataques a aplicaciones web',
                'size': '~100MB',
                'format': 'CSV',
                'download': 'git'
            }
        }
        
        print("=" * 70)
        print("DATASETS PÚBLICOS DISPONIBLES PARA SEGURIDAD")
        print("=" * 70)
        print()
        
        for name, info in datasets_info.items():
            print(f"📦 {name}")
            print(f"   Descripción: {info['description']}")
            print(f"   URL: {info['url']}")
            print(f"   Tamaño: {info['size']}")
            print(f"   Formato: {info['format']}")
            print(f"   Descarga: {info['download']}")
            if 'search_terms' in info:
                print(f"   Términos de búsqueda: {', '.join(info['search_terms'])}")
            print()
        
        return datasets_info

def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Descargar y preparar datasets para SVM')
    parser.add_argument('--list', action='store_true', help='Listar datasets disponibles')
    parser.add_argument('--create-synthetic', action='store_true', 
                       help='Crear datasets sintéticos mejorados')
    parser.add_argument('--all', action='store_true', 
                       help='Crear todos los datasets sintéticos')
    
    args = parser.parse_args()
    
    downloader = DatasetDownloader()
    
    if args.list:
        downloader.list_available_datasets()
        return
    
    if args.create_synthetic or args.all:
        downloader.create_synthetic_enhanced_dataset()
        print("\n" + "=" * 70)
        print("✓ Datasets sintéticos mejorados creados en data/datasets/")
        print("=" * 70)
        print("\nArchivos creados:")
        print("  - risk_dataset.csv (5,000 muestras)")
        print("  - attack_dataset.csv (10,000 muestras)")
        print("  - threat_dataset.csv (5,000 muestras)")
        print("\nPara usar estos datasets:")
        print("  python scripts/train_with_datasets.py")
        return
    
    # Modo interactivo
    print("=" * 70)
    print("DESCARGADOR DE DATASETS PARA SVM")
    print("=" * 70)
    print()
    print("Opciones:")
    print("  1. Listar datasets públicos disponibles")
    print("  2. Crear datasets sintéticos mejorados")
    print()
    print("Comandos:")
    print("  python scripts/download_datasets.py --list")
    print("  python scripts/download_datasets.py --create-synthetic")
    print()

if __name__ == "__main__":
    main()


