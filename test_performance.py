"""
Script para medir el rendimiento de extracción de embeddings
"""

import time
from app.services.embedding_service import embedding_service

# Pon aquí la ruta a una imagen de prueba
TEST_IMAGE = "test_face.jpg"

print("=" * 60)
print("TEST DE RENDIMIENTO - Extracción de Embeddings")
print("=" * 60)

# Primera ejecución (puede tardar más por carga de modelos)
print("\n1. Primera ejecución (carga de modelos)...")
start = time.time()
try:
    with open(TEST_IMAGE, "rb") as f:
        image_data = f.read()

    embedding = embedding_service.extract_embedding(image_data)
    elapsed = time.time() - start
    print(f"✅ Completado en {elapsed:.2f} segundos")
    print(f"   Embedding generado: {len(embedding)} dimensiones")
except FileNotFoundError:
    print(f"❌ No se encontró {TEST_IMAGE}")
    print("   Coloca una imagen de prueba o cambia TEST_IMAGE")
    exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)

# Ejecuciones subsecuentes (deberían ser más rápidas)
print("\n2. Ejecutando 5 veces más para promediar...")
times = []
for i in range(5):
    start = time.time()
    embedding = embedding_service.extract_embedding(image_data)
    elapsed = time.time() - start
    times.append(elapsed)
    print(f"   Intento {i+1}: {elapsed:.2f}s")

avg_time = sum(times) / len(times)
print(f"\n📊 Tiempo promedio: {avg_time:.2f} segundos")

if avg_time < 3:
    print("✅ Excelente rendimiento (posible GPU)")
elif avg_time < 7:
    print("✅ Buen rendimiento (CPU normal)")
elif avg_time < 15:
    print("⚠️  Rendimiento aceptable (CPU lento)")
else:
    print("❌ Rendimiento bajo (considera optimización)")

print("\n" + "=" * 60)
