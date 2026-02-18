# File Content Tags Implementation

## Overview

The File Content Tags feature allows AI responses to include explanatory text before and after the actual file content, while ensuring only the relevant content is saved to files. This is achieved using special tags `<FileStart>` and `<FileEnd>` that mark the boundaries of content that should be saved to files.

## Implementation Date

January 2025

## Problem Statement

Previously, when users requested file generation, the entire AI response was saved to the file, including any explanatory text, greetings, or meta-commentary. This resulted in files containing unnecessary content that users didn't want in their generated files.

## Solution

AI responses now use special tags to mark the actual file content:
- `<FileStart>` - Marks the beginning of content to save to file
- `<FileEnd>` - Marks the end of content to save to file

Content outside these tags is shown to the user in the chat but not saved to the file.

## Components

### 1. Constants

**File**: `app/constants/file_content_tags.py`

```python
FILE_START_TAG = "<FileStart>"
FILE_END_TAG = "<FileEnd>"
```

### 2. Prompts Update

**File**: `app/constants/prompts.py`

The `FILE_EXPORT_SYSTEM_PROMPT_TEMPLATE` has been updated to instruct AI models to:
- Include explanatory text before `<FileStart>` tag
- Wrap actual file content between `<FileStart>` and `<FileEnd>` tags
- Include additional notes after `<FileEnd>` tag
- Never include the tags themselves in the file content

### 3. Streaming Parser

**File**: `app/services/ai_content_streaming_service.py`

**Method**: `_create_streaming_parser()`

Creates a streaming parser that:
- Processes chunks in real-time during streaming
- Detects `<FileStart>` and `<FileEnd>` tags as they arrive
- Filters tags from the stream output
- Separates content into three parts:
  - `before_file_start`: Content before `<FileStart>`
  - `file_content`: Content between tags
  - `after_file_end`: Content after `<FileEnd>`

**Usage**:
```python
parser = self._create_streaming_parser()
async for chunk in stream:
    parsed_result = parser["process_chunk"](chunk)
    content_to_yield = parsed_result["content"]  # Tags removed
    yield content_to_yield

# After streaming completes
parsed_content = parser["get_parsed_content"]()
file_content = parsed_content["file_content"]
```

### 4. Content Parser

**File**: `app/services/ai_content_streaming_service.py`

**Method**: `_parse_file_content_tags(content: str)`

Parses complete content string after streaming is complete:
- Detects tags in full content
- Returns structured dict with content parts
- Used as fallback when streaming parser is not available

### 5. Database Saving

**File**: `app/services/ai_content_streaming_service.py`

**Method**: `_save_to_database()`

Updated to:
- Accept `parsed_file_content` parameter
- Use parsed content to extract file content
- Save complete message (all parts) to database
- Only extract content between tags for file generation

### 6. File Writers

All file writers have been updated to ensure consistent formatting:

**PDF Writer**:
- Font: Helvetica (Bold for headings, Regular for body)
- Sizes: 18pt (title), 16pt (H1), 14pt (H2), 12pt (H3), 11pt (body)
- Consistent table formatting with borders
- Proper list indentation

**DOCX Writer**:
- Font: Calibri throughout
- Sizes: 18pt (H1), 16pt (H2), 14pt (H3), 12pt (H4), 11pt (body)
- Table styling with headers
- Proper list formatting

**XLSX Writer**:
- Font: Calibri throughout
- Auto-adjusted column widths for tables
- Bold headers for tables
- Text wrapping enabled

## Flow Diagram

```
User Query
    ↓
Query Categorization (detects file format)
    ↓
AI Model generates response with tags
    ↓
Streaming Response:
    "Explanation text..."
    "<FileStart>"  ← Filtered out
    "Actual file content"
    "<FileEnd>"    ← Filtered out
    "Additional notes..."
    ↓
Streaming Parser processes chunks:
    - Shows "Explanation text..." to user
    - Skips "<FileStart>" tag
    - Shows "Actual file content" to user
    - Extracts "Actual file content" for file
    - Skips "<FileEnd>" tag
    - Shows "Additional notes..." to user
    ↓
File Generation:
    - Only "Actual file content" saved to file
    ↓
Database Saving:
    - Full message saved (all parts)
    - File record created
    - Download link appended
```

## Example

### User Query
```
"Create a report about AI trends and save it as PDF"
```

### AI Response (with tags)
```
I'll create a comprehensive report for you.
<FileStart>
# AI Trends Report 2025

## Introduction
This report covers the latest trends...

## Key Trends
- Trend 1: ...
- Trend 2: ...

## Conclusion
...
<FileEnd>
The report has been generated and is ready for download!
```

### What User Sees
```
I'll create a comprehensive report for you.
# AI Trends Report 2025

## Introduction
This report covers the latest trends...

## Key Trends
- Trend 1: ...
- Trend 2: ...

## Conclusion
...
The report has been generated and is ready for download!

📎 File Generated: Your file has been created successfully!
[Download generated_abc123.pdf](https://...)
```

### What's Saved to File
```
# AI Trends Report 2025

## Introduction
This report covers the latest trends...

## Key Trends
- Trend 1: ...
- Trend 2: ...

## Conclusion
...
```

## Benefits

1. **Cleaner Files**: Files contain only relevant content, no explanatory text
2. **Better UX**: Users still see helpful explanations in chat
3. **Flexibility**: AI can provide context without polluting files
4. **Professional Output**: Generated files are clean and professional

## Testing

Unit tests are available in:
- `test/unit/test_file_content_tags.py` - Tests tag parsing functionality
- `test/unit/test_file_writers_with_tags.py` - Tests file writers with tag-extracted content

## Error Handling

- If tags are missing: Entire content is saved (backward compatible)
- If only `<FileStart>` found: Content after tag is saved as file content
- If only `<FileEnd>` found: Entire content is saved (tags are just markers)
- If tags are malformed: Handled gracefully, content saved as-is

## Security Considerations

- Tags are simple string markers, no code execution
- Tags are validated before use
- Content sanitization happens in file writers

## Future Enhancements

1. Multiple file sections (multiple tag pairs)
2. Named sections (e.g., `<FileStart:appendix>`)
3. Conditional file sections based on format
4. Tag validation and error reporting

## Related Documentation

- `AI_FILE_GENERATION_IMPLEMENTATION_SUMMARY.md` - Main file generation documentation
- `AI_STREAMING_API_DOCUMENTATION.html` - Streaming API documentation

