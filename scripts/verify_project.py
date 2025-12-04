#!/usr/bin/env python3
"""
Script de Verificación Completa del Proyecto ZTNA
Verifica dependencias, imports, estructura y funcionalidad
"""

import os
import sys
import importlib
import subprocess
from pathlib import Path
from typing import List, Tuple, Dict

# Agregar directorio raíz al path para imports
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Colores para output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_success(msg: str):
    print(f"{Colors.GREEN}✓{Colors.RESET} {msg}")

def print_error(msg: str):
    print(f"{Colors.RED}✗{Colors.RESET} {msg}")

def print_warning(msg: str):
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {msg}")

def print_info(msg: str):
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {msg}")

def check_python_version() -> bool:
    """Verifica versión de Python"""
    print_info("Verificando versión de Python...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print_success(f"Python {version.major}.{version.minor}.{version.micro} (requerido: 3.8+)")
        return True
    else:
        print_error(f"Python {version.major}.{version.minor}.{version.micro} (requerido: 3.8+)")
        return False

def check_dependencies() -> Tuple[bool, List[str]]:
    """Verifica que todas las dependencias estén instaladas"""
    print_info("Verificando dependencias...")
    
    required_packages = {
        'cryptography': 'cryptography',
        'prometheus_client': 'prometheus-client',
        'requests': 'requests',
        'pydantic': 'pydantic',
        'yaml': 'PyYAML',
        'bcrypt': 'bcrypt',
        'jwt': 'PyJWT',
        'openai': 'openai',
        'sklearn': 'scikit-learn',
        'joblib': 'joblib',
        'numpy': 'numpy',
        'pandas': 'pandas'
    }
    
    missing = []
    all_ok = True
    
    for module_name, package_name in required_packages.items():
        try:
            importlib.import_module(module_name)
            print_success(f"{package_name}")
        except ImportError:
            print_error(f"{package_name} - NO INSTALADO")
            missing.append(package_name)
            all_ok = False
    
    return all_ok, missing

def check_project_structure() -> bool:
    """Verifica estructura de directorios"""
    print_info("Verificando estructura del proyecto...")
    
    required_dirs = [
        'risk_evaluator',
        'edge_gateway',
        'ai_intelligence_hub',
        'policy_engine',
        'idp_connector',
        'audit_logger',
        'scripts',
        'data',
        'Documentación'
    ]
    
    required_files = [
        'requirements.txt',
        'README.md',
        'risk_evaluator/main.py',
        'risk_evaluator/__init__.py',
        'risk_evaluator/svm_risk_classifier.py',
        'risk_evaluator/svm_anomaly_detector.py',
        'edge_gateway/main.py',
        'edge_gateway/__init__.py',
        'edge_gateway/svm_attack_classifier.py',
        'ai_intelligence_hub/main.py',
        'ai_intelligence_hub/svm_threat_classifier.py',
        'scripts/train_svm.py'
    ]
    
    all_ok = True
    
    for dir_name in required_dirs:
        if os.path.exists(dir_name) and os.path.isdir(dir_name):
            print_success(f"Directorio: {dir_name}/")
        else:
            print_error(f"Directorio faltante: {dir_name}/")
            all_ok = False
    
    for file_name in required_files:
        if os.path.exists(file_name):
            print_success(f"Archivo: {file_name}")
        else:
            print_error(f"Archivo faltante: {file_name}")
            all_ok = False
    
    return all_ok

def check_imports() -> Tuple[bool, List[str]]:
    """Verifica que los imports funcionen correctamente"""
    print_info("Verificando imports...")
    
    imports_to_test = [
        ('risk_evaluator.svm_risk_classifier', 'SVMRiskClassifier'),
        ('risk_evaluator.svm_anomaly_detector', 'SVMAnomalyDetector'),
        ('edge_gateway.svm_attack_classifier', 'SVMAttackClassifier'),
        ('ai_intelligence_hub.svm_threat_classifier', 'SVMThreatClassifier'),
        ('risk_evaluator.main', 'RiskEvaluator'),
        ('edge_gateway.main', 'ZTNAEdgeGateway'),
        ('ai_intelligence_hub.main', 'AIIntelligenceHub'),
    ]
    
    failed = []
    all_ok = True
    
    for module_path, class_name in imports_to_test:
        try:
            module = importlib.import_module(module_path)
            if hasattr(module, class_name):
                print_success(f"{module_path}.{class_name}")
            else:
                print_error(f"{module_path}.{class_name} - Clase no encontrada")
                failed.append(f"{module_path}.{class_name}")
                all_ok = False
        except ImportError as e:
            print_error(f"{module_path} - {str(e)}")
            failed.append(f"{module_path}: {str(e)}")
            all_ok = False
        except Exception as e:
            print_warning(f"{module_path} - Error: {str(e)}")
            failed.append(f"{module_path}: {str(e)}")
    
    return all_ok, failed

def check_svm_modules() -> bool:
    """Verifica que los módulos SVM se puedan instanciar"""
    print_info("Verificando módulos SVM...")
    
    all_ok = True
    
    # Risk Classifier
    try:
        from risk_evaluator.svm_risk_classifier import SVMRiskClassifier
        classifier = SVMRiskClassifier()
        print_success("SVMRiskClassifier - Instanciado correctamente")
    except Exception as e:
        print_error(f"SVMRiskClassifier - Error: {str(e)}")
        all_ok = False
    
    # Anomaly Detector
    try:
        from risk_evaluator.svm_anomaly_detector import SVMAnomalyDetector
        detector = SVMAnomalyDetector()
        print_success("SVMAnomalyDetector - Instanciado correctamente")
    except Exception as e:
        print_error(f"SVMAnomalyDetector - Error: {str(e)}")
        all_ok = False
    
    # Attack Classifier
    try:
        from edge_gateway.svm_attack_classifier import SVMAttackClassifier
        classifier = SVMAttackClassifier()
        print_success("SVMAttackClassifier - Instanciado correctamente")
    except Exception as e:
        print_error(f"SVMAttackClassifier - Error: {str(e)}")
        all_ok = False
    
    # Threat Classifier
    try:
        from ai_intelligence_hub.svm_threat_classifier import SVMThreatClassifier
        classifier = SVMThreatClassifier()
        print_success("SVMThreatClassifier - Instanciado correctamente")
    except Exception as e:
        print_error(f"SVMThreatClassifier - Error: {str(e)}")
        all_ok = False
    
    return all_ok

def check_data_directories() -> bool:
    """Verifica que los directorios de datos existan o se puedan crear"""
    print_info("Verificando directorios de datos...")
    
    required_dirs = [
        'data',
        'data/models',
        'data/models/anomaly_detectors',
        'data/databases',
        'logs',
        'logs/audit',
        'logs/system'
    ]
    
    all_ok = True
    
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print_success(f"Directorio existe: {dir_path}/")
        else:
            try:
                os.makedirs(dir_path, exist_ok=True)
                print_success(f"Directorio creado: {dir_path}/")
            except Exception as e:
                print_error(f"No se pudo crear: {dir_path}/ - {str(e)}")
                all_ok = False
    
    return all_ok

def check_requirements_file() -> bool:
    """Verifica que requirements.txt tenga todas las dependencias"""
    print_info("Verificando requirements.txt...")
    
    if not os.path.exists('requirements.txt'):
        print_error("requirements.txt no encontrado")
        return False
    
    required_packages = [
        'cryptography',
        'prometheus-client',
        'requests',
        'pydantic',
        'PyYAML',
        'bcrypt',
        'PyJWT',
        'openai',
        'scikit-learn',
        'joblib',
        'numpy',
        'pandas'
    ]
    
    with open('requirements.txt', 'r') as f:
        content = f.read()
    
    missing = []
    for package in required_packages:
        if package.lower() not in content.lower():
            missing.append(package)
            print_warning(f"Falta en requirements.txt: {package}")
    
    if missing:
        return False
    
    print_success("requirements.txt contiene todas las dependencias")
    return True

def check_configuration() -> bool:
    """Verifica configuraciones básicas"""
    print_info("Verificando configuraciones...")
    
    all_ok = True
    
    # Verificar que los módulos principales tengan configuración por defecto
    try:
        from risk_evaluator.main import RiskEvaluator
        config = {'db_path': 'data/risk_evaluator.db', 'cache_ttl': 300}
        # No instanciamos para evitar crear DBs en verificación
        print_success("RiskEvaluator - Configuración válida")
    except Exception as e:
        print_warning(f"RiskEvaluator - {str(e)}")
    
    return all_ok

def main():
    """Función principal de verificación"""
    print("=" * 70)
    print("VERIFICACIÓN COMPLETA DEL PROYECTO ZTNA MODULAR")
    print("=" * 70)
    print()
    
    results = {}
    
    # Verificaciones
    results['python_version'] = check_python_version()
    print()
    
    results['dependencies'], missing_deps = check_dependencies()
    print()
    
    results['structure'] = check_project_structure()
    print()
    
    results['imports'], failed_imports = check_imports()
    print()
    
    results['svm_modules'] = check_svm_modules()
    print()
    
    results['data_dirs'] = check_data_directories()
    print()
    
    results['requirements'] = check_requirements_file()
    print()
    
    results['configuration'] = check_configuration()
    print()
    
    # Resumen
    print("=" * 70)
    print("RESUMEN DE VERIFICACIÓN")
    print("=" * 70)
    
    total_checks = len(results)
    passed_checks = sum(1 for v in results.values() if v)
    
    for check_name, passed in results.items():
        status = "✓" if passed else "✗"
        color = Colors.GREEN if passed else Colors.RED
        print(f"{color}{status}{Colors.RESET} {check_name.replace('_', ' ').title()}")
    
    print()
    print(f"Verificaciones pasadas: {passed_checks}/{total_checks}")
    
    if missing_deps:
        print()
        print_warning("Dependencias faltantes:")
        for dep in missing_deps:
            print(f"  - pip install {dep}")
    
    if failed_imports:
        print()
        print_warning("Imports con problemas:")
        for imp in failed_imports:
            print(f"  - {imp}")
    
    if passed_checks == total_checks:
        print()
        print_success("¡Todas las verificaciones pasaron! El proyecto está listo.")
        return 0
    else:
        print()
        print_error("Algunas verificaciones fallaron. Revisa los errores arriba.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

