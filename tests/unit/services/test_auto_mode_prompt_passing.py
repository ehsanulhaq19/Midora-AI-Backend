"""
Unit tests for auto_mode parameter passing in AI services.

Tests verify that the auto_mode parameter is correctly passed through the
call chain from AIRoutingService to individual AI provider services and
ultimately to the get_markdown_response_format_prompt function.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, Any

from app.services.claude_service import ClaudeService
from app.services.openai_service import OpenAIService
from app.services.gemini_service import GeminiService
from app.services.deepseek_service import DeepSeekService
from app.services.ai_routing_service import AIRoutingService


class TestClaudeServiceAutoMode:
    """Test suite for Claude service auto_mode parameter handling"""
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_with_auto_mode_true(self):
        """Test that auto_mode=True is passed to get_markdown_response_format_prompt"""
        db_session = Mock()
        service = ClaudeService(db_session)
        
        user_data = {
            "first_name": "John",
            "last_name": "Doe",
            "language": "English"
        }
        
        with patch('app.services.claude_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="claude-3-opus",
                    user_data=user_data,
                    auto_mode=True
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=True)
                assert result["error"] is None
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_with_auto_mode_false(self):
        """Test that auto_mode=False is passed to get_markdown_response_format_prompt"""
        db_session = Mock()
        service = ClaudeService(db_session)
        
        user_data = {
            "first_name": "Jane",
            "last_name": "Smith",
            "language": "English"
        }
        
        with patch('app.services.claude_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="claude-3-sonnet",
                    user_data=user_data,
                    auto_mode=False
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=False)
                assert result["error"] is None
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_auto_mode_defaults_to_false(self):
        """Test that auto_mode defaults to False when not specified"""
        db_session = Mock()
        service = ClaudeService(db_session)
        
        user_data = {"first_name": "Test"}
        
        with patch('app.services.claude_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="claude-3-opus",
                    user_data=user_data
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=False)


class TestOpenAIServiceAutoMode:
    """Test suite for OpenAI service auto_mode parameter handling"""
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_passes_auto_mode_true(self):
        """Test that OpenAI service passes auto_mode=True correctly"""
        db_session = Mock()
        service = OpenAIService(db_session)
        
        user_data = {
            "first_name": "John",
            "language": "English"
        }
        
        with patch('app.services.openai_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="gpt-4",
                    user_data=user_data,
                    auto_mode=True
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=True)
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_passes_auto_mode_false(self):
        """Test that OpenAI service passes auto_mode=False correctly"""
        db_session = Mock()
        service = OpenAIService(db_session)
        
        user_data = {"first_name": "Jane"}
        
        with patch('app.services.openai_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="gpt-3.5-turbo",
                    user_data=user_data,
                    auto_mode=False
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=False)


class TestGeminiServiceAutoMode:
    """Test suite for Gemini service auto_mode parameter handling"""
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_passes_auto_mode_true(self):
        """Test that Gemini service passes auto_mode=True correctly"""
        db_session = Mock()
        service = GeminiService(db_session)
        
        user_data = {"first_name": "John"}
        
        with patch('app.services.gemini_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="gemini-pro",
                    user_data=user_data,
                    auto_mode=True
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=True)


class TestDeepSeekServiceAutoMode:
    """Test suite for DeepSeek service auto_mode parameter handling"""
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_passes_auto_mode_true(self):
        """Test that DeepSeek service passes auto_mode=True correctly"""
        db_session = Mock()
        service = DeepSeekService(db_session)
        
        user_data = {"first_name": "John"}
        
        with patch('app.services.deepseek_service.get_markdown_response_format_prompt') as mock_prompt:
            mock_prompt.return_value = "mocked prompt"
            
            with patch.object(service.llm_service, 'generate_content_stream', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = {
                    "stream": AsyncMock(),
                    "error": None
                }
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    model_name="deepseek-chat",
                    user_data=user_data,
                    auto_mode=True
                )
                
                mock_prompt.assert_called_once_with(user_data, auto_mode=True)


class TestAIRoutingServiceAutoMode:
    """Test suite for AIRoutingService auto_mode parameter handling"""
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_manual_mode_auto_mode_false(self):
        """Test that manual mode (with ai_model_uuid) sets auto_mode=False"""
        db_session = Mock()
        service = AIRoutingService(db_session)
        
        model_mock = Mock()
        model_mock.uuid = "test-uuid"
        model_mock.model_name = "gpt-4"
        model_mock.provider = "OpenAI"
        
        provider_mock = Mock()
        provider_mock.name = "OpenAI"
        
        with patch.object(service, '_get_model_by_uuid') as mock_get_model:
            mock_get_model.return_value = {
                "success": True,
                "model": model_mock,
                "provider": provider_mock
            }
            
            with patch.object(service, '_generate_stream_with_provider', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = None
                
                categorization_result = {"query_category": "general"}
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    ai_model_uuid="encoded-uuid-123",
                    categorization_result=categorization_result,
                    user_data={"first_name": "John"}
                )
                
                mock_stream.assert_called_once()
                call_kwargs = mock_stream.call_args[1]
                assert call_kwargs["auto_mode"] is False
                assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_auto_mode_auto_mode_true(self):
        """Test that auto mode (without ai_model_uuid) sets auto_mode=True"""
        db_session = Mock()
        service = AIRoutingService(db_session)
        
        model_mock = Mock()
        model_mock.uuid = "test-uuid"
        model_mock.model_name = "gpt-4"
        model_mock.is_active = True
        
        categorization_result = {
            "query_category": "general",
            "model_name": "gpt-4",
            "rank": 1
        }
        
        with patch('app.services.ai_routing_service.AiModelRepository') as mock_repo_class:
            mock_repo = Mock()
            mock_repo.get_model_by_name.return_value = model_mock
            mock_repo_class.return_value = mock_repo
            
            with patch.object(service, '_generate_stream_with_provider', new_callable=AsyncMock) as mock_stream:
                mock_stream.return_value = None
                
                result = await service.generate_content_stream(
                    user_query="Test query",
                    ai_model_uuid=None,
                    categorization_result=categorization_result,
                    user_data={"first_name": "John"}
                )
                
                mock_stream.assert_called_once()
                call_kwargs = mock_stream.call_args[1]
                assert call_kwargs["auto_mode"] is True
                assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_generate_stream_with_provider_openai_auto_mode(self):
        """Test that _generate_stream_with_provider passes auto_mode to OpenAI service"""
        db_session = Mock()
        service = AIRoutingService(db_session)
        
        with patch('app.services.ai_routing_service.OpenAIService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            
            mock_service.generate_content_stream = AsyncMock(return_value={
                "stream": AsyncMock(),
                "error": None
            })
            
            stream = []
            async for chunk in service._generate_stream_with_provider(
                provider="OpenAI",
                query="Test query",
                max_tokens=2000,
                model_name="gpt-4",
                system_prompt="Test prompt",
                user_data={"first_name": "John"},
                auto_mode=True
            ):
                stream.append(chunk)
            
            mock_service.generate_content_stream.assert_called_once()
            call_kwargs = mock_service.generate_content_stream.call_args[1]
            assert call_kwargs["auto_mode"] is True
    
    @pytest.mark.asyncio
    async def test_generate_stream_with_provider_claude_auto_mode(self):
        """Test that _generate_stream_with_provider passes auto_mode to Claude service"""
        db_session = Mock()
        service = AIRoutingService(db_session)
        
        with patch('app.services.ai_routing_service.ClaudeService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            
            mock_service.generate_content_stream = AsyncMock(return_value={
                "stream": AsyncMock(),
                "error": None
            })
            
            stream = []
            async for chunk in service._generate_stream_with_provider(
                provider="Claude",
                query="Test query",
                max_tokens=2000,
                model_name="claude-3-opus",
                user_data={"first_name": "Jane"},
                auto_mode=False
            ):
                stream.append(chunk)
            
            mock_service.generate_content_stream.assert_called_once()
            call_kwargs = mock_service.generate_content_stream.call_args[1]
            assert call_kwargs["auto_mode"] is False


class TestAutoModePromptFormatting:
    """Test suite for auto_mode affecting prompt formatting"""
    
    def test_auto_mode_template_inclusion(self):
        """Test that AUTO_MODE_PROMPT_TEMPLATE is included when auto_mode=True"""
        from app.constants.prompts import get_markdown_response_format_prompt, AUTO_MODE_PROMPT_TEMPLATE
        
        user_data = {
            "first_name": "John",
            "last_name": "Doe",
            "language": "English"
        }
        
        prompt_auto_true = get_markdown_response_format_prompt(user_data, auto_mode=True)
        prompt_auto_false = get_markdown_response_format_prompt(user_data, auto_mode=False)
        
        assert AUTO_MODE_PROMPT_TEMPLATE.strip() in prompt_auto_true
        assert AUTO_MODE_PROMPT_TEMPLATE.strip() not in prompt_auto_false
        assert len(prompt_auto_true) > len(prompt_auto_false)
    
    def test_auto_mode_with_no_user_data(self):
        """Test that auto_mode works correctly with no user data"""
        from app.constants.prompts import get_markdown_response_format_prompt, AUTO_MODE_PROMPT_TEMPLATE
        
        prompt_auto_true = get_markdown_response_format_prompt(None, auto_mode=True)
        prompt_auto_false = get_markdown_response_format_prompt(None, auto_mode=False)
        
        assert AUTO_MODE_PROMPT_TEMPLATE.strip() in prompt_auto_true
        assert AUTO_MODE_PROMPT_TEMPLATE.strip() not in prompt_auto_false


class TestAutoModeIntegration:
    """Integration tests for auto_mode parameter flow"""
    
    @pytest.mark.asyncio
    async def test_full_call_chain_manual_mode(self):
        """Test the full call chain in manual mode (auto_mode should be False)"""
        from app.constants.prompts import get_markdown_response_format_prompt, AUTO_MODE_PROMPT_TEMPLATE
        
        db_session = Mock()
        routing_service = AIRoutingService(db_session)
        
        model_mock = Mock()
        model_mock.uuid = "test-uuid"
        model_mock.model_name = "gpt-4"
        model_mock.provider = "OpenAI"
        
        provider_mock = Mock()
        provider_mock.name = "OpenAI"
        
        with patch.object(routing_service, '_get_model_by_uuid') as mock_get_model:
            mock_get_model.return_value = {
                "success": True,
                "model": model_mock,
                "provider": provider_mock
            }
            
            with patch('app.services.ai_routing_service.OpenAIService') as mock_service_class:
                mock_service = Mock()
                mock_service_class.return_value = mock_service
                
                prompt_used = None
                
                async def capture_prompt(**kwargs):
                    nonlocal prompt_used
                    prompt_used = get_markdown_response_format_prompt(
                        kwargs.get("user_data"),
                        auto_mode=kwargs.get("auto_mode", False)
                    )
                    return {
                        "stream": AsyncMock(),
                        "error": None
                    }
                
                mock_service.generate_content_stream = AsyncMock(side_effect=capture_prompt)
                
                categorization_result = {"query_category": "general"}
                user_data = {"first_name": "John"}
                
                result = await routing_service.generate_content_stream(
                    user_query="Test query",
                    ai_model_uuid="encoded-uuid-123",
                    categorization_result=categorization_result,
                    user_data=user_data
                )
                
                assert prompt_used is not None
                assert AUTO_MODE_PROMPT_TEMPLATE.strip() not in prompt_used
    
    @pytest.mark.asyncio
    async def test_full_call_chain_auto_mode(self):
        """Test the full call chain in auto mode (auto_mode should be True)"""
        from app.constants.prompts import get_markdown_response_format_prompt, AUTO_MODE_PROMPT_TEMPLATE
        
        db_session = Mock()
        routing_service = AIRoutingService(db_session)
        
        model_mock = Mock()
        model_mock.uuid = "test-uuid"
        model_mock.model_name = "gpt-4"
        model_mock.is_active = True
        
        categorization_result = {
            "query_category": "general",
            "model_name": "gpt-4",
            "rank": 1
        }
        
        prompt_used = None
        
        async def capture_prompt(**kwargs):
            nonlocal prompt_used
            prompt_used = get_markdown_response_format_prompt(
                kwargs.get("user_data"),
                auto_mode=kwargs.get("auto_mode", False)
            )
            return {
                "stream": AsyncMock(),
                "error": None
            }
        
        with patch('app.services.ai_routing_service.AiModelRepository') as mock_repo_class:
            mock_repo = Mock()
            mock_repo.get_model_by_name.return_value = model_mock
            mock_repo_class.return_value = mock_repo
            
            with patch('app.services.ai_routing_service.OpenAIService') as mock_service_class:
                mock_service = Mock()
                mock_service_class.return_value = mock_service
                mock_service.generate_content_stream = AsyncMock(side_effect=capture_prompt)
                
                user_data = {"first_name": "John"}
                
                result = await routing_service.generate_content_stream(
                    user_query="Test query",
                    ai_model_uuid=None,
                    categorization_result=categorization_result,
                    user_data=user_data
                )
                
                assert prompt_used is not None
                assert AUTO_MODE_PROMPT_TEMPLATE.strip() in prompt_used

