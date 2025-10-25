"""
Startup command to disable ChromaDB telemetry
This command sets environment variables to disable ChromaDB telemetry globally
"""

import os
import logging

logger = logging.getLogger(__name__)

def disable_chromadb_telemetry():
    """
    Disable ChromaDB telemetry by setting environment variables.
    This should be called early in the application startup process.
    """
    try:
        # Set environment variables to disable telemetry
        os.environ["ANONYMIZED_TELEMETRY"] = "False"
        os.environ["CHROMA_TELEMETRY"] = "False"
        os.environ["CHROMA_DB_IMPL"] = "duckdb+parquet"
        
        # Also set ChromaDB specific environment variables
        os.environ["CHROMA_SERVER_NOFILE"] = "1"
        os.environ["CHROMA_SERVER_HOST"] = "localhost"
        os.environ["CHROMA_SERVER_HTTP_PORT"] = "8000"
        
        logger.info("ChromaDB telemetry disabled successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to disable ChromaDB telemetry: {str(e)}")
        return False

if __name__ == "__main__":
    disable_chromadb_telemetry()
