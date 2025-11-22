"""
Vector Database Service
Handles vector database operations with support for local ChromaDB and future Pinecone integration
"""

import os
import json
import logging
import shutil
from typing import List, Dict, Any, Optional, Tuple
from abc import ABC, abstractmethod
import numpy as np
from openai import OpenAI
from app.core.config import settings

# Disable ChromaDB telemetry before any imports
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"

logger = logging.getLogger(__name__)

# Suppress ChromaDB telemetry warnings
import warnings
warnings.filterwarnings("ignore", message=".*telemetry.*")
warnings.filterwarnings("ignore", message=".*posthog.*")

# Suppress ChromaDB telemetry logging
import logging

class ChromaDBTelemetryFilter(logging.Filter):
    """Filter to suppress ChromaDB telemetry errors"""
    def filter(self, record):
        return not (
            "telemetry" in record.getMessage().lower() or
            "posthog" in record.getMessage().lower() or
            "CollectionAddEvent" in record.getMessage()
        )

# Apply filter to ChromaDB loggers
chromadb_logger = logging.getLogger("chromadb.telemetry.product.posthog")
chromadb_logger.setLevel(logging.CRITICAL)
chromadb_logger.disabled = True
chromadb_logger.addFilter(ChromaDBTelemetryFilter())

# Also apply to root logger to catch any missed telemetry messages
root_logger = logging.getLogger()
root_logger.addFilter(ChromaDBTelemetryFilter())


class VectorDatabaseInterface(ABC):
    """
    Abstract interface for vector database operations.
    This allows easy switching between different vector database implementations.
    """
    
    @abstractmethod
    async def create_collection(self, collection_name: str, dimension: int) -> bool:
        """
        Create a new collection in the vector database.
        
        Args:
            collection_name: Name of the collection to create
            dimension: Dimension of the vectors
            
        Returns:
            bool: True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def add_embeddings(self, collection_name: str, embeddings: List[Dict[str, Any]]) -> bool:
        """
        Add embeddings to a collection.
        
        Args:
            collection_name: Name of the collection
            embeddings: List of embedding dictionaries with id, vector, and metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def search_similar(self, collection_name: str, query_vector: List[float], 
                           top_k: int = 5, filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in a collection.
        
        Args:
            collection_name: Name of the collection to search
            query_vector: Query vector for similarity search
            top_k: Number of similar vectors to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar vectors with metadata
        """
        pass
    
    @abstractmethod
    async def delete_embeddings(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete embeddings by IDs.
        
        Args:
            collection_name: Name of the collection
            ids: List of IDs to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        pass


class ChromaDBVectorDatabase(VectorDatabaseInterface):
    """
    ChromaDB implementation of vector database interface.
    Uses local ChromaDB for vector storage and retrieval.
    """
    
    def __init__(self):
        """
        Initialize ChromaDB vector database with lazy initialization.
        """
        self._client = None
        self._initialized = False
        
    def _ensure_client(self):
        """
        Ensure ChromaDB client is initialized (lazy initialization).
        """
        if self._client is None and not self._initialized:
            try:
                from chromadb import PersistentClient
                
                # Disable ChromaDB telemetry completely
                os.environ["ANONYMIZED_TELEMETRY"] = "False"
                os.environ["CHROMA_TELEMETRY"] = "False"
                
                # Ensure data directory exists
                os.makedirs(settings.vector_db_path, exist_ok=True)
                
                # Create ChromaDB client with new configuration (ChromaDB 0.4.0+)
                # Use PersistentClient for local persistence
                self._client = PersistentClient(path=settings.vector_db_path)
                self._initialized = True
                
                logger.info(f"ChromaDB initialized at {settings.vector_db_path}")
            except ImportError:
                logger.error("ChromaDB not installed. Please install with: pip install chromadb")
                self._initialized = True  # Mark as initialized to avoid retry loops
                self._client = None
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB: {str(e)}")
                self._initialized = True  # Mark as initialized to avoid retry loops
                self._client = None
        
        return self._client
    
    @property
    def client(self):
        """Get ChromaDB client with lazy initialization."""
        client = self._ensure_client()
        if client is None:
            logger.error("ChromaDB client is not available. Vector database operations will fail.")
        return client
    
    async def create_collection(self, collection_name: str, dimension: int) -> bool:
        """
        Create a new collection in ChromaDB.
        
        Args:
            collection_name: Name of the collection to create
            dimension: Dimension of the vectors
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            client = self.client
            if client is None:
                logger.error(f"Cannot create collection {collection_name}: ChromaDB client is not available")
                return False
            # Use get_or_create_collection for the new API
            collection = client.get_or_create_collection(
                name=collection_name,
                metadata={"dimension": dimension}
            )
            logger.info(f"Collection {collection_name} ready with dimension {dimension}")
            return True
        except Exception as e:
            logger.error(f"Failed to create collection {collection_name}: {str(e)}")
            return False
    
    async def add_embeddings(self, collection_name: str, embeddings: List[Dict[str, Any]]) -> bool:
        """
        Add embeddings to a ChromaDB collection.
        
        Args:
            collection_name: Name of the collection
            embeddings: List of embedding dictionaries with id, vector, and metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            client = self.client
            print("--------client-----------", client)
            if client is None:
                logger.error(f"Cannot add embeddings to collection {collection_name}: ChromaDB client is not available")
                return False
            collection = client.get_or_create_collection(collection_name)
            
            # Prepare data for ChromaDB
            ids = [emb["id"] for emb in embeddings]
            vectors = [emb["vector"] for emb in embeddings]
            metadatas = [emb.get("metadata", {}) for emb in embeddings]
            documents = [emb.get("document", "") for emb in embeddings]
            
            collection.add(
                ids=ids,
                embeddings=vectors,
                metadatas=metadatas,
                documents=documents
            )
            
            logger.info(f"Added {len(embeddings)} embeddings to collection {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add embeddings to collection {collection_name}: {str(e)}")
            print("-------error adding embeddings------", str(e))
            return False
    
    async def search_similar(self, collection_name: str, query_vector: List[float], 
                           top_k: int = 5, filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in ChromaDB collection.
        
        Args:
            collection_name: Name of the collection to search
            query_vector: Query vector for similarity search
            top_k: Number of similar vectors to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar vectors with metadata
        """
        try:
            client = self.client
            print("--------client in search-----------", client)
            if client is None:
                logger.error(f"Cannot search in collection {collection_name}: ChromaDB client is not available")
                return []
            collection = client.get_or_create_collection(collection_name)
            
            # Prepare where clause for metadata filtering
            where_clause = None
            if filter_metadata:
                where_clause = filter_metadata
            
            results = collection.query(
                query_embeddings=[query_vector],
                n_results=top_k,
                where=where_clause
            )
            
            # Format results
            similar_vectors = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    similar_vectors.append({
                        "id": results["ids"][0][i],
                        "distance": results["distances"][0][i] if "distances" in results else None,
                        "metadata": results["metadatas"][0][i] if "metadatas" in results else {},
                        "document": results["documents"][0][i] if "documents" in results else ""
                    })
            
            logger.info(f"Found {len(similar_vectors)} similar vectors in collection {collection_name}")
            return similar_vectors
        except Exception as e:
            logger.error(f"Failed to search in collection {collection_name}: {str(e)}")
            return []
    
    async def delete_embeddings(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete embeddings by IDs from ChromaDB collection.
        
        Args:
            collection_name: Name of the collection
            ids: List of IDs to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            client = self.client
            if client is None:
                logger.error(f"Cannot delete embeddings from collection {collection_name}: ChromaDB client is not available")
                return False
            collection = client.get_or_create_collection(collection_name)
            collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} embeddings from collection {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings from collection {collection_name}: {str(e)}")
            return False


class PineconeVectorDatabase(VectorDatabaseInterface):
    """
    Pinecone implementation of vector database interface.
    For future integration with Pinecone cloud service.
    """
    
    def __init__(self):
        """
        Initialize Pinecone vector database.
        """
        try:
            import pinecone
            
            if not settings.pinecone_api_key:
                raise ValueError("Pinecone API key not configured")
            
            pinecone.init(
                api_key=settings.pinecone_api_key,
                environment=settings.pinecone_environment
            )
            
            self.index = pinecone.Index(settings.pinecone_index_name)
            logger.info(f"Pinecone initialized with index {settings.pinecone_index_name}")
        except ImportError:
            logger.error("Pinecone client not installed. Please install with: pip install pinecone-client")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {str(e)}")
            raise
    
    async def create_collection(self, collection_name: str, dimension: int) -> bool:
        """
        Create a new index in Pinecone.
        
        Args:
            collection_name: Name of the index to create
            dimension: Dimension of the vectors
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            import pinecone
            
            # Check if index already exists
            if collection_name in pinecone.list_indexes():
                logger.info(f"Index {collection_name} already exists")
                return True
            
            pinecone.create_index(
                name=collection_name,
                dimension=dimension,
                metric="cosine"
            )
            logger.info(f"Created Pinecone index {collection_name} with dimension {dimension}")
            return True
        except Exception as e:
            logger.error(f"Failed to create Pinecone index {collection_name}: {str(e)}")
            return False
    
    async def add_embeddings(self, collection_name: str, embeddings: List[Dict[str, Any]]) -> bool:
        """
        Add embeddings to a Pinecone index.
        
        Args:
            collection_name: Name of the index
            embeddings: List of embedding dictionaries with id, vector, and metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Prepare vectors for Pinecone
            vectors = []
            for emb in embeddings:
                vectors.append({
                    "id": emb["id"],
                    "values": emb["vector"],
                    "metadata": emb.get("metadata", {})
                })
            
            self.index.upsert(vectors=vectors)
            logger.info(f"Added {len(embeddings)} embeddings to Pinecone index {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add embeddings to Pinecone index {collection_name}: {str(e)}")
            return False
    
    async def search_similar(self, collection_name: str, query_vector: List[float], 
                           top_k: int = 5, filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in Pinecone index.
        
        Args:
            collection_name: Name of the index to search
            query_vector: Query vector for similarity search
            top_k: Number of similar vectors to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar vectors with metadata
        """
        try:
            results = self.index.query(
                vector=query_vector,
                top_k=top_k,
                filter=filter_metadata,
                include_metadata=True
            )
            
            # Format results
            similar_vectors = []
            for match in results.matches:
                similar_vectors.append({
                    "id": match.id,
                    "distance": match.score,
                    "metadata": match.metadata or {},
                    "document": match.metadata.get("document", "") if match.metadata else ""
                })
            
            logger.info(f"Found {len(similar_vectors)} similar vectors in Pinecone index {collection_name}")
            return similar_vectors
        except Exception as e:
            logger.error(f"Failed to search in Pinecone index {collection_name}: {str(e)}")
            return []
    
    async def delete_embeddings(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete embeddings by IDs from Pinecone index.
        
        Args:
            collection_name: Name of the index
            ids: List of IDs to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.index.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} embeddings from Pinecone index {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings from Pinecone index {collection_name}: {str(e)}")
            return False


class VectorDatabaseService:
    """
    Main vector database service that handles embedding generation and vector operations.
    """
    
    def __init__(self):
        """
        Initialize vector database service with lazy initialization.
        """
        self.embedding_model = settings.embedding_model
        self.embedding_dimension = settings.embedding_dimension
        self.top_k = settings.vector_search_top_k
        
        # Initialize OpenAI client for embeddings
        self.openai_client = OpenAI(api_key=settings.openai_api_key)
        
        # Lazy initialization of vector database
        self._vector_db = None
        self._vector_db_initialized = False
        
    def _ensure_vector_db(self):
        """
        Ensure vector database is initialized (lazy initialization).
        """
        if self._vector_db is None and not self._vector_db_initialized:
            try:
                # Initialize vector database based on configuration
                if settings.vector_db_type == "pinecone":
                    self._vector_db = PineconeVectorDatabase()
                else:
                    self._vector_db = ChromaDBVectorDatabase()
                
                self._vector_db_initialized = True
                logger.info(f"Vector database service initialized with {settings.vector_db_type}")
            except Exception as e:
                logger.error(f"Failed to initialize vector database: {str(e)}")
                self._vector_db_initialized = True  # Mark as initialized to avoid retry loops
                raise
        
        return self._vector_db
    
    @property
    def vector_db(self):
        """Get vector database with lazy initialization."""
        return self._ensure_vector_db()
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for given text using OpenAI.
        
        Args:
            text: Text to generate embedding for
            
        Returns:
            List of float values representing the embedding
        """
        try:
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}")
            raise
    
    async def store_conversation_embedding(self, conversation_uuid: str, message_uuid: str, 
                                         content: str, content_type: str, 
                                         metadata: Optional[Dict] = None) -> bool:
        """
        Store conversation embedding in vector database.
        
        Args:
            conversation_uuid: UUID of the conversation
            message_uuid: UUID of the message
            content: Content to embed
            content_type: Type of content ('user_message' or 'ai_response')
            metadata: Optional metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Generate embedding
            embedding_vector = await self.generate_embedding(content)
            
            # Prepare embedding data
            embedding_id = f"{conversation_uuid}_{message_uuid}"
            embedding_data = {
                "id": embedding_id,
                "vector": embedding_vector,
                "document": content,
                "metadata": {
                    "conversation_uuid": conversation_uuid,
                    "message_uuid": message_uuid,
                    "content_type": content_type,
                    "embedding_model": self.embedding_model,
                    **(metadata or {})
                }
            }
            
            # Store in vector database
            success = await self.vector_db.add_embeddings(
                collection_name=conversation_uuid,
                embeddings=[embedding_data]
            )
            
            if success:
                logger.info(f"Stored embedding for message {message_uuid} in conversation {conversation_uuid}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to store conversation embedding: {str(e)}")
            return False
    
    async def search_conversation_context(self, conversation_uuid: str, query: str, 
                                        top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a conversation.
        
        Args:
            conversation_uuid: UUID of the conversation to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            
        Returns:
            List of relevant context with metadata
        """
        try:
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)
            
            # Search for similar vectors
            similar_vectors = await self.vector_db.search_similar(
                collection_name=conversation_uuid,
                query_vector=query_embedding,
                top_k=top_k or self.top_k
            )
            
            logger.info(f"Found {len(similar_vectors)} relevant contexts for query in conversation {conversation_uuid}")
            return similar_vectors
        except Exception as e:
            logger.error(f"Failed to search conversation context: {str(e)}")
            return []
    
    async def ensure_conversation_collection(self, conversation_uuid: str) -> bool:
        """
        Ensure that a collection exists for the given conversation.
        
        Args:
            conversation_uuid: UUID of the conversation
            
        Returns:
            bool: True if collection exists or was created successfully
        """
        try:
            return await self.vector_db.create_collection(
                collection_name=conversation_uuid,
                dimension=self.embedding_dimension
            )
        except Exception as e:
            logger.error(f"Failed to ensure conversation collection {conversation_uuid}: {str(e)}")
            return False
    
    async def delete_conversation_embeddings(self, conversation_uuid: str, message_uuids: List[str]) -> bool:
        """
        Delete specific message embeddings from a conversation.
        
        Args:
            conversation_uuid: UUID of the conversation
            message_uuids: List of message UUIDs to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Prepare IDs for deletion
            ids_to_delete = [f"{conversation_uuid}_{msg_uuid}" for msg_uuid in message_uuids]
            
            return await self.vector_db.delete_embeddings(
                collection_name=conversation_uuid,
                ids=ids_to_delete
            )
        except Exception as e:
            logger.error(f"Failed to delete conversation embeddings: {str(e)}")
            return False
    
    async def store_project_embedding(self, project_uuid: str, file_uuid: str, 
                                     content: str, content_type: str, 
                                     metadata: Optional[Dict] = None) -> bool:
        """
        Store project embedding in vector database.
        
        Args:
            project_uuid: UUID of the project
            file_uuid: UUID of the file
            content: Content to embed
            content_type: Type of content ('file_content')
            metadata: Optional metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Generate embedding
            embedding_vector = await self.generate_embedding(content)
            
            # Prepare embedding data
            embedding_id = f"{project_uuid}_{file_uuid}"
            embedding_data = {
                "id": embedding_id,
                "vector": embedding_vector,
                "document": content,
                "metadata": {
                    "project_uuid": project_uuid,
                    "file_uuid": file_uuid,
                    "content_type": content_type,
                    "embedding_model": self.embedding_model,
                    **(metadata or {})
                }
            }
            
            # Store in vector database
            success = await self.vector_db.add_embeddings(
                collection_name=project_uuid,
                embeddings=[embedding_data]
            )
            print("-------store project embedding result success------", success)
            if success:
                logger.info(f"Stored embedding for file {file_uuid} in project {project_uuid}")
            
            return success
        except Exception as e:
            print("-------error storing project embedding------", str(e))
            logger.error(f"Failed to store project embedding: {str(e)}")
            return False
    
    async def search_project_context(self, project_uuid: str, query: str, 
                                    top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a project.
        
        Args:
            project_uuid: UUID of the project to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            
        Returns:
            List of relevant context with metadata
        """
        try:
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)
            
            # Search for similar vectors
            similar_vectors = await self.vector_db.search_similar(
                collection_name=project_uuid,
                query_vector=query_embedding,
                top_k=top_k or self.top_k
            )
            
            logger.info(f"Found {len(similar_vectors)} relevant contexts for query in project {project_uuid}")
            return similar_vectors
        except Exception as e:
            logger.error(f"Failed to search project context: {str(e)}")
            return []
    
    async def ensure_project_collection(self, project_uuid: str) -> bool:
        """
        Ensure that a collection exists for the given project.
        
        Args:
            project_uuid: UUID of the project
            
        Returns:
            bool: True if collection exists or was created successfully
        """
        try:
            return await self.vector_db.create_collection(
                collection_name=project_uuid,
                dimension=self.embedding_dimension
            )
        except Exception as e:
            logger.error(f"Failed to ensure project collection {project_uuid}: {str(e)}")
            return False
    
    async def delete_project_embeddings(self, project_uuid: str, file_uuids: List[str]) -> bool:
        """
        Delete specific file embeddings from a project.
        
        Args:
            project_uuid: UUID of the project
            file_uuids: List of file UUIDs to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Prepare IDs for deletion
            ids_to_delete = [f"{project_uuid}_{file_uuid}" for file_uuid in file_uuids]
            
            return await self.vector_db.delete_embeddings(
                collection_name=project_uuid,
                ids=ids_to_delete
            )
        except Exception as e:
            logger.error(f"Failed to delete project embeddings: {str(e)}")
            return False


# Global instance
vector_db_service = VectorDatabaseService()
