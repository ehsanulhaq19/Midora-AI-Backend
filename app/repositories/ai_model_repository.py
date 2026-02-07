from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from app.models.ai_model import AiModel
from app.models.ai_service_provider import AiServiceProvider
from typing import Optional, List, Dict, Any
from app.schemas.ai_model import AiModelCreate, AiModelUpdate


class AiModelRepository:
    """
    Repository class for AI model-related database operations.
    
    This repository handles all database interactions for AI model management,
    including CRUD operations and model-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiModelRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_model_by_id(self, model_id: int) -> Optional[AiModel]:
        """
        Get AI model by internal ID.
        
        Args:
            model_id: Model's internal ID
            
        Returns:
            Optional[AiModel]: Model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.id == model_id).first()

    def get_model_by_uuid(self, uuid: str) -> Optional[AiModel]:
        """
        Get AI model by UUID.
        
        Args:
            uuid: Model's UUID
            
        Returns:
            Optional[AiModel]: Model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.uuid == uuid).first()

    def get_model_by_name(self, model_name: str) -> Optional[AiModel]:
        """
        Get AI model by model name.
        
        Args:
            model_name: Model's name
            
        Returns:
            Optional[AiModel]: Model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.model_name == model_name).first()

    def get_model_by_api_name(self, api_model_name: str) -> Optional[AiModel]:
        """
        Get AI model by API model name.
        
        Args:
            api_model_name: Model's API name
            
        Returns:
            Optional[AiModel]: Model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.api_model_name == api_model_name).first()

    def get_models_by_provider(self, provider_name: str) -> List[AiModel]:
        """
        Get all AI models for a specific provider.
        
        Args:
            provider_name: Provider's name
            
        Returns:
            List[AiModel]: List of model objects for the provider
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.provider == provider_name).all()

    def get_models_by_service_provider_id(self, service_provider_id: int) -> List[AiModel]:
        """
        Get all AI models for a specific service provider ID.
        
        Args:
            service_provider_id: Service provider's internal ID
            
        Returns:
            List[AiModel]: List of model objects for the service provider
        """
        from sqlalchemy import desc
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(AiModel.service_provider_id == service_provider_id).order_by(desc(AiModel.created_at)).all()

    def get_active_models_by_service_provider_uuid(self, service_provider_uuid: str) -> List[AiModel]:
        """
        Get all active AI models for a specific service provider UUID.
        
        Args:
            service_provider_uuid: Service provider's UUID
            
        Returns:
            List[AiModel]: List of active model objects for the service provider
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(
            and_(
                AiModel.service_provider.has(uuid=service_provider_uuid),
                AiModel.is_active == True
            )
        ).all()

    def get_default_model_by_provider(self, provider_name: str) -> Optional[AiModel]:
        """
        Get default AI model for a specific provider.
        
        Args:
            provider_name: Provider's name
            
        Returns:
            Optional[AiModel]: Default model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(
            AiModel.provider == provider_name,
            AiModel.is_default_model == True
        ).first()

    def get_fallback_model_by_provider(self, provider_name: str) -> Optional[AiModel]:
        """
        Get fallback AI model for a specific provider.
        
        Args:
            provider_name: Provider's name
            
        Returns:
            Optional[AiModel]: Fallback model object if found, None otherwise
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).filter(
            AiModel.provider == provider_name,
            AiModel.is_fallback_model == True
        ).first()

    def get_all_models(self) -> List[AiModel]:
        """
        Get all AI models.
        
        Returns:
            List[AiModel]: List of all model objects
        """
        return self.db.query(AiModel).options(joinedload(AiModel.service_provider)).all()


    def create_model(self, model_data: AiModelCreate) -> AiModel:
        """
        Create a new AI model.
        
        Args:
            model_data: Model creation data
            
        Returns:
            AiModel: Created model object
        """
        from datetime import datetime
        
        release_date = None
        if model_data.release_date:
            try:
                release_date = datetime.strptime(model_data.release_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                release_date = None
        
        db_model = AiModel(
            model_name=model_data.model_name,
            input_cost_per_million=model_data.input_cost_per_million,
            output_cost_per_million=model_data.output_cost_per_million,
            provider=model_data.provider,
            api_model_name=model_data.api_model_name,
            image_path=model_data.image_path,
            is_fallback_model=model_data.is_fallback_model,
            is_default_model=model_data.is_default_model,
            release_date=release_date,
            service_provider_id=model_data.service_provider_id
        )
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def update_model(self, model_id: int, update_data: AiModelUpdate) -> Optional[AiModel]:
        """
        Update AI model with provided data.
        
        Args:
            model_id: Model's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[AiModel]: Updated model object if successful, None otherwise
        """
        from datetime import datetime
        
        model = self.get_model_by_id(model_id)
        if model:
            update_dict = update_data.dict(exclude_unset=True)
            
            if "release_date" in update_dict and update_dict["release_date"]:
                try:
                    update_dict["release_date"] = datetime.strptime(update_dict["release_date"], "%Y-%m-%d").date()
                except (ValueError, TypeError):
                    update_dict["release_date"] = None
            
            for field, value in update_dict.items():
                if hasattr(model, field):
                    setattr(model, field, value)
            self.db.commit()
            self.db.refresh(model)
            return model
        return None

    def delete_model(self, model_id: int) -> bool:
        """
        Delete AI model by ID.
        
        Args:
            model_id: Model's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        model = self.get_model_by_id(model_id)
        if model:
            self.db.delete(model)
            self.db.commit()
            return True
        return False

    def check_model_name_exists(self, model_name: str, exclude_id: Optional[int] = None) -> bool:
        """
        Check if model name already exists.
        
        Args:
            model_name: Model name to check
            exclude_id: Optional ID to exclude from check (for updates)
            
        Returns:
            bool: True if name exists, False otherwise
        """
        query = self.db.query(AiModel).filter(AiModel.model_name == model_name)
        if exclude_id:
            query = query.filter(AiModel.id != exclude_id)
        model = query.first()
        return model is not None

    def check_api_model_name_exists(self, api_model_name: str, exclude_id: Optional[int] = None) -> bool:
        """
        Check if API model name already exists.
        
        Args:
            api_model_name: API model name to check
            exclude_id: Optional ID to exclude from check (for updates)
            
        Returns:
            bool: True if name exists, False otherwise
        """
        query = self.db.query(AiModel).filter(AiModel.api_model_name == api_model_name)
        if exclude_id:
            query = query.filter(AiModel.id != exclude_id)
        model = query.first()
        return model is not None

    def get_provider_default_and_fallback_models(self) -> Dict[str, Dict[str, Optional[AiModel]]]:
        """
        Get default and fallback models for all providers.
        
        Returns:
            Dict[str, Dict[str, Optional[AiModel]]]: Dictionary with provider names as keys and 
            dictionaries containing 'default' and 'fallback' model objects as values
        """
        providers = self.db.query(AiModel.provider).distinct().all()
        result = {}
        
        for (provider,) in providers:
            default_model = self.get_default_model_by_provider(provider)
            fallback_model = self.get_fallback_model_by_provider(provider)
            
            result[provider] = {
                'default': default_model,
                'fallback': fallback_model
            }
        
        return result

    def create_model_with_data(self, model_data: dict) -> AiModel:
        """
        Create a new AI model with custom data.
        
        Args:
            model_data: Model data dictionary containing all required fields
            
        Returns:
            AiModel: Created model object
        """
        db_model = AiModel(**model_data)
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get_active_models_by_provider(self, provider_name: str) -> List[AiModel]:
        """
        Get all active models for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            List of active AI models for the provider
        """
        return self.db.query(AiModel).filter(
            AiModel.provider == provider_name,
            AiModel.is_active == True
        ).all()
