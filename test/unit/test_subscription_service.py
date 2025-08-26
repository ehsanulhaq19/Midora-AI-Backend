import pytest
from unittest.mock import Mock, patch
from decimal import Decimal
from datetime import date
from app.services.subscription_service import SubscriptionService
from app.schemas.plan import PlanCreate, PlanUpdate
from app.schemas.plan_allowance import PlanAllowanceCreate
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate
from app.schemas.custom_plan_rule import CustomPlanRuleCreate
from app.schemas.user_subscription import UserSubscriptionCreate
from app.schemas.user_usage import UserUsageCreate
from app.constants.error_types import (
    ERROR_PLAN_NOT_FOUND, ERROR_PLAN_ALREADY_EXISTS, ERROR_PLAN_ALLOWANCE_NOT_FOUND,
    ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND, ERROR_CUSTOM_PLAN_RULE_NOT_FOUND,
    ERROR_USER_SUBSCRIPTION_NOT_FOUND, ERROR_USER_USAGE_NOT_FOUND,
    ERROR_INSUFFICIENT_ALLOWANCE
)

class TestSubscriptionService:
    """Test cases for SubscriptionService class."""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock()
    
    @pytest.fixture
    def subscription_service(self, mock_db):
        """Create a SubscriptionService instance with mocked dependencies."""
        return SubscriptionService(mock_db)
    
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

    def test_create_plan_success(self, subscription_service, sample_plan_data, sample_plan):
        """Test successful plan creation."""
        # Mock repository methods
        subscription_service.plan_repo.plan_exists.return_value = False
        subscription_service.plan_repo.create_plan.return_value = sample_plan
        
        # Execute
        result = subscription_service.create_plan(sample_plan_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan 'Test Plan' created successfully"
        subscription_service.plan_repo.plan_exists.assert_called_once_with("Test Plan")
        subscription_service.plan_repo.create_plan.assert_called_once_with(sample_plan_data)

    def test_create_plan_already_exists(self, subscription_service, sample_plan_data):
        """Test plan creation when plan already exists."""
        # Mock repository methods
        subscription_service.plan_repo.plan_exists.return_value = True
        
        # Execute
        result = subscription_service.create_plan(sample_plan_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_ALREADY_EXISTS
        assert "already exists" in result["error"]["message"]
        subscription_service.plan_repo.plan_exists.assert_called_once_with("Test Plan")
        subscription_service.plan_repo.create_plan.assert_not_called()

    def test_get_plan_by_uuid_success(self, subscription_service, sample_plan):
        """Test successful plan retrieval by UUID."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        
        # Execute
        result = subscription_service.get_plan_by_uuid("encoded-test-uuid-123")
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan retrieved successfully"
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")

    def test_get_plan_by_uuid_not_found(self, subscription_service):
        """Test plan retrieval when plan not found."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = None
        
        # Execute
        result = subscription_service.get_plan_by_uuid("invalid-uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")

    def test_get_all_plans_success(self, subscription_service, sample_plan):
        """Test successful retrieval of all plans."""
        # Mock repository methods
        subscription_service.plan_repo.get_all_plans.return_value = [sample_plan]
        
        # Execute
        result = subscription_service.get_all_plans(skip=0, limit=10)
        
        # Assert
        assert result["success"] is True
        assert len(result["data"].plans) == 1
        assert result["data"].plans[0].name == "Test Plan"
        assert result["data"].total == 1
        assert result["message"] == "Plans retrieved successfully"
        subscription_service.plan_repo.get_all_plans.assert_called_once_with(0, 10)

    def test_update_plan_success(self, subscription_service, sample_plan):
        """Test successful plan update."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        subscription_service.plan_repo.plan_exists.return_value = False
        subscription_service.plan_repo.update_plan.return_value = sample_plan
        
        update_data = PlanUpdate(name="Updated Plan")
        
        # Execute
        result = subscription_service.update_plan("encoded-test-uuid-123", update_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["message"] == "Plan 'Test Plan' updated successfully"
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")
        subscription_service.plan_repo.update_plan.assert_called_once_with(1, update_data)

    def test_update_plan_not_found(self, subscription_service):
        """Test plan update when plan not found."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = None
        
        update_data = PlanUpdate(name="Updated Plan")
        
        # Execute
        result = subscription_service.update_plan("invalid-uuid", update_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")
        subscription_service.plan_repo.update_plan.assert_not_called()

    def test_delete_plan_success(self, subscription_service, sample_plan):
        """Test successful plan deletion."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = sample_plan
        subscription_service.plan_repo.delete_plan.return_value = True
        
        # Execute
        result = subscription_service.delete_plan("encoded-test-uuid-123")
        
        # Assert
        assert result["success"] is True
        assert result["message"] == "Plan 'Test Plan' deleted successfully"
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("encoded-test-uuid-123")
        subscription_service.plan_repo.delete_plan.assert_called_once_with(1)

    def test_delete_plan_not_found(self, subscription_service):
        """Test plan deletion when plan not found."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_uuid.return_value = None
        
        # Execute
        result = subscription_service.delete_plan("invalid-uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        subscription_service.plan_repo.get_plan_by_uuid.assert_called_once_with("invalid-uuid")
        subscription_service.plan_repo.delete_plan.assert_not_called()

    def test_create_plan_allowance_success(self, subscription_service, sample_plan):
        """Test successful plan allowance creation."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_id.return_value = sample_plan
        subscription_service.allowance_repo.allowance_exists_for_plan.return_value = False
        
        allowance_data = PlanAllowanceCreate(
            plan_id=1,
            standard_messages=1000,
            upm_messages=100,
            images=10,
            audio_minutes=5,
            doc_pages=100
        )
        
        mock_allowance = Mock()
        mock_allowance.plan_id = 1
        mock_allowance.to_dict.return_value = {
            "id": 1,
            "uuid": "allowance-uuid-123",
            "encoded_uuid": "encoded-allowance-uuid-123",
            "plan_id": 1,
            "standard_messages": 1000,
            "upm_messages": 100,
            "images": 10,
            "audio_minutes": 5,
            "doc_pages": 100,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        
        subscription_service.allowance_repo.create_plan_allowance.return_value = mock_allowance
        
        # Execute
        result = subscription_service.create_plan_allowance(allowance_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].plan_id == 1
        assert result["message"] == "Allowance created for plan ID 1"
        subscription_service.plan_repo.get_plan_by_id.assert_called_once_with(1)
        subscription_service.allowance_repo.create_plan_allowance.assert_called_once_with(allowance_data)

    def test_create_plan_allowance_plan_not_found(self, subscription_service):
        """Test plan allowance creation when plan not found."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_id.return_value = None
        
        allowance_data = PlanAllowanceCreate(
            plan_id=999,
            standard_messages=1000,
            upm_messages=100,
            images=10,
            audio_minutes=5,
            doc_pages=100
        )
        
        # Execute
        result = subscription_service.create_plan_allowance(allowance_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        subscription_service.plan_repo.get_plan_by_id.assert_called_once_with(999)
        subscription_service.allowance_repo.create_plan_allowance.assert_not_called()

    def test_check_usage_limits_success(self, subscription_service):
        """Test successful usage limits check."""
        # Mock current usage
        mock_current_usage = Mock()
        mock_current_usage.sm_used = 1000
        mock_current_usage.upm_used = 50
        mock_current_usage.images_used = 10
        mock_current_usage.audio_used = 20
        mock_current_usage.docs_used = 100
        mock_current_usage.to_dict.return_value = {
            "user_id": 123,
            "plan_id": 1,
            "sm_used": 1000,
            "upm_used": 50,
            "images_used": 10,
            "audio_used": 20,
            "docs_used": 100,
            "period_start": "2024-01-01",
            "period_end": "2024-01-31"
        }
        
        # Mock allowance
        mock_allowance = Mock()
        mock_allowance.standard_messages = 4000
        mock_allowance.upm_messages = 250
        mock_allowance.images = 50
        mock_allowance.audio_minutes = 30
        mock_allowance.doc_pages = 200
        mock_allowance.to_dict.return_value = {
            "plan_id": 1,
            "standard_messages": 4000,
            "upm_messages": 250,
            "images": 50,
            "audio_minutes": 30,
            "doc_pages": 200
        }
        
        # Mock repository methods
        subscription_service.usage_repo.get_current_usage_by_user_id.return_value = mock_current_usage
        subscription_service.allowance_repo.get_allowance_by_plan_id.return_value = mock_allowance
        
        # Execute
        result = subscription_service.check_usage_limits(
            user_id=123,
            plan_id=1,
            sm_usage=100,
            upm_usage=5,
            images_usage=2,
            audio_usage=5,
            docs_usage=25
        )
        
        # Assert
        assert result["success"] is True
        assert result["data"]["remaining"]["standard_messages"] == 2900  # 4000 - (1000 + 100)
        assert result["data"]["remaining"]["upm_messages"] == 195  # 250 - (50 + 5)
        assert result["data"]["remaining"]["images"] == 38  # 50 - (10 + 2)
        assert result["data"]["remaining"]["audio_minutes"] == 5  # 30 - (20 + 5)
        assert result["data"]["remaining"]["doc_pages"] == 75  # 200 - (100 + 25)
        assert result["message"] == "Usage limits check passed"

    def test_check_usage_limits_insufficient_allowance(self, subscription_service):
        """Test usage limits check when insufficient allowance."""
        # Mock current usage
        mock_current_usage = Mock()
        mock_current_usage.sm_used = 3900  # Almost at limit
        mock_current_usage.upm_used = 50
        mock_current_usage.images_used = 10
        mock_current_usage.audio_used = 20
        mock_current_usage.docs_used = 100
        
        # Mock allowance
        mock_allowance = Mock()
        mock_allowance.standard_messages = 4000
        mock_allowance.upm_messages = 250
        mock_allowance.images = 50
        mock_allowance.audio_minutes = 30
        mock_allowance.doc_pages = 200
        
        # Mock repository methods
        subscription_service.usage_repo.get_current_usage_by_user_id.return_value = mock_current_usage
        subscription_service.allowance_repo.get_allowance_by_plan_id.return_value = mock_allowance
        
        # Execute - try to use 200 more SM when only 100 remaining
        result = subscription_service.check_usage_limits(
            user_id=123,
            plan_id=1,
            sm_usage=200,  # This will exceed the limit
            upm_usage=5,
            images_usage=2,
            audio_usage=5,
            docs_usage=25
        )
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INSUFFICIENT_ALLOWANCE
        assert "Insufficient standard messages allowance" in result["error"]["message"]

    def test_calculate_custom_plan_cost_success(self, subscription_service, sample_plan):
        """Test successful custom plan cost calculation."""
        # Mock pricing
        mock_pricing = Mock()
        mock_pricing.price_per_sm = Decimal("0.005")
        mock_pricing.price_per_upm = Decimal("0.05")
        mock_pricing.price_per_image = Decimal("0.02")
        mock_pricing.price_per_audio = Decimal("0.01")
        mock_pricing.price_per_doc = Decimal("0.002")
        mock_pricing.min_monthly_fee = Decimal("15.00")
        mock_pricing.to_dict.return_value = {
            "price_per_sm": 0.005,
            "price_per_upm": 0.05,
            "price_per_image": 0.02,
            "price_per_audio": 0.01,
            "price_per_doc": 0.002,
            "min_monthly_fee": 15.00
        }
        
        # Mock repository methods
        subscription_service.pricing_repo.get_latest_pricing.return_value = mock_pricing
        subscription_service.rule_repo.get_rule_by_price_range.return_value = None  # No abuse detected
        
        # Execute
        result = subscription_service.calculate_custom_plan_cost(
            sm_count=1000,
            upm_count=50,
            images_count=20,
            audio_minutes=30,
            doc_pages=100
        )
        
        # Assert
        assert result["success"] is True
        cost_data = result["data"]
        assert cost_data["cost_breakdown"]["standard_messages"] == 5.00  # 1000 * 0.005
        assert cost_data["cost_breakdown"]["upm_messages"] == 2.50  # 50 * 0.05
        assert cost_data["cost_breakdown"]["images"] == 0.40  # 20 * 0.02
        assert cost_data["cost_breakdown"]["audio_minutes"] == 0.30  # 30 * 0.01
        assert cost_data["cost_breakdown"]["doc_pages"] == 0.20  # 100 * 0.002
        assert cost_data["total_cost"] == 8.40  # Sum of all costs
        assert cost_data["final_cost"] == 15.00  # Minimum monthly fee
        assert cost_data["min_monthly_fee"] == 15.00
        assert cost_data["abuse_detected"] is False
        assert result["message"] == "Custom plan cost calculated successfully"

    def test_calculate_custom_plan_cost_abuse_detected(self, subscription_service, sample_plan):
        """Test custom plan cost calculation with abuse detection."""
        # Mock pricing
        mock_pricing = Mock()
        mock_pricing.price_per_sm = Decimal("0.005")
        mock_pricing.price_per_upm = Decimal("0.05")
        mock_pricing.price_per_image = Decimal("0.02")
        mock_pricing.price_per_audio = Decimal("0.01")
        mock_pricing.price_per_doc = Decimal("0.002")
        mock_pricing.min_monthly_fee = Decimal("15.00")
        mock_pricing.to_dict.return_value = {
            "price_per_sm": 0.005,
            "price_per_upm": 0.05,
            "price_per_image": 0.02,
            "price_per_audio": 0.01,
            "price_per_doc": 0.002,
            "min_monthly_fee": 15.00
        }
        
        # Mock rule (abuse detected)
        mock_rule = Mock()
        mock_rule.suggested_plan_id = 1
        
        # Mock repository methods
        subscription_service.pricing_repo.get_latest_pricing.return_value = mock_pricing
        subscription_service.rule_repo.get_rule_by_price_range.return_value = mock_rule
        subscription_service.plan_repo.get_plan_by_id.return_value = sample_plan
        
        # Execute
        result = subscription_service.calculate_custom_plan_cost(
            sm_count=10000,  # High usage that triggers abuse detection
            upm_count=500,
            images_count=200,
            audio_minutes=300,
            doc_pages=1000
        )
        
        # Assert
        assert result["success"] is True
        cost_data = result["data"]
        assert cost_data["abuse_detected"] is True
        assert cost_data["suggested_plan"] is not None
        assert result["message"] == "Custom plan cost calculated successfully"

    def test_calculate_custom_plan_cost_pricing_not_found(self, subscription_service):
        """Test custom plan cost calculation when pricing not found."""
        # Mock repository methods
        subscription_service.pricing_repo.get_latest_pricing.return_value = None
        
        # Execute
        result = subscription_service.calculate_custom_plan_cost(
            sm_count=1000,
            upm_count=50,
            images_count=20,
            audio_minutes=30,
            doc_pages=100
        )
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND
        subscription_service.pricing_repo.get_latest_pricing.assert_called_once()

    def test_create_user_subscription_success(self, subscription_service, sample_plan):
        """Test successful user subscription creation."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_id.return_value = sample_plan
        
        subscription_data = UserSubscriptionCreate(
            user_id=123,
            plan_id=1,
            custom_config=None,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            is_active=True
        )
        
        mock_subscription = Mock()
        mock_subscription.user_id = 123
        mock_subscription.plan_id = 1
        mock_subscription.to_dict.return_value = {
            "user_id": 123,
            "plan_id": 1,
            "custom_config": None,
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "is_active": True
        }
        
        subscription_service.subscription_repo.create_user_subscription.return_value = mock_subscription
        
        # Execute
        result = subscription_service.create_user_subscription(subscription_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"].user_id == 123
        assert result["message"] == "Subscription created for user 123"
        subscription_service.plan_repo.get_plan_by_id.assert_called_once_with(1)
        subscription_service.subscription_repo.create_user_subscription.assert_called_once_with(subscription_data)

    def test_create_user_subscription_plan_not_found(self, subscription_service):
        """Test user subscription creation when plan not found."""
        # Mock repository methods
        subscription_service.plan_repo.get_plan_by_id.return_value = None
        
        subscription_data = UserSubscriptionCreate(
            user_id=123,
            plan_id=999,
            custom_config=None,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            is_active=True
        )
        
        # Execute
        result = subscription_service.create_user_subscription(subscription_data)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PLAN_NOT_FOUND
        subscription_service.plan_repo.get_plan_by_id.assert_called_once_with(999)
        subscription_service.subscription_repo.create_user_subscription.assert_not_called() 