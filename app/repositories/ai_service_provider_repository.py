from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.ai_service_provider import AiServiceProvider
from app.models.ai_model import AiModel
from typing import Optional, List
from app.schemas.ai_service_provider import AiServiceProviderCreate, AiServiceProviderUpdate
from app.schemas.ai_model import AiModelResponse

class AiServiceProviderRepository:
    """
    Repository class for AI service provider-related database operations.
    
    This repository handles all database interactions for AI service provider management,
    including CRUD operations and provider-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiServiceProviderRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_service_provider_by_id(self, provider_id: int) -> Optional[AiServiceProvider]:
        """
        Get AI service provider by internal ID.
        
        Args:
            provider_id: Provider's internal ID
            
        Returns:
            Optional[AiServiceProvider]: Provider object if found, None otherwise
        """
        return self.db.query(AiServiceProvider).filter(AiServiceProvider.id == provider_id).first()

    def get_service_provider_by_uuid(self, uuid: str) -> Optional[AiServiceProvider]:
        """
        Get AI service provider by UUID.
        
        Args:
            uuid: Provider's UUID
            
        Returns:
            Optional[AiServiceProvider]: Provider object if found, None otherwise
        """
        return self.db.query(AiServiceProvider).filter(AiServiceProvider.uuid == uuid).first()

    def get_service_provider_by_name(self, name: str) -> Optional[AiServiceProvider]:
        """
        Get AI service provider by name.
        
        Args:
            name: Provider's name
            
        Returns:
            Optional[AiServiceProvider]: Provider object if found, None otherwise
        """
        return self.db.query(AiServiceProvider).filter(AiServiceProvider.name == name).first()

    def get_all_service_providers(self) -> List[AiServiceProvider]:
        """
        Get all AI service providers ordered by created_at descending (newest first).
        
        Returns:
            List[AiServiceProvider]: List of all provider objects ordered by created_at descending
        """
        from sqlalchemy import desc
        return self.db.query(AiServiceProvider).order_by(desc(AiServiceProvider.created_at)).all()

    def create_service_provider(self, provider_data: AiServiceProviderCreate) -> AiServiceProvider:
        """
        Create a new AI service provider.
        
        Args:
            provider_data: Provider creation data
            
        Returns:
            AiServiceProvider: Created provider object
        """
        db_provider = AiServiceProvider(
            name=provider_data.name,
            api_key=provider_data.api_key,
            system_prompt=provider_data.system_prompt,
            image_path=provider_data.image_path,
            is_active=provider_data.is_active if provider_data.is_active is not None else True
        )
        self.db.add(db_provider)
        self.db.commit()
        self.db.refresh(db_provider)
        return db_provider

    def update_service_provider(self, provider_id: int, update_data: AiServiceProviderUpdate) -> Optional[AiServiceProvider]:
        """
        Update AI service provider with provided data.
        
        Args:
            provider_id: Provider's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[AiServiceProvider]: Updated provider object if successful, None otherwise
        """
        provider = self.get_service_provider_by_id(provider_id)
        if provider:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(provider, field):
                    setattr(provider, field, value)
            self.db.commit()
            self.db.refresh(provider)
            return provider
        return None

    def delete_service_provider(self, provider_id: int) -> bool:
        """
        Delete AI service provider by ID.
        
        Args:
            provider_id: Provider's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        provider = self.get_service_provider_by_id(provider_id)
        if provider:
            self.db.delete(provider)
            self.db.commit()
            return True
        return False

    def check_name_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """
        Check if provider name already exists.
        
        Args:
            name: Provider name to check
            exclude_id: Optional ID to exclude from check (for updates)
            
        Returns:
            bool: True if name exists, False otherwise
        """
        query = self.db.query(AiServiceProvider).filter(AiServiceProvider.name == name)
        if exclude_id:
            query = query.filter(AiServiceProvider.id != exclude_id)
        provider = query.first()
        return provider is not None

    def create_service_provider_with_data(self, provider_data: dict) -> AiServiceProvider:
        """
        Create a new AI service provider with custom data.
        
        Args:
            provider_data: Provider data dictionary containing all required fields
            
        Returns:
            AiServiceProvider: Created provider object
        """
        db_provider = AiServiceProvider(**provider_data)
        self.db.add(db_provider)
        self.db.commit()
        self.db.refresh(db_provider)
        return db_provider

    def get_all_service_providers_with_active_models(self) -> List[dict]:
        """
        Get all AI service providers with their active models using separate database queries.
        Returns processed data ready for API response.
        Models are sorted by release_date (newest first, then by model_name for null dates).
        Each model includes ai_model_type based on output_cost_per_million.
        
        Returns:
            List[dict]: List of provider dictionaries with active models and counts
        """
        from sqlalchemy import desc, asc
        
        # Step 1: Get all service providers
        providers = self.db.query(AiServiceProvider).filter(AiServiceProvider.is_active == True).all()
        
        # Step 2: Process each provider and find their related active AI models
        providers_data = []
        for provider in providers:
            # Convert provider to dictionary format
            provider_dict = provider.to_dict()
            
            # Step 3: Find active AI models for this provider, sorted by release_date
            active_models = self.db.query(AiModel).filter(
                and_(
                    AiModel.service_provider_id == provider.id,
                    AiModel.is_active == True
                )
            ).order_by(
                desc(AiModel.release_date),
                asc(AiModel.model_name)
            ).all()
            
            # Step 4: Format the active models data with ai_model_type
            models_data = []
            for model in active_models:
                model_dict = model.to_dict()
                
                # Calculate ai_model_type based on output_cost_per_million
                try:
                    output_cost = float(model.output_cost_per_million)
                    if output_cost > 5:
                        ai_model_type = "high"
                    elif output_cost >= 1:
                        ai_model_type = "medium"
                    else:
                        ai_model_type = "low"
                except (ValueError, TypeError):
                    ai_model_type = "low"
                
                model_dict["ai_model_type"] = ai_model_type
                models_data.append(
                    AiModelResponse(**model_dict)
                )
            
            # Step 5: Add active models data to provider
            provider_dict["active_models"] = models_data
            provider_dict["active_models_count"] = len(models_data)
            
            # Step 6: Add to results
            providers_data.append(provider_dict)
        
        return providers_data
