"""
IdP Connector - Conector de Proveedor de Identidad ZTNA
Sistema de autenticación y gestión de sesiones
"""

__version__ = "1.0.0"
__author__ = "ZTNA Team"
__description__ = "Conector de identidad para sistema ZTNA"

from .main import IdPConnector, User, Session, IdPConnectorHandler

__all__ = [
    'IdPConnector',
    'User',
    'Session',
    'IdPConnectorHandler'
]
