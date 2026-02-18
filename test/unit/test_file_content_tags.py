"""
Unit tests for file content tag parsing functionality
"""

import pytest
from app.constants.file_content_tags import FILE_START_TAG, FILE_END_TAG
from app.services.ai_content_streaming_service import AIContentStreamingService
from unittest.mock import Mock


class TestFileContentTags:
    """
    Test cases for file content tag parsing
    """
    
    def test_file_start_tag_constant(self):
        """
        Test that FILE_START_TAG constant is defined correctly
        """
        assert FILE_START_TAG == "<FileStart>"
    
    def test_file_end_tag_constant(self):
        """
        Test that FILE_END_TAG constant is defined correctly
        """
        assert FILE_END_TAG == "<FileEnd>"
    
    def test_parse_file_content_tags_with_tags(self):
        """
        Test parsing content with FileStart and FileEnd tags
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        content = f"Introduction text here{FILE_START_TAG}Actual file content{FILE_END_TAG}Conclusion text here"
        
        result = service._parse_file_content_tags(content)
        
        assert result["has_file_tags"] is True
        assert result["before_file_start"] == "Introduction text here"
        assert result["file_content"] == "Actual file content"
        assert result["after_file_end"] == "Conclusion text here"
    
    def test_parse_file_content_tags_without_tags(self):
        """
        Test parsing content without FileStart and FileEnd tags
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        content = "Regular content without tags"
        
        result = service._parse_file_content_tags(content)
        
        assert result["has_file_tags"] is False
        assert result["before_file_start"] == content
        assert result["file_content"] == ""
        assert result["after_file_end"] == ""
    
    def test_parse_file_content_tags_only_file_start(self):
        """
        Test parsing content with only FileStart tag
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        content = f"Intro{FILE_START_TAG}File content without end"
        
        result = service._parse_file_content_tags(content)
        
        assert result["has_file_tags"] is True
        assert result["before_file_start"] == "Intro"
        assert result["file_content"] == "File content without end"
        assert result["after_file_end"] == ""
    
    def test_parse_file_content_tags_empty_file_content(self):
        """
        Test parsing content with tags but empty file content
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        content = f"Intro{FILE_START_TAG}{FILE_END_TAG}Outro"
        
        result = service._parse_file_content_tags(content)
        
        assert result["has_file_tags"] is True
        assert result["before_file_start"] == "Intro"
        assert result["file_content"] == ""
        assert result["after_file_end"] == "Outro"
    
    def test_streaming_parser_creation(self):
        """
        Test that streaming parser can be created
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        parser = service._create_streaming_parser()
        
        assert parser is not None
        assert "process_chunk" in parser
        assert "get_parsed_content" in parser
    
    def test_streaming_parser_process_chunk(self):
        """
        Test streaming parser processing chunks
        """
        db_mock = Mock()
        service = AIContentStreamingService(db_mock)
        
        parser = service._create_streaming_parser()
        
        # Test before file start
        result = parser["process_chunk"]("Intro text")
        assert result["content"] == "Intro text"
        assert result["current_state"] == "before_file_start"
        
        # Test file start tag
        result = parser["process_chunk"](FILE_START_TAG)
        assert result["current_state"] == "in_file_content"
        
        # Test file content
        result = parser["process_chunk"]("File content")
        assert result["content"] == "File content"
        assert result["current_state"] == "in_file_content"
        
        # Test file end tag
        result = parser["process_chunk"](FILE_END_TAG)
        assert result["current_state"] == "after_file_end"
        
        # Test after file end
        result = parser["process_chunk"]("Outro text")
        assert result["content"] == "Outro text"
        assert result["current_state"] == "after_file_end"
        
        # Get final parsed content
        parsed = parser["get_parsed_content"]()
        assert parsed["has_file_tags"] is True
        assert parsed["file_content"] == "File content"
        assert "Intro text" in parsed["before_file_start"]
        assert "Outro text" in parsed["after_file_end"]


