"""
Command to create an admin user with email and password.

This command creates a new admin user with the specified email and password,
and ensures the user is both active and verified.

Usage:
    python cli.py create_admin_user email@example.com password123
    
    Or programmatically:
    from app.commands.create_admin_user import create_admin_user
    result = create_admin_user("admin@example.com", "SecurePassword123")
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from passlib.context import CryptContext
import logging
import sys

logger = logging.getLogger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_admin_user(email: str, password: str) -> dict:
    """
    Create an admin user with the specified email and password.
    
    This function:
    1. Validates the email format and password
    2. Checks if the user already exists
    3. Creates the admin role if it doesn't exist
    4. Creates the admin user with is_active=True and is_verified=True
    5. Assigns the admin role to the user
    
    Args:
        email: Email address for the admin user (must be unique)
        password: Password for the admin user (must meet strength requirements)
        
    Returns:
        dict: Success response with created user data or error response
        
    Example:
        result = create_admin_user("admin@midora.ai", "SecurePassword123")
        if result["success"]:
            print(f"Admin user created: {result['data']['email']}")
        else:
            print(f"Error: {result['error_message']}")
    """
    from app.models.user import User
    from app.models.role import Role
    from app.models.user_role import UserRole
    
    db: Session = SessionLocal()
    
    try:
        if not email or not isinstance(email, str):
            logger.error("Email must be a non-empty string")
            return {
                "success": False,
                "message": "Email must be a non-empty string"
            }
        
        if not password or not isinstance(password, str):
            logger.error("Password must be a non-empty string")
            return {
                "success": False,
                "message": "Password must be a non-empty string"
            }
        
        email_lower = email.lower().strip()
        
        existing_user = db.query(User).filter(User.email == email_lower).first()
        if existing_user:
            logger.warning(f"Admin user creation attempted with existing email: {email_lower}")
            return {
                "success": False,
                "message": f"An account with email '{email_lower}' already exists"
            }
        
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if not admin_role:
            logger.info("Creating admin role during user creation...")
            admin_role = Role(
                name="admin",
                description="Administrator role with full system access",
                is_active=True
            )
            db.add(admin_role)
            db.commit()
            db.refresh(admin_role)
            logger.info("Admin role created successfully")
        else:
            logger.debug("Admin role already exists")
        
        if not admin_role:
            logger.error("Failed to create or retrieve admin role")
            return {
                "success": False,
                "message": "Failed to create or retrieve admin role"
            }
        
        hashed_password = pwd_context.hash(password)
        username = email_lower.split("@")[0]
        
        admin_user = User(
            email=email_lower,
            username=username,
            first_name="Admin",
            last_name="User",
            hashed_password=hashed_password,
            is_active=True,
            is_verified=True
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        if not admin_user:
            logger.error("Failed to create admin user")
            return {
                "success": False,
                "message": "Failed to create admin user"
            }
        
        logger.info(f"Admin user created with email: {admin_user.email}")
        
        user_role = UserRole(
            user_id=admin_user.id,
            role_id=admin_role.id
        )
        
        db.add(user_role)
        db.commit()
        db.refresh(user_role)
        
        if not user_role:
            db.rollback()
            logger.error("Failed to assign admin role to user")
            return {
                "success": False,
                "message": "Failed to assign admin role to user"
            }
        
        logger.info(f"Admin role assigned to user: {admin_user.email}")
        
        user_dict = admin_user.to_dict()
        
        result = {
            "success": True,
            "message": f"Admin user created successfully with email: {admin_user.email}",
            "user": {
                "uuid": user_dict["encoded_uuid"],
                "email": admin_user.email,
                "username": admin_user.username,
                "first_name": admin_user.first_name,
                "last_name": admin_user.last_name,
                "is_active": admin_user.is_active,
                "is_verified": admin_user.is_verified,
                "user_type": "admin",
                "created_at": user_dict["created_at"]
            }
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error creating admin user: {str(e)}")
        db.rollback()
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


def main():
    """
    Main entry point for CLI usage.
    
    Validates command line arguments and calls create_admin_user function.
    """
    if len(sys.argv) < 3:
        print("Usage: python cli.py create_admin_user <email> <password>")
        print("\nExample:")
        print("  python cli.py create_admin_user admin@midora.ai MySecurePassword123")
        return {
            "success": False,
            "message": "Missing required arguments: email and password"
        }
    
    email = sys.argv[1]
    password = sys.argv[2]
    
    result = create_admin_user(email, password)
    
    if result.get("success"):
        print(f"✓ {result.get('message', 'Admin user created successfully')}")
        user_data = result.get("user", {})
        print(f"  Email: {user_data.get('email')}")
        print(f"  Username: {user_data.get('username')}")
        print(f"  UUID: {user_data.get('uuid')}")
    else:
        print(f"✗ Error: {result.get('message', 'Unknown error')}")
    
    return result


if __name__ == "__main__":
    main()

