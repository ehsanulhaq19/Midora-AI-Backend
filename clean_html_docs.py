#!/usr/bin/env python3
"""
Script to clean up HTML documentation files by removing:
- DOCTYPE declaration
- html, head, body tags
- style tags and CSS
- container div wrapper
- meta tags
- title tags
"""

import os
import re
from pathlib import Path

def clean_html_file(file_path):
    """Clean a single HTML file by removing HTML structure and styling."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Remove DOCTYPE declaration
        content = re.sub(r'<!DOCTYPE html>', '', content, flags=re.IGNORECASE)
        
        # Remove html tag (opening and closing)
        content = re.sub(r'<html[^>]*>', '', content, flags=re.IGNORECASE)
        content = re.sub(r'</html>', '', content, flags=re.IGNORECASE)
        
        # Remove head tag and everything inside it
        content = re.sub(r'<head[^>]*>.*?</head>', '', content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove body tag (opening and closing)
        content = re.sub(r'<body[^>]*>', '', content, flags=re.IGNORECASE)
        content = re.sub(r'</body>', '', content, flags=re.IGNORECASE)
        
        # Remove style tags and everything inside them
        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove container div wrapper (opening and closing)
        content = re.sub(r'<div[^>]*class="container"[^>]*>', '', content, flags=re.IGNORECASE)
        content = re.sub(r'</div>', '', content, count=1)  # Remove first closing div (container)
        
        # Remove any remaining meta tags
        content = re.sub(r'<meta[^>]*>', '', content, flags=re.IGNORECASE)
        
        # Remove title tags
        content = re.sub(r'<title[^>]*>.*?</title>', '', content, flags=re.IGNORECASE | re.DOTALL)
        
        # Clean up extra whitespace and newlines
        content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)  # Replace multiple newlines with double newlines
        content = content.strip()
        
        # Write the cleaned content back
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✓ Cleaned: {file_path}")
        return True
        
    except Exception as e:
        print(f"✗ Error cleaning {file_path}: {e}")
        return False

def main():
    """Main function to clean all HTML files in the docs directory."""
    docs_dir = Path(__file__).parent / "docs"
    
    if not docs_dir.exists():
        print(f"Error: {docs_dir} does not exist")
        return
    
    html_files = list(docs_dir.glob("*.html"))
    
    if not html_files:
        print("No HTML files found in docs directory")
        return
    
    print(f"Found {len(html_files)} HTML files to clean...")
    
    success_count = 0
    for html_file in html_files:
        if clean_html_file(html_file):
            success_count += 1
    
    print(f"\nCompleted: {success_count}/{len(html_files)} files cleaned successfully")

if __name__ == "__main__":
    main()





