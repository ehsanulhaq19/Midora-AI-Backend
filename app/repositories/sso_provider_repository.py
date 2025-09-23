from sqlalchemy.orm import Session
from app.models.sso_provider import SSOProvider
from typing import Optional, List

class SSOProviderRepository:
    """
    Repository class for SSO provider-related database operations.
    
    This repository handles all database interactions for SSO provider management,
    including CRUD operations and provider-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SSOProviderRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_sso_provider_by_provider_user_id(self, provider: str, provider_user_id: str) -> Optional[SSOProvider]:
        """
        Get SSO provider by provider and provider user ID.
        
        Args:
            provider: SSO provider name (google, microsoft)
            provider_user_id: Provider's user ID
            
        Returns:
            Optional[SSOProvider]: SSO provider object if found, None otherwise
        """
        return self.db.query(SSOProvider).filter(
            SSOProvider.provider == provider,
            SSOProvider.provider_user_id == provider_user_id
        ).first()

    def get_sso_provider_by_email(self, provider: str, email: str) -> Optional[SSOProvider]:
        """
        Get SSO provider by provider and email.
        
        Args:
            provider: SSO provider name (google, microsoft)
            email: User's email address
            
        Returns:
            Optional[SSOProvider]: SSO provider object if found, None otherwise
        """
        return self.db.query(SSOProvider).filter(
            SSOProvider.provider == provider,
            SSOProvider.email == email
        ).first()

    def get_sso_providers_by_user_id(self, user_id: int) -> List[SSOProvider]:
        """
        Get all SSO providers for a user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[SSOProvider]: List of SSO provider objects
        """
        return self.db.query(SSOProvider).filter(
            SSOProvider.user_id == user_id,
            SSOProvider.is_active == True
        ).all()

    def get_sso_provider_by_id(self, sso_provider_id: int) -> Optional[SSOProvider]:
        """
        Get SSO provider by internal ID.
        
        Args:
            sso_provider_id: SSO provider's internal ID
            
        Returns:
            Optional[SSOProvider]: SSO provider object if found, None otherwise
        """
        return self.db.query(SSOProvider).filter(SSOProvider.id == sso_provider_id).first()

    def get_sso_provider_by_uuid(self, uuid: str) -> Optional[SSOProvider]:
        """
        Get SSO provider by UUID.
        
        Args:
            uuid: SSO provider's UUID
            
        Returns:
            Optional[SSOProvider]: SSO provider object if found, None otherwise
        """
        return self.db.query(SSOProvider).filter(SSOProvider.uuid == uuid).first()

    def create_sso_provider(self, sso_provider_data: dict) -> SSOProvider:
        """
        Create a new SSO provider.
        
        Args:
            sso_provider_data: SSO provider data dictionary
            
        Returns:
            SSOProvider: Created SSO provider object
        """
        db_sso_provider = SSOProvider(**sso_provider_data)
        self.db.add(db_sso_provider)
        self.db.commit()
        self.db.refresh(db_sso_provider)
        return db_sso_provider

    def update_sso_provider(self, sso_provider_id: int, update_data: dict) -> bool:
        """
        Update SSO provider information.
        
        Args:
            sso_provider_id: SSO provider's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            bool: True if update successful, False otherwise
        """
        sso_provider = self.get_sso_provider_by_id(sso_provider_id)
        if sso_provider:
            for key, value in update_data.items():
                if hasattr(sso_provider, key):
                    setattr(sso_provider, key, value)
            self.db.commit()
            return True
        return False

    def deactivate_sso_provider(self, sso_provider_id: int) -> bool:
        """
        Deactivate SSO provider.
        
        Args:
            sso_provider_id: SSO provider's internal ID
            
        Returns:
            bool: True if deactivation successful, False otherwise
        """
        return self.update_sso_provider(sso_provider_id, {"is_active": False})

    def activate_sso_provider(self, sso_provider_id: int) -> bool:
        """
        Activate SSO provider.
        
        Args:
            sso_provider_id: SSO provider's internal ID
            
        Returns:
            bool: True if activation successful, False otherwise
        """
        return self.update_sso_provider(sso_provider_id, {"is_active": True})

    def delete_sso_provider(self, sso_provider_id: int) -> bool:
        """
        Delete SSO provider.
        
        Args:
            sso_provider_id: SSO provider's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        sso_provider = self.get_sso_provider_by_id(sso_provider_id)
        if sso_provider:
            self.db.delete(sso_provider)
            self.db.commit()
            return True
        return False

    def check_sso_provider_exists(self, provider: str, provider_user_id: str) -> bool:
        """
        Check if SSO provider exists.
        
        Args:
            provider: SSO provider name (google, microsoft)
            provider_user_id: Provider's user ID
            
        Returns:
            bool: True if SSO provider exists, False otherwise
        """
        sso_provider = self.get_sso_provider_by_provider_user_id(provider, provider_user_id)
        return sso_provider is not None

    def get_sso_providers_by_provider(self, provider: str) -> List[SSOProvider]:
        """
        Get all SSO providers for a specific provider.
        
        Args:
            provider: SSO provider name (google, microsoft)
            
        Returns:
            List[SSOProvider]: List of SSO provider objects
        """
        return self.db.query(SSOProvider).filter(
            SSOProvider.provider == provider,
            SSOProvider.is_active == True
        ).all()
