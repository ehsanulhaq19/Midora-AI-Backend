import pytest
from unittest.mock import Mock, patch
from decimal import Decimal
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate, PlanUpdate
from app.constants.error_types import ERROR_PLAN_NOT_FOUND, ERROR_PLAN_ALREADY_EXISTS

class TestPlanService:
    """Test cases for PlanService class."""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock()
    
    @pytest.fixture
    def plan_service(self, mock_db):
        """Create a PlanService instance with mocked dependencies."""
        return PlanService(mock_db)
    
    @pytest.fixture
    def sample_plan_data(self):
        """Sample plan creation data."""
        return PlanCreate(
            name="Test Plan",
            price_monthly=Decimal("29.99"),
            price_yearly=Decimal("299.99"),
            is_custom=False
        )
    
    @pytest.fixture
    def sample_plan(self):
        """Sample plan object."""
        plan = Mock()
        plan.id = 1
        plan.name = "Test Plan"
        plan.price_monthly = Decimal("29.99")
        plan.price_yearly = Decimal("299.99")
        plan.is_custom = False
        plan.uuid = "test-uuid-123"
        plan.to_dict.return_value = {
            "id": 1,
            "uuid": "test-uuid-123",
            "encoded_uuid": "encoded-test-uuid-123",
            "name": "Test Plan",
            "price_monthly": 29.99,
            "price_yearly": 299.99,
            "is_custom": False,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        return plan

    def test_create_plan_success(self, plan_service, sample_plan_data, sample_plan):
        """Test successful plan creation."""
        # Mock repository methods
        plan_service.plan_repo.plan_exists.return_value = False
        plan_service.plan_repo.create_plan.return_value = sample_plan
        
        # Execute
        result = plan_service.create_plan(sample_plan_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan 'Test Plan' created successfully"
        plan_service.plan_repo.plan_exists.assert_called_once_with("Test Plan")
        plan_service.plan_repo.create_plan.assert_called_once_with(sample_plan_data)

    def test_create_plan_already_exists(self, plan_service, sample_plan_data):
        """Test plan creation when plan already exists."""
        # Mock repository methods
        plan_service.plan_repo.plan_exists.return_value = True
        
        # Execute
        result = plan_service.create_plan(sample_plan_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_ALREADY_EXISTS
        assert "already exists" in result["error"]["message"]
        plan_service.plan_repo.plan_exists.assert_called_once_with("Test Plan")
        plan_service.plan_repo.create_plan.assert_not_called()

    def test_get_plan_by_uuid_success(self, plan_service, sample_plan):
        """Test successful plan retrieval by UUID."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        
        # Execute
        result = plan_service.get_plan_by_uuid("encoded-test-uuid-123")
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan retrieved successfully"
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")

    def test_get_plan_by_uuid_not_found(self, plan_service):
        """Test plan retrieval when plan not found."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = None
        
        # Execute
        result = plan_service.get_plan_by_uuid("invalid-uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")

    def test_get_all_plans_success(self, plan_service, sample_plan):
        """Test successful retrieval of all plans."""
        # Mock repository methods
        plan_service.plan_repo.get_all_plans.return_value = [sample_plan]
        
        # Execute
        result = plan_service.get_all_plans(skip=0, limit=10)
        
        # Assert
        assert result["success"] is True
        assert len(result["data"].plans) == 1
        assert result["data"].plans[0].name == "Test Plan"
        assert result["data"].total == 1
        assert result["message"] == "Plans retrieved successfully"
        plan_service.plan_repo.get_all_plans.assert_called_once_with(0, 10)

    def test_update_plan_success(self, plan_service, sample_plan):
        """Test successful plan update."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        plan_service.plan_repo.plan_exists.return_value = False
        plan_service.plan_repo.update_plan.return_value = sample_plan
        
        update_data = PlanUpdate(name="Updated Plan")
        
        # Execute
        result = plan_service.update_plan("encoded-test-uuid-123", update_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan 'Test Plan' updated successfully"
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")
        plan_service.plan_repo.update_plan.assert_called_once_with(1, update_data)

    def test_update_plan_not_found(self, plan_service):
        """Test plan update when plan not found."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = None
        
        update_data = PlanUpdate(name="Updated Plan")
        
        # Execute
        result = plan_service.update_plan("invalid-uuid", update_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")
        plan_service.plan_repo.update_plan.assert_not_called()

    def test_delete_plan_success(self, plan_service, sample_plan):
        """Test successful plan deletion."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        plan_service.plan_repo.delete_plan.return_value = True
        
        # Execute
        result = plan_service.delete_plan("encoded-test-uuid-123")
        
        # Assert
        assert result["success"] is True
        assert result["message"] == "Plan 'Test Plan' deleted successfully"
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")
        plan_service.plan_repo.delete_plan.assert_called_once_with(1)

    def test_delete_plan_not_found(self, plan_service):
        """Test plan deletion when plan not found."""
        # Mock repository methods
        plan_service.plan_repo.get_plan_by_uuid.return_value = None
        
        # Execute
        result = plan_service.delete_plan("invalid-uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        plan_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")
        plan_service.plan_repo.delete_plan.assert_not_called() 