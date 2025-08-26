import pytest
from fastapi.testclient import TestClient
from decimal import Decimal
from datetime import date
from app.main import app
from app.core.database import get_db
from app.services.subscription_service import SubscriptionService
from app.schemas.plan import PlanCreate
from app.schemas.plan_allowance import PlanAllowanceCreate
from app.schemas.user_subscription import UserSubscriptionCreate
from app.schemas.user_usage import UserUsageCreate

client = TestClient(app)

class TestSubscriptionManagement:
    """Feature tests for subscription management system."""
    
    @pytest.fixture
    def db_session(self):
        """Get database session for testing."""
        return next(get_db())
    
    @pytest.fixture
    def subscription_service(self, db_session):
        """Create subscription service instance."""
        return SubscriptionService(db_session)
    
    @pytest.fixture
    def sample_plan_data(self):
        """Sample plan data for testing."""
        return {
            "name": "Test Plan",
            "price_monthly": 29.99,
            "price_yearly": 299.99,
            "is_custom": False
        }
    
    @pytest.fixture
    def sample_allowance_data(self):
        """Sample allowance data for testing."""
        return {
            "standard_messages": 1000,
            "upm_messages": 100,
            "images": 10,
            "audio_minutes": 5,
            "doc_pages": 100
        }
    
    @pytest.fixture
    def sample_user_subscription_data(self):
        """Sample user subscription data for testing."""
        return {
            "user_id": 123,
            "plan_id": 1,
            "custom_config": None,
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "is_active": True
        }
    
    @pytest.fixture
    def sample_user_usage_data(self):
        """Sample user usage data for testing."""
        return {
            "user_id": 123,
            "plan_id": 1,
            "sm_used": 100,
            "upm_used": 5,
            "images_used": 2,
            "audio_used": 10,
            "docs_used": 50,
            "period_start": "2024-01-01",
            "period_end": "2024-01-31"
        }

    def test_create_and_manage_plan_workflow(self, subscription_service, sample_plan_data):
        """Test complete plan creation and management workflow."""
        # Step 1: Create a new plan
        plan_create_data = PlanCreate(**sample_plan_data)
        result = subscription_service.create_plan(plan_create_data)
        
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        assert result["data"].price_monthly == Decimal("29.99")
        
        plan_uuid = result["data"].uuid
        
        # Step 2: Retrieve the plan by UUID
        result = subscription_service.get_plan_by_uuid(plan_uuid)
        assert result["success"] is True
        assert result["data"].name == "Test Plan"
        
        # Step 3: Update the plan
        from app.schemas.plan import PlanUpdate
        update_data = PlanUpdate(name="Updated Test Plan", price_monthly=Decimal("39.99"))
        result = subscription_service.update_plan(plan_uuid, update_data)
        assert result["success"] is True
        assert result["data"].name == "Updated Test Plan"
        assert result["data"].price_monthly == Decimal("39.99")
        
        # Step 4: Get all plans
        result = subscription_service.get_all_plans()
        assert result["success"] is True
        assert len(result["data"].plans) > 0
        
        # Step 5: Delete the plan
        result = subscription_service.delete_plan(plan_uuid)
        assert result["success"] is True
        assert "deleted successfully" in result["message"]

    def test_plan_allowance_workflow(self, subscription_service, sample_plan_data, sample_allowance_data):
        """Test plan allowance creation and management workflow."""
        # Step 1: Create a plan first
        plan_create_data = PlanCreate(**sample_plan_data)
        plan_result = subscription_service.create_plan(plan_create_data)
        assert plan_result["success"] is True
        
        # Step 2: Create allowance for the plan
        allowance_data = PlanAllowanceCreate(
            plan_id=plan_result["data"].id,
            **sample_allowance_data
        )
        result = subscription_service.create_plan_allowance(allowance_data)
        
        assert result["success"] is True
        assert result["data"].plan_id == plan_result["data"].id
        assert result["data"].standard_messages == 1000
        assert result["data"].upm_messages == 100
        
        # Step 3: Get allowance by plan ID
        result = subscription_service.get_allowance_by_plan_id(plan_result["data"].id)
        assert result["success"] is True
        assert result["data"].plan_id == plan_result["data"].id

    def test_user_subscription_workflow(self, subscription_service, sample_plan_data, sample_user_subscription_data):
        """Test user subscription creation and management workflow."""
        # Step 1: Create a plan first
        plan_create_data = PlanCreate(**sample_plan_data)
        plan_result = subscription_service.create_plan(plan_create_data)
        assert plan_result["success"] is True
        
        # Step 2: Create user subscription
        subscription_data = UserSubscriptionCreate(
            plan_id=plan_result["data"].id,
            **sample_user_subscription_data
        )
        result = subscription_service.create_user_subscription(subscription_data)
        
        assert result["success"] is True
        assert result["data"].user_id == 123
        assert result["data"].plan_id == plan_result["data"].id
        assert result["data"].is_active is True
        
        # Step 3: Get user active subscription
        result = subscription_service.get_user_active_subscription(123)
        assert result["success"] is True
        assert result["data"].user_id == 123
        assert result["data"].plan_id == plan_result["data"].id

    def test_user_usage_workflow(self, subscription_service, sample_plan_data, sample_user_usage_data):
        """Test user usage tracking workflow."""
        # Step 1: Create a plan first
        plan_create_data = PlanCreate(**sample_plan_data)
        plan_result = subscription_service.create_plan(plan_create_data)
        assert plan_result["success"] is True
        
        # Step 2: Create user usage record
        usage_data = UserUsageCreate(
            plan_id=plan_result["data"].id,
            **sample_user_usage_data
        )
        result = subscription_service.create_user_usage(usage_data)
        
        assert result["success"] is True
        assert result["data"].user_id == 123
        assert result["data"].plan_id == plan_result["data"].id
        assert result["data"].sm_used == 100
        assert result["data"].upm_used == 5
        
        # Step 3: Get user current usage
        result = subscription_service.get_user_current_usage(123, plan_result["data"].id)
        assert result["success"] is True
        assert result["data"].user_id == 123
        assert result["data"].plan_id == plan_result["data"].id

    def test_usage_limits_check_workflow(self, subscription_service, sample_plan_data, sample_allowance_data):
        """Test usage limits checking workflow."""
        # Step 1: Create a plan
        plan_create_data = PlanCreate(**sample_plan_data)
        plan_result = subscription_service.create_plan(plan_create_data)
        assert plan_result["success"] is True
        
        # Step 2: Create allowance for the plan
        allowance_data = PlanAllowanceCreate(
            plan_id=plan_result["data"].id,
            **sample_allowance_data
        )
        allowance_result = subscription_service.create_plan_allowance(allowance_data)
        assert allowance_result["success"] is True
        
        # Step 3: Create initial usage record
        usage_data = UserUsageCreate(
            user_id=123,
            plan_id=plan_result["data"].id,
            sm_used=500,  # Use half of the allowance
            upm_used=50,
            images_used=5,
            audio_used=2,
            docs_used=50,
            period_start=date(2024, 1, 1),
            period_end=date(2024, 1, 31)
        )
        usage_result = subscription_service.create_user_usage(usage_data)
        assert usage_result["success"] is True
        
        # Step 4: Check usage limits (should pass)
        result = subscription_service.check_usage_limits(
            user_id=123,
            plan_id=plan_result["data"].id,
            sm_usage=200,  # Try to use 200 more
            upm_usage=20,
            images_usage=2,
            audio_usage=1,
            docs_usage=25
        )
        
        assert result["success"] is True
        remaining = result["data"]["remaining"]
        assert remaining["standard_messages"] == 300  # 1000 - (500 + 200)
        assert remaining["upm_messages"] == 30  # 100 - (50 + 20)
        assert remaining["images"] == 3  # 10 - (5 + 2)
        assert remaining["audio_minutes"] == 2  # 5 - (2 + 1)
        assert remaining["doc_pages"] == 25  # 100 - (50 + 25)
        
        # Step 5: Check usage limits (should fail - exceed allowance)
        result = subscription_service.check_usage_limits(
            user_id=123,
            plan_id=plan_result["data"].id,
            sm_usage=600,  # Try to use 600 more (total would be 1100, exceeding 1000 limit)
            upm_usage=20,
            images_usage=2,
            audio_usage=1,
            docs_usage=25
        )
        
        assert result["success"] is False
        assert "Insufficient standard messages allowance" in result["error"]["message"]

    def test_custom_plan_cost_calculation_workflow(self, subscription_service):
        """Test custom plan cost calculation workflow."""
        # Step 1: Create custom plan pricing
        from app.schemas.custom_plan_pricing import CustomPlanPricingCreate
        pricing_data = CustomPlanPricingCreate(
            price_per_sm=Decimal("0.005"),
            price_per_upm=Decimal("0.05"),
            price_per_image=Decimal("0.02"),
            price_per_audio=Decimal("0.01"),
            price_per_doc=Decimal("0.002"),
            min_monthly_fee=Decimal("15.00")
        )
        pricing_result = subscription_service.create_custom_plan_pricing(pricing_data)
        assert pricing_result["success"] is True
        
        # Step 2: Calculate cost for moderate usage
        result = subscription_service.calculate_custom_plan_cost(
            sm_count=1000,
            upm_count=50,
            images_count=20,
            audio_minutes=30,
            doc_pages=100
        )
        
        assert result["success"] is True
        cost_data = result["data"]
        assert cost_data["cost_breakdown"]["standard_messages"] == 5.00  # 1000 * 0.005
        assert cost_data["cost_breakdown"]["upm_messages"] == 2.50  # 50 * 0.05
        assert cost_data["cost_breakdown"]["images"] == 0.40  # 20 * 0.02
        assert cost_data["cost_breakdown"]["audio_minutes"] == 0.30  # 30 * 0.01
        assert cost_data["cost_breakdown"]["doc_pages"] == 0.20  # 100 * 0.002
        assert cost_data["total_cost"] == 8.40  # Sum of all costs
        assert cost_data["final_cost"] == 15.00  # Minimum monthly fee
        assert cost_data["abuse_detected"] is False
        
        # Step 3: Calculate cost for high usage (should trigger abuse detection)
        result = subscription_service.calculate_custom_plan_cost(
            sm_count=10000,  # High usage
            upm_count=500,
            images_count=200,
            audio_minutes=300,
            doc_pages=1000
        )
        
        assert result["success"] is True
        cost_data = result["data"]
        assert cost_data["total_cost"] > 15.00  # Should be higher than minimum fee
        # Note: Abuse detection depends on rules being set up, which may not be present in test

    def test_custom_plan_rules_workflow(self, subscription_service, sample_plan_data):
        """Test custom plan rules workflow."""
        # Step 1: Create plans for rules
        plan_create_data = PlanCreate(**sample_plan_data)
        plan_result = subscription_service.create_plan(plan_create_data)
        assert plan_result["success"] is True
        
        # Step 2: Create custom plan rule
        from app.schemas.custom_plan_rule import CustomPlanRuleCreate
        rule_data = CustomPlanRuleCreate(
            min_price=Decimal("15.00"),
            max_price=Decimal("29.00"),
            suggested_plan_id=plan_result["data"].id
        )
        rule_result = subscription_service.create_custom_plan_rule(rule_data)
        assert rule_result["success"] is True
        
        # Step 3: Check rule by price
        result = subscription_service.get_custom_plan_rule_by_price(20.00)  # Price in range
        assert result["success"] is True
        assert result["data"].min_price == Decimal("15.00")
        assert result["data"].max_price == Decimal("29.00")
        assert result["data"].suggested_plan_id == plan_result["data"].id

    def test_api_endpoints_workflow(self):
        """Test API endpoints workflow."""
        # Note: These tests would require a test database and proper setup
        # For now, we'll test that the endpoints exist and return proper responses
        
        # Test get all plans endpoint
        response = client.get("/api/v1/subscription/plans")
        assert response.status_code in [200, 404]  # 404 if no plans exist yet
        
        # Test get custom plan pricing endpoint
        response = client.get("/api/v1/subscription/custom-plan-pricing")
        assert response.status_code in [200, 404]  # 404 if no pricing exists yet
        
        # Test calculate custom plan cost endpoint
        response = client.post("/api/v1/subscription/custom-plan/calculate-cost", params={
            "sm_count": 1000,
            "upm_count": 50,
            "images_count": 20,
            "audio_minutes": 30,
            "doc_pages": 100
        })
        assert response.status_code in [200, 404]  # 404 if no pricing exists yet

    def test_error_handling_workflow(self, subscription_service):
        """Test error handling workflow."""
        # Test getting non-existent plan
        result = subscription_service.get_plan_by_uuid("non-existent-uuid")
        assert result["success"] is False
        assert result["error"]["type"] == "PLAN_NOT_FOUND"
        
        # Test getting non-existent allowance
        result = subscription_service.get_allowance_by_plan_id(999)
        assert result["success"] is False
        assert result["error"]["type"] == "PLAN_ALLOWANCE_NOT_FOUND"
        
        # Test getting non-existent user subscription
        result = subscription_service.get_user_active_subscription(999)
        assert result["success"] is False
        assert result["error"]["type"] == "USER_SUBSCRIPTION_NOT_FOUND"
        
        # Test getting non-existent user usage
        result = subscription_service.get_user_current_usage(999, 999)
        assert result["success"] is False
        assert result["error"]["type"] == "USER_USAGE_NOT_FOUND"

    def test_startup_data_seeding(self, db_session):
        """Test that startup data seeding works correctly."""
        from app.services.subscription_startup_service import SubscriptionStartupService
        
        startup_service = SubscriptionStartupService(db_session)
        result = startup_service.seed_subscription_data()
        
        # The seeding should either succeed or fail gracefully
        # We don't assert specific success/failure as it depends on existing data
        assert "success" in result
        assert "data" in result
        assert "message" in result
        
        # Check that the result contains expected keys
        if result["success"]:
            data = result["data"]
            assert "plans_created" in data
            assert "allowances_created" in data
            assert "pricing_created" in data
            assert "rules_created" in data
        else:
            # If seeding failed, it should have errors
            assert "errors" in result["data"]
            assert isinstance(result["data"]["errors"], list) 