#!/usr/bin/env python3
"""
ZTNA Client Agent - Agente Cliente para Conexión Segura
Proporciona conexión segura desde dispositivos cliente al sistema ZTNA
"""

import json
import logging
import os
import requests
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import platform
import hashlib
import uuid

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ZTNAClientAgent:
    """MEJORA: Agente cliente para conexión segura al sistema ZTNA"""
    
    def __init__(self, gateway_url: str = "http://localhost:8000", 
                 idp_url: str = "http://localhost:8003",
                 device_registry_url: str = "http://localhost:8006"):
        self.gateway_url = gateway_url
        self.idp_url = idp_url
        self.device_registry_url = device_registry_url
        self.device_id = self._get_or_create_device_id()
        self.session_token = None
        self.refresh_token = None
        
    def _get_or_create_device_id(self) -> str:
        """Obtiene o crea un ID único para este dispositivo"""
        device_id_file = os.path.join(os.path.expanduser("~"), ".ztna_device_id")
        
        if os.path.exists(device_id_file):
            with open(device_id_file, 'r') as f:
                return f.read().strip()
        
        # Generar nuevo device_id basado en hardware
        machine_id = platform.node()
        mac_address = self._get_mac_address()
        device_id = hashlib.sha256(f"{machine_id}{mac_address}".encode()).hexdigest()[:32]
        
        with open(device_id_file, 'w') as f:
            f.write(device_id)
        
        return device_id
    
    def _get_mac_address(self) -> str:
        """Obtiene dirección MAC del dispositivo"""
        try:
            import uuid
            mac = uuid.getnode()
            return ':'.join(['{:02x}'.format((mac >> elements) & 0xff) 
                           for elements in range(0, 2*6, 2)][::-1])
        except:
            return "00:00:00:00:00:00"
    
    def register_device(self, user_id: str, device_name: str = None) -> Dict[str, Any]:
        """MEJORA: Registra el dispositivo en Device Registry"""
        try:
            if not device_name:
                device_name = f"{platform.system()} - {platform.node()}"
            
            device_data = {
                'device_id': self.device_id,
                'device_name': device_name,
                'device_type': platform.system(),
                'user_id': user_id,
                'mac_address': self._get_mac_address(),
                'os_type': platform.system(),
                'os_version': platform.version(),
                'hardware_fingerprint': self.device_id,
                'edr_active': True,  # En producción, verificar realmente
                'disk_encrypted': True,  # En producción, verificar realmente
                'antivirus_updated': True,  # En producción, verificar realmente
                'patch_level_days': 0  # En producción, calcular realmente
            }
            
            response = requests.post(
                f"{self.device_registry_url}/",
                json={'action': 'register', 'device_data': device_data},
                timeout=5.0
            )
            
            if response.status_code == 200:
                logger.info(f"Dispositivo registrado: {self.device_id[:8]}...")
                return response.json()
            else:
                logger.error(f"Error registrando dispositivo: {response.status_code}")
                return {'success': False, 'error': f'HTTP {response.status_code}'}
                
        except Exception as e:
            logger.error(f"Error en registro de dispositivo: {e}")
            return {'success': False, 'error': str(e)}
    
    def authenticate(self, username: str, password: str, mfa_code: str = None, 
                    tenant_id: str = None) -> Dict[str, Any]:
        """MEJORA: Autentica usuario con el sistema ZTNA"""
        try:
            auth_data = {
                'action': 'authenticate',
                'username': username,
                'password': password,
                'device_id': self.device_id,
                'tenant_id': tenant_id
            }
            
            if mfa_code:
                auth_data['mfa_code'] = mfa_code
            
            response = requests.post(
                f"{self.idp_url}/",
                json=auth_data,
                timeout=5.0
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    self.session_token = result.get('jwt_token')
                    self.refresh_token = result.get('refresh_token')
                    logger.info(f"Autenticación exitosa para {username}")
                    return result
                else:
                    logger.warning(f"Autenticación fallida: {result.get('reason', 'Unknown')}")
                    return result
            else:
                logger.error(f"Error en autenticación: HTTP {response.status_code}")
                return {'success': False, 'error': f'HTTP {response.status_code}'}
                
        except Exception as e:
            logger.error(f"Error en autenticación: {e}")
            return {'success': False, 'error': str(e)}
    
    def refresh_session(self) -> Dict[str, Any]:
        """MEJORA: Renueva la sesión usando refresh token"""
        if not self.refresh_token:
            return {'success': False, 'error': 'No refresh token available'}
        
        try:
            response = requests.post(
                f"{self.idp_url}/",
                json={'action': 'refresh_token', 'refresh_token': self.refresh_token},
                timeout=5.0
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    self.session_token = result.get('jwt_token')
                    if result.get('refresh_token_rotated'):
                        self.refresh_token = result.get('refresh_token')
                    logger.info("Sesión renovada exitosamente")
                    return result
                else:
                    logger.warning(f"Error renovando sesión: {result.get('reason', 'Unknown')}")
                    return result
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}'}
                
        except Exception as e:
            logger.error(f"Error renovando sesión: {e}")
            return {'success': False, 'error': str(e)}
    
    def access_resource(self, resource_path: str, method: str = 'GET', 
                       data: Dict[str, Any] = None) -> Dict[str, Any]:
        """MEJORA: Accede a un recurso protegido a través del Edge Gateway"""
        if not self.session_token:
            return {'success': False, 'error': 'Not authenticated'}
        
        try:
            headers = {
                'Authorization': f'Bearer {self.session_token}',
                'Content-Type': 'application/json'
            }
            
            if method.upper() == 'GET':
                response = requests.get(
                    f"{self.gateway_url}{resource_path}",
                    headers=headers,
                    timeout=10.0
                )
            else:
                response = requests.request(
                    method,
                    f"{self.gateway_url}{resource_path}",
                    headers=headers,
                    json=data,
                    timeout=10.0
                )
            
            if response.status_code == 200:
                return {'success': True, 'data': response.json()}
            elif response.status_code == 401:
                # Token expirado, intentar renovar
                refresh_result = self.refresh_session()
                if refresh_result.get('success'):
                    # Reintentar request
                    return self.access_resource(resource_path, method, data)
                else:
                    return {'success': False, 'error': 'Session expired and refresh failed'}
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}', 
                       'response': response.text}
                
        except Exception as e:
            logger.error(f"Error accediendo a recurso: {e}")
            return {'success': False, 'error': str(e)}
    
    def logout(self) -> Dict[str, Any]:
        """MEJORA: Cierra sesión y revoca tokens"""
        if not self.session_token:
            return {'success': False, 'error': 'Not authenticated'}
        
        try:
            # Revocar refresh token si existe
            if self.refresh_token:
                requests.post(
                    f"{self.idp_url}/",
                    json={'action': 'revoke_refresh_token', 'refresh_token': self.refresh_token},
                    timeout=5.0
                )
            
            self.session_token = None
            self.refresh_token = None
            logger.info("Sesión cerrada exitosamente")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Error cerrando sesión: {e}")
            return {'success': False, 'error': str(e)}


def main():
    """Ejemplo de uso del agente cliente"""
    agent = ZTNAClientAgent()
    
    # Registrar dispositivo
    print("Registrando dispositivo...")
    register_result = agent.register_device("user1", "Mi Laptop")
    print(f"Registro: {register_result}")
    
    # Autenticar
    print("\nAutenticando...")
    auth_result = agent.authenticate("admin", "admin123")
    print(f"Autenticación: {auth_result.get('success', False)}")
    
    if auth_result.get('success'):
        # Acceder a recurso
        print("\nAccediendo a recurso protegido...")
        access_result = agent.access_resource("/protected")
        print(f"Acceso: {access_result}")


if __name__ == "__main__":
    main()

