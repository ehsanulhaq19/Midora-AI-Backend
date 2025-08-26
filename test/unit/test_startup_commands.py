"""
Unit tests for startup commands
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from app.commands.startup.create_bot_user import create_bot_user_command
from app.commands.startup.seed_subscription_data import seed_subscription_data_command, SubscriptionDataSeeder
from app.commands.startup.run_startup_commands import run_startup_commands


class TestCreateBotUserCommand:
    """Test cases for bot user creation command"""

    @patch('app.commands.startup.create_bot_user.SessionLocal')
    @patch('app.commands.startup.create_bot_user.BotUserService')
    def test_create_bot_user_command_success(self, mock_bot_service_class, mock_session_local):
        """Test successful bot user creation command execution"""
        
        # Setup mocks
        mock_db = Mock(spec=Session)
        mock_session_local.return_value = mock_db
        
        mock_bot_service = Mock()
        mock_bot_service_class.return_value = mock_bot_service
        mock_bot_service.create_bot_user_if_not_exists.return_value = {
            "success": True,
            "message": "Bot user created successfully"
        }
        
        # Execute command
        create_bot_user_command()
        
        # Assertions
        mock_session_local.assert_called_once()
        mock_bot_service_class.assert_called_once_with(mock_db)
        mock_bot_service.create_bot_user_if_not_exists.assert_called_once()
        mock_db.close.assert_called_once()

    @patch('app.commands.startup.create_bot_user.SessionLocal')
    @patch('app.commands.startup.create_bot_user.BotUserService')
    def test_create_bot_user_command_failure(self, mock_bot_service_class, mock_session_local):
        """Test bot user creation command execution with service failure"""
        
        # Setup mocks
        mock_db = Mock(spec=Session)
        mock_session_local.return_value = mock_db
        
        mock_bot_service = Mock()
        mock_bot_service_class.return_value = mock_bot_service
        mock_bot_service.create_bot_user_if_not_exists.return_value = {
            "success": False,
            "error": "Bot user creation failed"
        }
        
        # Execute command
        create_bot_user_command()
        
        # Assertions
        mock_session_local.assert_called_once()
        mock_bot_service_class.assert_called_once_with(mock_db)
        mock_bot_service.create_bot_user_if_not_exists.assert_called_once()
        mock_db.close.assert_called_once()

    @patch('app.commands.startup.create_bot_user.SessionLocal')
    def test_create_bot_user_command_exception(self, mock_session_local):
        """Test bot user creation command execution with exception"""
        
        # Setup mocks to raise exception
        mock_session_local.side_effect = Exception("Database connection failed")
        
        # Execute command (should not raise exception)
        create_bot_user_command()
        
        # Assertions
        mock_session_local.assert_called_once()


class TestSeedSubscriptionDataCommand:
    """Test cases for subscription data seeding command"""

    @patch('app.commands.startup.seed_subscription_data.SessionLocal')
    def test_seed_subscription_data_command_success(self, mock_session_local):
        """Test successful subscription data seeding command execution"""
        
        # Setup mocks
        mock_db = Mock(spec=Session)
        mock_session_local.return_value = mock_db
        
        with patch('app.commands.startup.seed_subscription_data.SubscriptionDataSeeder') as mock_seeder_class:
            mock_seeder = Mock()
            mock_seeder_class.return_value = mock_seeder
            mock_seeder.seed_subscription_data.return_value = {
                "success": True,
                "message": "Subscription data seeded successfully",
                "data": {
                    "plans_created": 5,
                    "allowances_created": 5,
                    "pricing_created": 1,
                    "rules_created": 3
                }
            }
            
            # Execute command
            seed_subscription_data_command()
            
            # Assertions
            mock_session_local.assert_called_once()
            mock_seeder_class.assert_called_once_with(mock_db)
            mock_seeder.seed_subscription_data.assert_called_once()
            mock_db.close.assert_called_once()

    @patch('app.commands.startup.seed_subscription_data.SessionLocal')
    def test_seed_subscription_data_command_failure(self, mock_session_local):
        """Test subscription data seeding command execution with seeder failure"""
        
        # Setup mocks
        mock_db = Mock(spec=Session)
        mock_session_local.return_value = mock_db
        
        with patch('app.commands.startup.seed_subscription_data.SubscriptionDataSeeder') as mock_seeder_class:
            mock_seeder = Mock()
            mock_seeder_class.return_value = mock_seeder
            mock_seeder.seed_subscription_data.return_value = {
                "success": False,
                "error": {"message": "Seeding failed"}
            }
            
            # Execute command
            seed_subscription_data_command()
            
            # Assertions
            mock_session_local.assert_called_once()
            mock_seeder_class.assert_called_once_with(mock_db)
            mock_seeder.seed_subscription_data.assert_called_once()
            mock_db.close.assert_called_once()

    @patch('app.commands.startup.seed_subscription_data.SessionLocal')
    def test_seed_subscription_data_command_exception(self, mock_session_local):
        """Test subscription data seeding command execution with exception"""
        
        # Setup mocks to raise exception
        mock_session_local.side_effect = Exception("Database connection failed")
        
        # Execute command (should not raise exception)
        seed_subscription_data_command()
        
        # Assertions
        mock_session_local.assert_called_once()


class TestSubscriptionDataSeeder:
    """Test cases for SubscriptionDataSeeder class"""

    def setup_method(self):
        """Setup method for each test"""
        self.mock_db = Mock(spec=Session)
        self.seeder = SubscriptionDataSeeder(self.mock_db)

    @patch('app.commands.startup.seed_subscription_data.PlanService')
    @patch('app.commands.startup.seed_subscription_data.PlanAllowanceService')
    @patch('app.commands.startup.seed_subscription_data.CustomPlanPricingService')
    @patch('app.commands.startup.seed_subscription_data.CustomPlanRuleService')
    def test_subscription_data_seeder_initialization(self, mock_rule_service, mock_pricing_service, 
                                                   mock_allowance_service, mock_plan_service):
        """Test SubscriptionDataSeeder initialization"""
        
        # Create seeder instance
        seeder = SubscriptionDataSeeder(self.mock_db)
        
        # Assertions
        assert seeder.db == self.mock_db
        mock_plan_service.assert_called_once_with(self.mock_db)
        mock_allowance_service.assert_called_once_with(self.mock_db)
        mock_pricing_service.assert_called_once_with(self.mock_db)
        mock_rule_service.assert_called_once_with(self.mock_db)

    def test_seed_subscription_data_success(self):
        """Test successful subscription data seeding"""
        
        # Setup mocks
        self.seeder._create_predefined_plans = Mock(return_value={
            "success": True,
            "data": {"plans_created": 5, "allowances_created": 5}
        })
        self.seeder._create_custom_plan_pricing = Mock(return_value={
            "success": True,
            "data": {"pricing_created": 1}
        })
        self.seeder._create_custom_plan_rules = Mock(return_value={
            "success": True,
            "data": {"rules_created": 3}
        })
        
        # Execute method
        result = self.seeder.seed_subscription_data()
        
        # Assertions
        assert result["success"] is True
        assert result["message"] == "Subscription data seeded successfully"
        assert result["data"]["plans_created"] == 5
        assert result["data"]["allowances_created"] == 5
        assert result["data"]["pricing_created"] == 1
        assert result["data"]["rules_created"] == 3

    def test_seed_subscription_data_with_errors(self):
        """Test subscription data seeding with errors"""
        
        # Setup mocks with errors
        self.seeder._create_predefined_plans = Mock(return_value={
            "success": False,
            "error": {"message": "Plans creation failed"}
        })
        self.seeder._create_custom_plan_pricing = Mock(return_value={
            "success": True,
            "data": {"pricing_created": 1}
        })
        self.seeder._create_custom_plan_rules = Mock(return_value={
            "success": True,
            "data": {"rules_created": 3}
        })
        
        # Execute method
        result = self.seeder.seed_subscription_data()
        
        # Assertions
        assert result["success"] is False
        assert "errors" in result["data"]
        assert len(result["data"]["errors"]) == 1
        assert "Plans creation failed" in result["data"]["errors"][0]

    def test_seed_subscription_data_exception(self):
        """Test subscription data seeding with exception"""
        
        # Setup mocks to raise exception
        self.seeder._create_predefined_plans = Mock(side_effect=Exception("Database error"))
        
        # Execute method
        result = self.seeder.seed_subscription_data()
        
        # Assertions
        assert result["success"] is False
        assert "error" in result
        assert "Failed to seed subscription data" in result["error"]["message"]


class TestRunStartupCommands:
    """Test cases for startup commands runner"""

    @patch('app.commands.startup.run_startup_commands.create_bot_user_command')
    @patch('app.commands.startup.run_startup_commands.seed_subscription_data_command')
    def test_run_startup_commands_success(self, mock_seed_command, mock_bot_command):
        """Test successful execution of all startup commands"""
        
        # Execute command
        run_startup_commands()
        
        # Assertions
        mock_bot_command.assert_called_once()
        mock_seed_command.assert_called_once()

    @patch('app.commands.startup.run_startup_commands.create_bot_user_command')
    @patch('app.commands.startup.run_startup_commands.seed_subscription_data_command')
    def test_run_startup_commands_with_exception(self, mock_seed_command, mock_bot_command):
        """Test startup commands execution with exception in one command"""
        
        # Setup mock to raise exception
        mock_bot_command.side_effect = Exception("Bot user creation failed")
        
        # Execute command (should not raise exception)
        run_startup_commands()
        
        # Assertions
        mock_bot_command.assert_called_once()
        mock_seed_command.assert_called_once() 