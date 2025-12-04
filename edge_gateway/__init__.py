"""
Edge Gateway - Módulo de Proxy ZTNA
Sistema Zero Trust Network Access
"""

__version__ = "1.0.0"
__author__ = "ZTNA Team"
__description__ = "Gateway principal ZTNA con validación de seguridad"

from .main import ZTNAEdgeGateway, RateLimiter, CircuitBreaker, SecureLogger

__all__ = [
    'ZTNAEdgeGateway',
    'RateLimiter', 
    'CircuitBreaker',
    'SecureLogger'
]
