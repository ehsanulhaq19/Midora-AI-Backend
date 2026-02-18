import chromadb
from chromadb.config import Settings

# Test ChromaDB initialization
try:
    settings = Settings(
        anonymized_telemetry=False,
        allow_reset=True,
        is_persistent=True
    )
    
    client = chromadb.PersistentClient(
        path="./data/vector_db",
        settings=settings
    )
    
    print("✓ ChromaDB initialized successfully")
    print(f"Collections: {client.list_collections()}")
    
except Exception as e:
    print(f"✗ ChromaDB initialization failed: {e}")
    import traceback
    traceback.print_exc()