"""
Endpoints para gestión de rostros faciales
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import Optional, Literal
from datetime import date

from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.face_models import (
    FaceBasicResponse,
    FaceListResponse,
    LinkUserRequest,
    UnlinkUserRequest,
    RecognitionRequest
)
from app.services.face_service import face_service
from app.services.embedding_service import embedding_service
from app.services.recognition_service import recognition_service


face_router = APIRouter(prefix="/api/v1/faces", tags=["Faces"])


# ===============================
# 1. POST /api/v1/faces - Registrar nuevo rostro
# ===============================

@face_router.post("", status_code=201, response_model=FaceBasicResponse)
async def create_face(
    image: UploadFile = File(..., description="Imagen del rostro"),
    user_id: Optional[int] = Form(None, description="ID del usuario (opcional)"),
    full_name: Optional[str] = Form(None, description="Nombre completo (obligatorio si user_id es null)"),
    expires_at: Optional[date] = Form(None, description="Fecha de expiración"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registrar nuevo rostro (con o sin usuario)

    Validaciones:
    - Si user_id existe: verificar que pertenece a la misma org
    - Si user_id es null: full_name es obligatorio
    - La imagen debe contener al menos un rostro detectable
    """
    # Validar tipos de archivo
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

    # Validar datos
    if user_id is None and not full_name:
        raise HTTPException(status_code=400, detail="full_name es obligatorio cuando user_id es null")

    # Crear objeto FaceCreate
    from app.models.face_models import FaceCreate

    face_data = FaceCreate(
        user_id=user_id,
        full_name=full_name,
        expires_at=expires_at
    )

    # Crear rostro
    face = await face_service.create_face(
        db=db,
        face_data=face_data,
        image_file=image,
        organization_id=current_user["organization_id"]
    )

    # Determinar tipo
    face_type = "registered_user" if face.user_id else "non_user"

    return FaceBasicResponse(
        id=face.id,
        organization_id=face.organization_id,
        user_id=face.user_id,
        type=face_type,
        created_at=face.created_at
    )


# ===============================
# 2. GET /api/v1/faces - Listar rostros
# ===============================

@face_router.get("", response_model=FaceListResponse)
async def list_faces(
    type: Literal["all", "users", "non_users"] = Query("all", description="Filtro por tipo"),
    search: Optional[str] = Query(None, description="Buscar en nombres"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Límite por página"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Listar rostros de la organización del usuario autenticado

    Parámetros:
    - type: "all", "users", "non_users"
    - search: búsqueda en nombres
    - page: número de página
    - limit: elementos por página
    """
    faces, total = await face_service.get_faces(
        db=db,
        organization_id=current_user["organization_id"],
        face_type=type,
        search=search,
        page=page,
        limit=limit
    )

    return FaceListResponse(
        total=total,
        page=page,
        limit=limit,
        data=faces
    )


# ===============================
# 3. GET /api/v1/faces/{face_id} - Obtener detalle
# ===============================

@face_router.get("/{face_id}")
async def get_face(
    face_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener detalle de rostro específico

    Validaciones:
    - Verificar que face.organization_id coincide con la org del usuario
    """
    face_detail = await face_service.get_face_by_id(
        db=db,
        face_id=face_id,
        organization_id=current_user["organization_id"]
    )

    return face_detail


# ===============================
# 4. PUT /api/v1/faces/{face_id} - Actualizar rostro
# ===============================

@face_router.put("/{face_id}")
async def update_face(
    face_id: int,
    image: Optional[UploadFile] = File(None, description="Nueva imagen (opcional)"),
    full_name: Optional[str] = Form(None, description="Nombre completo"),
    expires_at: Optional[date] = Form(None, description="Fecha de expiración"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Actualizar rostro

    Request (multipart/form-data, todos opcionales):
    - image: File (si se provee, re-extraer embedding)
    - full_name: str (solo para non_user)
    - identification: str
    - notes: str
    - access_level: enum
    - expires_at: date

    Validaciones:
    - No se puede cambiar user_id aquí (usar endpoints de link/unlink)
    - Si face tiene user_id, ignorar campos de metadata
    """
    # Validar imagen si se provee
    if image and not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

    # Crear objeto FaceUpdate
    from app.models.face_models import FaceUpdate

    face_data = FaceUpdate(
        full_name=full_name,
        expires_at=expires_at
    )

    # Actualizar rostro
    face = await face_service.update_face(
        db=db,
        face_id=face_id,
        organization_id=current_user["organization_id"],
        face_data=face_data,
        image_file=image
    )

    # Retornar detalle actualizado
    return await face_service.get_face_by_id(
        db=db,
        face_id=face.id,
        organization_id=current_user["organization_id"]
    )


# ===============================
# 5. DELETE /api/v1/faces/{face_id} - Eliminar rostro
# ===============================

@face_router.delete("/{face_id}", status_code=204)
async def delete_face(
    face_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Eliminar rostro

    Proceso:
    - Eliminar imagen de S3
    - Eliminar registro de faces (CASCADE elimina face_metadata)
    - NO eliminar usuario si estaba vinculado
    """
    await face_service.delete_face(
        db=db,
        face_id=face_id,
        organization_id=current_user["organization_id"]
    )

    return None


# ===============================
# 6. POST /api/v1/recognize - Reconocimiento facial
# ===============================

@face_router.post("/recognize")
async def recognize_face(
    image: UploadFile = File(..., description="Imagen del rostro a reconocer"),
    threshold: float = Form(0.4, ge=0.0, le=1.0, description="Umbral de similitud"),
    top_n: int = Form(1, ge=1, le=10, description="Número de mejores matches"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Reconocimiento facial

    Proceso:
    1. Extraer embedding de la imagen
    2. Obtener todos los embeddings de la organización
    3. Calcular distancia coseno con cada uno
    4. Retornar el/los mejores matches si distancia < threshold
    """
    # Validar imagen
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

    # Leer imagen
    image_content = await image.read()

    # Extraer embedding
    try:
        embedding = embedding_service.extract_embedding(image_content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Error en la imagen: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar la imagen: {str(e)}")

    # Buscar match
    result = await recognition_service.find_match(
        db=db,
        embedding=embedding,
        organization_id=current_user["organization_id"],
        threshold=threshold,
        top_n=top_n
    )

    return result


# ===============================
# 7. POST /api/v1/faces/{face_id}/link-user - Vincular usuario
# ===============================

@face_router.post("/{face_id}/link-user")
async def link_user_to_face(
    face_id: int,
    request: LinkUserRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Vincular rostro existente a un usuario

    Validaciones:
    - Face debe tener user_id = NULL actualmente
    - User debe pertenecer a la misma organización
    - Eliminar face_metadata después de vincular
    """
    face = await face_service.link_user(
        db=db,
        face_id=face_id,
        user_id=request.user_id,
        organization_id=current_user["organization_id"]
    )

    # Retornar detalle actualizado
    return await face_service.get_face_by_id(
        db=db,
        face_id=face.id,
        organization_id=current_user["organization_id"]
    )


# ===============================
# 8. POST /api/v1/faces/{face_id}/unlink-user - Desvincular usuario
# ===============================

@face_router.post("/{face_id}/unlink-user")
async def unlink_user_from_face(
    face_id: int,
    request: UnlinkUserRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Desvincular rostro de usuario

    Proceso:
    - Cambiar user_id a NULL
    - Crear registro en face_metadata
    """
    face = await face_service.unlink_user(
        db=db,
        face_id=face_id,
        organization_id=current_user["organization_id"],
        full_name=request.full_name,
        notes=request.notes,
        identification=request.identification,
        access_level=request.access_level
    )

    # Retornar detalle actualizado
    return await face_service.get_face_by_id(
        db=db,
        face_id=face.id,
        organization_id=current_user["organization_id"]
    )


# ===============================
# 9. GET /api/v1/users/{user_id}/face - Obtener rostro de usuario
# ===============================

@face_router.get("/users/{user_id}/face")
async def get_user_face(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener rostro de un usuario específico

    Validaciones:
    - Verificar que user pertenece a la misma org
    """
    face = await face_service.get_user_face(
        db=db,
        user_id=user_id,
        organization_id=current_user["organization_id"]
    )

    return await face_service.get_face_by_id(
        db=db,
        face_id=face.id,
        organization_id=current_user["organization_id"]
    )


