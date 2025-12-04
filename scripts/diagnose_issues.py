#!/usr/bin/env python3
"""
Script de Diagnóstico del Sistema ZTNA
Identifica y soluciona problemas comunes
"""

import sqlite3
import yaml
import bcrypt
from pathlib import Path

class ZTNADiagnostic:
    """Diagnóstico del sistema ZTNA"""
    
    def __init__(self):
        self.base_dir = Path(".")
        self.data_dir = self.base_dir / "data" / "databases"
        self.policies_dir = self.base_dir / "policies"
        
    def diagnose_authentication_issues(self):
        """Diagnostica problemas de autenticación"""
        print("🔐 Diagnóstico de Autenticación")
        print("-" * 40)
        
        db_path = self.data_dir / "idp_connector.db"
        if not db_path.exists():
            print("❌ Base de datos del IdP Connector no encontrada")
            return
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Verificar usuarios
            cursor.execute("SELECT username, password_hash, groups FROM users")
            users = cursor.fetchall()
            
            print(f"Total de usuarios en BD: {len(users)}")
            
            for username, password_hash, groups in users:
                print(f"\nUsuario: {username}")
                print(f"  Hash de contraseña: {password_hash[:20]}...")
                print(f"  Grupos: {groups}")
                
                # Verificar si el hash es válido
                if password_hash and len(password_hash) > 10:
                    print(f"  ✅ Hash válido")
                else:
                    print(f"  ❌ Hash inválido")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error accediendo a la BD: {e}")
    
    def diagnose_policy_issues(self):
        """Diagnostica problemas de políticas"""
        print("\n📜 Diagnóstico de Políticas")
        print("-" * 40)
        
        db_path = self.data_dir / "policy_engine.db"
        if not db_path.exists():
            print("❌ Base de datos del Policy Engine no encontrada")
            return
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Verificar políticas
            cursor.execute("SELECT name, description, policy_data FROM policies")
            policies = cursor.fetchall()
            
            print(f"Total de políticas en BD: {len(policies)}")
            
            for name, description, policy_data in policies:
                print(f"\nPolítica: {name}")
                print(f"  Descripción: {description}")
                
                try:
                    # Intentar parsear el policy_data
                    if policy_data:
                        policy_dict = yaml.safe_load(policy_data)
                        resources = policy_dict.get('resources', [])
                        groups = policy_dict.get('groups', [])
                        
                        print(f"  Recursos: {len(resources)}")
                        for resource in resources:
                            path = resource.get('path', 'N/A')
                            print(f"    - {path}")
                        
                        print(f"  Grupos permitidos: {groups}")
                    else:
                        print(f"  ❌ Policy data vacío")
                        
                except Exception as e:
                    print(f"  ❌ Error parseando policy_data: {e}")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error accediendo a la BD: {e}")
    
    def test_policy_matching(self):
        """Prueba el matching de políticas"""
        print("\n🎯 Prueba de Matching de Políticas")
        print("-" * 40)
        
        # Cargar políticas desde YAML
        policies_file = self.policies_dir / "policies.yaml"
        if not policies_file.exists():
            print("❌ Archivo de políticas no encontrado")
            return
        
        try:
            with open(policies_file, 'r', encoding='utf-8') as f:
                policies_data = yaml.safe_load(f)
            
            policies = policies_data.get('policies', [])
            
            # Casos de prueba
            test_cases = [
                {
                    'user_groups': ['contabilidad'],
                    'resource': '/archivos-compartidos/contabilidad/facturas/factura-001.txt',
                    'action': 'READ',
                    'expected_policy': 'POLITICA_CONTABILIDAD'
                },
                {
                    'user_groups': ['rrhh'],
                    'resource': '/archivos-compartidos/recursos-humanos/nominas/nomina-enero-2025.txt',
                    'action': 'READ',
                    'expected_policy': 'POLITICA_RRHH'
                },
                {
                    'user_groups': ['proyectos'],
                    'resource': '/archivos-compartidos/proyectos/proyecto-a/plan-proyecto.txt',
                    'action': 'READ',
                    'expected_policy': 'POLITICA_PROYECTOS'
                }
            ]
            
            for test_case in test_cases:
                print(f"\nCaso de prueba:")
                print(f"  Usuario con grupos: {test_case['user_groups']}")
                print(f"  Recurso: {test_case['resource']}")
                print(f"  Acción: {test_case['action']}")
                print(f"  Política esperada: {test_case['expected_policy']}")
                
                # Buscar política aplicable
                applicable_policies = []
                for policy in policies:
                    # Verificar grupos
                    policy_groups = policy.get('groups', [])
                    if any(group in policy_groups for group in test_case['user_groups']):
                        # Verificar recursos
                        resources = policy.get('resources', [])
                        for resource in resources:
                            resource_path = resource.get('path', '')
                            if self._path_matches(resource_path, test_case['resource']):
                                applicable_policies.append(policy['name'])
                                break
                
                if applicable_policies:
                    print(f"  ✅ Políticas aplicables: {applicable_policies}")
                else:
                    print(f"  ❌ No hay políticas aplicables")
                    
        except Exception as e:
            print(f"❌ Error en prueba de matching: {e}")
    
    def _path_matches(self, pattern, path):
        """Verifica si un path coincide con un patrón"""
        if not pattern or not path:
            return False
        
        # Patrón simple con ** para wildcard
        if '**' in pattern:
            base_pattern = pattern.replace('**', '')
            return path.startswith(base_pattern)
        else:
            return path == pattern
    
    def fix_authentication_issues(self):
        """Soluciona problemas de autenticación"""
        print("\n🔧 Solucionando Problemas de Autenticación")
        print("-" * 40)
        
        # Cargar usuarios desde YAML
        users_file = self.policies_dir / "users.yaml"
        if not users_file.exists():
            print("❌ Archivo de usuarios no encontrado")
            return
        
        try:
            with open(users_file, 'r', encoding='utf-8') as f:
                users_data = yaml.safe_load(f)
            
            users = users_data.get('users', [])
            
            # Reconectar usuarios en la BD
            db_path = self.data_dir / "idp_connector.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            for user_data in users:
                username = user_data['username']
                password = user_data['password']
                
                # Generar nuevo hash
                password_hash = bcrypt.hashpw(
                    password.encode('utf-8'), 
                    bcrypt.gensalt()
                ).decode('utf-8')
                
                # Actualizar usuario
                cursor.execute('''
                    UPDATE users 
                    SET password_hash = ? 
                    WHERE username = ?
                ''', (password_hash, username))
                
                print(f"✅ Usuario {username} actualizado")
            
            conn.commit()
            conn.close()
            print("✅ Todos los usuarios actualizados")
            
        except Exception as e:
            print(f"❌ Error solucionando autenticación: {e}")
    
    def run_diagnosis(self):
        """Ejecuta diagnóstico completo"""
        print("🔍 DIAGNÓSTICO COMPLETO DEL SISTEMA ZTNA")
        print("=" * 60)
        
        self.diagnose_authentication_issues()
        self.diagnose_policy_issues()
        self.test_policy_matching()
        
        print("\n" + "=" * 60)
        print("¿Desea solucionar automáticamente los problemas de autenticación? (s/n)")
        
        try:
            response = input().lower().strip()
            if response in ['s', 'si', 'sí', 'y', 'yes']:
                self.fix_authentication_issues()
                print("\n✅ Problemas de autenticación solucionados")
                print("Reinicie los servicios para aplicar los cambios")
            else:
                print("❌ No se aplicaron correcciones automáticas")
        except KeyboardInterrupt:
            print("\n❌ Operación cancelada por el usuario")

def main():
    """Función principal"""
    diagnostic = ZTNADiagnostic()
    diagnostic.run_diagnosis()

if __name__ == "__main__":
    main()
