"""
Audit Logger - Sistema de Auditoría ZTNA
Sistema completo de logging y auditoría
"""

__version__ = "1.0.0"
__author__ = "ZTNA Team"
__description__ = "Sistema de auditoría para sistema ZTNA"

from .main import AuditLogger, AuditEvent, AuditLoggerHandler

__all__ = [
    'AuditLogger',
    'AuditEvent',
    'AuditLoggerHandler'
]
