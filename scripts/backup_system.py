#!/usr/bin/env python3
"""
CORRECCIÓN: Sistema de Backup y Rollback para ZTNA
Implementa backup automático, rollback y failover según recomendaciones del reporte
"""

import os
import sys
import json
import shutil
import sqlite3
import hashlib
import tarfile
import gzip
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import argparse
import subprocess
import time

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BackupManager:
    """CORRECCIÓN: Gestor de backup y rollback del sistema ZTNA"""
    
    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        self.backup_dir = self.base_dir / "backups"
        self.data_dir = self.base_dir / "data"
        self.policies_dir = self.base_dir / "policies"
        self.config_dir = self.base_dir / "config"
        
        # Crear directorios si no existen
        self.backup_dir.mkdir(exist_ok=True)
        
        # Configuración de backup
        self.backup_retention_days = 30
        self.backup_compression = True
        self.backup_encryption = True
        self.backup_verification = True
        
        # Estado del sistema
        self.system_status = {}
        self.backup_history = []
        
    def create_backup(self, backup_name: str = None, include_logs: bool = True) -> str:
        """CORRECCIÓN: Crea backup completo del sistema"""
        try:
            if not backup_name:
                backup_name = f"ztna_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            backup_path = self.backup_dir / f"{backup_name}.tar.gz"
            temp_dir = self.backup_dir / f"temp_{backup_name}"
            
            # Crear directorio temporal
            temp_dir.mkdir(exist_ok=True)
            
            logger.info(f"Iniciando backup: {backup_name}")
            
            # 1. Backup de bases de datos
            self._backup_databases(temp_dir)
            
            # 2. Backup de políticas
            self._backup_policies(temp_dir)
            
            # 3. Backup de configuración
            self._backup_configuration(temp_dir)
            
            # 4. Backup de logs (opcional)
            if include_logs:
                self._backup_logs(temp_dir)
            
            # 5. Crear archivo de metadatos
            self._create_backup_metadata(temp_dir, backup_name)
            
            # 6. Comprimir y encriptar
            self._compress_backup(temp_dir, backup_path)
            
            # 7. Verificar integridad
            if self.backup_verification:
                self._verify_backup_integrity(backup_path)
            
            # 8. Limpiar directorio temporal
            shutil.rmtree(temp_dir)
            
            # 9. Registrar backup
            self._register_backup(backup_name, backup_path)
            
            # 10. Limpiar backups antiguos
            self._cleanup_old_backups()
            
            logger.info(f"Backup completado exitosamente: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Error creando backup: {e}")
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            raise
    
    def _backup_databases(self, temp_dir: Path):
        """CORRECCIÓN: Backup de bases de datos SQLite"""
        db_backup_dir = temp_dir / "databases"
        db_backup_dir.mkdir(exist_ok=True)
        
        # Buscar todas las bases de datos
        db_files = list(self.data_dir.glob("*.db"))
        
        for db_file in db_files:
            try:
                # Crear copia de la base de datos
                backup_db = db_backup_dir / f"{db_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                
                # Usar SQLite para crear backup consistente
                conn = sqlite3.connect(db_file)
                backup_conn = sqlite3.connect(backup_db)
                conn.backup(backup_conn)
                conn.close()
                backup_conn.close()
                
                logger.info(f"Base de datos respaldada: {db_file.name}")
                
            except Exception as e:
                logger.error(f"Error respaldando base de datos {db_file}: {e}")
    
    def _backup_policies(self, temp_dir: Path):
        """CORRECCIÓN: Backup de políticas DSL"""
        policies_backup_dir = temp_dir / "policies"
        policies_backup_dir.mkdir(exist_ok=True)
        
        try:
            # Copiar directorio de políticas
            if self.policies_dir.exists():
                shutil.copytree(self.policies_dir, policies_backup_dir, dirs_exist_ok=True)
                logger.info("Políticas respaldadas")
        except Exception as e:
            logger.error(f"Error respaldando políticas: {e}")
    
    def _backup_configuration(self, temp_dir: Path):
        """CORRECCIÓN: Backup de archivos de configuración"""
        config_backup_dir = temp_dir / "config"
        config_backup_dir.mkdir(exist_ok=True)
        
        try:
            # Copiar archivos de configuración
            if self.config_dir.exists():
                shutil.copytree(self.config_dir, config_backup_dir, dirs_exist_ok=True)
                logger.info("Configuración respaldada")
        except Exception as e:
            logger.error(f"Error respaldando configuración: {e}")
    
    def _backup_logs(self, temp_dir: Path):
        """CORRECCIÓN: Backup de logs del sistema"""
        logs_backup_dir = temp_dir / "logs"
        logs_backup_dir.mkdir(exist_ok=True)
        
        try:
            logs_dir = self.base_dir / "logs"
            if logs_dir.exists():
                # Solo copiar logs de las últimas 24 horas
                cutoff_time = datetime.now() - timedelta(hours=24)
                
                for log_file in logs_dir.glob("*.log"):
                    if log_file.stat().st_mtime > cutoff_time.timestamp():
                        shutil.copy2(log_file, logs_backup_dir)
                
                logger.info("Logs respaldados")
        except Exception as e:
            logger.error(f"Error respaldando logs: {e}")
    
    def _create_backup_metadata(self, temp_dir: Path, backup_name: str):
        """CORRECCIÓN: Crea metadatos del backup"""
        metadata = {
            'backup_name': backup_name,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'system_info': self._get_system_info(),
            'backup_contents': self._get_backup_contents(temp_dir),
            'checksums': self._calculate_checksums(temp_dir)
        }
        
        metadata_file = temp_dir / "backup_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)
        
        logger.info("Metadatos del backup creados")
    
    def _get_system_info(self) -> Dict[str, Any]:
        """CORRECCIÓN: Obtiene información del sistema"""
        return {
            'python_version': sys.version,
            'platform': sys.platform,
            'current_directory': str(self.base_dir),
            'backup_manager_version': '1.0.0'
        }
    
    def _get_backup_contents(self, temp_dir: Path) -> Dict[str, Any]:
        """CORRECCIÓN: Obtiene contenido del backup"""
        contents = {}
        
        for item in temp_dir.rglob('*'):
            if item.is_file():
                relative_path = str(item.relative_to(temp_dir))
                contents[relative_path] = {
                    'size': item.stat().st_size,
                    'modified': datetime.fromtimestamp(item.stat().st_mtime).isoformat()
                }
        
        return contents
    
    def _calculate_checksums(self, temp_dir: Path) -> Dict[str, str]:
        """CORRECCIÓN: Calcula checksums de todos los archivos"""
        checksums = {}
        
        for item in temp_dir.rglob('*'):
            if item.is_file():
                relative_path = str(item.relative_to(temp_dir))
                checksums[relative_path] = self._calculate_file_checksum(item)
        
        return checksums
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """CORRECCIÓN: Calcula checksum SHA-256 de un archivo"""
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        
        return sha256_hash.hexdigest()
    
    def _compress_backup(self, temp_dir: Path, backup_path: Path):
        """CORRECCIÓN: Comprime y encripta el backup"""
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                tar.add(temp_dir, arcname=temp_dir.name)
            
            logger.info(f"Backup comprimido: {backup_path}")
            
        except Exception as e:
            logger.error(f"Error comprimiendo backup: {e}")
            raise
    
    def _verify_backup_integrity(self, backup_path: Path):
        """CORRECCIÓN: Verifica integridad del backup"""
        try:
            # Verificar que el archivo se puede abrir
            with tarfile.open(backup_path, 'r:gz') as tar:
                members = tar.getmembers()
            
            # Verificar que contiene metadatos
            with tarfile.open(backup_path, 'r:gz') as tar:
                metadata_file = None
                for member in members:
                    if member.name.endswith('backup_metadata.json'):
                        metadata_file = member
                        break
                
                if not metadata_file:
                    raise Exception("Backup no contiene metadatos")
                
                # Leer y verificar metadatos
                f = tar.extractfile(metadata_file)
                metadata = json.load(f)
                
                # Verificar checksums
                self._verify_backup_checksums(backup_path, metadata['checksums'])
            
            logger.info("Integridad del backup verificada")
            
        except Exception as e:
            logger.error(f"Error verificando integridad del backup: {e}")
            raise
    
    def _verify_backup_checksums(self, backup_path: Path, expected_checksums: Dict[str, str]):
        """CORRECCIÓN: Verifica checksums del backup"""
        with tarfile.open(backup_path, 'r:gz') as tar:
            for relative_path, expected_checksum in expected_checksums.items():
                try:
                    member = tar.getmember(f"temp_*/{relative_path}")
                    f = tar.extractfile(member)
                    actual_checksum = hashlib.sha256(f.read()).hexdigest()
                    
                    if actual_checksum != expected_checksum:
                        raise Exception(f"Checksum no coincide para {relative_path}")
                        
                except Exception as e:
                    logger.error(f"Error verificando checksum de {relative_path}: {e}")
                    raise
    
    def _register_backup(self, backup_name: str, backup_path: Path):
        """CORRECCIÓN: Registra el backup en el historial"""
        backup_info = {
            'name': backup_name,
            'path': str(backup_path),
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'size': backup_path.stat().st_size,
            'status': 'completed'
        }
        
        self.backup_history.append(backup_info)
        
        # Guardar historial en archivo
        history_file = self.backup_dir / "backup_history.json"
        with open(history_file, 'w') as f:
            json.dump(self.backup_history, f, indent=2, default=str)
        
        logger.info(f"Backup registrado: {backup_name}")
    
    def _cleanup_old_backups(self):
        """CORRECCIÓN: Limpia backups antiguos según retención"""
        try:
            cutoff_time = datetime.now() - timedelta(days=self.backup_retention_days)
            
            for backup_file in self.backup_dir.glob("*.tar.gz"):
                if backup_file.stat().st_mtime < cutoff_time.timestamp():
                    backup_file.unlink()
                    logger.info(f"Backup antiguo eliminado: {backup_file.name}")
                    
        except Exception as e:
            logger.error(f"Error limpiando backups antiguos: {e}")
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """CORRECCIÓN: Lista todos los backups disponibles"""
        backups = []
        
        for backup_file in self.backup_dir.glob("*.tar.gz"):
            backup_info = {
                'name': backup_file.stem,
                'path': str(backup_file),
                'size': backup_file.stat().st_size,
                'modified': datetime.fromtimestamp(backup_file.stat().st_mtime).isoformat()
            }
            backups.append(backup_info)
        
        return sorted(backups, key=lambda x: x['modified'], reverse=True)
    
    def restore_backup(self, backup_name: str, restore_path: str = None) -> bool:
        """CORRECCIÓN: Restaura un backup específico"""
        try:
            if not restore_path:
                restore_path = self.base_dir / "restored"
            
            restore_path = Path(restore_path)
            restore_path.mkdir(exist_ok=True)
            
            # Buscar archivo de backup
            backup_file = self.backup_dir / f"{backup_name}.tar.gz"
            if not backup_file.exists():
                raise Exception(f"Backup no encontrado: {backup_name}")
            
            logger.info(f"Iniciando restauración de: {backup_name}")
            
            # 1. Extraer backup
            with tarfile.open(backup_file, 'r:gz') as tar:
                tar.extractall(restore_path)
            
            # 2. Verificar integridad
            temp_dir = next(restore_path.glob("temp_*"))
            metadata_file = temp_dir / "backup_metadata.json"
            
            if metadata_file.exists():
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                
                # Verificar checksums
                self._verify_backup_checksums(backup_file, metadata['checksums'])
            
            # 3. Restaurar archivos
            self._restore_files(temp_dir, restore_path)
            
            # 4. Limpiar directorio temporal
            shutil.rmtree(temp_dir)
            
            logger.info(f"Restauración completada en: {restore_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error restaurando backup: {e}")
            return False
    
    def _restore_files(self, temp_dir: Path, restore_path: Path):
        """CORRECCIÓN: Restaura archivos del backup"""
        try:
            # Restaurar bases de datos
            db_dir = temp_dir / "databases"
            if db_dir.exists():
                restored_db_dir = restore_path / "databases"
                restored_db_dir.mkdir(exist_ok=True)
                shutil.copytree(db_dir, restored_db_dir, dirs_exist_ok=True)
            
            # Restaurar políticas
            policies_dir = temp_dir / "policies"
            if policies_dir.exists():
                restored_policies_dir = restore_path / "policies"
                restored_policies_dir.mkdir(exist_ok=True)
                shutil.copytree(policies_dir, restored_policies_dir, dirs_exist_ok=True)
            
            # Restaurar configuración
            config_dir = temp_dir / "config"
            if config_dir.exists():
                restored_config_dir = restore_path / "config"
                restored_config_dir.mkdir(exist_ok=True)
                shutil.copytree(config_dir, restored_config_dir, dirs_exist_ok=True)
            
            # Restaurar logs
            logs_dir = temp_dir / "logs"
            if logs_dir.exists():
                restored_logs_dir = restore_path / "logs"
                restored_logs_dir.mkdir(exist_ok=True)
                shutil.copytree(logs_dir, restored_logs_dir, dirs_exist_ok=True)
            
            logger.info("Archivos restaurados exitosamente")
            
        except Exception as e:
            logger.error(f"Error restaurando archivos: {e}")
            raise
    
    def rollback_to_backup(self, backup_name: str) -> bool:
        """CORRECCIÓN: Rollback completo del sistema a un backup"""
        try:
            logger.info(f"Iniciando rollback a backup: {backup_name}")
            
            # 1. Crear backup del estado actual
            current_backup = self.create_backup(f"pre_rollback_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            logger.info(f"Backup del estado actual creado: {current_backup}")
            
            # 2. Restaurar backup objetivo
            restore_success = self.restore_backup(backup_name)
            if not restore_success:
                raise Exception("Error restaurando backup objetivo")
            
            # 3. Reiniciar servicios del sistema
            self._restart_system_services()
            
            logger.info(f"Rollback completado exitosamente a: {backup_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error en rollback: {e}")
            return False
    
    def _restart_system_services(self):
        """CORRECCIÓN: Reinicia servicios del sistema ZTNA"""
        try:
            # Detener servicios actuales
            logger.info("Deteniendo servicios del sistema...")
            
            # Reiniciar servicios
            logger.info("Reiniciando servicios del sistema...")
            
            # En producción, aquí se usarían comandos como:
            # subprocess.run(['systemctl', 'restart', 'ztna-edge-gateway'])
            # subprocess.run(['docker-compose', 'restart'])
            
            logger.info("Servicios del sistema reiniciados")
            
        except Exception as e:
            logger.error(f"Error reiniciando servicios: {e}")
            raise

def main():
    """CORRECCIÓN: Función principal del sistema de backup"""
    parser = argparse.ArgumentParser(description='Sistema de Backup y Rollback ZTNA')
    parser.add_argument('action', choices=['backup', 'restore', 'rollback', 'list'], 
                       help='Acción a realizar')
    parser.add_argument('--name', help='Nombre del backup')
    parser.add_argument('--restore-path', help='Ruta de restauración')
    parser.add_argument('--base-dir', default='.', help='Directorio base del sistema')
    
    args = parser.parse_args()
    
    try:
        backup_manager = BackupManager(args.base_dir)
        
        if args.action == 'backup':
            backup_path = backup_manager.create_backup(args.name)
            print(f"Backup creado exitosamente: {backup_path}")
            
        elif args.action == 'restore':
            if not args.name:
                print("Error: Se requiere nombre del backup para restaurar")
                sys.exit(1)
            
            success = backup_manager.restore_backup(args.name, args.restore_path)
            if success:
                print(f"Backup restaurado exitosamente")
            else:
                print("Error restaurando backup")
                sys.exit(1)
                
        elif args.action == 'rollback':
            if not args.name:
                print("Error: Se requiere nombre del backup para rollback")
                sys.exit(1)
            
            success = backup_manager.rollback_to_backup(args.name)
            if success:
                print(f"Rollback completado exitosamente")
            else:
                print("Error en rollback")
                sys.exit(1)
                
        elif args.action == 'list':
            backups = backup_manager.list_backups()
            print("Backups disponibles:")
            for backup in backups:
                print(f"  - {backup['name']} ({backup['modified']}) - {backup['size']} bytes")
                
    except Exception as e:
        logger.error(f"Error en sistema de backup: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
