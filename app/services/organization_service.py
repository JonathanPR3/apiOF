"""
Servicio de gestión de organizaciones
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.database import User, Organization, UserRole, Camera


class OrganizationService:
    """Servicio para gestión de organizaciones"""
    
    @staticmethod
    def transfer_ownership(
        db: Session,
        current_user_id: int,
        new_admin_user_id: int
    ) -> dict:
        """
        Transfiere la administración de la organización a otro usuario
        Crea una nueva organización para el usuario que transfiere
        """
        # Obtener usuario actual
        current_user = db.query(User).filter(User.id == current_user_id).first()
        
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Verificar que sea ADMIN
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo un administrador puede transferir la propiedad"
            )
        
        # Obtener nuevo admin
        new_admin = db.query(User).filter(User.id == new_admin_user_id).first()
        
        if not new_admin:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario destino no encontrado"
            )
        
        # Verificar que esté en la misma organización
        if new_admin.organization_id != current_user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario debe pertenecer a tu organización"
            )
        
        # Verificar que no sea el mismo usuario
        if new_admin_user_id == current_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes transferir la administración a ti mismo"
            )

        # Verificar que el nuevo admin tenga una organización original
        if not new_admin.original_organization_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario seleccionado no tiene una organización original a la cual regresar"
            )

        # Guardar datos para response
        old_org_id = current_user.organization_id
        old_org = db.query(Organization).filter(Organization.id == old_org_id).first()
        new_admin_org_id = new_admin.original_organization_id

        # Obtener la organización original del nuevo admin
        new_admin_org = db.query(Organization).filter(
            Organization.id == new_admin_org_id
        ).first()

        if not new_admin_org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La organización original del nuevo administrador no existe"
            )

        # Reactivar la org del nuevo admin si estaba inactiva
        if new_admin_org.is_active == 0:
            new_admin_org.is_active = 1

        # Obtener TODOS los usuarios de la organización actual (excepto el admin que transfiere)
        users_to_transfer = db.query(User).filter(
            User.organization_id == old_org_id,
            User.id != current_user_id
        ).all()

        # Mover TODOS los usuarios a la org del nuevo admin
        for user in users_to_transfer:
            user.organization_id = new_admin_org_id

        # El nuevo admin se convierte en ADMIN de su org original
        new_admin.role = UserRole.ADMIN
        new_admin.organization_id = new_admin_org_id

        # El admin actual se queda solo en su org (que sigue activa)
        # No hacemos nada con current_user porque ya está en su org original

        db.commit()
        db.refresh(current_user)
        db.refresh(new_admin)
        db.refresh(new_admin_org)

        return {
            'message': 'Administración transferida exitosamente. Los usuarios fueron transferidos a la organización del nuevo administrador.',
            'transferred_users_to': {
                'organization_id': new_admin_org_id,
                'organization_name': new_admin_org.name,
                'new_admin': {
                    'user_id': new_admin.id,
                    'email': new_admin.email,
                    'name': new_admin.name,
                    'role': new_admin.role.value
                },
                'users_transferred': len(users_to_transfer)
            },
            'your_organization': {
                'id': current_user.organization_id,
                'name': old_org.name if old_org else 'Desconocida',
                'user_id': current_user.id,
                'role': current_user.role.value
            }
        }
    
    @staticmethod
    def get_my_organization(db: Session, user_id: int) -> dict:
        """
        Obtiene información de la organización del usuario
        """
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user or not user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No tienes organización"
            )
        
        org = db.query(Organization).filter(
            Organization.id == user.organization_id
        ).first()
        
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organización no encontrada"
            )
        
        # Obtener todos los miembros de la organización
        members = db.query(User).filter(
            User.organization_id == org.id
        ).all()

        # Convertir miembros a lista de diccionarios
        members_list = [
            {
                'user_id': m.id,
                'id': m.id,
                'name': m.name,
                'last_name': m.last_name,
                'mother_last_name': m.mother_last_name,
                'email': m.email,
                'role': m.role.value,
            }
            for m in members
        ]

        cameras_count = db.query(Camera).filter(
            Camera.organization_id == org.id
        ).count()

        return {
            'id': org.id,
            'name': org.name,
            'members': members_list,
            'user_count': len(members_list),
            'camera_count': cameras_count,
            'is_admin': user.role == UserRole.ADMIN
        }

    @staticmethod
    def remove_user(
        db: Session,
        admin_user_id: int,
        user_id_to_remove: int
    ) -> dict:
        """
        Admin saca a un usuario de la organización
        Si el usuario tenía una org original, la recupera
        """
        # Obtener admin
        admin = db.query(User).filter(User.id == admin_user_id).first()

        if not admin or admin.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo un administrador puede remover usuarios"
            )

        # Obtener usuario a remover
        user = db.query(User).filter(User.id == user_id_to_remove).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Verificar que esté en la misma organización
        if user.organization_id != admin.organization_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario no pertenece a tu organización"
            )

        # No puede remover a un ADMIN
        if user.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes remover a un administrador. Primero debe transferir su administración."
            )

        # Verificar si tiene organización original para recuperar
        if user.original_organization_id:
            original_org = db.query(Organization).filter(
                Organization.id == user.original_organization_id
            ).first()

            if original_org and original_org.is_active == 0:
                # Recuperar su organización original
                user.organization_id = user.original_organization_id
                user.role = UserRole.ADMIN
                # Mantener original_organization_id para futuras referencias
                original_org.is_active = 1  # Reactivar org

                db.commit()
                db.refresh(user)

                return {
                    'message': 'Usuario removido y su organización original fue recuperada',
                    'user': {
                        'id': user.id,
                        'email': user.email,
                        'name': user.name
                    },
                    'recovered_organization': {
                        'id': original_org.id,
                        'name': original_org.name
                    }
                }

        # Si no tiene org original, dejarlo sin organización
        user.organization_id = None
        user.role = UserRole.USER

        db.commit()
        db.refresh(user)

        return {
            'message': 'Usuario removido de la organización',
            'user': {
                'id': user.id,
                'email': user.email,
                'name': user.name
            }
        }

    @staticmethod
    def leave_organization(db: Session, user_id: int) -> dict:
        """
        Usuario se sale de su organización actual
        Si tenía una org original, la recupera
        """
        # Obtener usuario
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        if not user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No perteneces a ninguna organización"
            )

        # No puede salirse si es ADMIN
        if user.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes salirte siendo administrador. Primero transfiere tu administración."
            )

        # Verificar si tiene organización original para recuperar
        if user.original_organization_id:
            original_org = db.query(Organization).filter(
                Organization.id == user.original_organization_id
            ).first()

            if original_org and original_org.is_active == 0:
                # Recuperar su organización original
                user.organization_id = user.original_organization_id
                user.role = UserRole.ADMIN
                # Mantener original_organization_id para futuras referencias
                original_org.is_active = 1  # Reactivar org

                db.commit()
                db.refresh(user)

                return {
                    'message': 'Te has salido de la organización y recuperaste tu organización original',
                    'recovered_organization': {
                        'id': original_org.id,
                        'name': original_org.name,
                        'role': 'ADMIN'
                    }
                }

        # Si no tiene org original, dejarlo sin organización
        user.organization_id = None
        user.role = UserRole.USER

        db.commit()
        db.refresh(user)

        return {
            'message': 'Te has salido de la organización exitosamente'
        }