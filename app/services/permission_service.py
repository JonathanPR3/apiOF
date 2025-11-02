"""
Servicio de gestión de permisos de acceso a cámaras
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from typing import List, Optional, Dict
from fastapi import HTTPException, status

from app.database import User, Camera, UserCameraPermission, Organization, UserRole


class PermissionService:
    """Servicio para gestión de permisos de acceso a cámaras"""

    @staticmethod
    def grant_permission(
        db: Session,
        user_id: int,
        camera_id: int,
        granted_by_user_id: int,
        organization_id: int
    ) -> UserCameraPermission:
        """
        Otorga permiso a un usuario para acceder a una cámara específica

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario que recibirá el permiso
            camera_id: ID de la cámara
            granted_by_user_id: ID del admin que otorga el permiso
            organization_id: ID de la organización

        Returns:
            UserCameraPermission creado

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario que otorga sea ADMIN
        admin = db.query(User).filter(User.id == granted_by_user_id).first()
        if not admin or admin.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden otorgar permisos de cámaras"
            )

        # Verificar que el usuario receptor existe y pertenece a la organización
        target_user = db.query(User).filter(
            User.id == user_id,
            User.organization_id == organization_id
        ).first()

        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado en tu organización"
            )

        # No tiene sentido dar permisos a un ADMIN (tienen acceso a todas las cámaras)
        if target_user.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Los administradores ya tienen acceso a todas las cámaras. No es necesario otorgar permisos individuales."
            )

        # Verificar que la cámara existe y pertenece a la organización
        camera = db.query(Camera).filter(
            Camera.id == camera_id,
            Camera.organization_id == organization_id
        ).first()

        if not camera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cámara con ID {camera_id} no encontrada en tu organización"
            )

        # Verificar si el permiso ya existe
        existing_permission = db.query(UserCameraPermission).filter(
            UserCameraPermission.user_id == user_id,
            UserCameraPermission.camera_id == camera_id
        ).first()

        if existing_permission:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El usuario '{target_user.name}' ya tiene permiso para acceder a la cámara '{camera.alias}'"
            )

        # Crear el permiso
        permission = UserCameraPermission(
            user_id=user_id,
            camera_id=camera_id,
            granted_by=granted_by_user_id
        )

        try:
            db.add(permission)
            db.commit()
            db.refresh(permission)
            return permission
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al otorgar permiso: {str(e)}"
            )

    @staticmethod
    def revoke_permission(
        db: Session,
        user_id: int,
        camera_id: int,
        revoked_by_user_id: int,
        organization_id: int
    ) -> Dict:
        """
        Revoca el permiso de un usuario para acceder a una cámara

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario al que se revocará el permiso
            camera_id: ID de la cámara
            revoked_by_user_id: ID del admin que revoca
            organization_id: ID de la organización

        Returns:
            Diccionario con mensaje de éxito

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario que revoca sea ADMIN
        admin = db.query(User).filter(User.id == revoked_by_user_id).first()
        if not admin or admin.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden revocar permisos de cámaras"
            )

        # Verificar que el usuario existe en la organización
        target_user = db.query(User).filter(
            User.id == user_id,
            User.organization_id == organization_id
        ).first()

        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado en tu organización"
            )

        # Verificar que la cámara existe en la organización
        camera = db.query(Camera).filter(
            Camera.id == camera_id,
            Camera.organization_id == organization_id
        ).first()

        if not camera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cámara con ID {camera_id} no encontrada en tu organización"
            )

        # Buscar el permiso
        permission = db.query(UserCameraPermission).filter(
            UserCameraPermission.user_id == user_id,
            UserCameraPermission.camera_id == camera_id
        ).first()

        if not permission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"El usuario '{target_user.name}' no tiene permiso para la cámara '{camera.alias}'"
            )

        try:
            db.delete(permission)
            db.commit()
            return {
                "message": "Permiso revocado exitosamente",
                "user_id": user_id,
                "user_name": target_user.name,
                "camera_id": camera_id,
                "camera_alias": camera.alias
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al revocar permiso: {str(e)}"
            )

    @staticmethod
    def grant_batch_permissions(
        db: Session,
        user_id: int,
        camera_ids: List[int],
        granted_by_user_id: int,
        organization_id: int
    ) -> Dict:
        """
        Otorga múltiples permisos de cámaras a un usuario

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario que recibirá los permisos
            camera_ids: Lista de IDs de cámaras
            granted_by_user_id: ID del admin que otorga
            organization_id: ID de la organización

        Returns:
            Diccionario con resumen de operación

        Raises:
            HTTPException con diferentes códigos según el error
        """
        granted = []
        already_exists = []
        errors = []

        for camera_id in camera_ids:
            try:
                permission = PermissionService.grant_permission(
                    db=db,
                    user_id=user_id,
                    camera_id=camera_id,
                    granted_by_user_id=granted_by_user_id,
                    organization_id=organization_id
                )
                granted.append(camera_id)
            except HTTPException as e:
                if e.status_code == status.HTTP_409_CONFLICT:
                    already_exists.append(camera_id)
                else:
                    errors.append({"camera_id": camera_id, "error": e.detail})

        return {
            "message": f"Operación completada. {len(granted)} permisos otorgados.",
            "granted": granted,
            "already_exists": already_exists,
            "errors": errors,
            "total_processed": len(camera_ids),
            "total_granted": len(granted)
        }

    @staticmethod
    def get_user_camera_permissions(
        db: Session,
        user_id: int,
        organization_id: int
    ) -> List[Camera]:
        """
        Obtiene todas las cámaras a las que un usuario tiene acceso

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario
            organization_id: ID de la organización

        Returns:
            Lista de cámaras con acceso

        Raises:
            HTTPException si el usuario no existe
        """
        # Verificar que el usuario existe en la organización
        user = db.query(User).filter(
            User.id == user_id,
            User.organization_id == organization_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado en tu organización"
            )

        # Si es ADMIN, devolver todas las cámaras
        if user.role == UserRole.ADMIN:
            cameras = db.query(Camera).filter(
                Camera.organization_id == organization_id
            ).all()
            return cameras

        # Si es USER, devolver solo las cámaras con permiso explícito
        cameras = db.query(Camera).join(
            UserCameraPermission,
            Camera.id == UserCameraPermission.camera_id
        ).filter(
            UserCameraPermission.user_id == user_id,
            Camera.organization_id == organization_id
        ).all()

        return cameras

    @staticmethod
    def get_camera_users_with_access(
        db: Session,
        camera_id: int,
        organization_id: int
    ) -> List[Dict]:
        """
        Obtiene todos los usuarios que tienen acceso a una cámara específica

        Args:
            db: Sesión de base de datos
            camera_id: ID de la cámara
            organization_id: ID de la organización

        Returns:
            Lista de usuarios con acceso y metadatos

        Raises:
            HTTPException si la cámara no existe
        """
        # Verificar que la cámara existe en la organización
        camera = db.query(Camera).filter(
            Camera.id == camera_id,
            Camera.organization_id == organization_id
        ).first()

        if not camera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cámara con ID {camera_id} no encontrada en tu organización"
            )

        # Obtener usuarios con permiso explícito (solo USER role)
        permissions = db.query(
            UserCameraPermission,
            User,
            User.id.label('granted_by_id')
        ).join(
            User,
            UserCameraPermission.user_id == User.id
        ).filter(
            UserCameraPermission.camera_id == camera_id,
            User.organization_id == organization_id
        ).all()

        users_with_access = []
        for permission, user, _ in permissions:
            granted_by = db.query(User).filter(User.id == permission.granted_by).first()
            users_with_access.append({
                "user_id": user.id,
                "name": f"{user.name} {user.last_name or ''}".strip(),
                "email": user.email,
                "role": user.role.value,
                "granted_at": permission.granted_at,
                "granted_by": granted_by.name if granted_by else "N/A"
            })

        return users_with_access

    @staticmethod
    def check_user_has_camera_access(
        db: Session,
        user_id: int,
        camera_id: int,
        organization_id: int
    ) -> bool:
        """
        Verifica si un usuario tiene acceso a una cámara específica

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario
            camera_id: ID de la cámara
            organization_id: ID de la organización

        Returns:
            True si tiene acceso, False si no
        """
        # Obtener el usuario
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False

        # Si es ADMIN, tiene acceso a todas las cámaras
        if user.role == UserRole.ADMIN:
            return True

        # Si es USER, verificar permiso explícito
        permission = db.query(UserCameraPermission).filter(
            UserCameraPermission.user_id == user_id,
            UserCameraPermission.camera_id == camera_id
        ).first()

        return permission is not None

    @staticmethod
    def revoke_all_user_permissions(
        db: Session,
        user_id: int,
        revoked_by_user_id: int,
        organization_id: int
    ) -> Dict:
        """
        Revoca todos los permisos de cámaras de un usuario

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario
            revoked_by_user_id: ID del admin que revoca
            organization_id: ID de la organización

        Returns:
            Diccionario con resumen de operación

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario que revoca sea ADMIN
        admin = db.query(User).filter(User.id == revoked_by_user_id).first()
        if not admin or admin.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden revocar permisos"
            )

        # Verificar que el usuario existe en la organización
        target_user = db.query(User).filter(
            User.id == user_id,
            User.organization_id == organization_id
        ).first()

        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado en tu organización"
            )

        # Obtener todos los permisos del usuario
        permissions = db.query(UserCameraPermission).filter(
            UserCameraPermission.user_id == user_id
        ).all()

        if not permissions:
            return {
                "message": f"El usuario '{target_user.name}' no tiene permisos de cámaras",
                "revoked_count": 0
            }

        try:
            count = len(permissions)
            for permission in permissions:
                db.delete(permission)
            db.commit()

            return {
                "message": f"Todos los permisos del usuario '{target_user.name}' han sido revocados",
                "user_id": user_id,
                "user_name": target_user.name,
                "revoked_count": count
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al revocar permisos: {str(e)}"
            )

    @staticmethod
    def get_permission_stats(
        db: Session,
        organization_id: int
    ) -> Dict:
        """
        Obtiene estadísticas de permisos de la organización

        Args:
            db: Sesión de base de datos
            organization_id: ID de la organización

        Returns:
            Diccionario con estadísticas
        """
        # Total de cámaras
        total_cameras = db.query(func.count(Camera.id)).filter(
            Camera.organization_id == organization_id
        ).scalar()

        # Total de usuarios (solo USER role)
        total_users = db.query(func.count(User.id)).filter(
            User.organization_id == organization_id,
            User.role == UserRole.USER
        ).scalar()

        # Total de permisos
        total_permissions = db.query(func.count(UserCameraPermission.id)).join(
            User,
            UserCameraPermission.user_id == User.id
        ).filter(
            User.organization_id == organization_id
        ).scalar()

        # Cámaras con permisos específicos
        cameras_with_permissions = db.query(
            func.count(func.distinct(UserCameraPermission.camera_id))
        ).join(
            Camera,
            UserCameraPermission.camera_id == Camera.id
        ).filter(
            Camera.organization_id == organization_id
        ).scalar()

        # Usuarios con al menos un permiso
        users_with_access = db.query(
            func.count(func.distinct(UserCameraPermission.user_id))
        ).join(
            User,
            UserCameraPermission.user_id == User.id
        ).filter(
            User.organization_id == organization_id
        ).scalar()

        return {
            "organization_id": organization_id,
            "total_cameras": total_cameras or 0,
            "total_users": total_users or 0,
            "total_permissions": total_permissions or 0,
            "cameras_with_restrictions": cameras_with_permissions or 0,
            "users_with_access": users_with_access or 0
        }
