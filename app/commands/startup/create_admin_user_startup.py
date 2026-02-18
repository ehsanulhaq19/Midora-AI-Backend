from sqlalchemy.orm import Session
from app.core.database import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.role_repository import RoleRepository
from app.services.uuid_service import uuid_service
from app.models.user import USER_TYPE_USER

def create_admin_user_startup():
    """
    Create an admin user during application startup if not already present.
    
    This function is called during application startup to ensure
    that an admin user exists in the system.
    """
    db = next(get_db())
    user_repository = UserRepository(db)
    role_repository = RoleRepository(db)
    
    try:
        # Check if admin role exists, create if not
        admin_role = role_repository.get_role_by_name("admin")
        if not admin_role:
            print("Creating admin role during startup...")
            admin_role = role_repository.create_role(
                name="admin",
                description="Administrator role with full system access"
            )
            print(f"Admin role created with UUID: {uuid_service.encode_uuid(admin_role.uuid)}")
        
        # Check if admin user exists
        admin_email = "admin@midora.ai"
        admin_user = user_repository.get_user_by_email(admin_email)
        
        if not admin_user:
            print("Creating admin user during startup...")
            
            # Create admin user
            from app.schemas.user import UserCreate
            admin_user_data = UserCreate(
                email=admin_email,
                username="admin",
                password="Admin@123",
                first_name="Admin",
                last_name="User",
                is_verified=True,
            )
            
            admin_user = user_repository.create_user(admin_user_data)
            print(f"Admin user created with UUID: {uuid_service.encode_uuid(admin_user.uuid)}")
            
            # Assign admin role to user
            user_role = role_repository.assign_role_to_user(admin_user.id, admin_role.id)
            if user_role:
                print("Admin role assigned to user during startup")
            else:
                print("Admin role assignment failed or role already assigned during startup")
        else:
            # Check if admin role is assigned
            user_roles = role_repository.get_user_roles(admin_user.id)
            has_admin_role = any(role.name == "admin" for role in user_roles)
            
            if not has_admin_role:
                print("Assigning admin role to existing user during startup...")
                user_role = role_repository.assign_role_to_user(admin_user.id, admin_role.id)
                if user_role:
                    print("Admin role assigned to existing user during startup")
                else:
                    print("Admin role assignment failed during startup")
        
        print("Admin user startup setup completed successfully!")
        
    except Exception as e:
        print(f"Error creating admin user during startup: {str(e)}")
        db.rollback()
    finally:
        db.close() 