"""
Unit tests for startup commands
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from app.commands.startup.create_bot_user import create_bot_user_command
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


class TestRunStartupCommands:
    """Test cases for startup commands runner"""

    @patch('app.commands.startup.run_startup_commands.create_bot_user_command')
    def test_run_startup_commands_success(self, mock_bot_command):
        """Test successful execution of all startup commands"""
        
        # Execute command
        run_startup_commands()
        
        # Assertions
        mock_bot_command.assert_called_once()

    @patch('app.commands.startup.run_startup_commands.create_bot_user_command')
    def test_run_startup_commands_with_exception(self, mock_bot_command):
        """Test startup commands execution with exception in one command"""
        
        # Setup mock to raise exception
        mock_bot_command.side_effect = Exception("Bot user creation failed")
        
        # Execute command (should not raise exception)
        run_startup_commands()
        
        # Assertions
        mock_bot_command.assert_called_once() 