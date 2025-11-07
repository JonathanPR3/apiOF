"""
Servicio de autenticación con JWT y bcrypt
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
import os

# Configuración JWT
SECRET_KEY = os.getenv('JWT_SECRET_KEY', '07dad8a37c904f8eb4a214a9f7f6976d694c76c34247629a3938f7472e0bc462')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv('JWT_EXPIRE_MINUTES', '60'))


class AuthService:
    """Servicio de autenticación"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hashea una contraseña con bcrypt"""
        # Convertir password a bytes y hashear
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password_bytes, salt)
        # Retornar como string
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verifica una contraseña contra su hash"""
        try:
            password_bytes = plain_password.encode('utf-8')
            hashed_bytes = hashed_password.encode('utf-8')
            return bcrypt.checkpw(password_bytes, hashed_bytes)
        except Exception as e:
            print(f"Error verificando contraseña: {e}")
            return False
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        Crea un token JWT
        
        Args:
            data: Datos a incluir en el token (user_id, email, role, organization_id)
            expires_delta: Tiempo de expiración personalizado
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> dict:
        """
        Decodifica y verifica un token JWT
        
        Returns:
            dict con los datos del token (user_id, email, role, organization_id)
        
        Raises:
            JWTError si el token es inválido o ha expirado
        """
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except JWTError:
            raise JWTError("Token inválido o expirado")

# Función auxiliar para compatibilidad con endpoints que usan verify_token
def verify_token(token: str) -> dict:
    """
    Alias de decode_token para compatibilidad con endpoints
    
    Returns:
        dict con los datos del token (user_id, email, role, organization_id)
    
    Raises:
        JWTError si el token es inválido o ha expirado
    """
    return AuthService.decode_token(token)
