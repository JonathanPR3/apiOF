"""
Servicio para extracción de embeddings faciales usando DeepFace
"""

from deepface import DeepFace
import numpy as np
import json
import io
from PIL import Image
from typing import Union, List
import tempfile
import os


class EmbeddingService:
    """Servicio para gestión de embeddings faciales"""

    MODEL_NAME = "Facenet512"
    DETECTOR_BACKEND = "opencv"
    EMBEDDING_SIZE = 512

    def extract_embedding(self, image_data: Union[bytes, str]) -> List[float]:
        """
        Extrae embedding de una imagen

        Args:
            image_data: Datos de la imagen en bytes o ruta al archivo

        Returns:
            Lista de 512 floats representando el embedding

        Raises:
            ValueError: Si no se detecta rostro en la imagen
            Exception: Si hay error en el procesamiento
        """
        try:
            # Si es bytes, guardar temporalmente
            if isinstance(image_data, bytes):
                # Guardar imagen temporalmente
                with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
                    tmp_file.write(image_data)
                    temp_path = tmp_file.name

                try:
                    # Extraer embedding
                    result = DeepFace.represent(
                        img_path=temp_path,
                        model_name=self.MODEL_NAME,
                        enforce_detection=True,
                        detector_backend=self.DETECTOR_BACKEND,
                        align=True
                    )
                finally:
                    # Limpiar archivo temporal
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
            else:
                # Es una ruta de archivo
                result = DeepFace.represent(
                    img_path=image_data,
                    model_name=self.MODEL_NAME,
                    enforce_detection=True,
                    detector_backend=self.DETECTOR_BACKEND,
                    align=True
                )

            # DeepFace.represent retorna una lista de diccionarios (uno por rostro detectado)
            if not result or len(result) == 0:
                raise ValueError("No se detectó ningún rostro en la imagen")

            # Tomar el primer rostro detectado
            embedding = result[0]["embedding"]

            # Validar tamaño del embedding
            if len(embedding) != self.EMBEDDING_SIZE:
                raise ValueError(f"Embedding tiene tamaño incorrecto: {len(embedding)} (esperado: {self.EMBEDDING_SIZE})")

            return embedding

        except ValueError as e:
            # Re-lanzar errores de validación
            raise e
        except Exception as e:
            raise Exception(f"Error al extraer embedding: {str(e)}")

    def serialize_embedding(self, embedding: List[float]) -> str:
        """
        Serializa embedding a JSON string para guardar en base de datos

        Args:
            embedding: Lista de floats

        Returns:
            JSON string del embedding
        """
        return json.dumps(embedding)

    def deserialize_embedding(self, embedding_str: str) -> np.ndarray:
        """
        Deserializa embedding desde JSON string

        Args:
            embedding_str: JSON string del embedding

        Returns:
            Numpy array del embedding
        """
        try:
            embedding_list = json.loads(embedding_str)
            return np.array(embedding_list, dtype=np.float64)
        except (json.JSONDecodeError, ValueError) as e:
            raise ValueError(f"Error al deserializar embedding: {str(e)}")

    def validate_image(self, image_data: bytes) -> bool:
        """
        Valida que la imagen contenga al menos un rostro detectable

        Args:
            image_data: Datos de la imagen en bytes

        Returns:
            True si la imagen es válida y contiene rostro
        """
        try:
            self.extract_embedding(image_data)
            return True
        except:
            return False

    def detect_faces_count(self, image_data: bytes) -> int:
        """
        Cuenta cuántos rostros hay en la imagen

        Args:
            image_data: Datos de la imagen en bytes

        Returns:
            Número de rostros detectados
        """
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
                tmp_file.write(image_data)
                temp_path = tmp_file.name

            try:
                result = DeepFace.represent(
                    img_path=temp_path,
                    model_name=self.MODEL_NAME,
                    enforce_detection=True,
                    detector_backend=self.DETECTOR_BACKEND,
                    align=True
                )
                return len(result)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        except:
            return 0

    def get_image_dimensions(self, image_data: bytes) -> tuple:
        """
        Obtiene las dimensiones de la imagen

        Args:
            image_data: Datos de la imagen en bytes

        Returns:
            Tupla (width, height)
        """
        try:
            image = Image.open(io.BytesIO(image_data))
            return image.size
        except Exception as e:
            raise ValueError(f"Error al leer dimensiones de la imagen: {str(e)}")


# Instancia global del servicio
embedding_service = EmbeddingService()
