# Configuración de Pruebas para Sistema ZTNA Modular
# Versión: 1.0

import os
import sys
from pathlib import Path

# Configuración de directorios de pruebas
TEST_BASE_DIR = Path(__file__).parent
PROJECT_ROOT = TEST_BASE_DIR.parent

# Agregar el directorio raíz del proyecto al path
sys.path.insert(0, str(PROJECT_ROOT))

# Configuración de pruebas unitarias
UNIT_TESTS_CONFIG = {
    "test_discovery": {
        "pattern": "test_*.py",
        "start_dir": "tests/unit",
        "top_level_dir": PROJECT_ROOT
    },
    "test_loader": {
        "verbosity": 2,
        "failfast": False,
        "buffer": True
    },
    "test_runner": {
        "parallel": True,
        "max_workers": 4
    }
}

# Configuración de pruebas de integración
INTEGRATION_TESTS_CONFIG = {
    "test_discovery": {
        "pattern": "test_*.py",
        "start_dir": "tests/integration",
        "top_level_dir": PROJECT_ROOT
    },
    "test_loader": {
        "verbosity": 2,
        "failfast": False,
        "buffer": True
    },
    "test_runner": {
        "parallel": False,  # Las pruebas de integración no deben ejecutarse en paralelo
        "max_workers": 1
    }
}

# Configuración de pruebas de sistema
SYSTEM_TESTS_CONFIG = {
    "test_discovery": {
        "pattern": "test_*.py",
        "start_dir": "tests/system",
        "top_level_dir": PROJECT_ROOT
    },
    "test_loader": {
        "verbosity": 2,
        "failfast": False,
        "buffer": True
    },
    "test_runner": {
        "parallel": False,
        "max_workers": 1
    }
}

# Configuración de pruebas de rendimiento
PERFORMANCE_TESTS_CONFIG = {
    "test_discovery": {
        "pattern": "test_*.py",
        "start_dir": "tests/performance",
        "top_level_dir": PROJECT_ROOT
    },
    "test_loader": {
        "verbosity": 1,
        "failfast": False,
        "buffer": False
    },
    "test_runner": {
        "parallel": False,
        "max_workers": 1
    }
}

# Configuración de pruebas de seguridad
SECURITY_TESTS_CONFIG = {
    "test_discovery": {
        "pattern": "test_*.py",
        "start_dir": "tests/security",
        "top_level_dir": PROJECT_ROOT
    },
    "test_loader": {
        "verbosity": 2,
        "failfast": False,
        "buffer": True
    },
    "test_runner": {
        "parallel": False,
        "max_workers": 1
    }
}

# Configuración de cobertura de código
COVERAGE_CONFIG = {
    "source": [
        "edge_gateway",
        "policy_engine",
        "risk_evaluator",
        "idp_connector",
        "audit_logger"
    ],
    "omit": [
        "*/tests/*",
        "*/test_*",
        "*/__pycache__/*",
        "*/venv/*",
        "*/env/*",
        "*/node_modules/*"
    ],
    "branch": True,
    "show_missing": True,
    "fail_under": 80,
    "report_formats": ["html", "xml", "term"],
    "html_dir": "tests/coverage/html",
    "xml_output": "tests/coverage/coverage.xml"
}

# Configuración de pruebas de Docker
DOCKER_TESTS_CONFIG = {
    "docker_compose_file": "docker-compose.test.yml",
    "services": [
        "edge-gateway",
        "policy-engine",
        "risk-evaluator",
        "idp-connector",
        "audit-logger"
    ],
    "timeout": 300,  # 5 minutos
    "cleanup": True,
    "network_name": "ztna_test_network"
}

# Configuración de base de datos de pruebas
TEST_DATABASE_CONFIG = {
    "sqlite": {
        "database": ":memory:",
        "timeout": 30,
        "check_same_thread": False
    },
    "postgresql": {
        "host": "localhost",
        "port": 5432,
        "database": "ztna_test",
        "user": "test_user",
        "password": "test_password"
    },
    "mysql": {
        "host": "localhost",
        "port": 3306,
        "database": "ztna_test",
        "user": "test_user",
        "password": "test_password"
    }
}

# Configuración de mocks y fixtures
MOCK_CONFIG = {
    "external_services": {
        "ldap": True,
        "smtp": True,
        "sms": True,
        "webhook": True
    },
    "time": {
        "freeze_time": "2024-01-01 12:00:00",
        "timezone": "UTC"
    },
    "random": {
        "seed": 42
    }
}

# Configuración de fixtures
FIXTURES_CONFIG = {
    "data_files": {
        "users": "tests/fixtures/users.json",
        "policies": "tests/fixtures/policies.json",
        "risk_data": "tests/fixtures/risk_data.json",
        "audit_events": "tests/fixtures/audit_events.json"
    },
    "cleanup": {
        "after_each_test": True,
        "after_test_class": True,
        "after_test_suite": True
    }
}

# Configuración de logging de pruebas
TEST_LOGGING_CONFIG = {
    "level": "DEBUG",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "tests/test.log",
    "max_size": "10MB",
    "backup_count": 5
}

# Configuración de timeouts
TIMEOUT_CONFIG = {
    "unit_tests": 30,
    "integration_tests": 120,
    "system_tests": 300,
    "performance_tests": 600,
    "security_tests": 180
}

# Configuración de entornos de prueba
TEST_ENVIRONMENTS = {
    "development": {
        "database": "sqlite",
        "logging": "DEBUG",
        "mocking": True,
        "cleanup": True
    },
    "staging": {
        "database": "postgresql",
        "logging": "INFO",
        "mocking": False,
        "cleanup": True
    },
    "production": {
        "database": "postgresql",
        "logging": "WARNING",
        "mocking": False,
        "cleanup": False
    }
}

# Configuración de reportes de pruebas
TEST_REPORTING_CONFIG = {
    "junit_xml": {
        "enabled": True,
        "output_dir": "tests/reports/junit",
        "filename": "test-results.xml"
    },
    "html": {
        "enabled": True,
        "output_dir": "tests/reports/html",
        "filename": "test-report.html"
    },
    "json": {
        "enabled": True,
        "output_dir": "tests/reports/json",
        "filename": "test-results.json"
    },
    "coverage": {
        "enabled": True,
        "output_dir": "tests/reports/coverage",
        "formats": ["html", "xml", "term"]
    }
}

# Configuración de herramientas de prueba
TEST_TOOLS_CONFIG = {
    "pytest": {
        "addopts": [
            "-v",
            "--tb=short",
            "--strict-markers",
            "--disable-warnings",
            "--color=yes"
        ],
        "markers": [
            "slow: marks tests as slow (deselect with '-m \"not slow\"')",
            "integration: marks tests as integration tests",
            "system: marks tests as system tests",
            "performance: marks tests as performance tests",
            "security: marks tests as security tests",
            "unit: marks tests as unit tests"
        ]
    },
    "coverage": {
        "run": {
            "source": ["edge_gateway", "policy_engine", "risk_evaluator", "idp_connector", "audit_logger"],
            "omit": ["*/tests/*", "*/test_*", "*/__pycache__/*"]
        },
        "report": {
            "show_missing": True,
            "fail_under": 80
        },
        "html": {
            "directory": "tests/coverage/html"
        }
    }
}

# Configuración de pruebas de carga
LOAD_TEST_CONFIG = {
    "users": 100,
    "spawn_rate": 10,
    "run_time": "5m",
    "target_rps": 1000,
    "stop_timeout": 60
}

# Configuración de pruebas de estrés
STRESS_TEST_CONFIG = {
    "users": 500,
    "spawn_rate": 50,
    "run_time": "10m",
    "target_rps": 5000,
    "stop_timeout": 120
}

# Configuración de pruebas de seguridad
SECURITY_TEST_CONFIG = {
    "vulnerability_scanning": True,
    "penetration_testing": True,
    "security_headers": True,
    "input_validation": True,
    "output_encoding": True,
    "authentication": True,
    "authorization": True,
    "session_management": True
}

# Configuración de limpieza de pruebas
CLEANUP_CONFIG = {
    "files": [
        "*.log",
        "*.db",
        "*.tmp",
        "*.cache"
    ],
    "directories": [
        "tests/tmp",
        "tests/coverage",
        "tests/reports"
    ],
    "databases": True,
    "logs": True,
    "temp_files": True
}

# Función para obtener la configuración de pruebas
def get_test_config(test_type="unit"):
    """Obtiene la configuración de pruebas según el tipo especificado"""
    configs = {
        "unit": UNIT_TESTS_CONFIG,
        "integration": INTEGRATION_TESTS_CONFIG,
        "system": SYSTEM_TESTS_CONFIG,
        "performance": PERFORMANCE_TESTS_CONFIG,
        "security": SECURITY_TESTS_CONFIG
    }
    
    return configs.get(test_type, UNIT_TESTS_CONFIG)

# Función para obtener la configuración del entorno de prueba
def get_test_environment(env="development"):
    """Obtiene la configuración del entorno de prueba"""
    return TEST_ENVIRONMENTS.get(env, TEST_ENVIRONMENTS["development"])

# Función para obtener la configuración de cobertura
def get_coverage_config():
    """Obtiene la configuración de cobertura de código"""
    return COVERAGE_CONFIG

# Función para obtener la configuración de Docker
def get_docker_test_config():
    """Obtiene la configuración de pruebas de Docker"""
    return DOCKER_TESTS_CONFIG

# Función para obtener la configuración de base de datos de pruebas
def get_test_database_config(db_type="sqlite"):
    """Obtiene la configuración de base de datos de pruebas"""
    return TEST_DATABASE_CONFIG.get(db_type, TEST_DATABASE_CONFIG["sqlite"])

# Función para obtener la configuración de mocks
def get_mock_config():
    """Obtiene la configuración de mocks y fixtures"""
    return MOCK_CONFIG

# Función para obtener la configuración de fixtures
def get_fixtures_config():
    """Obtiene la configuración de fixtures"""
    return FIXTURES_CONFIG

# Función para obtener la configuración de logging de pruebas
def get_test_logging_config():
    """Obtiene la configuración de logging de pruebas"""
    return TEST_LOGGING_CONFIG

# Función para obtener la configuración de timeouts
def get_timeout_config():
    """Obtiene la configuración de timeouts de pruebas"""
    return TIMEOUT_CONFIG

# Función para obtener la configuración de reportes
def get_test_reporting_config():
    """Obtiene la configuración de reportes de pruebas"""
    return TEST_REPORTING_CONFIG

# Función para obtener la configuración de herramientas
def get_test_tools_config():
    """Obtiene la configuración de herramientas de prueba"""
    return TEST_TOOLS_CONFIG

# Función para obtener la configuración de pruebas de carga
def get_load_test_config():
    """Obtiene la configuración de pruebas de carga"""
    return LOAD_TEST_CONFIG

# Función para obtener la configuración de pruebas de estrés
def get_stress_test_config():
    """Obtiene la configuración de pruebas de estrés"""
    return STRESS_TEST_CONFIG

# Función para obtener la configuración de pruebas de seguridad
def get_security_test_config():
    """Obtiene la configuración de pruebas de seguridad"""
    return SECURITY_TEST_CONFIG

# Función para obtener la configuración de limpieza
def get_cleanup_config():
    """Obtiene la configuración de limpieza de pruebas"""
    return CLEANUP_CONFIG

# Configuración por defecto para ejecutar pruebas
if __name__ == "__main__":
    print("Configuración de Pruebas del Sistema ZTNA")
    print("=" * 50)
    print(f"Directorio de pruebas: {TEST_BASE_DIR}")
    print(f"Directorio raíz del proyecto: {PROJECT_ROOT}")
    print(f"Tipos de pruebas disponibles: {list(TEST_ENVIRONMENTS.keys())}")
    print(f"Configuración de cobertura: {COVERAGE_CONFIG['fail_under']}% mínimo")
    print("=" * 50)
