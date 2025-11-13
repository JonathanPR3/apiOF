"""
Servicio para gestión de rostros faciales
"""

from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from fastapi import HTTPException, UploadFile
from datetime import datetime

from app.database import Face, FaceMetadata, User, Organization
from app.models.face_models import FaceCreate, FaceUpdate
from app.services.embedding_service import embedding_service
from app.services.recognition_service import recognition_service


class FaceService:
    """Servicio para operaciones CRUD de rostros"""

    async def create_face(
        self,
        db: Session,
        face_data: FaceCreate,
        image_file: UploadFile,
        organization_id: int
    ) -> Face:
        """
        Crear nuevo rostro

        Args:
            db: Sesión de base de datos
            face_data: Datos del rostro
            image_file: Archivo de imagen
            organization_id: ID de la organización

        Returns:
            Rostro creado

        Raises:
            HTTPException: Si hay errores de validación
        """
        # Leer contenido de la imagen
        image_content = await image_file.read()

        # Validar que la imagen contenga un rostro
        try:
            embedding = embedding_service.extract_embedding(image_content)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Error en la imagen: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error al procesar la imagen: {str(e)}")

        # Verificar duplicados
        duplicate_id = recognition_service.is_duplicate(db, embedding, organization_id)
        if duplicate_id:
            raise HTTPException(
                status_code=409,
                detail=f"Ya existe un rostro muy similar registrado (ID: {duplicate_id})"
            )

        # Si tiene user_id, validar que el usuario existe y pertenece a la org
        if face_data.user_id:
            user = db.query(User).filter(User.id == face_data.user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="Usuario no encontrado")
            if user.organization_id != organization_id:
                raise HTTPException(
                    status_code=403,
                    detail="El usuario no pertenece a tu organización"
                )

        # Crear registro de Face
        face = Face(
            organization_id=organization_id,
            user_id=face_data.user_id,
            embedding=embedding_service.serialize_embedding(embedding)
        )

        db.add(face)
        db.flush()  # Para obtener el ID del face

        # Si NO tiene user_id, crear metadata
        if not face_data.user_id:
            metadata = FaceMetadata(
                face_id=face.id,
                full_name=face_data.full_name,
                expires_at=face_data.expires_at
            )
            db.add(metadata)

        db.commit()
        db.refresh(face)

        return face

    async def get_faces(
        self,
        db: Session,
        organization_id: int,
        face_type: str = "all",
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Obtener lista de rostros con paginación

        Args:
            db: Sesión de base de datos
            organization_id: ID de la organización
            face_type: Tipo de rostros ("all", "users", "non_users")
            search: Término de búsqueda
            page: Número de página
            limit: Límite por página

        Returns:
            Tupla (lista de rostros formateados, total de registros)
        """
        # Query base
        query = db.query(Face).filter(Face.organization_id == organization_id)

        # Filtrar por tipo
        if face_type == "users":
            query = query.filter(Face.user_id.isnot(None))
        elif face_type == "non_users":
            query = query.filter(Face.user_id.is_(None))

        # Búsqueda
        if search:
            # Join con User y FaceMetadata para buscar en nombres
            query = query.outerjoin(User, Face.user_id == User.id)\
                        .outerjoin(FaceMetadata, Face.id == FaceMetadata.face_id)\
                        .filter(
                            or_(
                                User.name.like(f"%{search}%"),
                                User.last_name.like(f"%{search}%"),
                                User.email.like(f"%{search}%"),
                                FaceMetadata.full_name.like(f"%{search}%")
                            )
                        )

        # Contar total
        total = query.count()

        # Paginación
        offset = (page - 1) * limit
        faces = query.order_by(Face.created_at.desc()).offset(offset).limit(limit).all()

        # Formatear respuesta
        formatted_faces = []
        for face in faces:
            if face.user_id:
                # Rostro con usuario
                user = db.query(User).filter(User.id == face.user_id).first()
                formatted_faces.append({
                    "id": face.id,
                    "type": "registered_user",
                    "display_name": f"{user.name} {user.last_name or ''} {user.mother_last_name or ''}".strip(),
                    "user_id": user.id,
                    "email": user.email,
                    "role": user.role.value if hasattr(user.role, 'value') else user.role,
                    "created_at": face.created_at
                })
            else:
                # Rostro sin usuario
                metadata = db.query(FaceMetadata).filter(FaceMetadata.face_id == face.id).first()
                formatted_faces.append({
                    "id": face.id,
                    "type": "non_user",
                    "display_name": metadata.full_name if metadata else "Sin nombre",
                    "user_id": None,
                    "created_at": face.created_at
                })

        return formatted_faces, total

    async def get_face_by_id(self, db: Session, face_id: int, organization_id: int) -> Dict[str, Any]:
        """
        Obtener rostro por ID

        Args:
            db: Sesión de base de datos
            face_id: ID del rostro
            organization_id: ID de la organización

        Returns:
            Rostro formateado

        Raises:
            HTTPException: Si no se encuentra o no pertenece a la org
        """
        face = db.query(Face).filter(Face.id == face_id).first()

        if not face:
            raise HTTPException(status_code=404, detail="Rostro no encontrado")

        if face.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="No tienes permiso para acceder a este rostro")

        # Formatear según tipo
        if face.user_id:
            user = db.query(User).filter(User.id == face.user_id).first()
            return {
                "id": face.id,
                "organization_id": face.organization_id,
                "type": "registered_user",
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "last_name": user.last_name,
                    "mother_last_name": user.mother_last_name,
                    "email": user.email,
                    "role": user.role.value if hasattr(user.role, 'value') else user.role
                },
                "created_at": face.created_at,
                "updated_at": face.updated_at
            }
        else:
            metadata = db.query(FaceMetadata).filter(FaceMetadata.face_id == face.id).first()
            return {
                "id": face.id,
                "organization_id": face.organization_id,
                "type": "non_user",
                "user_id": None,
                "metadata": {
                    "full_name": metadata.full_name if metadata else "",
                    "expires_at": metadata.expires_at if metadata else None
                },
                "created_at": face.created_at,
                "updated_at": face.updated_at
            }

    async def update_face(
        self,
        db: Session,
        face_id: int,
        organization_id: int,
        face_data: FaceUpdate,
        image_file: Optional[UploadFile] = None
    ) -> Face:
        """
        Actualizar rostro

        Args:
            db: Sesión de base de datos
            face_id: ID del rostro
            organization_id: ID de la organización
            face_data: Datos a actualizar
            image_file: Nueva imagen (opcional)

        Returns:
            Rostro actualizado
        """
        face = db.query(Face).filter(Face.id == face_id).first()

        if not face:
            raise HTTPException(status_code=404, detail="Rostro no encontrado")

        if face.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="No tienes permiso para modificar este rostro")

        # Si hay nueva imagen, actualizar embedding
        if image_file:
            image_content = await image_file.read()

            try:
                embedding = embedding_service.extract_embedding(image_content)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=f"Error en la imagen: {str(e)}")

            # Verificar duplicados (excluyendo este face)
            duplicate_id = recognition_service.is_duplicate(
                db, embedding, organization_id, exclude_face_id=face_id
            )
            if duplicate_id:
                raise HTTPException(
                    status_code=409,
                    detail=f"La nueva imagen es muy similar a otro rostro (ID: {duplicate_id})"
                )

            face.embedding = embedding_service.serialize_embedding(embedding)

        # Si el rostro NO tiene user_id, actualizar metadata
        if not face.user_id:
            metadata = db.query(FaceMetadata).filter(FaceMetadata.face_id == face.id).first()
            if metadata:
                if face_data.full_name is not None:
                    metadata.full_name = face_data.full_name
                if face_data.expires_at is not None:
                    metadata.expires_at = face_data.expires_at

        db.commit()
        db.refresh(face)

        return face

    async def delete_face(self, db: Session, face_id: int, organization_id: int) -> bool:
        """
        Eliminar rostro

        Args:
            db: Sesión de base de datos
            face_id: ID del rostro
            organization_id: ID de la organización

        Returns:
            True si se eliminó correctamente
        """
        face = db.query(Face).filter(Face.id == face_id).first()

        if not face:
            raise HTTPException(status_code=404, detail="Rostro no encontrado")

        if face.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="No tienes permiso para eliminar este rostro")

        # Eliminar registro (CASCADE elimina metadata)
        db.delete(face)
        db.commit()

        return True

    async def link_user(self, db: Session, face_id: int, user_id: int, organization_id: int) -> Face:
        """
        Vincular rostro existente a un usuario
        """
        face = db.query(Face).filter(Face.id == face_id).first()

        if not face:
            raise HTTPException(status_code=404, detail="Rostro no encontrado")

        if face.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="No tienes permiso")

        if face.user_id is not None:
            raise HTTPException(status_code=400, detail="Este rostro ya está vinculado a un usuario")

        # Validar usuario
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        if user.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="El usuario no pertenece a tu organización")

        # Vincular
        face.user_id = user_id

        # Eliminar metadata
        db.query(FaceMetadata).filter(FaceMetadata.face_id == face.id).delete()

        db.commit()
        db.refresh(face)

        return face

    async def unlink_user(
        self,
        db: Session,
        face_id: int,
        organization_id: int,
        full_name: str
    ) -> Face:
        """
        Desvincular rostro de usuario
        """
        face = db.query(Face).filter(Face.id == face_id).first()

        if not face:
            raise HTTPException(status_code=404, detail="Rostro no encontrado")

        if face.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="No tienes permiso")

        if face.user_id is None:
            raise HTTPException(status_code=400, detail="Este rostro no está vinculado a ningún usuario")

        # Desvincular
        face.user_id = None

        # Crear metadata
        metadata = FaceMetadata(
            face_id=face.id,
            full_name=full_name
        )
        db.add(metadata)

        db.commit()
        db.refresh(face)

        return face

    async def get_user_face(self, db: Session, user_id: int, organization_id: int) -> Optional[Face]:
        """
        Obtener rostro de un usuario específico
        """
        # Validar que el usuario pertenece a la org
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        if user.organization_id != organization_id:
            raise HTTPException(status_code=403, detail="El usuario no pertenece a tu organización")

        # Buscar rostro
        face = db.query(Face).filter(
            Face.user_id == user_id,
            Face.organization_id == organization_id
        ).first()

        if not face:
            raise HTTPException(status_code=404, detail="El usuario no tiene rostro registrado")

        return face



# Instancia global del servicio
face_service = FaceService()
