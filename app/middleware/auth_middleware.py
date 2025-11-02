"""
Middleware de autenticación JWT
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError

from app.database import get_db, User, UserRole as DBUserRole
from app.services.auth_service import AuthService

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> dict:
    """
    Middleware para verificar token JWT y obtener usuario actual
    
    Returns:
        dict con información del usuario: {
            'user_id': int,
            'email': str,
            'role': str,
            'organization_id': int
        }
    """
    try:
        token = credentials.credentials
        
        # Decodificar token
        payload = AuthService.decode_token(token)
        
        user_id: int = payload.get("user_id")
        email: str = payload.get("email")
        role: str = payload.get("role")
        organization_id: int = payload.get("organization_id")
        
        if user_id is None or email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )
        
        # Verificar que el usuario existe en la base de datos
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        return {
            'user_id': user_id,
            'email': email,
            'role': role,
            'organization_id': organization_id
        }
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Error de autenticación"
        )


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Middleware que requiere rol de administrador
    """
    if current_user['role'] != 'ADMIN':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren permisos de administrador"
        )
    return current_user


async def require_same_organization(
    organization_id: int,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Middleware para verificar que el usuario pertenece a la organización especificada
    """
    if current_user['organization_id'] != organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta organización"
        )
    return current_user
