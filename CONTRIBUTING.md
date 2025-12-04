# 🤝 Guía de Contribución

## 📋 Tabla de Contenidos

1. [Código de Conducta](#código-de-conducta)
2. [Cómo Contribuir](#cómo-contribuir)
3. [Proceso de Desarrollo](#proceso-de-desarrollo)
4. [Estándares de Código](#estándares-de-código)
5. [Testing](#testing)
6. [Documentación](#documentación)

---

## 📜 Código de Conducta

Este proyecto sigue un código de conducta para asegurar un ambiente acogedor y respetuoso para todos los contribuidores.

### Nuestros Valores

- ✅ Respeto mutuo
- ✅ Comunicación constructiva
- ✅ Colaboración
- ✅ Inclusión

---

## 🚀 Cómo Contribuir

### Reportar Bugs

1. Verifica que el bug no haya sido reportado ya
2. Crea un nuevo issue con:
   - Descripción clara del problema
   - Pasos para reproducir
   - Comportamiento esperado vs actual
   - Información del entorno (OS, Python version, etc.)

### Sugerir Mejoras

1. Abre un issue con la etiqueta "enhancement"
2. Describe la mejora propuesta
3. Explica por qué sería útil
4. Proporciona ejemplos si es posible

### Contribuir Código

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Realiza tus cambios
4. Agrega tests si es necesario
5. Asegúrate de que todos los tests pasen
6. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
7. Push a la rama (`git push origin feature/AmazingFeature`)
8. Abre un Pull Request

---

## 💻 Proceso de Desarrollo

### Estructura de Ramas

- `main` - Código de producción estable
- `develop` - Código en desarrollo
- `feature/*` - Nuevas características
- `bugfix/*` - Correcciones de bugs
- `hotfix/*` - Correcciones urgentes

### Workflow

```
1. Crear rama desde develop
2. Desarrollar feature
3. Escribir tests
4. Ejecutar tests
5. Actualizar documentación
6. Crear Pull Request
7. Code review
8. Merge a develop
9. Testing en develop
10. Merge a main
```

---

## 📝 Estándares de Código

### Python Style Guide

Seguimos [PEP 8](https://www.python.org/dev/peps/pep-0008/) con algunas modificaciones:

- **Indentación:** 4 espacios
- **Línea máxima:** 120 caracteres
- **Nombres:** snake_case para funciones/variables, PascalCase para clases
- **Docstrings:** Google style

### Ejemplo de Código

```python
def authenticate_user(
    username: str, 
    password: str, 
    client_ip: str = ''
) -> Dict[str, Any]:
    """
    Autentica un usuario en el sistema.
    
    Args:
        username: Nombre de usuario
        password: Contraseña del usuario
        client_ip: IP del cliente (opcional)
    
    Returns:
        Diccionario con resultado de autenticación
    
    Raises:
        ValueError: Si las credenciales son inválidas
    """
    # Implementación aquí
    pass
```

### Type Hints

Usa type hints en todas las funciones:

```python
from typing import Dict, Any, Optional, List

def process_data(
    data: Dict[str, Any],
    options: Optional[List[str]] = None
) -> Dict[str, Any]:
    pass
```

### Docstrings

Todas las funciones públicas deben tener docstrings:

```python
def calculate_risk_score(context: Dict[str, Any]) -> float:
    """
    Calcula el score de riesgo basado en el contexto.
    
    Args:
        context: Contexto de la solicitud (IP, dispositivo, etc.)
    
    Returns:
        Score de riesgo (0-100)
    """
    pass
```

---

## 🧪 Testing

### Escribir Tests

- ✅ Tests unitarios para funciones individuales
- ✅ Tests de integración para flujos completos
- ✅ Tests de seguridad para validar protecciones

### Ejecutar Tests

```bash
# Todos los tests
pytest

# Tests específicos
pytest tests/test_authentication.py

# Con cobertura
pytest --cov=. --cov-report=html
```

### Cobertura Mínima

- **Nuevo código:** Mínimo 80% de cobertura
- **Código crítico:** Mínimo 90% de cobertura

---

## 📚 Documentación

### Actualizar Documentación

Cuando agregues nuevas características:

1. ✅ Actualiza README.md si es necesario
2. ✅ Actualiza INSTALL.md si cambia el proceso de instalación
3. ✅ Actualiza API.md si agregas nuevos endpoints
4. ✅ Agrega docstrings a funciones nuevas
5. ✅ Actualiza comentarios en código complejo

### Formato de Documentación

- Usa Markdown para documentación
- Incluye ejemplos de código
- Agrega diagramas cuando sea útil
- Mantén la documentación actualizada

---

## 🔍 Code Review

### Proceso de Review

1. **Automático:** CI/CD ejecuta tests
2. **Manual:** Al menos un reviewer debe aprobar
3. **Feedback:** Comentarios constructivos
4. **Iteración:** Hacer cambios según feedback

### Checklist de Review

- [ ] Código sigue estándares
- [ ] Tests pasan
- [ ] Documentación actualizada
- [ ] No introduce vulnerabilidades
- [ ] Performance aceptable
- [ ] Manejo de errores adecuado

---

## 📦 Pull Requests

### Template de PR

```markdown
## Descripción
Breve descripción de los cambios

## Tipo de Cambio
- [ ] Bug fix
- [ ] Nueva feature
- [ ] Breaking change
- [ ] Documentación

## Testing
Cómo se probaron los cambios

## Checklist
- [ ] Tests pasan
- [ ] Documentación actualizada
- [ ] Código sigue estándares
```

---

## 🐛 Reportar Vulnerabilidades

**NO** reportes vulnerabilidades de seguridad en issues públicos.

En su lugar:
1. Envía un email a: security@example.com
2. Incluye detalles de la vulnerabilidad
3. Espera respuesta antes de hacer público

---

## 📞 Contacto

Para preguntas sobre contribuciones:
- Abre un issue en GitHub
- Consulta la documentación
- Contacta a los maintainers

---

**Gracias por contribuir!** 🎉

