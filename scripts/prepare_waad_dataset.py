#!/usr/bin/env python3
"""
Script para preparar el dataset WAAD (Web Application Attack Dataset)
Descarga y prepara el dataset para entrenamiento
"""

import os
import sys
import subprocess
import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def download_waad():
    """Descarga el dataset WAAD desde GitHub"""
    datasets_dir = Path('data/datasets')
    waad_dir = datasets_dir / 'waad'
    
    if waad_dir.exists():
        logger.info("WAAD ya está descargado")
        return True
    
    logger.info("Descargando WAAD desde GitHub...")
    logger.info("URL: https://github.com/faizann24/Web-Attack-Dataset")
    
    try:
        # Intentar clonar con git
        result = subprocess.run(
            ['git', 'clone', 'https://github.com/faizann24/Web-Attack-Dataset.git', str(waad_dir)],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            logger.info("✓ WAAD descargado exitosamente")
            return True
        else:
            logger.warning("Git no disponible o error. Descarga manual requerida.")
            logger.info("Instrucciones:")
            logger.info("  1. Visita: https://github.com/faizann24/Web-Attack-Dataset")
            logger.info("  2. Descarga como ZIP")
            logger.info(f"  3. Extrae en: {waad_dir}")
            return False
            
    except FileNotFoundError:
        logger.warning("Git no encontrado. Descarga manual requerida.")
        logger.info("Instrucciones:")
        logger.info("  1. Visita: https://github.com/faizann24/Web-Attack-Dataset")
        logger.info("  2. Descarga como ZIP")
        logger.info(f"  3. Extrae en: {waad_dir}")
        return False

def prepare_waad_for_training():
    """Prepara el dataset WAAD para entrenamiento"""
    waad_dir = Path('data/datasets/waad')
    
    if not waad_dir.exists():
        logger.error("WAAD no está descargado. Ejecuta primero la descarga.")
        return False
    
    # Buscar archivo CSV del dataset
    csv_files = list(waad_dir.glob('*.csv'))
    
    if not csv_files:
        logger.error("No se encontraron archivos CSV en WAAD")
        logger.info("Estructura esperada:")
        logger.info("  data/datasets/waad/dataset.csv")
        return False
    
    dataset_file = csv_files[0]
    logger.info(f"Procesando: {dataset_file}")
    
    try:
        # Cargar dataset
        df = pd.read_csv(dataset_file)
        logger.info(f"Dataset cargado: {len(df)} muestras")
        logger.info(f"Columnas: {list(df.columns)}")
        
        # Preparar según estructura del dataset
        # (Ajustar según la estructura real del dataset WAAD)
        
        output_path = Path('data/datasets/attack_dataset_waad.csv')
        df.to_csv(output_path, index=False)
        logger.info(f"✓ Dataset preparado: {output_path}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error preparando dataset: {e}")
        return False

def main():
    """Función principal"""
    logger.info("=" * 60)
    logger.info("PREPARACIÓN DE DATASET WAAD")
    logger.info("=" * 60)
    
    if download_waad():
        prepare_waad_for_training()
    else:
        logger.info("\nDescarga manual requerida. Ver instrucciones arriba.")

if __name__ == "__main__":
    main()


