"""
Servicio para reconocimiento facial
"""

from scipy.spatial.distance import cosine
import numpy as np
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.database import Face, FaceMetadata, User
from app.services.embedding_service import embedding_service


class RecognitionService:
    """Servicio para reconocimiento facial basado en embeddings"""

    async def find_match(
        self,
        db: Session,
        embedding: List[float],
        organization_id: int,
        threshold: float = 0.4,
        top_n: int = 1
    ) -> Optional[Dict[str, Any]]:
        """
        Encuentra el mejor match en la organización

        Args:
            db: Sesión de base de datos
            embedding: Embedding del rostro a buscar
            organization_id: ID de la organización
            threshold: Umbral de similitud (distancia coseno)
            top_n: Número de mejores matches a retornar

        Returns:
            Diccionario con el resultado del match o None si no hay coincidencia
        """
        # Obtener todos los rostros de la organización
        faces = db.query(Face).filter(
            Face.organization_id == organization_id,
            Face.embedding.isnot(None)
        ).all()

        if not faces:
            return {
                "match_found": False,
                "message": "No hay rostros registrados en la organización"
            }

        # Calcular distancias con todos los rostros
        matches = []
        for face in faces:
            try:
                stored_embedding = embedding_service.deserialize_embedding(face.embedding)
                distance = cosine(embedding, stored_embedding)

                if distance < threshold:
                    confidence = 1 - distance
                    matches.append({
                        'face': face,
                        'distance': distance,
                        'confidence': confidence
                    })
            except Exception as e:
                print(f"Error al comparar con face {face.id}: {e}")
                continue

        # Si no hay matches
        if not matches:
            return {
                "match_found": False,
                "message": "No se encontró coincidencia"
            }

        # Ordenar por mejor match (menor distancia)
        matches.sort(key=lambda x: x['distance'])

        # Tomar los top_n mejores
        top_matches = matches[:top_n]

        # Si solo se pidió 1 match, retornar en formato simple
        if top_n == 1:
            best_match = top_matches[0]
            return await self._format_match_response(db, best_match)

        # Si se pidieron múltiples matches, retornar lista
        formatted_matches = []
        for match in top_matches:
            formatted = await self._format_match_response(db, match)
            formatted_matches.append(formatted)

        return {
            "match_found": True,
            "matches": formatted_matches,
            "count": len(formatted_matches)
        }

    async def _format_match_response(
        self,
        db: Session,
        match: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Formatea la respuesta de un match

        Args:
            db: Sesión de base de datos
            match: Diccionario con face, distance y confidence

        Returns:
            Diccionario formateado para respuesta
        """
        face = match['face']
        confidence = match['confidence']

        # Determinar tipo y construir respuesta
        if face.user_id:
            # Rostro de usuario registrado
            user = db.query(User).filter(User.id == face.user_id).first()

            return {
                "match_found": True,
                "confidence": round(confidence, 4),
                "face": {
                    "id": face.id,
                    "type": "registered_user",
                    "user": {
                        "id": user.id,
                        "name": user.name,
                        "last_name": user.last_name,
                        "mother_last_name": user.mother_last_name,
                        "email": user.email,
                        "role": user.role.value if hasattr(user.role, 'value') else user.role
                    }
                }
            }
        else:
            # Rostro sin usuario (non-user)
            metadata = db.query(FaceMetadata).filter(FaceMetadata.face_id == face.id).first()

            metadata_dict = {
                "full_name": metadata.full_name if metadata else "Sin nombre"
            }

            return {
                "match_found": True,
                "confidence": round(confidence, 4),
                "face": {
                    "id": face.id,
                    "type": "non_user",
                    "metadata": metadata_dict
                }
            }

    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calcula la similitud entre dos embeddings

        Args:
            embedding1: Primer embedding
            embedding2: Segundo embedding

        Returns:
            Similitud entre 0 y 1 (1 = idénticos)
        """
        distance = cosine(embedding1, embedding2)
        similarity = 1 - distance
        return similarity

    def is_duplicate(
        self,
        db: Session,
        embedding: List[float],
        organization_id: int,
        threshold: float = 0.15,
        exclude_face_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Verifica si un rostro es duplicado en la organización

        Args:
            db: Sesión de base de datos
            embedding: Embedding a verificar
            organization_id: ID de la organización
            threshold: Umbral para considerar duplicado (más estricto que recognition)
            exclude_face_id: ID de face a excluir de la comparación (para updates)

        Returns:
            ID del rostro duplicado si existe, None si no hay duplicados
        """
        faces_query = db.query(Face).filter(
            Face.organization_id == organization_id,
            Face.embedding.isnot(None)
        )

        if exclude_face_id:
            faces_query = faces_query.filter(Face.id != exclude_face_id)

        faces = faces_query.all()

        for face in faces:
            try:
                stored_embedding = embedding_service.deserialize_embedding(face.embedding)
                distance = cosine(embedding, stored_embedding)

                if distance < threshold:
                    return face.id
            except Exception as e:
                print(f"Error al comparar con face {face.id}: {e}")
                continue

        return None


# Instancia global del servicio
recognition_service = RecognitionService()
