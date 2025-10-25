# File Read Services Documentation

## Overview

The File Read Services module provides a comprehensive system for reading and extracting content from various file types. This system is designed to support the AI content generation pipeline by processing attached files and making their content available for AI analysis.

## Architecture

The file read system follows a modular architecture with the following components:

- **BaseFileReader**: Abstract base class defining the interface for all file readers
- **Specialized Readers**: Specific implementations for different file types
- **FileReadService**: Main service coordinating file reading operations
- **Storage Integration**: Seamless integration with the storage system (S3/Offline)

## File Readers

### TextFileReader

Handles text-based files including:
- Plain text files (.txt, .md, .csv, .json, .xml, .html, .css, .js, .py, .java, .cpp, .c, .h, .sql, .yaml, .yml, .ini, .cfg, .conf, .log)
- Supports multiple encodings (UTF-8, UTF-16, Latin-1, CP1252)
- Automatic encoding detection with fallback handling

**Features:**
- Multi-encoding support
- Automatic encoding detection
- Error handling for corrupted files
- Support for various text formats

### PDFFileReader

Extracts text content from PDF documents:
- Uses PyPDF2 for text extraction
- Processes multiple pages
- Handles page-by-page content extraction
- Error handling for corrupted or password-protected PDFs

**Features:**
- Page-by-page text extraction
- Metadata extraction (page count)
- Error handling for various PDF issues
- Support for complex PDF layouts

**Dependencies:**
- PyPDF2 (optional)

### ImageFileReader

Extracts text from images using OCR:
- Supports common image formats (.jpg, .jpeg, .png, .gif, .bmp, .tiff, .tif, .webp)
- Uses Tesseract OCR engine
- Automatic image preprocessing
- Confidence scoring for extracted text

**Features:**
- OCR text extraction
- Image format conversion
- Text confidence scoring
- Support for multiple image formats

**Dependencies:**
- pytesseract (optional)
- PIL/Pillow (optional)

### AudioFileReader

Converts speech to text from audio files:
- Supports common audio formats (.mp3, .wav, .flac, .aac, .ogg, .m4a, .wma)
- Uses Google Speech Recognition as primary engine
- Falls back to Sphinx for offline processing
- Audio format conversion and preprocessing

**Features:**
- Speech-to-text conversion
- Multiple recognition engines
- Audio format conversion
- Duration tracking

**Dependencies:**
- speech_recognition (optional)
- pydub (optional)

## FileReadService

The main service that coordinates file reading operations:

### Key Methods

#### `read_file_content(file_uuid: str) -> Dict[str, Any]`
Reads content from a single file by its UUID.

**Process:**
1. Decode the file UUID
2. Retrieve file metadata from database
3. Download file content from storage
4. Determine appropriate reader
5. Extract content using the reader
6. Return structured response

#### `read_multiple_files_content(file_uuids: List[str]) -> Dict[str, Any]`
Reads content from multiple files in batch.

**Process:**
1. Process each file individually
2. Collect successful and failed reads
3. Return aggregated results with statistics

#### `get_supported_file_types() -> Dict[str, Any]`
Returns information about supported file types and their capabilities.

## Error Handling

The system implements comprehensive error handling:

### Error Types

- **FILE_NOT_FOUND**: File not found in database or storage
- **FILE_READ_FAILED**: Failed to read or process file content
- **UNSUPPORTED_FILE_TYPE**: File type not supported by any reader
- **MESSAGE_FILE_CREATION_FAILED**: Failed to create message-file relationship
- **MESSAGE_FILE_DELETE_FAILED**: Failed to delete message-file relationship

### Error Response Format

```json
{
  "success": false,
  "error_type": "ERROR_TYPE",
  "error_message": "Human-readable error message",
  "error_id": "UNIQUE_ERROR_ID"
}
```

## Integration with AI Content Generation

The file read services integrate seamlessly with the AI content generation pipeline:

### Process Flow

1. **File Attachment**: User attaches files to a message
2. **Content Extraction**: FileReadService extracts content from all files
3. **Context Building**: Content is integrated into the AI prompt
4. **Embedding Creation**: File content is embedded in vector database
5. **Response Generation**: AI generates response considering file content

### Context Integration

File content is added to the AI prompt in the following format:

```
Attached Files:
1. filename.txt (text):
   [File content here]

2. document.pdf (pdf):
   [Extracted PDF text here]

Current User Query: [User's question]
```

## Configuration

### Storage Configuration

The system automatically detects the storage type from configuration:
- **S3**: Files stored in Amazon S3
- **Offline**: Files stored locally

### Reader Configuration

Each reader can be configured independently:
- Enable/disable specific readers
- Configure processing parameters
- Set quality thresholds

## Performance Considerations

### Optimization Strategies

1. **Lazy Loading**: Readers are instantiated only when needed
2. **Caching**: File content can be cached for repeated access
3. **Batch Processing**: Multiple files processed efficiently
4. **Error Recovery**: Graceful handling of processing failures

### Resource Management

- Memory usage optimized for large files
- Processing timeouts for long operations
- Concurrent processing limits
- Resource cleanup after processing

## Testing

The system includes comprehensive test coverage:

### Unit Tests
- Individual reader functionality
- Error handling scenarios
- Edge cases and boundary conditions

### Integration Tests
- End-to-end file processing
- API integration testing
- Performance testing

### Test Files
- `test_file_read_service.py`: Unit tests for FileReadService
- `test_message_file_repository.py`: Unit tests for MessageFileRepository
- `test_file_attachment_api.py`: Feature tests for API integration

## Dependencies

### Required Dependencies
- FastAPI
- SQLAlchemy
- Pydantic

### Optional Dependencies
- PyPDF2 (for PDF processing)
- pytesseract (for OCR)
- PIL/Pillow (for image processing)
- speech_recognition (for speech-to-text)
- pydub (for audio processing)

### Installation

```bash
# Core dependencies (always required)
pip install fastapi sqlalchemy pydantic

# Optional dependencies for full functionality
pip install PyPDF2 pytesseract pillow speechrecognition pydub
```

## Usage Examples

### Basic File Reading

```python
from app.services.file_read.file_read_service import FileReadService

# Initialize service
file_read_service = FileReadService(db_session)

# Read single file
result = await file_read_service.read_file_content("encoded-file-uuid")
if result["success"]:
    content = result["data"]["content"]
    print(f"File content: {content}")

# Read multiple files
results = await file_read_service.read_multiple_files_content([
    "uuid1", "uuid2", "uuid3"
])
print(f"Processed {results['data']['successful_reads']} files successfully")
```

### Custom Reader Implementation

```python
from app.services.file_read.base_file_reader import BaseFileReader

class CustomFileReader(BaseFileReader):
    def __init__(self):
        super().__init__()
        self.supported_extensions = {'.custom'}
        self.supported_mime_types = {'application/custom'}
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        # Custom processing logic
        content = self._process_custom_format(file_data)
        return {
            "success": True,
            "content": content,
            "content_type": "custom",
            "file_info": self.get_file_info(file_path, file_data)
        }
```

## Monitoring and Logging

### Logging Levels

- **INFO**: Successful operations and general information
- **WARNING**: Non-critical issues (e.g., encoding fallbacks)
- **ERROR**: Processing failures and critical issues
- **DEBUG**: Detailed processing information

### Metrics

- File processing success rates
- Processing time per file type
- Error rates by file type
- Resource usage statistics

## Security Considerations

### File Validation

- File type validation
- Size limit enforcement
- Malicious content detection
- Access control verification

### Data Privacy

- Secure file storage
- Encrypted transmission
- Access logging
- Data retention policies

## Future Enhancements

### Planned Features

1. **Additional File Types**: Support for more document formats
2. **Advanced OCR**: Better image processing and text extraction
3. **Language Detection**: Automatic language detection for better processing
4. **Content Summarization**: Automatic content summarization
5. **Metadata Extraction**: Enhanced metadata extraction from files

### Performance Improvements

1. **Parallel Processing**: Concurrent file processing
2. **Streaming**: Stream processing for large files
3. **Caching**: Intelligent content caching
4. **Compression**: File compression for storage efficiency

## Troubleshooting

### Common Issues

1. **Import Errors**: Missing optional dependencies
2. **Encoding Issues**: File encoding problems
3. **Memory Issues**: Large file processing
4. **Timeout Issues**: Long processing times

### Solutions

1. Install missing dependencies
2. Check file encoding and format
3. Increase memory limits or process files in chunks
4. Adjust timeout settings or optimize processing

## Contributing

### Development Guidelines

1. Follow the existing code structure
2. Add comprehensive tests
3. Update documentation
4. Follow error handling patterns
5. Maintain backward compatibility

### Code Style

- Use type hints
- Follow PEP 8 guidelines
- Add docstrings for all methods
- Use meaningful variable names
- Handle errors gracefully
