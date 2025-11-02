"""
Servicio de gestión de cámaras RTSP
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from fastapi import HTTPException, status
import ipaddress

from app.database import Camera, User, Organization, UserRole
from app.models.camera_models import CameraCreate, CameraUpdate, CameraResponse


class CameraService:
    """Servicio para gestión de cámaras RTSP"""

    @staticmethod
    def validate_ip_address(ip: str) -> bool:
        """
        Valida que una dirección IP sea válida (IPv4 o IPv6)

        Args:
            ip: Dirección IP a validar

        Returns:
            True si es válida

        Raises:
            ValueError si no es válida
        """
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            raise ValueError(f"'{ip}' no es una dirección IP válida (IPv4 o IPv6)")

    @staticmethod
    def validate_port(port: int) -> bool:
        """
        Valida que el puerto esté en el rango válido (1-65535)

        Args:
            port: Puerto a validar

        Returns:
            True si es válido

        Raises:
            ValueError si no es válido
        """
        if not isinstance(port, int):
            raise ValueError("El puerto debe ser un número entero")

        if port < 1 or port > 65535:
            raise ValueError(f"El puerto {port} no es válido. Debe estar entre 1 y 65535")

        return True

    @staticmethod
    def check_alias_exists(db: Session, alias: str, organization_id: int, exclude_camera_id: Optional[int] = None) -> bool:
        """
        Verifica si ya existe una cámara con el mismo alias en la organización

        Args:
            db: Sesión de base de datos
            alias: Alias a verificar
            organization_id: ID de la organización
            exclude_camera_id: ID de cámara a excluir (para updates)

        Returns:
            True si existe, False si no
        """
        query = db.query(Camera).filter(
            Camera.alias == alias,
            Camera.organization_id == organization_id
        )

        # Excluir la cámara actual si estamos actualizando
        if exclude_camera_id:
            query = query.filter(Camera.id != exclude_camera_id)

        return query.first() is not None

    @staticmethod
    def create_camera(
        db: Session,
        camera_data: CameraCreate,
        user_id: int,
        organization_id: int
    ) -> Camera:
        """
        Crea una nueva cámara

        Args:
            db: Sesión de base de datos
            camera_data: Datos de la cámara
            user_id: ID del usuario que crea la cámara
            organization_id: ID de la organización (del usuario autenticado)

        Returns:
            Camera creada

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario sea ADMIN
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden crear cámaras"
            )

        # Validar IP
        try:
            CameraService.validate_ip_address(camera_data.ip_address)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

        # Validar puerto
        try:
            CameraService.validate_port(camera_data.port)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

        # Verificar que el alias no exista en la organización
        if CameraService.check_alias_exists(db, camera_data.alias, organization_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe una cámara con el alias '{camera_data.alias}' en esta organización"
            )

        # Crear la cámara
        camera = Camera(
            alias=camera_data.alias,
            ip_address=camera_data.ip_address,
            port=camera_data.port,
            rtsp_url=camera_data.rtsp_url,
            username=camera_data.username,
            password=camera_data.password,
            location=camera_data.location,
            description=camera_data.description,
            organization_id=organization_id  # Automáticamente desde el usuario
        )

        try:
            db.add(camera)
            db.commit()
            db.refresh(camera)
            return camera
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al crear la cámara: {str(e)}"
            )

    @staticmethod
    def get_cameras(db: Session, organization_id: int, user_id: int = None, user_role: str = None) -> List[Camera]:
        """
        Obtiene las cámaras de una organización según los permisos del usuario

        Args:
            db: Sesión de base de datos
            organization_id: ID de la organización
            user_id: ID del usuario (opcional, para filtrar según permisos)
            user_role: Rol del usuario (opcional, ADMIN ve todas, USER solo asignadas)

        Returns:
            Lista de cámaras según permisos
        """
        # Si es ADMIN o no se proporcionó user_id, devolver todas las cámaras
        if user_role == "ADMIN" or not user_id:
            cameras = db.query(Camera).filter(
                Camera.organization_id == organization_id
            ).order_by(Camera.created_at.desc()).all()
            return cameras

        # Si es USER, devolver solo las cámaras con permiso explícito
        from app.database import UserCameraPermission
        cameras = db.query(Camera).join(
            UserCameraPermission,
            Camera.id == UserCameraPermission.camera_id
        ).filter(
            UserCameraPermission.user_id == user_id,
            Camera.organization_id == organization_id
        ).order_by(Camera.created_at.desc()).all()

        return cameras

    @staticmethod
    def get_camera_by_id(
        db: Session,
        camera_id: int,
        organization_id: int,
        user_id: int = None,
        user_role: str = None
    ) -> Camera:
        """
        Obtiene una cámara por ID validando permisos de acceso

        Args:
            db: Sesión de base de datos
            camera_id: ID de la cámara
            organization_id: ID de la organización del usuario
            user_id: ID del usuario (opcional, para verificar permisos)
            user_role: Rol del usuario (opcional, ADMIN tiene acceso a todas)

        Returns:
            Camera encontrada

        Raises:
            HTTPException si no existe, no pertenece a la organización o sin permiso
        """
        camera = db.query(Camera).filter(
            Camera.id == camera_id,
            Camera.organization_id == organization_id
        ).first()

        if not camera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cámara con ID {camera_id} no encontrada o no pertenece a tu organización"
            )

        # Verificar permisos si se proporcionaron credenciales
        if user_id and user_role:
            # ADMIN tiene acceso a todas las cámaras
            if user_role != "ADMIN":
                # USER solo si tiene permiso explícito
                from app.database import UserCameraPermission
                permission = db.query(UserCameraPermission).filter(
                    UserCameraPermission.user_id == user_id,
                    UserCameraPermission.camera_id == camera_id
                ).first()

                if not permission:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"No tienes permiso para acceder a la cámara '{camera.alias}'"
                    )

        return camera

    @staticmethod
    def update_camera(
        db: Session,
        camera_id: int,
        camera_data: CameraUpdate,
        user_id: int,
        organization_id: int
    ) -> Camera:
        """
        Actualiza una cámara existente

        Args:
            db: Sesión de base de datos
            camera_id: ID de la cámara a actualizar
            camera_data: Nuevos datos
            user_id: ID del usuario que actualiza
            organization_id: ID de la organización

        Returns:
            Camera actualizada

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario sea ADMIN
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden actualizar cámaras"
            )

        # Verificar que la cámara exista y pertenezca a la organización
        camera = CameraService.get_camera_by_id(db, camera_id, organization_id)

        # Validar IP si se proporciona
        if camera_data.ip_address:
            try:
                CameraService.validate_ip_address(camera_data.ip_address)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(e)
                )

        # Validar puerto si se proporciona
        if camera_data.port:
            try:
                CameraService.validate_port(camera_data.port)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(e)
                )

        # Verificar alias si se proporciona
        if camera_data.alias and camera_data.alias != camera.alias:
            if CameraService.check_alias_exists(db, camera_data.alias, organization_id, exclude_camera_id=camera_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe otra cámara con el alias '{camera_data.alias}' en esta organización"
                )

        # Actualizar campos
        update_data = camera_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(camera, field, value)

        try:
            db.commit()
            db.refresh(camera)
            return camera
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al actualizar la cámara: {str(e)}"
            )

    @staticmethod
    def delete_camera(
        db: Session,
        camera_id: int,
        user_id: int,
        organization_id: int
    ) -> dict:
        """
        Elimina una cámara

        Args:
            db: Sesión de base de datos
            camera_id: ID de la cámara a eliminar
            user_id: ID del usuario que elimina
            organization_id: ID de la organización

        Returns:
            Diccionario con mensaje de éxito

        Raises:
            HTTPException con diferentes códigos según el error
        """
        # Verificar que el usuario sea ADMIN
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden eliminar cámaras"
            )

        # Verificar que la cámara exista y pertenezca a la organización
        camera = CameraService.get_camera_by_id(db, camera_id, organization_id)

        try:
            db.delete(camera)
            db.commit()
            return {
                "message": "Cámara eliminada exitosamente",
                "camera_id": camera_id,
                "alias": camera.alias
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar la cámara: {str(e)}"
            )

    @staticmethod
    def verify_camera_belongs_to_org(
        db: Session,
        camera_id: int,
        organization_id: int
    ) -> bool:
        """
        Verifica que una cámara pertenezca a una organización

        Args:
            db: Sesión de base de datos
            camera_id: ID de la cámara
            organization_id: ID de la organización

        Returns:
            True si pertenece, False si no
        """
        camera = db.query(Camera).filter(
            Camera.id == camera_id,
            Camera.organization_id == organization_id
        ).first()

        return camera is not None
