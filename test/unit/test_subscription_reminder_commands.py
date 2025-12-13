"""
Unit tests for subscription reminder commands
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from app.commands.cron.subscription_payment_reminders import subscription_payment_reminders_command
from app.commands.cron.subscription_overdue_reminders import subscription_overdue_reminders_command
from app.models.subscription import Subscription, SubscriptionStatus, BillingCycle
from app.models.subscription_plan import SubscriptionPlan


class TestSubscriptionPaymentReminders:
    """Test cases for subscription payment reminder command"""

    @patch('app.commands.cron.subscription_payment_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_payment_reminders.UserRepository')
    @patch('app.commands.cron.subscription_payment_reminders.EmailService')
    def test_payment_reminder_skipped_for_free_monthly_plan(self, mock_email_service_class, mock_user_repo_class, 
                                                              mock_plan_repo_class, mock_sub_repo_class, mock_session_local):
        """Test that payment reminders are skipped for free monthly plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.MONTHLY
        subscription.current_period_end = datetime.utcnow() + timedelta(days=7)
        subscription.current_period_start = datetime.utcnow()
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Plan"
        plan.monthly_price = 0.0
        plan.annual_price = 0.0
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_subscriptions_expiring_in_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_payment_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_payment_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_payment_reminders.UserRepository')
    @patch('app.commands.cron.subscription_payment_reminders.EmailService')
    def test_payment_reminder_skipped_for_free_annual_plan(self, mock_email_service_class, mock_user_repo_class, 
                                                             mock_plan_repo_class, mock_sub_repo_class, mock_session_local):
        """Test that payment reminders are skipped for free annual plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.ANNUAL
        subscription.current_period_end = datetime.utcnow() + timedelta(days=7)
        subscription.current_period_start = datetime.utcnow()
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Plan"
        plan.monthly_price = 0.0
        plan.annual_price = 0.0
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_subscriptions_expiring_in_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_payment_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_payment_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_payment_reminders.UserRepository')
    @patch('app.commands.cron.subscription_payment_reminders.EmailService')
    @patch('app.commands.cron.subscription_payment_reminders.get_subscription_email_template')
    def test_payment_reminder_sent_for_paid_monthly_plan(self, mock_get_template, mock_email_service_class, 
                                                           mock_user_repo_class, mock_plan_repo_class, 
                                                           mock_sub_repo_class, mock_session_local):
        """Test that payment reminders are sent for paid monthly plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service.send_email.return_value = True
        mock_email_service_class.return_value = mock_email_service
        
        mock_get_template.return_value = "<html>Email content</html>"
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.MONTHLY
        subscription.current_period_end = datetime.utcnow() + timedelta(days=7)
        subscription.current_period_start = datetime.utcnow()
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Pro Plan"
        plan.monthly_price = 29.99
        plan.annual_price = 299.99
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_subscriptions_expiring_in_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_payment_reminders_command()
        
        mock_email_service.send_email.assert_called_once()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_payment_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_payment_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_payment_reminders.UserRepository')
    @patch('app.commands.cron.subscription_payment_reminders.EmailService')
    def test_payment_reminder_skipped_when_monthly_price_zero_but_annual_not(self, mock_email_service_class, 
                                                                               mock_user_repo_class, 
                                                                               mock_plan_repo_class, 
                                                                               mock_sub_repo_class, mock_session_local):
        """Test that payment reminders are skipped for monthly subscription when monthly price is 0 even if annual is not"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.MONTHLY
        subscription.current_period_end = datetime.utcnow() + timedelta(days=7)
        subscription.current_period_start = datetime.utcnow()
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Monthly Plan"
        plan.monthly_price = 0.0
        plan.annual_price = 99.99
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_subscriptions_expiring_in_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_payment_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()


class TestSubscriptionOverdueReminders:
    """Test cases for subscription overdue reminder command"""

    @patch('app.commands.cron.subscription_overdue_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.UserRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.EmailService')
    def test_overdue_reminder_skipped_for_free_monthly_plan(self, mock_email_service_class, mock_user_repo_class, 
                                                              mock_plan_repo_class, mock_sub_repo_class, mock_session_local):
        """Test that overdue reminders are skipped for free monthly plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.MONTHLY
        subscription.current_period_end = datetime.utcnow() - timedelta(days=7)
        subscription.current_period_start = datetime.utcnow() - timedelta(days=37)
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Plan"
        plan.monthly_price = 0.0
        plan.annual_price = 0.0
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_past_due_subscriptions_overdue_by_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_overdue_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_overdue_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.UserRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.EmailService')
    def test_overdue_reminder_skipped_for_free_annual_plan(self, mock_email_service_class, mock_user_repo_class, 
                                                             mock_plan_repo_class, mock_sub_repo_class, mock_session_local):
        """Test that overdue reminders are skipped for free annual plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.ANNUAL
        subscription.current_period_end = datetime.utcnow() - timedelta(days=7)
        subscription.current_period_start = datetime.utcnow() - timedelta(days=377)
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Plan"
        plan.monthly_price = 0.0
        plan.annual_price = 0.0
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_past_due_subscriptions_overdue_by_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_overdue_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_overdue_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.UserRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.EmailService')
    @patch('app.commands.cron.subscription_overdue_reminders.get_subscription_email_template')
    def test_overdue_reminder_sent_for_paid_plan(self, mock_get_template, mock_email_service_class, 
                                                   mock_user_repo_class, mock_plan_repo_class, 
                                                   mock_sub_repo_class, mock_session_local):
        """Test that overdue reminders are sent for paid plan subscriptions"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service.send_email.return_value = True
        mock_email_service_class.return_value = mock_email_service
        
        mock_get_template.return_value = "<html>Email content</html>"
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.MONTHLY
        subscription.current_period_end = datetime.utcnow() - timedelta(days=7)
        subscription.current_period_start = datetime.utcnow() - timedelta(days=37)
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Pro Plan"
        plan.monthly_price = 29.99
        plan.annual_price = 299.99
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_past_due_subscriptions_overdue_by_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_overdue_reminders_command()
        
        mock_email_service.send_email.assert_called_once()
        mock_db.close.assert_called_once()

    @patch('app.commands.cron.subscription_overdue_reminders.SessionLocal')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.SubscriptionPlanRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.UserRepository')
    @patch('app.commands.cron.subscription_overdue_reminders.EmailService')
    def test_overdue_reminder_skipped_when_annual_price_zero_but_monthly_not(self, mock_email_service_class, 
                                                                                mock_user_repo_class, 
                                                                                mock_plan_repo_class, 
                                                                                mock_sub_repo_class, mock_session_local):
        """Test that overdue reminders are skipped for annual subscription when annual price is 0 even if monthly is not"""
        
        mock_db = Mock()
        mock_session_local.return_value = mock_db
        
        mock_subscription_repo = Mock()
        mock_sub_repo_class.return_value = mock_subscription_repo
        
        mock_plan_repo = Mock()
        mock_plan_repo_class.return_value = mock_plan_repo
        
        mock_user_repo = Mock()
        mock_user_repo_class.return_value = mock_user_repo
        
        mock_email_service = Mock()
        mock_email_service_class.return_value = mock_email_service
        
        subscription = Mock(spec=Subscription)
        subscription.id = 1
        subscription.user_id = 1
        subscription.plan_id = 1
        subscription.billing_cycle = BillingCycle.ANNUAL
        subscription.current_period_end = datetime.utcnow() - timedelta(days=7)
        subscription.current_period_start = datetime.utcnow() - timedelta(days=377)
        
        plan = Mock(spec=SubscriptionPlan)
        plan.id = 1
        plan.name = "Free Annual Plan"
        plan.monthly_price = 9.99
        plan.annual_price = 0.0
        
        user = Mock()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        
        mock_subscription_repo.get_past_due_subscriptions_overdue_by_days.return_value = [subscription]
        mock_plan_repo.get_plan_by_id.return_value = plan
        mock_user_repo.get_user_by_id.return_value = user
        
        subscription_overdue_reminders_command()
        
        mock_email_service.send_email.assert_not_called()
        mock_db.close.assert_called_once()

