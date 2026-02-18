"""
Command to ensure admin and user roles exist and assign roles to users.

This command:
- Checks if 'admin' and 'user' roles exist, creates them if missing
- Gets all users from the database
- Checks if each user has a user_role assigned
- If not, creates a user_role for that user (defaults to 'user' role)
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


def ensure_user_roles():
    """
    Ensure admin and user roles exist and assign roles to all users.
    """
    # Import models inside function to avoid circular import issues
    from app.models.role import Role
    from app.models.user import User
    from app.models.user_role import UserRole
    
    db: Session = SessionLocal()
    try:
        # Step 1: Ensure 'admin' and 'user' roles exist
        admin_role = db.query(Role).filter(Role.name.ilike("admin")).first()
        user_role = db.query(Role).filter(Role.name.ilike("user")).first()
        
        roles_created = 0
        
        if not admin_role:
            admin_role = Role(
                name="admin",
                description="Administrator role with full system access",
                is_active=True
            )
            db.add(admin_role)
            db.commit()
            db.refresh(admin_role)
            roles_created += 1
            logger.info("Created 'admin' role")
        else:
            logger.debug("'admin' role already exists")
        
        if not user_role:
            user_role = Role(
                name="user",
                description="Standard user role with basic access",
                is_active=True
            )
            db.add(user_role)
            db.commit()
            db.refresh(user_role)
            roles_created += 1
            logger.info("Created 'user' role")
        else:
            logger.debug("'user' role already exists")
        
        # Ensure user_role is available (should always be after above checks)
        if not user_role:
            logger.error("Failed to create or retrieve 'user' role. Cannot proceed.")
            return {
                "success": False,
                "message": "Failed to create or retrieve 'user' role"
            }
        
        # Step 2: Get all users from database
        all_users = db.query(User).all()
        logger.info(f"Found {len(all_users)} users in database")
        
        roles_assigned = 0
        skipped_count = 0
        error_count = 0
        
        # Step 3: Check each user and assign role if missing
        for user in all_users:
            try:
                # Check if user has any user_role assigned
                existing_user_role = db.query(UserRole).filter(
                    UserRole.user_id == user.id
                ).first()
                
                if existing_user_role:
                    skipped_count += 1
                    logger.debug(f"User {user.id} ({user.email}) already has a role assigned")
                    continue
                
                # Assign default 'user' role to the user
                new_user_role = UserRole(
                    user_id=user.id,
                    role_id=user_role.id
                )
                
                db.add(new_user_role)
                db.commit()
                db.refresh(new_user_role)
                
                roles_assigned += 1
                logger.info(f"Assigned 'user' role to user {user.id} ({user.email})")
                
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error assigning role to user {user.id} ({user.email}): {str(e)}")
        
        result = {
            "success": True,
            "message": f"Roles ensured: {roles_created} created. Users processed: {roles_assigned} roles assigned, {skipped_count} already had roles. Errors: {error_count}",
            "roles_created": roles_created,
            "roles_assigned": roles_assigned,
            "skipped_count": skipped_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in ensure_user_roles command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = ensure_user_roles()
    print(result)

