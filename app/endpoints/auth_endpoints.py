"""
FastAPI - Endpoints de Usuarios y Autenticación - VERSIÓN MYSQL
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List
import re

from app.database import get_db, User
from app.services.user_service import UserService, OrganizationService
from app.models.base_models import (
    UserRegisterRequest, UserLoginRequest, UserUpdateRequest,
    UserResponse, UserListResponse, AuthResponse, UserRole,
    EmailVerificationRequest, ResendVerificationRequest,
    ForgotPasswordRequest, VerifyResetCodeRequest, ResetPasswordRequest
)
from app.middleware.auth_middleware import get_current_user, require_admin
from app.services.auth_service import ACCESS_TOKEN_EXPIRE_MINUTES
from app.services.email_service import EmailServiceException

# Routers
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
users_router = APIRouter(prefix="/users", tags=["Users"])


# ===============================
# UTILIDADES DE VALIDACIÓN
# ===============================

def validate_email(email: str) -> bool:
    """Valida formato de email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


# ===============================
# ENDPOINTS DE AUTENTICACIÓN
# ===============================

@auth_router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse
)
async def register_user(
    user_data: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Registrar un nuevo usuario en el sistema

    Al registrarse, se crea automáticamente:
    - Una organización personal para el usuario
    - El usuario como ADMIN de su organización
    - Se envía un código de verificación por email

    **Campos requeridos:**
    - email: Email válido y único
    - password: Contraseña con mínimo 8 caracteres
    - name: Nombre del usuario

    **Campos opcionales:**
    - last_name: Apellido paterno
    - mother_last_name: Apellido materno

    **Códigos de respuesta:**
    - `201`: Usuario registrado exitosamente y correo enviado
    - `400`: Datos inválidos o mal formateados
    - `409`: Email ya registrado en el sistema
    - `503`: Servicio de correo no disponible (usuario NO creado)
    """
    try:
        # Validar formato de email
        if not validate_email(user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de email inválido"
            )

        # Validar longitud de contraseña
        if len(user_data.password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La contraseña debe tener al menos 8 caracteres"
            )

        # Crear usuario SIN hacer commit
        new_user = UserService.create_user(db, user_data, commit=False)

        try:
            # Intentar enviar código de verificación por correo SIN hacer commit
            UserService.send_verification_code(db, new_user.id, commit=False)

            # Si el email se envió correctamente, hacer commit de todo
            db.commit()
            db.refresh(new_user)

        except EmailServiceException as email_error:
            # Si falla el envío de correo, hacer rollback
            db.rollback()
            print(f"Error al enviar correo durante registro: {email_error}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(email_error)
            )

        # Convertir is_verified de int a bool
        is_verified = bool(new_user.is_verified)

        return UserResponse(
            id=new_user.id,
            email=new_user.email,
            name=new_user.name,
            last_name=new_user.last_name,
            mother_last_name=new_user.mother_last_name,
            role=new_user.role,
            organization_id=new_user.organization_id,
            is_verified=is_verified,
            created_at=None  # MySQL no tiene este campo por defecto
        )

    except HTTPException:
        raise
    except Exception as e:
        # Hacer rollback en caso de cualquier error inesperado
        db.rollback()
        print(f"Error inesperado durante registro: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.post("/login", response_model=AuthResponse)
async def login_user(
    login_data: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Autenticar un usuario y obtener token JWT
    
    **Requiere:**
    - email: Email del usuario
    - password: Contraseña del usuario
    
    **Retorna:**
    - access_token: Token JWT para autenticación
    - token_type: Tipo de token (bearer)
    - expires_in: Tiempo de expiración en segundos
    - user: Información del usuario
    
    **Códigos de respuesta:**
    - `200`: Login exitoso
    - `401`: Credenciales incorrectas
    """
    try:
        # Autenticar usuario
        user, access_token = UserService.authenticate_user(db, login_data)
        
        return AuthResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # Convertir a segundos
            user=UserResponse(
                id=user.id,
                email=user.email,
                name=user.name,
                last_name=user.last_name,
                mother_last_name=user.mother_last_name,
                role=user.role,
                organization_id=user.organization_id,
                is_verified=bool(user.is_verified),
                created_at=None
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error en login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener información del usuario autenticado actual

    Requiere token JWT válido en el header Authorization
    """
    user = UserService.get_user_by_id(db, current_user['user_id'])

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )

    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        last_name=user.last_name,
        mother_last_name=user.mother_last_name,
        role=user.role,
        organization_id=user.organization_id,
        is_verified=bool(user.is_verified),
        created_at=None
    )


@auth_router.post("/verify-email", status_code=status.HTTP_200_OK)
async def verify_email(
    verification_data: EmailVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Verificar el código de confirmación de email

    **Requiere:**
    - email: Email del usuario
    - verification_code: Código de 6 dígitos enviado por correo

    **Códigos de respuesta:**
    - `200`: Email verificado exitosamente
    - `400`: Código inválido, expirado o email ya verificado
    - `404`: Usuario no encontrado
    """
    try:
        success = UserService.verify_email_code(
            db,
            verification_data.email,
            verification_data.verification_code
        )

        if success:
            return {
                "message": "Email verificado exitosamente",
                "verified": True
            }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al verificar email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.post("/resend-verification", status_code=status.HTTP_200_OK)
async def resend_verification_code(
    resend_data: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Reenviar código de verificación de email

    **Requiere:**
    - email: Email del usuario

    **Códigos de respuesta:**
    - `200`: Código reenviado exitosamente
    - `400`: Email ya verificado
    - `404`: Usuario no encontrado
    """
    try:
        success = UserService.resend_verification_code(db, resend_data.email)

        if success:
            return {
                "message": "Código de verificación enviado exitosamente",
                "sent": True
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al enviar el código de verificación"
            )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al reenviar código: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    request_data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Solicitar código de recuperación de contraseña

    Envía un código de 6 dígitos al email del usuario para recuperar su contraseña.

    **Requiere:**
    - email: Email del usuario registrado

    **Códigos de respuesta:**
    - `200`: Código enviado exitosamente
    - `404`: Usuario no encontrado
    - `503`: Servicio de correo no disponible
    """
    try:
        # Intentar enviar código de recuperación
        UserService.send_password_reset_code(db, request_data.email, commit=True)

        return {
            "message": "Código de recuperación enviado exitosamente a tu correo",
            "sent": True
        }

    except EmailServiceException as email_error:
        print(f"Error al enviar correo de recuperación: {email_error}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(email_error)
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error inesperado al solicitar recuperación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.post("/verify-reset-code", status_code=status.HTTP_200_OK)
async def verify_reset_code(
    verify_data: VerifyResetCodeRequest,
    db: Session = Depends(get_db)
):
    """
    Verificar código de recuperación de contraseña

    Verifica que el código de 6 dígitos sea válido antes de permitir el cambio de contraseña.

    **Requiere:**
    - email: Email del usuario
    - reset_code: Código de 6 dígitos enviado por correo

    **Códigos de respuesta:**
    - `200`: Código válido
    - `400`: Código inválido, expirado o no existe
    - `404`: Usuario no encontrado
    """
    try:
        is_valid = UserService.verify_reset_code(
            db,
            verify_data.email,
            verify_data.reset_code
        )

        if is_valid:
            return {
                "message": "Código verificado exitosamente",
                "valid": True
            }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al verificar código de recuperación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@auth_router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    reset_data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Restablecer contraseña con código de recuperación

    Cambia la contraseña del usuario usando el código de recuperación previamente enviado.

    **Requiere:**
    - email: Email del usuario
    - reset_code: Código de 6 dígitos enviado por correo
    - new_password: Nueva contraseña (mínimo 8 caracteres)

    **Códigos de respuesta:**
    - `200`: Contraseña restablecida exitosamente
    - `400`: Código inválido, expirado o contraseña muy corta
    - `404`: Usuario no encontrado
    """
    try:
        # Validar longitud de contraseña
        if len(reset_data.new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La contraseña debe tener al menos 8 caracteres"
            )

        # Restablecer contraseña
        success = UserService.reset_password_with_code(
            db,
            reset_data.email,
            reset_data.reset_code,
            reset_data.new_password
        )

        if success:
            return {
                "message": "Contraseña restablecida exitosamente",
                "reset": True
            }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al restablecer contraseña: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# ===============================
# ENDPOINTS DE USUARIOS
# ===============================

@users_router.get("", response_model=UserListResponse)
async def list_users(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Listar todos los usuarios de la organización (solo administradores)

    Requiere rol ADMIN
    """
    users = UserService.get_users_by_organization(db, current_user['organization_id'])

    user_responses = [
        UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            last_name=user.last_name,
            mother_last_name=user.mother_last_name,
            role=user.role,
            organization_id=user.organization_id,
            is_verified=bool(user.is_verified),
            created_at=None
        )
        for user in users
    ]

    # Mensaje si la lista está vacía
    message = None
    if len(user_responses) == 0:
        message = "No hay usuarios en tu organización. Invita a nuevos usuarios para comenzar."

    return UserListResponse(
        users=user_responses,
        total=len(user_responses),
        organization_id=current_user['organization_id'],
        message=message
    )


@users_router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener información de un usuario específico
    
    - Los administradores pueden ver cualquier usuario de su organización
    - Los usuarios normales solo pueden ver su propia información
    """
    # Obtener usuario
    user = UserService.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Verificar permisos
    if current_user['role'] != 'ADMIN':
        if current_user['user_id'] != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para ver este usuario"
            )
    else:
        # Admin: verificar que el usuario pertenece a su organización
        if user.organization_id != current_user['organization_id']:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario no pertenece a tu organización"
            )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        last_name=user.last_name,
        mother_last_name=user.mother_last_name,
        role=user.role,
        organization_id=user.organization_id,
        is_verified=bool(user.is_verified),
        created_at=None
    )


@users_router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    update_data: UserUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Actualizar información de un usuario
    
    - Los administradores pueden actualizar cualquier usuario de su organización
    - Los usuarios normales solo pueden actualizar su propia información
    - Solo los administradores pueden cambiar el rol de usuarios
    """
    # Verificar que el usuario existe
    user = UserService.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Verificar permisos
    if current_user['role'] != 'ADMIN' and current_user['user_id'] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para actualizar este usuario"
        )
    
    # Si no es admin, no puede cambiar el rol
    if current_user['role'] != 'ADMIN' and update_data.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo los administradores pueden cambiar roles"
        )
    
    # Si es admin, verificar que el usuario pertenece a su organización
    if current_user['role'] == 'ADMIN':
        if user.organization_id != current_user['organization_id']:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario no pertenece a tu organización"
            )
    
    # Actualizar usuario
    updated_user = UserService.update_user(db, user_id, update_data)
    
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar usuario"
        )
    
    return UserResponse(
        id=updated_user.id,
        email=updated_user.email,
        name=updated_user.name,
        last_name=updated_user.last_name,
        mother_last_name=updated_user.mother_last_name,
        role=updated_user.role,
        organization_id=updated_user.organization_id,
        is_verified=bool(updated_user.is_verified),
        created_at=None
    )


@users_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Eliminar un usuario
    
    Solo los administradores pueden eliminar usuarios de su organización
    """
    # Verificar que el usuario existe
    user = UserService.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Verificar que pertenece a la misma organización
    if user.organization_id != current_user['organization_id']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario no pertenece a tu organización"
        )
    
    # No permitir que el admin se elimine a sí mismo
    if user_id == current_user['user_id']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes eliminarte a ti mismo"
        )
    
    # Eliminar usuario
    success = UserService.delete_user(db, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al eliminar usuario"
        )


@users_router.post("/{user_id}/change-password")
async def change_user_password(
    user_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cambiar contraseña de un usuario
    
    - Los administradores pueden cambiar la contraseña de cualquier usuario de su organización
    - Los usuarios normales solo pueden cambiar su propia contraseña
    """
    # Obtener nueva contraseña del body
    body = await request.json()
    new_password = body.get('new_password')
    
    if not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Se requiere el campo 'new_password'"
        )
    
    # Verificar permisos
    if current_user['role'] != 'ADMIN' and current_user['user_id'] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para cambiar esta contraseña"
        )
    
    # Verificar que el usuario existe
    user = UserService.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Si es admin, verificar que el usuario pertenece a su organización
    if current_user['role'] == 'ADMIN':
        if user.organization_id != current_user['organization_id']:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario no pertenece a tu organización"
            )
    
    # Validar nueva contraseña
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe tener al menos 8 caracteres"
        )
    
    # Cambiar contraseña
    success = UserService.change_password(db, user_id, new_password)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al cambiar contraseña"
        )
    
    return {"message": "Contraseña actualizada exitosamente"}


@users_router.get("/search/{email}", response_model=UserResponse)
async def search_user_by_email(
    email: str,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Buscar un usuario por email (solo administradores)
    
    Útil para verificar si un usuario existe antes de asignar permisos
    """
    user = UserService.get_user_by_email(db, email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Verificar que pertenece a la misma organización
    if user.organization_id != current_user['organization_id']:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado en tu organización"
        )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        last_name=user.last_name,
        mother_last_name=user.mother_last_name,
        role=user.role,
        organization_id=user.organization_id,
        is_verified=bool(user.is_verified),
        created_at=None
    )