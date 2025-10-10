#!/usr/bin/env python3
"""
Markdown to HTML Converter Script
Converts all .md files in the docs directory to properly formatted HTML files
and removes the original markdown files after successful conversion.
"""

import os
import sys
import glob
import markdown
from pathlib import Path
from typing import List, Tuple
import argparse
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('md_to_html_conversion.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class MarkdownToHTMLConverter:
    """Converts markdown files to HTML with proper formatting and styling."""
    
    def __init__(self, docs_dir: str = "docs"):
        self.docs_dir = Path(docs_dir)
        self.converted_files = []
        self.failed_files = []
        
        # Configure markdown with extensions for better HTML output
        self.md = markdown.Markdown(
            extensions=[
                'markdown.extensions.extra',
                'markdown.extensions.codehilite',
                'markdown.extensions.toc',
                'markdown.extensions.tables',
                'markdown.extensions.fenced_code',
                'markdown.extensions.attr_list',
                'markdown.extensions.def_list',
                'markdown.extensions.nl2br',
                'markdown.extensions.sane_lists'
            ],
            extension_configs={
                'markdown.extensions.codehilite': {
                    'css_class': 'highlight',
                    'use_pygments': False
                },
                'markdown.extensions.toc': {
                    'permalink': True,
                    'permalink_title': 'Link to this section'
                }
            }
        )
    
    def get_html_template(self, title: str, content: str) -> str:
        """Generate a complete HTML document with proper styling."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f8f9fa;
        }}
        
        .container {{
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }}
        
        h2 {{
            color: #34495e;
            border-bottom: 2px solid #ecf0f1;
            padding-bottom: 8px;
            margin-top: 40px;
            margin-bottom: 20px;
        }}
        
        h3 {{
            color: #2c3e50;
            margin-top: 30px;
            margin-bottom: 15px;
        }}
        
        h4, h5, h6 {{
            color: #34495e;
            margin-top: 25px;
            margin-bottom: 10px;
        }}
        
        p {{
            margin-bottom: 16px;
            text-align: justify;
        }}
        
        code {{
            background-color: #f4f4f4;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
            font-size: 0.9em;
            color: #e74c3c;
        }}
        
        pre {{
            background-color: #2d3748;
            color: #e2e8f0;
            padding: 20px;
            border-radius: 8px;
            overflow-x: auto;
            margin: 20px 0;
            border-left: 4px solid #3498db;
        }}
        
        pre code {{
            background: none;
            color: inherit;
            padding: 0;
            border-radius: 0;
        }}
        
        blockquote {{
            border-left: 4px solid #3498db;
            margin: 20px 0;
            padding: 10px 20px;
            background-color: #f8f9fa;
            color: #555;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background: white;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        
        th, td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        
        th {{
            background-color: #3498db;
            color: white;
            font-weight: 600;
        }}
        
        tr:nth-child(even) {{
            background-color: #f8f9fa;
        }}
        
        tr:hover {{
            background-color: #e3f2fd;
        }}
        
        ul, ol {{
            margin: 16px 0;
            padding-left: 30px;
        }}
        
        li {{
            margin-bottom: 8px;
        }}
        
        a {{
            color: #3498db;
            text-decoration: none;
            border-bottom: 1px solid transparent;
            transition: border-bottom 0.3s ease;
        }}
        
        a:hover {{
            border-bottom: 1px solid #3498db;
        }}
        
        .highlight {{
            background-color: #fff3cd;
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid #ffc107;
            margin: 20px 0;
        }}
        
        .toc {{
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 5px;
            padding: 20px;
            margin: 20px 0;
        }}
        
        .toc h2 {{
            margin-top: 0;
            color: #495057;
        }}
        
        .toc ul {{
            list-style-type: none;
            padding-left: 0;
        }}
        
        .toc li {{
            margin-bottom: 5px;
        }}
        
        .toc a {{
            color: #495057;
            text-decoration: none;
        }}
        
        .toc a:hover {{
            color: #3498db;
        }}
        
        hr {{
            border: none;
            height: 2px;
            background: linear-gradient(to right, #3498db, #2ecc71);
            margin: 40px 0;
        }}
        
        .footer {{
            margin-top: 50px;
            padding-top: 20px;
            border-top: 1px solid #dee2e6;
            color: #6c757d;
            text-align: center;
            font-size: 0.9em;
        }}
        
        @media (max-width: 768px) {{
            body {{
                padding: 10px;
            }}
            
            .container {{
                padding: 20px;
            }}
            
            table {{
                font-size: 0.9em;
            }}
            
            th, td {{
                padding: 8px 10px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        {content}
        <div class="footer">
            <p>Generated from Markdown • Midora AI Backend Documentation</p>
        </div>
    </div>
</body>
</html>"""
    
    def extract_title_from_content(self, content: str) -> str:
        """Extract title from markdown content (first h1 or filename)."""
        lines = content.split('\n')
        for line in lines:
            if line.startswith('# '):
                return line[2:].strip()
        return "Documentation"
    
    def convert_file(self, md_file_path: Path) -> Tuple[bool, str]:
        """Convert a single markdown file to HTML."""
        try:
            logger.info(f"Converting: {md_file_path}")
            
            # Read markdown content
            with open(md_file_path, 'r', encoding='utf-8') as f:
                md_content = f.read()
            
            # Convert markdown to HTML
            html_content = self.md.convert(md_content)
            
            # Extract title
            title = self.extract_title_from_content(md_content)
            
            # Generate complete HTML document
            full_html = self.get_html_template(title, html_content)
            
            # Create HTML file path
            html_file_path = md_file_path.with_suffix('.html')
            
            # Write HTML file
            with open(html_file_path, 'w', encoding='utf-8') as f:
                f.write(full_html)
            
            logger.info(f"Successfully converted: {md_file_path} -> {html_file_path}")
            return True, str(html_file_path)
            
        except Exception as e:
            error_msg = f"Failed to convert {md_file_path}: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
    
    def find_markdown_files(self) -> List[Path]:
        """Find all markdown files in the docs directory."""
        if not self.docs_dir.exists():
            logger.error(f"Directory {self.docs_dir} does not exist")
            return []
        
        md_files = list(self.docs_dir.glob("*.md"))
        logger.info(f"Found {len(md_files)} markdown files in {self.docs_dir}")
        return md_files
    
    def convert_all_files(self, remove_md: bool = True) -> dict:
        """Convert all markdown files to HTML."""
        md_files = self.find_markdown_files()
        
        if not md_files:
            logger.warning("No markdown files found to convert")
            return {"converted": [], "failed": []}
        
        logger.info(f"Starting conversion of {len(md_files)} files...")
        
        for md_file in md_files:
            success, result = self.convert_file(md_file)
            
            if success:
                self.converted_files.append(result)
                # Remove original markdown file if requested
                if remove_md:
                    try:
                        md_file.unlink()
                        logger.info(f"Removed original markdown file: {md_file}")
                    except Exception as e:
                        logger.warning(f"Could not remove {md_file}: {str(e)}")
            else:
                self.failed_files.append(result)
        
        return {
            "converted": self.converted_files,
            "failed": self.failed_files
        }
    
    def print_summary(self, results: dict):
        """Print conversion summary."""
        converted_count = len(results["converted"])
        failed_count = len(results["failed"])
        total_count = converted_count + failed_count
        
        print("\n" + "="*60)
        print("MARKDOWN TO HTML CONVERSION SUMMARY")
        print("="*60)
        print(f"Total files processed: {total_count}")
        print(f"Successfully converted: {converted_count}")
        print(f"Failed conversions: {failed_count}")
        
        if results["converted"]:
            print(f"\n✅ Successfully converted files:")
            for file_path in results["converted"]:
                print(f"   • {file_path}")
        
        if results["failed"]:
            print(f"\n❌ Failed conversions:")
            for error in results["failed"]:
                print(f"   • {error}")
        
        print("="*60)
        
        if failed_count == 0:
            print("🎉 All files converted successfully!")
        else:
            print(f"⚠️  {failed_count} files failed to convert. Check the log for details.")

def main():
    """Main function to run the converter."""
    parser = argparse.ArgumentParser(description="Convert markdown files to HTML")
    parser.add_argument(
        "--docs-dir", 
        default="docs", 
        help="Directory containing markdown files (default: docs)"
    )
    parser.add_argument(
        "--keep-md", 
        action="store_true", 
        help="Keep original markdown files after conversion"
    )
    parser.add_argument(
        "--dry-run", 
        action="store_true", 
        help="Show what would be converted without actually converting"
    )
    
    args = parser.parse_args()
    
    # Validate docs directory
    docs_path = Path(args.docs_dir)
    if not docs_path.exists():
        logger.error(f"Directory '{args.docs_dir}' does not exist")
        sys.exit(1)
    
    if args.dry_run:
        converter = MarkdownToHTMLConverter(args.docs_dir)
        md_files = converter.find_markdown_files()
        print(f"Dry run: Found {len(md_files)} markdown files to convert:")
        for md_file in md_files:
            print(f"  • {md_file}")
        return
    
    # Create converter and run conversion
    converter = MarkdownToHTMLConverter(args.docs_dir)
    results = converter.convert_all_files(remove_md=not args.keep_md)
    converter.print_summary(results)
    
    # Exit with appropriate code
    if results["failed"]:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()





