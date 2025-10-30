#!/usr/bin/env python3
"""
Script de pruebas automatizadas para la API
"""

import requests
import json
import sys
from time import sleep

# Configuración
BASE_URL = "http://localhost:8000"
TEST_EMAIL = "test_user@ejemplo.com"
TEST_PASSWORD = "test12345"
ADMIN_EMAIL = "admin@demo.com"
ADMIN_PASSWORD = "admin123456"

# Colores para output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

def print_test(test_name):
    print(f"\n{BLUE}▶ {test_name}{RESET}")

def print_success(message):
    print(f"{GREEN}✓ {message}{RESET}")

def print_error(message):
    print(f"{RED}✗ {message}{RESET}")

def print_warning(message):
    print(f"{YELLOW}⚠ {message}{RESET}")

def test_health_check():
    """Test 1: Health check"""
    print_test("Test 1: Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print_success("API está funcionando correctamente")
        return True
    except Exception as e:
        print_error(f"Error en health check: {e}")
        return False

def test_register_user():
    """Test 2: Registrar usuario"""
    print_test("Test 2: Registro de Usuario")
    try:
        payload = {
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "name": "Test",
            "last_name": "Usuario",
            "mother_last_name": "Prueba",
            "role": "USER",
            "organization_id": 1
        }
        response = requests.post(f"{BASE_URL}/auth/register", json=payload)
        
        if response.status_code == 409:
            print_warning("Usuario ya existe (esto está bien para tests repetidos)")
            return True
        
        assert response.status_code == 201
        data = response.json()
        assert "email" in data
        assert data["email"] == TEST_EMAIL
        print_success(f"Usuario registrado: {TEST_EMAIL}")
        return True
    except AssertionError:
        print_error(f"Error en registro: status {response.status_code}")
        return False
    except Exception as e:
        print_error(f"Error en registro: {e}")
        return False

def test_login():
    """Test 3: Login y obtener token"""
    print_test("Test 3: Login")
    try:
        payload = {
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        token = data["access_token"]
        print_success("Login exitoso")
        print_success(f"Token obtenido: {token[:20]}...")
        return token
    except Exception as e:
        print_error(f"Error en login: {e}")
        return None

def test_get_me(token):
    """Test 4: Obtener perfil del usuario actual"""
    print_test("Test 4: Obtener Perfil (/auth/me)")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "email" in data
        assert data["email"] == TEST_EMAIL
        print_success(f"Perfil obtenido: {data['name']} {data['last_name']}")
        return data
    except Exception as e:
        print_error(f"Error obteniendo perfil: {e}")
        return None

def test_admin_login():
    """Test 5: Login como admin"""
    print_test("Test 5: Login como Admin")
    try:
        payload = {
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=payload)
        assert response.status_code == 200
        data = response.json()
        token = data["access_token"]
        print_success("Login admin exitoso")
        return token
    except Exception as e:
        print_error(f"Error en login admin: {e}")
        return None

def test_list_users(admin_token):
    """Test 6: Listar usuarios (admin)"""
    print_test("Test 6: Listar Usuarios (Admin)")
    try:
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/users", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print_success(f"Usuarios obtenidos: {len(data)}")
        return data
    except Exception as e:
        print_error(f"Error listando usuarios: {e}")
        return None

def test_unauthorized_access():
    """Test 7: Intento de acceso sin token"""
    print_test("Test 7: Acceso No Autorizado")
    try:
        response = requests.get(f"{BASE_URL}/auth/me")
        assert response.status_code == 403 or response.status_code == 401
        print_success("Protección contra acceso no autorizado funciona")
        return True
    except Exception as e:
        print_error(f"Error en test de autorización: {e}")
        return False

def test_invalid_login():
    """Test 8: Login con credenciales inválidas"""
    print_test("Test 8: Login con Credenciales Inválidas")
    try:
        payload = {
            "email": TEST_EMAIL,
            "password": "passwordincorrecto"
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=payload)
        assert response.status_code == 401
        print_success("Rechazo de credenciales inválidas funciona")
        return True
    except Exception as e:
        print_error(f"Error en test de login inválido: {e}")
        return False

def test_update_user(user_token, user_data):
    """Test 9: Actualizar usuario"""
    print_test("Test 9: Actualizar Usuario")
    try:
        headers = {"Authorization": f"Bearer {user_token}"}
        payload = {
            "name": "Test Actualizado"
        }
        user_id = user_data["id"]
        response = requests.put(f"{BASE_URL}/users/{user_id}", json=payload, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Actualizado"
        print_success("Usuario actualizado correctamente")
        return True
    except Exception as e:
        print_error(f"Error actualizando usuario: {e}")
        return False

def test_change_password(user_token, user_data):
    """Test 10: Cambiar contraseña"""
    print_test("Test 10: Cambiar Contraseña")
    try:
        headers = {"Authorization": f"Bearer {user_token}"}
        payload = {
            "new_password": "nuevapassword123"
        }
        user_id = user_data["id"]
        response = requests.post(
            f"{BASE_URL}/users/{user_id}/change-password",
            json=payload,
            headers=headers
        )
        assert response.status_code == 200
        print_success("Contraseña cambiada")
        
        # Intentar login con nueva contraseña
        login_payload = {
            "email": TEST_EMAIL,
            "password": "nuevapassword123"
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_payload)
        assert response.status_code == 200
        print_success("Login con nueva contraseña exitoso")
        
        # Restaurar contraseña original para futuros tests
        new_token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {new_token}"}
        payload = {"new_password": TEST_PASSWORD}
        requests.post(
            f"{BASE_URL}/users/{user_id}/change-password",
            json=payload,
            headers=headers
        )
        
        return True
    except Exception as e:
        print_error(f"Error cambiando contraseña: {e}")
        return False

def run_all_tests():
    """Ejecutar todos los tests"""
    print(f"\n{BLUE}{'='*60}")
    print(f"SUITE DE PRUEBAS AUTOMATIZADAS")
    print(f"{'='*60}{RESET}\n")
    
    results = []
    
    # Test 1: Health check
    results.append(("Health Check", test_health_check()))
    
    if not results[-1][1]:
        print_warning(f"Comando: python main.py")
        print_warning(f"O con Docker: docker-compose up -d")
        return
    
    sleep(0.5)
    
    # Test 2: Registro
    results.append(("Registro de Usuario", test_register_user()))
    sleep(0.5)
    
    # Test 3: Login
    user_token = test_login()
    results.append(("Login Usuario", user_token is not None))
    sleep(0.5)
    
    if not user_token:
        print_error("\nNo se pudo obtener token. Tests restantes omitidos.")
        return
    
    # Test 4: Obtener perfil
    user_data = test_get_me(user_token)
    results.append(("Obtener Perfil", user_data is not None))
    sleep(0.5)
    
    # Test 5: Login admin
    admin_token = test_admin_login()
    results.append(("Login Admin", admin_token is not None))
    sleep(0.5)
    
    # Test 6: Listar usuarios
    if admin_token:
        users = test_list_users(admin_token)
        results.append(("Listar Usuarios", users is not None))
        sleep(0.5)
    
    # Test 7: Acceso no autorizado
    results.append(("Protección No Autorizado", test_unauthorized_access()))
    sleep(0.5)
    
    # Test 8: Login inválido
    results.append(("Rechazo Login Inválido", test_invalid_login()))
    sleep(0.5)
    
    # Test 9: Actualizar usuario
    if user_token and user_data:
        results.append(("Actualizar Usuario", test_update_user(user_token, user_data)))
        sleep(0.5)
    
    # Test 10: Cambiar contraseña
    if user_token and user_data:
        results.append(("Cambiar Contraseña", test_change_password(user_token, user_data)))
    
    # Resumen
    print(f"\n{BLUE}{'='*60}")
    print(f"RESUMEN DE PRUEBAS")
    print(f"{'='*60}{RESET}\n")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{GREEN}✓ PASS{RESET}" if result else f"{RED}✗ FAIL{RESET}"
        print(f"{test_name:.<50} {status}")
    
    print(f"\n{BLUE}{'='*60}{RESET}")
    if passed == total:
        print(f"{GREEN}✅ TODOS LOS TESTS PASARON ({passed}/{total}){RESET}")
    else:
        print(f"{YELLOW} {passed}/{total} tests pasaron{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")

if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Tests interrumpidos por el usuario{RESET}\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n{RED}Error fatal: {e}{RESET}\n")
        sys.exit(1)
