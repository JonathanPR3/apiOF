"""
Script de prueba para el módulo de gestión de rostros
"""

import requests
import json
from pathlib import Path

# Configuración
BASE_URL = "http://localhost:8000"
TEST_IMAGE = "test_face.jpg"  # Asegúrate de tener esta imagen en el directorio


def test_faces_module():
    """Prueba completa del módulo de faces"""

    print("=" * 60)
    print("TEST: Módulo de Gestión de Rostros Faciales")
    print("=" * 60)

    # 1. Registrar usuario de prueba
    print("\n1. Registrando usuario de prueba...")
    register_data = {
        "name": "Test",
        "email": "test_faces@example.com",
        "password": "password123"
    }

    response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
    if response.status_code == 201:
        print("✅ Usuario registrado exitosamente")
    else:
        print(f"❌ Error al registrar: {response.text}")
        return

    # 2. Login para obtener token
    print("\n2. Obteniendo token de autenticación...")
    login_data = {
        "username": "test_faces@example.com",
        "password": "password123"
    }

    response = requests.post(
        f"{BASE_URL}/auth/login",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )

    if response.status_code == 200:
        token = response.json()["access_token"]
        print(f"✅ Token obtenido: {token[:20]}...")
    else:
        print(f"❌ Error al login: {response.text}")
        return

    headers = {"Authorization": f"Bearer {token}"}

    # 3. Verificar que el archivo de imagen existe
    print("\n3. Verificando imagen de prueba...")
    if not Path(TEST_IMAGE).exists():
        print(f"⚠️  No se encontró {TEST_IMAGE}")
        print(f"   Crea una imagen de prueba o cambia TEST_IMAGE en el script")
        return
    print(f"✅ Imagen encontrada: {TEST_IMAGE}")

    # 4. Crear rostro sin usuario
    print("\n4. Creando rostro de visitante...")
    with open(TEST_IMAGE, "rb") as f:
        files = {"image": f}
        data = {
            "full_name": "María López"
        }

        response = requests.post(
            f"{BASE_URL}/api/v1/faces",
            headers=headers,
            files=files,
            data=data
        )

    if response.status_code == 201:
        face = response.json()
        face_id = face["id"]
        print(f"✅ Rostro creado: ID={face_id}, Tipo={face['type']}")
    else:
        print(f"❌ Error al crear rostro: {response.text}")
        return

    # 5. Listar rostros
    print("\n5. Listando rostros...")
    response = requests.get(f"{BASE_URL}/api/v1/faces", headers=headers)

    if response.status_code == 200:
        faces_list = response.json()
        print(f"✅ Total de rostros: {faces_list['total']}")
        for face_item in faces_list["data"]:
            print(f"   - ID={face_item['id']}, Nombre={face_item['display_name']}, Tipo={face_item['type']}")
    else:
        print(f"❌ Error al listar: {response.text}")

    # 6. Obtener detalle del rostro
    print(f"\n6. Obteniendo detalle del rostro {face_id}...")
    response = requests.get(f"{BASE_URL}/api/v1/faces/{face_id}", headers=headers)

    if response.status_code == 200:
        detail = response.json()
        print(f"✅ Detalle obtenido:")
        print(f"   - ID: {detail['id']}")
        print(f"   - Tipo: {detail['type']}")
        if detail['type'] == 'non_user':
            print(f"   - Nombre: {detail['metadata']['full_name']}")
    else:
        print(f"❌ Error al obtener detalle: {response.text}")

    # 7. Reconocer rostro
    print("\n7. Probando reconocimiento facial...")
    with open(TEST_IMAGE, "rb") as f:
        files = {"image": f}
        data = {"threshold": 0.4, "top_n": 1}

        response = requests.post(
            f"{BASE_URL}/api/v1/faces/recognize",
            headers=headers,
            files=files,
            data=data
        )

    if response.status_code == 200:
        result = response.json()
        if result["match_found"]:
            print(f"✅ Match encontrado!")
            print(f"   - Confianza: {result['confidence']*100:.1f}%")
            print(f"   - Tipo: {result['face']['type']}")
        else:
            print(f"⚠️  No se encontró match: {result['message']}")
    else:
        print(f"❌ Error en reconocimiento: {response.text}")

    # 8. Actualizar rostro
    print(f"\n8. Actualizando rostro {face_id}...")
    data = {
        "full_name": "María López Actualizada"
    }

    response = requests.put(
        f"{BASE_URL}/api/v1/faces/{face_id}",
        headers=headers,
        data=data
    )

    if response.status_code == 200:
        print("✅ Rostro actualizado exitosamente")
    else:
        print(f"❌ Error al actualizar: {response.text}")

    # 9. Eliminar rostro
    print(f"\n9. Eliminando rostro {face_id}...")
    response = requests.delete(f"{BASE_URL}/api/v1/faces/{face_id}", headers=headers)

    if response.status_code == 204:
        print("✅ Rostro eliminado exitosamente")
    else:
        print(f"❌ Error al eliminar: {response.text}")

    # 10. Verificar eliminación
    print(f"\n10. Verificando eliminación...")
    response = requests.get(f"{BASE_URL}/api/v1/faces/{face_id}", headers=headers)

    if response.status_code == 404:
        print("✅ Rostro eliminado correctamente")
    else:
        print("⚠️  El rostro aún existe")

    print("\n" + "=" * 60)
    print("PRUEBAS COMPLETADAS")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_faces_module()
    except requests.exceptions.ConnectionError:
        print("❌ Error: No se pudo conectar al servidor")
        print("   Asegúrate de que el servidor esté corriendo en http://localhost:8000")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
