"""
Policy Engine - Motor de Políticas ZTNA
Sistema de evaluación de políticas de acceso
"""

__version__ = "1.0.0"
__author__ = "ZTNA Team"
__description__ = "Motor de políticas para sistema ZTNA"

from .main import PolicyEngine, Policy, PolicyEngineHandler

__all__ = [
    'PolicyEngine',
    'Policy',
    'PolicyEngineHandler'
]
