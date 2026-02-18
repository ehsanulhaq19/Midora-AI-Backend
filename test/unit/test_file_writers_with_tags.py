"""
Unit tests for file writers with file content tags
"""

import pytest
import os
import tempfile
from app.services.file_write.pdf_file_writer import PDFFileWriter
from app.services.file_write.docx_file_writer import DOCXFileWriter, DOCX_AVAILABLE
from app.services.file_write.xlsx_file_writer import XLSXFileWriter, XLSX_AVAILABLE
from app.constants.file_content_tags import FILE_START_TAG, FILE_END_TAG


class TestFileWritersWithTags:
    """
    Test cases for file writers handling content with tags
    """
    
    @pytest.mark.asyncio
    async def test_pdf_writer_with_content(self):
        """
        Test PDF writer with markdown content
        """
        writer = PDFFileWriter()
        
        content = f"""# Title
This is a test document{FILE_START_TAG}
# Document Title
## Section 1
Content for section 1

### Subsection
- Bullet point 1
- Bullet point 2

## Section 2
More content here
{FILE_END_TAG}
This text should not be in the file"""
        
        # Extract file content
        file_content = content.split(FILE_START_TAG)[1].split(FILE_END_TAG)[0].strip()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            filename = "test.pdf"
            result = await writer.write_content(file_content, filename, tmpdir)
            
            assert result["success"] is True
            assert os.path.exists(result["file_path"])
    
    @pytest.mark.asyncio
    async def test_docx_writer_with_content(self):
        """
        Test DOCX writer with markdown content
        """
        if not DOCX_AVAILABLE:
            pytest.skip("python-docx not available")
        
        writer = DOCXFileWriter()
        
        content = f"""Introduction{FILE_START_TAG}
# Title
## Section
- Item 1
- Item 2

| Column 1 | Column 2 |
|----------|----------|
| Data 1   | Data 2   |
{FILE_END_TAG}
Conclusion"""
        
        # Extract file content
        file_content = content.split(FILE_START_TAG)[1].split(FILE_END_TAG)[0].strip()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            filename = "test.docx"
            result = await writer.write_content(file_content, filename, tmpdir)
            
            assert result["success"] is True
            assert os.path.exists(result["file_path"])
    
    @pytest.mark.asyncio
    async def test_xlsx_writer_with_content(self):
        """
        Test XLSX writer with markdown content
        """
        if not XLSX_AVAILABLE:
            pytest.skip("openpyxl not available")
        
        writer = XLSXFileWriter()
        
        content = f"""Intro{FILE_START_TAG}
| Name | Age | City |
|------|-----|------|
| John | 30  | NYC  |
| Jane | 25  | LA   |
{FILE_END_TAG}
Outro"""
        
        # Extract file content
        file_content = content.split(FILE_START_TAG)[1].split(FILE_END_TAG)[0].strip()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            filename = "test.xlsx"
            result = await writer.write_content(file_content, filename, tmpdir)
            
            assert result["success"] is True
            assert os.path.exists(result["file_path"])
    
    def test_content_extraction_from_tags(self):
        """
        Test that content can be extracted correctly from tags
        """
        content = f"""Introduction text{FILE_START_TAG}
# File Content
This is the actual file content.
{FILE_END_TAG}
Conclusion text"""
        
        parts = content.split(FILE_START_TAG)
        assert len(parts) == 2
        
        before_and_file = parts[1].split(FILE_END_TAG)
        file_content = before_and_file[0].strip()
        after_content = before_and_file[1].strip() if len(before_and_file) > 1 else ""
        
        assert "# File Content" in file_content
        assert "This is the actual file content" in file_content
        assert "Introduction text" in parts[0]
        assert "Conclusion text" in after_content

