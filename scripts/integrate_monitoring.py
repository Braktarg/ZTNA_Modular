#!/usr/bin/env python3
"""
Script para integrar monitoreo SVM en los módulos principales
Agrega código de monitoreo a los archivos existentes
"""

import os
import re
from pathlib import Path

def add_monitoring_to_risk_evaluator():
    """Agrega monitoreo al Risk Evaluator"""
    file_path = 'risk_evaluator/main.py'
    
    if not os.path.exists(file_path):
        print(f"Archivo no encontrado: {file_path}")
        return False
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar si ya tiene monitoreo
    if 'SVMMetricsMonitor' in content:
        print("Risk Evaluator ya tiene monitoreo integrado")
        return True
    
    # Agregar import
    import_pattern = r'(from typing import.*?\n)'
    new_import = "from typing import Dict, Any, List, Optional\n"
    if 'from typing import' in content:
        content = re.sub(
            r'from typing import.*?\n',
            new_import,
            content,
            count=1
        )
    
    # Agregar import de monitor después de otros imports
    if 'import logging' in content and 'SVMMetricsMonitor' not in content:
        content = content.replace(
            'import logging',
            'import logging\nimport sys\nimport os\n# Agregar path para monitoreo\nif os.path.dirname(os.path.dirname(os.path.abspath(__file__))) not in sys.path:\n    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))'
        )
        content = content.replace(
            'logger = logging.getLogger(__name__)',
            'logger = logging.getLogger(__name__)\n\n# Inicializar monitor de métricas (opcional)\ntry:\n    from scripts.monitor_svm_metrics import SVMMetricsMonitor\n    svm_monitor = SVMMetricsMonitor()\n    MONITORING_ENABLED = True\nexcept Exception as e:\n    logger.warning(f"Monitoreo SVM no disponible: {e}")\n    svm_monitor = None\n    MONITORING_ENABLED = False'
        )
    
    # Agregar registro después de predicción SVM
    if 'svm_result = self.svm_risk_classifier.predict_risk_level(svm_features)' in content:
        pattern = r'(svm_result = self\.svm_risk_classifier\.predict_risk_level\(svm_features\)\n.*?logger\.debug)'
        replacement = r'''svm_result = self.svm_risk_classifier.predict_risk_level(svm_features)
                    
                    # Registrar predicción para monitoreo
                    if MONITORING_ENABLED and svm_monitor:
                        try:
                            svm_monitor.record_prediction(
                                model_name='SVMRiskClassifier',
                                predicted=svm_result['risk_level'],
                                actual=None,  # Se puede agregar después si está disponible
                                confidence=svm_result['confidence'],
                                context={'user_id': context.get('user_id'), 'evaluation_id': evaluation_id}
                            )
                        except Exception as e:
                            logger.debug(f"Error registrando métrica: {e}")
                    
                    \1'''
        content = re.sub(pattern, replacement, content, flags=re.DOTALL)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✓ Monitoreo agregado a Risk Evaluator")
    return True

def main():
    """Función principal"""
    print("Integrando monitoreo SVM en módulos...")
    print("=" * 60)
    
    add_monitoring_to_risk_evaluator()
    
    print("\n" + "=" * 60)
    print("NOTA: La integración completa requiere:")
    print("  1. Agregar registro de predicciones en cada módulo")
    print("  2. Capturar valores reales cuando estén disponibles")
    print("  3. Configurar cron jobs para métricas diarias")
    print("\nVer: Documentación/Guia_Monitoreo_SVM.md")

if __name__ == "__main__":
    main()


