#!/usr/bin/env python3
"""
Script para iniciar todos los módulos del sistema ZTNA
"""

import subprocess
import time
import sys
import os
from pathlib import Path

# Cargar variables de entorno desde .env si existe
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv no instalado, usar variables de sistema

def start_module(module_name, port, script_path, base_dir):
    """Inicia un módulo en un proceso separado"""
    try:
        print(f"Iniciando {module_name} en puerto {port}...")
        
        # Ruta completa del script
        script_full_path = base_dir / script_path
        
        if not script_full_path.exists():
            print(f"❌ Script no encontrado: {script_full_path}")
            return None
        
        # Preparar variables de entorno (copiar del proceso actual)
        env = os.environ.copy()
        
        # Iniciar proceso desde el directorio base
        process = subprocess.Popen(
            [sys.executable, str(script_full_path)],
            cwd=str(base_dir),
            env=env,  # Pasar variables de entorno
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Esperar un momento para verificar que se inició
        time.sleep(2)
        
        if process.poll() is None:
            print(f"✅ {module_name} iniciado exitosamente (PID: {process.pid})")
            return process
        else:
            # Leer stderr para ver el error
            _, stderr = process.communicate()
            print(f"❌ Error iniciando {module_name}")
            if stderr:
                print(f"   Error: {stderr[:200]}")
            return None
            
    except Exception as e:
        print(f"❌ Error iniciando {module_name}: {e}")
        return None

def main():
    """Función principal"""
    print("🚀 Iniciando Sistema ZTNA Modular...")
    print("=" * 50)
    
    # Obtener directorio base del proyecto
    base_dir = Path(__file__).parent.parent
    
    # Configuración de módulos
    modules = [
        {
            'name': 'Policy Engine',
            'port': 8001,
            'script': 'policy_engine/main.py'
        },
        {
            'name': 'Risk Evaluator',
            'port': 8002,
            'script': 'risk_evaluator/main.py'
        },
        {
            'name': 'IdP Connector',
            'port': 8003,
            'script': 'idp_connector/main.py'
        },
        {
            'name': 'Audit Logger',
            'port': 8004,
            'script': 'audit_logger/main.py'
        },
        {
            'name': 'AI Intelligence Hub',
            'port': 8005,
            'script': 'ai_intelligence_hub/main.py'
        },
        {
            'name': 'Device Registry',
            'port': 8006,
            'script': 'device_registry/main.py'
        },
        {
            'name': 'Dashboard',
            'port': 8007,
            'script': 'dashboard/main.py'
        },
        {
            'name': 'Edge Gateway',
            'port': 8080,
            'script': 'edge_gateway/main.py'
        }
    ]
    
    processes = []
    
    # Iniciar módulos en orden (dependencias primero)
    for module in modules:
        process = start_module(
            module['name'],
            module['port'],
            module['script'],
            base_dir
        )
        
        if process:
            processes.append((module['name'], process))
        else:
            print(f"❌ No se pudo iniciar {module['name']}")
            print("Deteniendo módulos ya iniciados...")
            
            # Detener módulos ya iniciados
            for name, proc in processes:
                print(f"Deteniendo {name}...")
                proc.terminate()
                proc.wait()
            
            sys.exit(1)
        
        # Esperar entre módulos
        time.sleep(1)
    
    print("\n" + "=" * 50)
    print("🎉 Todos los módulos iniciados exitosamente!")
    print("\nServicios disponibles:")
    print(f"  • Policy Engine: http://localhost:8001")
    print(f"  • Risk Evaluator: http://localhost:8002")
    print(f"  • IdP Connector: http://localhost:8003")
    print(f"  • Audit Logger: http://localhost:8004")
    print(f"  • AI Intelligence Hub: http://localhost:8005")
    print(f"  • Device Registry: http://localhost:8006")
    print(f"  • Dashboard: http://localhost:8007")
    print(f"  • Edge Gateway: http://localhost:8080")
    print("\nPresiona Ctrl+C para detener todos los módulos...")
    
    try:
        # Mantener script ejecutándose
        while True:
            time.sleep(1)
            
            # Verificar que todos los procesos estén vivos
            for name, process in processes:
                if process.poll() is not None:
                    print(f"❌ {name} se detuvo inesperadamente")
                    sys.exit(1)
                    
    except KeyboardInterrupt:
        print("\n\n🛑 Deteniendo módulos...")
        
        # Detener todos los módulos
        for name, process in processes:
            print(f"Deteniendo {name}...")
            process.terminate()
            process.wait()
        
        print("✅ Todos los módulos detenidos")

if __name__ == "__main__":
    main()
