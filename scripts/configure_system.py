#!/usr/bin/env python3
"""
Script de Configuración del Sistema ZTNA
Configura usuarios, políticas y recursos según Implementacion.md
"""

import os
import sys
import sqlite3
import yaml
import bcrypt
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Configurar logging
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SystemConfigurator:
    """Configurador del sistema ZTNA"""
    
    def __init__(self):
        self.base_dir = Path(".")
        self.data_dir = self.base_dir / "data" / "databases"
        self.policies_dir = self.base_dir / "policies"
        
    def load_users(self):
        """Carga usuarios desde el archivo YAML"""
        users_file = self.policies_dir / "users.yaml"
        
        try:
            with open(users_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                return data.get('users', [])
        except Exception as e:
            logger.error(f"Error cargando usuarios: {e}")
            return []
    
    def load_policies(self):
        """Carga políticas desde el archivo YAML"""
        policies_file = self.policies_dir / "policies.yaml"
        
        try:
            with open(policies_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                return data.get('policies', [])
        except Exception as e:
            logger.error(f"Error cargando políticas: {e}")
            return []
    
    def configure_idp_connector(self):
        """Configura el IdP Connector con nuevos usuarios"""
        logger.info("Configurando IdP Connector...")
        
        db_path = self.data_dir / "idp_connector.db"
        if not db_path.exists():
            logger.error("Base de datos del IdP Connector no encontrada")
            return False
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Cargar usuarios
            users = self.load_users()
            
            for user_data in users:
                # Generar hash de contraseña
                password_hash = bcrypt.hashpw(
                    user_data['password'].encode('utf-8'), 
                    bcrypt.gensalt()
                ).decode('utf-8')
                
                # Generar ID único
                user_id = f"{user_data['username']}-{str(uuid.uuid4())[:8]}"
                
                # Insertar o actualizar usuario
                cursor.execute('''
                    INSERT OR REPLACE INTO users (
                        user_id, username, email, full_name, groups, 
                        roles, status, mfa_enabled, password_hash, 
                        created_at, last_login, failed_attempts
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user_id,
                    user_data['username'],
                    user_data['email'],
                    user_data['full_name'],
                    ','.join(user_data['groups']),
                    'user',  # rol por defecto
                    'ACTIVE',
                    user_data['mfa_enabled'],
                    password_hash,
                    datetime.now(timezone.utc).isoformat(),
                    '',
                    0
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"IdP Connector configurado con {len(users)} usuarios")
            return True
            
        except Exception as e:
            logger.error(f"Error configurando IdP Connector: {e}")
            return False
    
    def configure_policy_engine(self):
        """Configura el Policy Engine con nuevas políticas"""
        logger.info("Configurando Policy Engine...")
        
        db_path = self.data_dir / "policy_engine.db"
        if not db_path.exists():
            logger.error("Base de datos del Policy Engine no encontrada")
            return False
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Cargar políticas
            policies = self.load_policies()
            
            for policy_data in policies:
                # Generar ID único
                policy_id = str(uuid.uuid4())
                
                # Crear policy_data como JSON con toda la información
                policy_json = {
                    'resources': policy_data.get('resources', []),
                    'groups': policy_data.get('groups', []),
                    'conditions': policy_data.get('conditions', {}),
                    'verification': policy_data.get('verification', {}),
                    'risk_level': policy_data.get('resources', [{}])[0].get('risk_level', 'MEDIO') if policy_data.get('resources') else 'MEDIO'
                }
                
                # Insertar o actualizar política
                cursor.execute('''
                    INSERT OR REPLACE INTO policies (
                        policy_id, name, description, status, priority,
                        policy_data, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    policy_id,
                    policy_data['name'],
                    policy_data['description'],
                    'ACTIVE',
                    10,  # prioridad por defecto
                    yaml.dump(policy_json),
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat()
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Policy Engine configurado con {len(policies)} políticas")
            return True
            
        except Exception as e:
            logger.error(f"Error configurando Policy Engine: {e}")
            return False
    
    def configure_risk_evaluator(self):
        """Configura el Risk Evaluator con factores de riesgo"""
        logger.info("Configurando Risk Evaluator...")
        
        db_path = self.data_dir / "risk_evaluator.db"
        if not db_path.exists():
            logger.error("Base de datos del Risk Evaluator no encontrada")
            return False
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Cargar niveles de riesgo
            risk_file = self.policies_dir / "risk_levels.yaml"
            with open(risk_file, 'r', encoding='utf-8') as f:
                risk_data = yaml.safe_load(f)
            
            # Configurar factores de riesgo
            risk_factors = risk_data.get('risk_factors', {})
            
            for factor_name, factor_data in risk_factors.items():
                factor_id = str(uuid.uuid4())
                
                cursor.execute('''
                    INSERT OR REPLACE INTO risk_factors (
                        id, name, weight, description, created_at
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    factor_id,
                    factor_name,
                    factor_data.get('weight', 0.0),
                    factor_data.get('description', ''),
                    datetime.now(timezone.utc).isoformat()
                ))
            
            conn.commit()
            conn.close()
            
            logger.info("Risk Evaluator configurado")
            return True
            
        except Exception as e:
            logger.error(f"Error configurando Risk Evaluator: {e}")
            return False
    
    def create_test_files(self):
        """Crea archivos de prueba en los directorios compartidos"""
        logger.info("Creando archivos de prueba...")
        
        test_files = [
            ("archivos-compartidos/contabilidad/facturas/factura-002.txt", 
             "FACTURA #002\nCliente: Empresa XYZ\nMonto: $2,500.00"),
            ("archivos-compartidos/recursos-humanos/contratos/contrato-001.txt",
             "CONTRATO #001\nEmpleado: Juan Pérez\nPuesto: Contador"),
            ("archivos-compartidos/proyectos/proyecto-b/especificacion.txt",
             "ESPECIFICACIÓN DEL PROYECTO B\nObjetivo: Sistema de Monitoreo"),
            ("archivos-compartidos/administracion/procedimientos/procedimiento-seguridad.txt",
             "PROCEDIMIENTO DE SEGURIDAD\nPaso 1: Verificar identidad\nPaso 2: Validar permisos")
        ]
        
        for file_path, content in test_files:
            try:
                full_path = self.base_dir / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                logger.info(f"Archivo creado: {file_path}")
                
            except Exception as e:
                logger.error(f"Error creando archivo {file_path}: {e}")
    
    def configure_system(self):
        """Configura todo el sistema"""
        logger.info("Iniciando configuración del sistema ZTNA...")
        
        try:
            # Configurar IdP Connector
            if not self.configure_idp_connector():
                return False
            
            # Configurar Policy Engine
            if not self.configure_policy_engine():
                return False
            
            # Configurar Risk Evaluator
            if not self.configure_risk_evaluator():
                return False
            
            # Crear archivos de prueba
            self.create_test_files()
            
            logger.info("Sistema ZTNA configurado exitosamente!")
            return True
            
        except Exception as e:
            logger.error(f"Error en configuración: {e}")
            return False

def main():
    """Función principal"""
    configurator = SystemConfigurator()
    
    if configurator.configure_system():
        print("\n🎉 Sistema ZTNA configurado exitosamente!")
        print("\nUsuarios disponibles:")
        users = configurator.load_users()
        for user in users:
            print(f"  - {user['username']} ({user['full_name']}) - Grupos: {', '.join(user['groups'])}")
        
        print("\nPróximos pasos:")
        print("1. Reiniciar servicios: python scripts/start_all.py")
        print("2. Probar autenticación con usuarios creados")
        print("3. Verificar acceso a archivos compartidos")
        
    else:
        print("\n❌ Error configurando el sistema")
        sys.exit(1)

if __name__ == "__main__":
    main()
