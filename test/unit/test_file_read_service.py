"""
Unit tests for FileReadService
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.file_read.file_read_service import FileReadService
from app.services.file_read.text_file_reader import TextFileReader
from app.services.file_read.pdf_file_reader import PDFFileReader
from app.services.file_read.image_file_reader import ImageFileReader
from app.services.file_read.audio_file_reader import AudioFileReader


class TestFileReadService:
    """Test cases for FileReadService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock()
    
    @pytest.fixture
    def file_read_service(self, mock_db):
        """FileReadService instance with mocked dependencies"""
        with patch('app.services.file_read.file_read_service.FileRepository') as mock_repo, \
             patch('app.services.file_read.file_read_service.StorageFactory') as mock_storage:
            
            mock_storage.create_storage_service.return_value = Mock()
            service = FileReadService(mock_db)
            service.file_repository = mock_repo.return_value
            service.storage_service = mock_storage.create_storage_service.return_value
            return service
    
    @pytest.mark.asyncio
    async def test_read_file_content_success(self, file_read_service):
        """Test successful file content reading"""
        # Mock data
        file_uuid = "encoded-uuid-123"
        decoded_uuid = "original-uuid-123"
        file_data = {
            "id": 1,
            "uuid": decoded_uuid,
            "filename": "test.txt",
            "file_extension": ".txt",
            "file_type": "text/plain",
            "file_path": "/path/to/test.txt",
            "storage_type": "offline"
        }
        file_content = b"Hello, World!"
        
        # Mock repository response
        file_read_service.file_repository.get_file_by_uuid.return_value = {
            "success": True,
            "data": file_data
        }
        
        # Mock storage service
        file_read_service.storage_service.download_file = AsyncMock(return_value=file_content)
        
        # Mock UUID service
        with patch('app.services.file_read.file_read_service.uuid_service') as mock_uuid:
            mock_uuid.decode_uuid.return_value = decoded_uuid
            
            # Mock text reader
            with patch.object(TextFileReader, 'can_read', return_value=True), \
                 patch.object(TextFileReader, 'read_content', new_callable=AsyncMock) as mock_read:
                
                mock_read.return_value = {
                    "success": True,
                    "content": "Hello, World!",
                    "content_type": "text",
                    "file_info": {"filename": "test.txt", "size": 13}
                }
                
                # Execute
                result = await file_read_service.read_file_content(file_uuid)
                
                # Assertions
                assert result["success"] is True
                assert result["data"]["file_uuid"] == file_uuid
                assert result["data"]["filename"] == "test.txt"
                assert result["data"]["content"] == "Hello, World!"
                assert result["data"]["content_type"] == "text"
    
    @pytest.mark.asyncio
    async def test_read_file_content_invalid_uuid(self, file_read_service):
        """Test file content reading with invalid UUID"""
        # Mock UUID service to raise ValueError
        with patch('app.services.file_read.file_read_service.uuid_service') as mock_uuid:
            mock_uuid.decode_uuid.side_effect = ValueError("Invalid UUID")
            
            # Execute
            result = await file_read_service.read_file_content("invalid-uuid")
            
            # Assertions
            assert result["success"] is False
            assert result["error_type"] == "FILE_NOT_FOUND"
            assert "Invalid file UUID format" in result["error_message"]
    
    @pytest.mark.asyncio
    async def test_read_file_content_file_not_found(self, file_read_service):
        """Test file content reading when file not found in database"""
        # Mock repository response
        file_read_service.file_repository.get_file_by_uuid.return_value = {
            "success": False,
            "error_message": "File not found"
        }
        
        # Mock UUID service
        with patch('app.services.file_read.file_read_service.uuid_service') as mock_uuid:
            mock_uuid.decode_uuid.return_value = "original-uuid-123"
            
            # Execute
            result = await file_read_service.read_file_content("encoded-uuid-123")
            
            # Assertions
            assert result["success"] is False
            assert result["error_type"] == "FILE_NOT_FOUND"
            assert "File not found in database" in result["error_message"]
    
    @pytest.mark.asyncio
    async def test_read_file_content_unsupported_type(self, file_read_service):
        """Test file content reading with unsupported file type"""
        # Mock data
        file_data = {
            "id": 1,
            "uuid": "original-uuid-123",
            "filename": "test.xyz",
            "file_extension": ".xyz",
            "file_type": "application/xyz",
            "file_path": "/path/to/test.xyz",
            "storage_type": "offline"
        }
        file_content = b"Some content"
        
        # Mock repository response
        file_read_service.file_repository.get_file_by_uuid.return_value = {
            "success": True,
            "data": file_data
        }
        
        # Mock storage service
        file_read_service.storage_service.download_file = AsyncMock(return_value=file_content)
        
        # Mock UUID service
        with patch('app.services.file_read.file_read_service.uuid_service') as mock_uuid:
            mock_uuid.decode_uuid.return_value = "original-uuid-123"
            
            # Execute
            result = await file_read_service.read_file_content("encoded-uuid-123")
            
            # Assertions
            assert result["success"] is False
            assert result["error_type"] == "UNSUPPORTED_FILE_TYPE"
            assert "Unsupported file type" in result["error_message"]
    
    @pytest.mark.asyncio
    async def test_read_multiple_files_content(self, file_read_service):
        """Test reading content from multiple files"""
        # Mock data
        file_uuids = ["uuid1", "uuid2"]
        
        # Mock individual file reads
        with patch.object(file_read_service, 'read_file_content', new_callable=AsyncMock) as mock_read:
            mock_read.side_effect = [
                {
                    "success": True,
                    "data": {
                        "file_uuid": "uuid1",
                        "filename": "file1.txt",
                        "content": "Content 1"
                    }
                },
                {
                    "success": False,
                    "error_message": "File not found",
                    "error_type": "FILE_NOT_FOUND"
                }
            ]
            
            # Execute
            result = await file_read_service.read_multiple_files_content(file_uuids)
            
            # Assertions
            assert result["success"] is True
            assert result["data"]["total_files"] == 2
            assert result["data"]["successful_reads"] == 1
            assert result["data"]["failed_reads"] == 1
            assert len(result["data"]["files"]) == 2
    
    def test_get_supported_file_types(self, file_read_service):
        """Test getting supported file types"""
        # Execute
        result = file_read_service.get_supported_file_types()
        
        # Assertions
        assert result["success"] is True
        assert "supported_types" in result["data"]
        assert "total_readers" in result["data"]
        assert result["data"]["total_readers"] == 4  # text, pdf, image, audio


class TestTextFileReader:
    """Test cases for TextFileReader"""
    
    @pytest.fixture
    def text_reader(self):
        """TextFileReader instance"""
        return TextFileReader()
    
    def test_can_read_text_files(self, text_reader):
        """Test that TextFileReader can read text files"""
        assert text_reader.can_read("test.txt") is True
        assert text_reader.can_read("test.md") is True
        assert text_reader.can_read("test.json") is True
        assert text_reader.can_read("test.py") is True
    
    def test_can_read_by_mime_type(self, text_reader):
        """Test that TextFileReader can read by MIME type"""
        assert text_reader.can_read("test.txt", "text/plain") is True
        assert text_reader.can_read("test.json", "application/json") is True
        assert text_reader.can_read("test.py", "text/x-python") is True
    
    def test_cannot_read_non_text_files(self, text_reader):
        """Test that TextFileReader cannot read non-text files"""
        assert text_reader.can_read("test.jpg") is False
        assert text_reader.can_read("test.mp3") is False
        assert text_reader.can_read("test.pdf") is False
    
    @pytest.mark.asyncio
    async def test_read_content_success(self, text_reader):
        """Test successful text content reading"""
        file_path = "test.txt"
        file_data = b"Hello, World!"
        
        # Execute
        result = await text_reader.read_content(file_path, file_data)
        
        # Assertions
        assert result["success"] is True
        assert result["content"] == "Hello, World!"
        assert result["content_type"] == "text"
        assert "file_info" in result
    
    @pytest.mark.asyncio
    async def test_read_content_with_encoding_issues(self, text_reader):
        """Test text content reading with encoding issues"""
        file_path = "test.txt"
        file_data = b"\xff\xfeHello"  # Invalid UTF-8
        
        # Execute
        result = await text_reader.read_content(file_path, file_data)
        
        # Assertions
        assert result["success"] is True
        assert "content" in result
        assert result["content_type"] == "text"


class TestPDFFileReader:
    """Test cases for PDFFileReader"""
    
    @pytest.fixture
    def pdf_reader(self):
        """PDFFileReader instance"""
        return PDFFileReader()
    
    def test_can_read_pdf_files(self, pdf_reader):
        """Test that PDFFileReader can read PDF files"""
        assert pdf_reader.can_read("test.pdf") is True
        assert pdf_reader.can_read("test.pdf", "application/pdf") is True
    
    def test_cannot_read_non_pdf_files(self, pdf_reader):
        """Test that PDFFileReader cannot read non-PDF files"""
        assert pdf_reader.can_read("test.txt") is False
        assert pdf_reader.can_read("test.jpg") is False
    
    @pytest.mark.asyncio
    async def test_read_content_without_pypdf2(self, pdf_reader):
        """Test PDF content reading when PyPDF2 is not available"""
        file_path = "test.pdf"
        file_data = b"PDF content"
        
        # Mock import error
        with patch('builtins.__import__', side_effect=ImportError):
            # Execute
            result = await pdf_reader.read_content(file_path, file_data)
            
            # Assertions
            assert result["success"] is False
            assert "PDF processing library not available" in result["error"]


class TestImageFileReader:
    """Test cases for ImageFileReader"""
    
    @pytest.fixture
    def image_reader(self):
        """ImageFileReader instance"""
        return ImageFileReader()
    
    def test_can_read_image_files(self, image_reader):
        """Test that ImageFileReader can read image files"""
        assert image_reader.can_read("test.jpg") is True
        assert image_reader.can_read("test.png") is True
        assert image_reader.can_read("test.gif") is True
        assert image_reader.can_read("test.jpg", "image/jpeg") is True
    
    def test_cannot_read_non_image_files(self, image_reader):
        """Test that ImageFileReader cannot read non-image files"""
        assert image_reader.can_read("test.txt") is False
        assert image_reader.can_read("test.mp3") is False
    
    @pytest.mark.asyncio
    async def test_read_content_without_ocr_libraries(self, image_reader):
        """Test image content reading when OCR libraries are not available"""
        file_path = "test.jpg"
        file_data = b"Image content"
        
        # Mock import error
        with patch('builtins.__import__', side_effect=ImportError):
            # Execute
            result = await image_reader.read_content(file_path, file_data)
            
            # Assertions
            assert result["success"] is False
            assert "OCR processing libraries not available" in result["error"]


class TestAudioFileReader:
    """Test cases for AudioFileReader"""
    
    @pytest.fixture
    def audio_reader(self):
        """AudioFileReader instance"""
        return AudioFileReader()
    
    def test_can_read_audio_files(self, audio_reader):
        """Test that AudioFileReader can read audio files"""
        assert audio_reader.can_read("test.mp3") is True
        assert audio_reader.can_read("test.wav") is True
        assert audio_reader.can_read("test.flac") is True
        assert audio_reader.can_read("test.mp3", "audio/mpeg") is True
    
    def test_cannot_read_non_audio_files(self, audio_reader):
        """Test that AudioFileReader cannot read non-audio files"""
        assert audio_reader.can_read("test.txt") is False
        assert audio_reader.can_read("test.jpg") is False
    
    @pytest.mark.asyncio
    async def test_read_content_without_speech_libraries(self, audio_reader):
        """Test audio content reading when speech recognition libraries are not available"""
        file_path = "test.mp3"
        file_data = b"Audio content"
        
        # Mock import error
        with patch('builtins.__import__', side_effect=ImportError):
            # Execute
            result = await audio_reader.read_content(file_path, file_data)
            
            # Assertions
            assert result["success"] is False
            assert "Speech recognition libraries not available" in result["error"]
