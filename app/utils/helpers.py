"""
Script de utilidades para la base de datos
"""

import sys
from sqlalchemy.orm import Session
from app.database import SessionLocal, Organization, User, UserRole
from app.services.auth_service import AuthService


def create_organization(name: str) -> int:
    """Crear una organización"""
    db = SessionLocal()
    try:
        org = Organization(name=name)
        db.add(org)
        db.commit()
        db.refresh(org)
        print(f"✅ Organización creada: {name} (ID: {org.id})")
        return org.id
    except Exception as e:
        print(f"❌ Error creando organización: {e}")
        db.rollback()
        return None
    finally:
        db.close()


def create_admin_user(email: str, password: str, name: str, organization_id: int):
    """Crear un usuario administrador"""
    db = SessionLocal()
    try:
        # Verificar si el usuario ya existe
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"⚠️  Usuario {email} ya existe")
            return
        
        # Crear usuario
        import uuid
        user = User(
            cognito_sub=f"admin_{uuid.uuid4()}",
            name=name,
            email=email,
            password_hash=AuthService.hash_password(password),
            role=UserRole.ADMIN,
            organization_id=organization_id
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✅ Usuario administrador creado:")
        print(f"   Email: {email}")
        print(f"   ID: {user.id}")
        print(f"   Organización: {organization_id}")
        
    except Exception as e:
        print(f"❌ Error creando usuario: {e}")
        db.rollback()
    finally:
        db.close()


def list_organizations():
    """Listar todas las organizaciones"""
    db = SessionLocal()
    try:
        orgs = db.query(Organization).all()
        if not orgs:
            print("No hay organizaciones en la base de datos")
            return
        
        print("\n📋 Organizaciones:")
        for org in orgs:
            print(f"   ID: {org.id} - {org.name}")
            
    finally:
        db.close()


def list_users(organization_id: int = None):
    """Listar usuarios"""
    db = SessionLocal()
    try:
        if organization_id:
            users = db.query(User).filter(User.organization_id == organization_id).all()
            print(f"\n👥 Usuarios de la organización {organization_id}:")
        else:
            users = db.query(User).all()
            print("\n👥 Todos los usuarios:")
        
        if not users:
            print("   No hay usuarios")
            return
            
        for user in users:
            print(f"   ID: {user.id} - {user.email} - {user.name} ({user.role.value})")
            
    finally:
        db.close()


def setup_demo():
    """Configurar datos de demostración"""
    print("🚀 Configurando datos de demostración...\n")
    
    # Crear organización
    org_id = create_organization("Empresa Demo")
    
    if org_id:
        # Crear admin
        create_admin_user(
            email="admin@demo.com",
            password="admin123456",
            name="Administrador",
            organization_id=org_id
        )
        
        print("\n" + "="*50)
        print("✅ Configuración completa!")
        print("="*50)
        print("\n📧 Credenciales de administrador:")
        print("   Email: admin@demo.com")
        print("   Password: admin123456")
        print("\n💡 Puedes hacer login en: POST /auth/login")
        print("="*50 + "\n")


def reset_user_password(email: str, new_password: str):
    """Resetear la contraseña de un usuario"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            print(f"❌ Usuario {email} no encontrado")
            return
        
        user.password_hash = AuthService.hash_password(new_password)
        db.commit()
        
        print(f"✅ Contraseña actualizada para {email}")
        
    except Exception as e:
        print(f"❌ Error actualizando contraseña: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("\n" + "="*50)
    print("🛠️  UTILIDADES DE BASE DE DATOS")
    print("="*50 + "\n")
    
    if len(sys.argv) < 2:
        print("Comandos disponibles:")
        print("  python utils.py setup           - Configurar datos demo")
        print("  python utils.py list-orgs       - Listar organizaciones")
        print("  python utils.py list-users [org_id] - Listar usuarios")
        print("  python utils.py create-org <name> - Crear organización")
        print("  python utils.py create-admin <email> <password> <name> <org_id> - Crear admin")
        print("  python utils.py reset-password <email> <new_password> - Resetear contraseña")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "setup":
        setup_demo()
    
    elif command == "list-orgs":
        list_organizations()
    
    elif command == "list-users":
        org_id = int(sys.argv[2]) if len(sys.argv) > 2 else None
        list_users(org_id)
    
    elif command == "create-org":
        if len(sys.argv) < 3:
            print("❌ Uso: python utils.py create-org <name>")
        else:
            create_organization(sys.argv[2])
    
    elif command == "create-admin":
        if len(sys.argv) < 6:
            print("❌ Uso: python utils.py create-admin <email> <password> <name> <org_id>")
        else:
            create_admin_user(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
    
    elif command == "reset-password":
        if len(sys.argv) < 4:
            print("❌ Uso: python utils.py reset-password <email> <new_password>")
        else:
            reset_user_password(sys.argv[2], sys.argv[3])
    
    else:
        print(f"❌ Comando desconocido: {command}")
