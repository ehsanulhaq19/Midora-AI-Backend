from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_
from app.models.user import User
from app.schemas.user import UserCreate
from passlib.context import CryptContext
from typing import Optional, List
from datetime import datetime
from app.constants.user import DEFAULT_LANGUAGE
import random

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserRepository:
    """
    Repository class for user-related database operations.
    
    This repository handles all database interactions for user management,
    including CRUD operations and authentication-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_password_hash(self, password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            str: Hashed password
        """
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            plain_password: Plain text password to verify
            hashed_password: Hashed password to compare against
            
        Returns:
            bool: True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)

    def generate_unique_username(self, first_name: str, last_name: str) -> str:
        """
        Generate a unique username from first_name and last_name with random number.
        
        Args:
            first_name: User's first name
            last_name: User's last name
            
        Returns:
            str: Unique username
        """
        clean_first = ''.join(c.lower() for c in first_name if c.isalnum())
        clean_last = ''.join(c.lower() for c in last_name if c.isalnum())
        
        base_username = f"{clean_first}{clean_last}"
        
        username = base_username
        counter = 0
        while self.get_user_by_username(username):
            random_num = random.randint(100, 999)
            username = f"{base_username}{random_num}"
            counter += 1
            if counter > 10:
                timestamp = str(int(datetime.utcnow().timestamp()))[-4:]
                username = f"{base_username}{timestamp}"
                break
        
        return username

    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: User's email address
            
        Returns:
            Optional[User]: User object if found, None otherwise
        """
        return self.db.query(User).filter(User.email == email).first()

    def check_email_exists(self, email: str) -> bool:
        """
        Check if email already exists in the system.
        
        Args:
            email: Email address to check
            
        Returns:
            bool: True if email exists, False otherwise
        """
        user = self.db.query(User).filter(User.email == email).first()
        return user is not None

    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            username: User's username
            
        Returns:
            Optional[User]: User object if found, None otherwise
        """
        return self.db.query(User).filter(User.username == username).first()

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by internal ID.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            Optional[User]: User object if found, None otherwise
        """
        return self.db.query(User).filter(User.id == user_id).first()

    def get_user_by_uuid(self, uuid: str) -> Optional[User]:
        """
        Get user by UUID.
        
        Args:
            uuid: User's UUID
            
        Returns:
            Optional[User]: User object if found, None otherwise
        """
        return self.db.query(User).filter(User.uuid == uuid).first()

    def get_all_users(self) -> List[User]:
        """
        Get all users from the database.
        
        Returns:
            List[User]: List of all user objects
        """
        return self.db.query(User).all()

    def get_users_paginated(self, skip: int = 0, limit: int = 20, email_search: Optional[str] = None, status: Optional[str] = None, order_by: str = "-created_at") -> tuple[List[User], int]:
        """
        Get users with pagination, optional email search, status filtering, and ordering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            email_search: Optional email search term
            status: Optional status filter ('active', 'inactive', 'deleted', 'unverified', 'verified')
            order_by: Field to order by (e.g., "id", "-id", "email", "-email", "created_at", "-created_at", "is_active", "-is_active", "is_verified", "-is_verified")
            
        Returns:
            tuple: (List of user objects, total count)
        """
        query = self.db.query(User)
        
        # Apply email search filter
        if email_search:
            query = query.filter(User.email.ilike(f"%{email_search}%"))
        
        # Apply status filter
        if status:
            status = status.lower()
            if status == "active":
                query = query.filter(User.is_active == True, User.deleted_at.is_(None))
            elif status == "inactive":
                query = query.filter(User.is_active == False, User.deleted_at.is_(None))
            elif status == "deleted":
                query = query.filter(User.deleted_at.isnot(None))
            elif status == "unverified":
                query = query.filter(User.is_verified == False, User.deleted_at.is_(None))
            elif status == "verified":
                query = query.filter(User.is_verified == True, User.deleted_at.is_(None))
        
        total = query.count()
        
        # Apply ordering
        query = self._apply_ordering(query, order_by)
        
        users = query.offset(skip).limit(limit).all()
        
        return users, total
    
    def _apply_ordering(self, query, order_by: str):
        """
        Apply ordering to a query.
        
        Args:
            query: SQLAlchemy query object
            order_by: Field to order by (e.g., "id", "-id", "email", "-email")
            
        Returns:
            Modified query with ordering applied
        """
        if order_by.startswith("-"):
            field_name = order_by[1:]
            descending = True
        else:
            field_name = order_by
            descending = False
        
        # Map field names to User attributes
        field_mapping = {
            "id": User.id,
            "email": User.email,
            "username": User.username,
            "first_name": User.first_name,
            "last_name": User.last_name,
            "is_active": User.is_active,
            "is_verified": User.is_verified,
            "created_at": User.created_at,
            "updated_at": User.updated_at
        }
        
        if field_name in field_mapping:
            field = field_mapping[field_name]
            if descending:
                query = query.order_by(field.desc())
            else:
                query = query.order_by(field.asc())
        else:
            # Default to created_at descending if invalid field
            query = query.order_by(User.created_at.desc())
        
        return query

    def activate_user(self, user_id: int) -> bool:
        """
        Activate a user by clearing deleted_at and setting is_active to True.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            bool: True if activation successful, False otherwise
        """
        user = self.get_user_by_id(user_id)
        if user:
            user.deleted_at = None
            user.is_active = True
            self.db.commit()
            return True
        return False

    def create_user(self, user_data: UserCreate) -> User:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            User: Created user object
        """
        hashed_password = self.get_password_hash(user_data.password)
        username = self.generate_unique_username(user_data.first_name, user_data.last_name)
        
        db_user = User(
            email=user_data.email,
            username=username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            hashed_password=hashed_password,
            meta_data=user_data.meta_data,
            language=DEFAULT_LANGUAGE
        )
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def create_user_with_data(self, user_data: dict) -> User:
        """
        Create a new user with custom data.
        
        Args:
            user_data: User data dictionary containing all required fields
            
        Returns:
            User: Created user object
        """
        db_user = User(**user_data)
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def update_user_tokens(self, user_id: int, access_token_hash: str, refresh_token_hash: str, 
                          access_expires: datetime, refresh_expires: datetime) -> bool:
        """
        Update user's access and refresh tokens.
        
        Args:
            user_id: User's internal ID
            access_token_hash: Hashed access token
            refresh_token_hash: Hashed refresh token
            access_expires: Access token expiration time
            refresh_expires: Refresh token expiration time
            
        Returns:
            bool: True if update successful, False otherwise
        """
        user = self.get_user_by_id(user_id)
        if user:
            user.access_token_hash = access_token_hash
            user.refresh_token_hash = refresh_token_hash
            user.access_token_expires_at = access_expires.isoformat() if access_expires else None
            user.refresh_token_expires_at = refresh_expires.isoformat() if refresh_expires else None
            self.db.commit()
            return True
        return False

    def clear_user_tokens(self, user_id: int) -> bool:
        """
        Clear user's access and refresh tokens.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            bool: True if clear successful, False otherwise
        """
        user = self.get_user_by_id(user_id)
        if user:
            user.access_token_hash = None
            user.refresh_token_hash = None
            user.access_token_expires_at = None
            user.refresh_token_expires_at = None
            self.db.commit()
            return True
        return False

    def get_user_by_refresh_token(self, refresh_token_hash: str) -> Optional[User]:
        """
        Get user by refresh token hash.
        
        Args:
            refresh_token_hash: Hashed refresh token
            
        Returns:
            Optional[User]: User object if found and token not expired, None otherwise
        """
        return self.db.query(User).filter(
            User.refresh_token_hash == refresh_token_hash,
            User.refresh_token_expires_at > datetime.utcnow().isoformat()
        ).first()

    def get_user_by_access_token(self, access_token_hash: str) -> Optional[User]:
        """
        Get user by access token hash.
        
        Args:
            access_token_hash: Hashed access token
            
        Returns:
            Optional[User]: User object if found and token not expired, None otherwise
        """
        return self.db.query(User).filter(
            User.access_token_hash == access_token_hash,
            User.access_token_expires_at > datetime.utcnow().isoformat()
        ).first()

    def update_user_verification_status(self, user_id: int, is_verified: bool = True) -> bool:
        """
        Update user verification status.
        
        Args:
            user_id: User's internal ID
            is_verified: Verification status to set
            
        Returns:
            bool: True if update successful, False otherwise
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_verified = is_verified
            self.db.commit()
            return True
        return False 
    
    def update_user_password(self, user_id: int, new_password: str) -> bool:
        """
        Update user password.
        
        Args:
            user_id: User's internal ID
            new_password: New password to set
            
        Returns:
            bool: True if update successful, False otherwise
        """
        user = self.get_user_by_id(user_id)
        if user:
            user.hashed_password = self.get_password_hash(new_password)
            self.db.commit()
            return True
        return False

    def update_user(self, user_id: int, update_data: dict) -> Optional[User]:
        """
        Update user with provided data.
        
        Args:
            user_id: User's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[User]: Updated user object if successful, None otherwise
        """
        user = self.get_user_by_id(user_id)
        if user:
            for field, value in update_data.items():
                if hasattr(user, field):
                    setattr(user, field, value)
            self.db.commit()
            self.db.refresh(user)
            return user
        return None

    def update_user_profile(self, user_id: int, first_name: Optional[str] = None, 
                           last_name: Optional[str] = None, password: Optional[str] = None,
                           profile_picture: Optional[str] = None, language: Optional[str] = None,
                           is_active: Optional[bool] = None, is_verified: Optional[bool] = None) -> Optional[User]:
        """
        Update user profile fields.
        
        Args:
            user_id: User's internal ID
            first_name: Optional first name to update
            last_name: Optional last name to update
            password: Optional password to update
            profile_picture: Optional profile picture URL to update
            language: Optional language to update
            is_active: Optional active status to update
            is_verified: Optional verified status to update
            
        Returns:
            Optional[User]: Updated user object if successful, None otherwise
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        if first_name is not None:
            user.first_name = first_name.title() if first_name else ""
        if last_name is not None:
            user.last_name = last_name.title() if last_name else ""
        if password is not None:
            user.hashed_password = self.get_password_hash(password)
        if profile_picture is not None:
            user.profile_picture = profile_picture
        if language is not None:
            user.language = language
        if is_active is not None:
            user.is_active = is_active
        if is_verified is not None:
            user.is_verified = is_verified
        
        self.db.commit()
        self.db.refresh(user)
        return user

    def soft_delete_user(self, user_id: int) -> bool:
        """
        Soft delete a user by setting deleted_at timestamp.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            bool: True if soft delete successful, False otherwise
        """
        from datetime import datetime
        user = self.get_user_by_id(user_id)
        if user:
            user.deleted_at = datetime.utcnow()
            user.is_active = False
            self.db.commit()
            return True
        return False

    def get_users_by_type_and_role_paginated(
        self,
        user_type: int,
        role_name: str,
        skip: int = 0,
        limit: int = 20,
        email_search: Optional[str] = None,
        status: Optional[str] = None,
        order_by: str = "-created_at"
    ) -> tuple[List[User], int]:
        """
        Get users filtered by user type and role with pagination, search, filtering, and ordering.
        
        Args:
            user_type: User type constant (1 for USER_TYPE_USER, 2 for USER_TYPE_BOT)
            role_name: Role name to filter by (e.g., 'user', 'admin')
            skip: Number of records to skip
            limit: Maximum number of records to return
            email_search: Optional email search term
            status: Optional status filter ('active', 'inactive', 'paid', 'unpaid')
            order_by: Field to order by (e.g., "created_at", "-email", "first_name", "-last_name")
            
        Returns:
            tuple: (List of user objects, total count)
        """
        from app.models.user_role import UserRole
        from app.models.role import Role
        from app.models.subscription import Subscription, SubscriptionStatus
        
        # Use a subquery to get user IDs by role to avoid DISTINCT issues with ordering
        user_ids_subquery = self.db.query(User.id).join(
            UserRole, User.id == UserRole.user_id
        ).join(
            Role, UserRole.role_id == Role.id
        ).filter(
            User.user_type == user_type,
            Role.name.ilike(role_name)
        ).subquery()
        
        query = self.db.query(User).filter(User.id.in_(self.db.query(user_ids_subquery)))
        
        # Apply email search filter
        if email_search:
            query = query.filter(User.email.ilike(f"%{email_search}%"))
        
        # Apply status filter with payment status for 'paid' and 'unpaid'
        if status:
            status = status.lower()
            if status == "active":
                query = query.filter(User.is_active == True, User.deleted_at.is_(None))
            elif status == "inactive":
                query = query.filter(User.is_active == False, User.deleted_at.is_(None))
            elif status == "paid":
                # Users with active subscription and payment succeeded
                active_sub = self.db.query(Subscription).filter(
                    Subscription.status == SubscriptionStatus.ACTIVE
                ).all()
                active_sub_user_ids = [sub.user_id for sub in active_sub]
                query = query.filter(User.id.in_(active_sub_user_ids))
            elif status == "unpaid":
                # Users with PAST_DUE subscriptions (unpaid)
                past_due_sub = self.db.query(Subscription).filter(
                    Subscription.status == SubscriptionStatus.PAST_DUE
                ).all()
                past_due_sub_user_ids = [sub.user_id for sub in past_due_sub]
                # Get users with past due subscriptions
                query = query.filter(User.id.in_(past_due_sub_user_ids))
        
        total = query.count()
        
        # Apply ordering
        query = self._apply_ordering(query, order_by)
        
        users = query.offset(skip).limit(limit).all()
        
        return users, total

    def get_users_by_type_and_subscription_status_paginated(
        self,
        user_type: int,
        skip: int = 0,
        limit: int = 20,
        email_search: Optional[str] = None,
        status: Optional[str] = None,
        order_by: str = "-created_at"
    ) -> tuple[List[User], int]:
        """
        Get users filtered by user type with subscription payment status, pagination, and ordering.
        Supports both 'active' and 'inactive' statuses based on is_active field.
        
        Args:
            user_type: User type constant (1 for USER_TYPE_USER, 2 for USER_TYPE_BOT)
            skip: Number of records to skip
            limit: Maximum number of records to return
            email_search: Optional email search term
            status: Optional status filter ('active', 'inactive', 'paid', 'unpaid')
            order_by: Field to order by
            
        Returns:
            tuple: (List of user objects, total count)
        """
        from app.models.subscription import Subscription, SubscriptionStatus
        
        query = self.db.query(User)
        
        # Filter by user type
        query = query.filter(User.user_type == user_type)
        
        # Apply email search filter
        if email_search:
            query = query.filter(User.email.ilike(f"%{email_search}%"))
        
        # Apply status filter
        if status:
            status = status.lower()
            if status == "active":
                query = query.filter(User.is_active == True, User.deleted_at.is_(None))
            elif status == "inactive":
                query = query.filter(User.is_active == False, User.deleted_at.is_(None))
            elif status == "paid":
                # Users with active subscription
                subscription_user_ids = self.db.query(Subscription.user_id).filter(
                    Subscription.status == SubscriptionStatus.ACTIVE
                ).all()
                user_ids = [uid[0] for uid in subscription_user_ids]
                query = query.filter(User.id.in_(user_ids))
            elif status == "unpaid":
                # Users with PAST_DUE subscriptions (unpaid)
                subscription_user_ids = self.db.query(Subscription.user_id).filter(
                    Subscription.status == SubscriptionStatus.PAST_DUE
                ).all()
                user_ids = [uid[0] for uid in subscription_user_ids]
                query = query.filter(User.id.in_(user_ids))
        
        total = query.count()
        
        # Apply ordering
        query = self._apply_ordering(query, order_by)
        
        users = query.offset(skip).limit(limit).all()
        
        return users, total