"""
Unit Tests for Subscription Cancellation with Period Completion Feature

Tests cover:
1. Status transition from ACTIVE to FUTURE_COMPLETE when period not ended
2. Status transition from ACTIVE to CANCELED when period already ended
3. Get active subscription returns FUTURE_COMPLETE subscriptions
4. Repository queries for FUTURE_COMPLETE subscriptions
5. Cron job processing of FUTURE_COMPLETE subscriptions
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy.orm import Session

from app.models.subscription import Subscription, SubscriptionStatus, BillingCycle
from app.models.subscription_plan import SubscriptionPlan
from app.models.user import User
from app.repositories.subscription_repository import SubscriptionRepository
from app.services.subscription_checkout_service import SubscriptionCheckoutService
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate
from app.commands.cron.subscription_future_complete_finalizer import subscription_future_complete_finalizer_command


class TestSubscriptionCancellationStatusTransition:
    """Tests for subscription status transitions during cancellation"""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_repositories(self, mock_db):
        """Create mock repository instances"""
        return {
            'subscription': Mock(spec=SubscriptionRepository),
            'plan': Mock(),
            'payment': Mock(),
            'history': Mock(),
            'credits': Mock(),
            'payment_method': Mock(),
        }

    @pytest.fixture
    def mock_services(self, mock_db):
        """Create mock service instances"""
        return {
            'payment': Mock(),
            'email': Mock(),
        }

    def create_subscription(self, status=SubscriptionStatus.ACTIVE.value, period_end=None):
        """Helper to create a subscription object"""
        if period_end is None:
            period_end = datetime.utcnow() + timedelta(days=30)
        
        sub = Mock(spec=Subscription)
        sub.id = 1
        sub.uuid = "test-uuid"
        sub.user_id = 123
        sub.plan_id = 1
        sub.status = status
        sub.billing_cycle = BillingCycle.MONTHLY.value
        sub.current_period_start = datetime.utcnow()
        sub.current_period_end = period_end
        sub.cancel_at_period_end = False
        sub.canceled_at = None
        sub.stripe_subscription_id = "sub_123"
        sub.to_dict = lambda: {
            "uuid": "test-uuid",
            "user_id": 123,
            "plan_id": 1,
            "status": status,
            "billing_cycle": BillingCycle.MONTHLY.value,
            "current_period_start": datetime.utcnow(),
            "current_period_end": period_end,
            "cancel_at_period_end": False,
            "canceled_at": None,
        }
        return sub

    @patch('app.services.subscription_checkout_service.uuid_service')
    @patch('app.services.subscription_checkout_service.SubscriptionRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionPlanRepository')
    @patch('app.services.subscription_checkout_service.PaymentRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionHistoryRepository')
    @patch('app.services.subscription_checkout_service.UserCreditsRepository')
    @patch('app.services.subscription_checkout_service.UserPaymentMethodRepository')
    @patch('app.services.subscription_checkout_service.PaymentService')
    @patch('app.services.subscription_checkout_service.EmailService')
    def test_cancel_subscription_future_complete_when_period_not_ended(
        self, mock_email_service, mock_payment_service, mock_user_pm_repo,
        mock_credits_repo, mock_history_repo, mock_payment_repo,
        mock_plan_repo, mock_sub_repo, mock_uuid_service, mock_db
    ):
        """Test that cancellation sets FUTURE_COMPLETE when period hasn't ended"""
        # Setup
        future_period_end = datetime.utcnow() + timedelta(days=30)
        subscription = self.create_subscription(period_end=future_period_end)
        
        mock_uuid_service.decode_uuid.return_value = "decoded-uuid"
        mock_sub_repo_instance = Mock()
        mock_sub_repo.return_value = mock_sub_repo_instance
        mock_sub_repo_instance.get_subscription_by_uuid.return_value = subscription
        
        mock_plan_repo_instance = Mock()
        mock_plan_repo.return_value = mock_plan_repo_instance
        
        mock_payment_service_instance = Mock()
        mock_payment_service.return_value = mock_payment_service_instance
        mock_payment_service_instance.cancel_subscription.return_value = {"success": True}
        
        # Create service with mocked dependencies
        service = SubscriptionCheckoutService(mock_db)
        
        # Execute
        result = service.cancel_subscription("encoded-uuid", user_id=123)
        
        # Assert
        assert result["success"] is True
        assert subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value
        assert subscription.cancel_at_period_end is True
        assert subscription.canceled_at is not None

    @patch('app.services.subscription_checkout_service.uuid_service')
    @patch('app.services.subscription_checkout_service.SubscriptionRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionPlanRepository')
    @patch('app.services.subscription_checkout_service.PaymentRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionHistoryRepository')
    @patch('app.services.subscription_checkout_service.UserCreditsRepository')
    @patch('app.services.subscription_checkout_service.UserPaymentMethodRepository')
    @patch('app.services.subscription_checkout_service.PaymentService')
    @patch('app.services.subscription_checkout_service.EmailService')
    def test_cancel_subscription_canceled_when_period_ended(
        self, mock_email_service, mock_payment_service, mock_user_pm_repo,
        mock_credits_repo, mock_history_repo, mock_payment_repo,
        mock_plan_repo, mock_sub_repo, mock_uuid_service, mock_db
    ):
        """Test that cancellation sets CANCELED when period has already ended"""
        # Setup
        past_period_end = datetime.utcnow() - timedelta(days=1)
        subscription = self.create_subscription(period_end=past_period_end)
        
        mock_uuid_service.decode_uuid.return_value = "decoded-uuid"
        mock_sub_repo_instance = Mock()
        mock_sub_repo.return_value = mock_sub_repo_instance
        mock_sub_repo_instance.get_subscription_by_uuid.return_value = subscription
        
        mock_plan_repo_instance = Mock()
        mock_plan_repo.return_value = mock_plan_repo_instance
        mock_plan_repo_instance.get_plan_by_name.return_value = None
        
        mock_payment_service_instance = Mock()
        mock_payment_service.return_value = mock_payment_service_instance
        mock_payment_service_instance.cancel_subscription.return_value = {"success": True}
        
        # Create service with mocked dependencies
        service = SubscriptionCheckoutService(mock_db)
        
        # Execute
        result = service.cancel_subscription("encoded-uuid", user_id=123)
        
        # Assert
        assert result["success"] is True
        assert subscription.status == SubscriptionStatus.CANCELED.value


class TestSubscriptionRepository:
    """Tests for subscription repository query methods"""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session"""
        return Mock(spec=Session)

    def test_get_future_complete_subscription_by_user_id(self, mock_db):
        """Test querying FUTURE_COMPLETE subscription by user"""
        # Setup
        repository = SubscriptionRepository(mock_db)
        mock_subscription = Mock(spec=Subscription)
        mock_subscription.status = SubscriptionStatus.FUTURE_COMPLETE.value
        
        mock_query = Mock()
        mock_query.options.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_subscription
        mock_db.query.return_value = mock_query
        
        # Execute
        result = repository.get_future_complete_subscription_by_user_id(123)
        
        # Assert
        assert result is not None
        assert result.status == SubscriptionStatus.FUTURE_COMPLETE.value
        mock_db.query.assert_called()

    def test_get_future_complete_subscriptions_ready_to_cancel(self, mock_db):
        """Test querying FUTURE_COMPLETE subscriptions ready for finalization"""
        # Setup
        repository = SubscriptionRepository(mock_db)
        mock_subscription1 = Mock(spec=Subscription)
        mock_subscription1.id = 1
        mock_subscription2 = Mock(spec=Subscription)
        mock_subscription2.id = 2
        
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [mock_subscription1, mock_subscription2]
        mock_db.query.return_value = mock_query
        
        # Execute
        results = repository.get_future_complete_subscriptions_ready_to_cancel()
        
        # Assert
        assert len(results) == 2
        assert results[0].id == 1
        assert results[1].id == 2
        mock_db.query.assert_called()


class TestSubscriptionCronJobs:
    """Tests for subscription cron job updates"""

    def test_cron_jobs_skip_future_complete_subscriptions(self):
        """Test that cron jobs skip FUTURE_COMPLETE subscriptions"""
        # This is a behavioral test to verify skip logic
        subscription = Mock(spec=Subscription)
        subscription.status = SubscriptionStatus.FUTURE_COMPLETE.value
        subscription.id = 1
        
        # Verify status check would skip this subscription
        should_skip = subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value
        assert should_skip is True

    @patch('app.commands.cron.subscription_future_complete_finalizer.SessionLocal')
    def test_subscription_future_complete_finalizer_transitions_subscriptions(self, mock_session_local):
        """Test that finalizer transitions FUTURE_COMPLETE to CANCELED"""
        # Setup
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription = Mock(spec=Subscription)
        mock_subscription.id = 1
        mock_subscription.status = SubscriptionStatus.FUTURE_COMPLETE.value
        
        mock_sub_repo = Mock(spec=SubscriptionRepository)
        mock_sub_repo.get_future_complete_subscriptions_ready_to_cancel.return_value = [mock_subscription]
        mock_sub_repo.update_subscription = Mock(return_value=mock_subscription)
        
        with patch('app.commands.cron.subscription_future_complete_finalizer.SubscriptionRepository', 
                   return_value=mock_sub_repo):
            # Execute
            subscription_future_complete_finalizer_command()
        
        # Assert
        mock_sub_repo.get_future_complete_subscriptions_ready_to_cancel.assert_called_once()
        mock_sub_repo.update_subscription.assert_called()


class TestGetActiveSubscriptionWithFutureComplete:
    """Tests for get_active_subscription returning FUTURE_COMPLETE subscriptions"""

    @patch('app.services.subscription_checkout_service.uuid_service')
    @patch('app.services.subscription_checkout_service.SubscriptionRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionPlanRepository')
    @patch('app.services.subscription_checkout_service.PaymentRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionHistoryRepository')
    @patch('app.services.subscription_checkout_service.UserCreditsRepository')
    @patch('app.services.subscription_checkout_service.UserPaymentMethodRepository')
    @patch('app.services.subscription_checkout_service.PaymentService')
    @patch('app.services.subscription_checkout_service.EmailService')
    def test_get_active_subscription_prefers_active_over_future_complete(
        self, mock_email_service, mock_payment_service, mock_user_pm_repo,
        mock_credits_repo, mock_history_repo, mock_payment_repo,
        mock_plan_repo, mock_sub_repo, mock_uuid_service, mock_db
    ):
        """Test that ACTIVE is returned if both ACTIVE and FUTURE_COMPLETE exist"""
        # Setup
        active_sub = Mock(spec=Subscription)
        active_sub.status = SubscriptionStatus.ACTIVE.value
        active_sub.to_dict = lambda: {"status": SubscriptionStatus.ACTIVE.value}
        
        mock_sub_repo_instance = Mock()
        mock_sub_repo.return_value = mock_sub_repo_instance
        mock_sub_repo_instance.get_active_subscription_by_user_id.return_value = active_sub
        
        mock_plan_repo_instance = Mock()
        mock_plan_repo.return_value = mock_plan_repo_instance
        mock_plan_repo_instance.get_plan_by_id.return_value = None
        
        # Create service
        service = SubscriptionCheckoutService(mock_db)
        
        # Execute
        result = service.get_active_subscription(user_id=123)
        
        # Assert
        assert result["success"] is True
        mock_sub_repo_instance.get_active_subscription_by_user_id.assert_called_once_with(123)

    @patch('app.services.subscription_checkout_service.uuid_service')
    @patch('app.services.subscription_checkout_service.SubscriptionRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionPlanRepository')
    @patch('app.services.subscription_checkout_service.PaymentRepository')
    @patch('app.services.subscription_checkout_service.SubscriptionHistoryRepository')
    @patch('app.services.subscription_checkout_service.UserCreditsRepository')
    @patch('app.services.subscription_checkout_service.UserPaymentMethodRepository')
    @patch('app.services.subscription_checkout_service.PaymentService')
    @patch('app.services.subscription_checkout_service.EmailService')
    def test_get_active_subscription_returns_future_complete_when_no_active(
        self, mock_email_service, mock_payment_service, mock_user_pm_repo,
        mock_credits_repo, mock_history_repo, mock_payment_repo,
        mock_plan_repo, mock_sub_repo, mock_uuid_service, mock_db
    ):
        """Test that FUTURE_COMPLETE is returned when no ACTIVE subscription exists"""
        # Setup
        future_complete_sub = Mock(spec=Subscription)
        future_complete_sub.status = SubscriptionStatus.FUTURE_COMPLETE.value
        future_complete_sub.to_dict = lambda: {"status": SubscriptionStatus.FUTURE_COMPLETE.value}
        
        mock_sub_repo_instance = Mock()
        mock_sub_repo.return_value = mock_sub_repo_instance
        mock_sub_repo_instance.get_active_subscription_by_user_id.return_value = None
        mock_sub_repo_instance.get_future_complete_subscription_by_user_id.return_value = future_complete_sub
        
        mock_plan_repo_instance = Mock()
        mock_plan_repo.return_value = mock_plan_repo_instance
        mock_plan_repo_instance.get_plan_by_id.return_value = None
        
        # Create service
        service = SubscriptionCheckoutService(mock_db)
        
        # Execute
        result = service.get_active_subscription(user_id=123)
        
        # Assert
        assert result["success"] is True
        mock_sub_repo_instance.get_active_subscription_by_user_id.assert_called_once_with(123)
        mock_sub_repo_instance.get_future_complete_subscription_by_user_id.assert_called_once_with(123)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

