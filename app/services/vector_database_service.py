"""
Vector Database Service
Handles vector database operations with Qdrant for local and cloud deployments
"""

import os
import json
import logging
import uuid
import hashlib
from typing import List, Dict, Any, Optional, Tuple, Union
from abc import ABC, abstractmethod
import numpy as np
from openai import OpenAI
from app.core.config import settings
from app.services.ai_provider_key_service import AIProviderKeyService
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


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


class QdrantVectorDatabase(VectorDatabaseInterface):
    """
    Qdrant implementation of vector database interface.
    Uses local Qdrant or Qdrant Cloud for vector storage and retrieval.
    """
    
    # UUID namespace for generating consistent UUIDs from string IDs
    UUID_NAMESPACE = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')
    
    def __init__(self):
        """
        Initialize Qdrant vector database with lazy initialization.
        """
        self._client = None
        self._collections = {}
        self._initialized = False
        self._init_error = None
    
    def _string_to_uuid(self, string_id: str) -> uuid.UUID:
        """
        Convert a string ID to a UUID using UUID5 (SHA-1 based).
        This ensures consistent UUID generation from the same string.
        
        Args:
            string_id: String identifier to convert
            
        Returns:
            UUID: Valid UUID generated from the string
        """
        return uuid.uuid5(self.UUID_NAMESPACE, string_id)
        
    def _ensure_client(self):
        """
        Ensure Qdrant client is initialized (lazy initialization).
        """
        if self._client is None and not self._initialized:
            try:
                from qdrant_client import QdrantClient
                from qdrant_client.models import Distance, VectorParams
                
                # Check if using Qdrant Cloud or local Qdrant
                if settings.qdrant_url and settings.qdrant_api_key:
                    logger.info(f"Connecting to Qdrant Cloud at {settings.qdrant_url}")
                    self._client = QdrantClient(
                        url=settings.qdrant_url,
                        api_key=settings.qdrant_api_key,
                    )
                else:
                    # Use local Qdrant
                    logger.info(f"Initializing local Qdrant at {settings.vector_db_path}")
                    os.makedirs(settings.vector_db_path, exist_ok=True)
                    self._client = QdrantClient(
                        path=settings.vector_db_path
                    )
                
                self._initialized = True
                logger.info(f"✓ Qdrant initialized successfully")
                
                # Test the connection
                try:
                    collections_response = self._client.get_collections()
                    collections_list = collections_response.collections if hasattr(collections_response, 'collections') else []
                    logger.info(f"✓ Qdrant connection verified. Found {len(collections_list)} collections.")
                except Exception as test_error:
                    logger.warning(f"Qdrant initialized but connection test failed: {str(test_error)}")
                
                return self._client
                
            except ImportError as ie:
                error_msg = "Qdrant client not installed. Please install with: pip install qdrant-client"
                logger.error(error_msg)
                self._initialized = True
                self._init_error = error_msg
                return None
            except Exception as e:
                error_msg = f"Failed to initialize Qdrant: {str(e)}"
                logger.error(error_msg)
                import traceback
                logger.error(f"Full traceback:\n{traceback.format_exc()}")
                
                logger.error("\nDiagnostic Information:")
                logger.error(f"- Qdrant URL: {settings.qdrant_url or 'Not set (using local)'}")
                logger.error(f"- Data path: {settings.vector_db_path}")
                logger.error(f"- Path exists: {os.path.exists(settings.vector_db_path)}")
                
                self._initialized = True
                self._init_error = error_msg
                return None
        
        if self._client is None and self._init_error:
            logger.error(f"Qdrant initialization failed: {self._init_error}")
        
        return self._client
    
    @property
    def client(self):
        """Get Qdrant client with lazy initialization."""
        return self._ensure_client()
    
    async def create_collection(self, collection_name: str, dimension: int) -> bool:
        """
        Create a new collection in Qdrant.
        
        Args:
            collection_name: Name of the collection to create
            dimension: Dimension of the vectors
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from qdrant_client.models import Distance, VectorParams
            
            client = self.client
            if client is None:
                logger.error(f"Cannot create collection {collection_name}: Qdrant client is not available")
                return False
            
            # Check if collection already exists
            try:
                existing_collection = client.get_collection(collection_name)
                if existing_collection:
                    logger.info(f"Collection {collection_name} already exists with dimension {existing_collection.config.params.vectors.size}")
                    return True
            except Exception:
                pass
            
            # Create new collection
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE
                )
            )
            
            logger.info(f"Collection {collection_name} created successfully with dimension {dimension}")
            return True
        except Exception as e:
            logger.error(f"Failed to create collection {collection_name}: {str(e)}")
            return False
    
    async def add_embeddings(self, collection_name: str, embeddings: List[Dict[str, Any]]) -> bool:
        """
        Add embeddings to a Qdrant collection.
        
        Args:
            collection_name: Name of the collection
            embeddings: List of embedding dictionaries with id, vector, and metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from qdrant_client.models import PointStruct
            
            client = self.client
            if client is None:
                logger.error(f"Cannot add embeddings to collection {collection_name}: Qdrant client is not available")
                return False
            
            # Ensure collection exists
            await self.create_collection(collection_name, len(embeddings[0]["vector"]) if embeddings else 1536)
            
            # Prepare points for Qdrant
            points = []
            for emb in embeddings:
                # Store document content in metadata
                metadata = emb.get("metadata", {}).copy()
                if "document" in emb:
                    metadata["document"] = emb["document"]
                
                # Store original ID in metadata for reference
                original_id = emb["id"]
                metadata["original_id"] = original_id
                
                # Convert string ID to UUID for Qdrant
                # Qdrant requires valid UUID format for point IDs
                try:
                    # Try to parse as UUID first
                    point_id = uuid.UUID(original_id)
                except (ValueError, AttributeError):
                    # If not a valid UUID, generate one from the string
                    point_id = self._string_to_uuid(original_id)
                
                points.append(
                    PointStruct(
                        id=str(point_id),
                        vector=emb["vector"],
                        payload=metadata
                    )
                )
            
            # Upsert points to Qdrant
            client.upsert(
                collection_name=collection_name,
                points=points
            )
            
            logger.info(f"Added {len(embeddings)} embeddings to collection {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add embeddings to collection {collection_name}: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return False
    
    async def search_similar(self, collection_name: str, query_vector: List[float], 
                           top_k: int = 5, filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in Qdrant collection.
        
        Args:
            collection_name: Name of the collection to search
            query_vector: Query vector for similarity search
            top_k: Number of similar vectors to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar vectors with metadata
        """
        try:
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            client = self.client
            if client is None:
                logger.error(f"Cannot search in collection {collection_name}: Qdrant client is not available")
                return []
            
            # Build filter if metadata filter is provided
            query_filter = None
            if filter_metadata:
                conditions = []
                for key, value in filter_metadata.items():
                    conditions.append(
                        FieldCondition(key=key, match=MatchValue(value=value))
                    )
                if conditions:
                    query_filter = Filter(must=conditions)
            
            # Search in Qdrant
            search_results = client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter
            )
            
            # Format results
            similar_vectors = []
            for result in search_results:
                payload = result.payload or {}
                # Use original_id if available, otherwise use the Qdrant UUID
                original_id = payload.get("original_id", result.id)
                similar_vectors.append({
                    "id": original_id,
                    "distance": result.score if hasattr(result, 'score') else None,
                    "metadata": {k: v for k, v in payload.items() if k not in ["document", "original_id"]},
                    "document": payload.get("document", "")
                })
            
            logger.info(f"Found {len(similar_vectors)} similar vectors in collection {collection_name}")
            return similar_vectors
        except Exception as e:
            logger.error(f"Failed to search in collection {collection_name}: {str(e)}")
            return []
    
    async def delete_embeddings(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete embeddings by IDs from Qdrant collection.
        
        Args:
            collection_name: Name of the collection
            ids: List of IDs to delete (can be original string IDs or UUIDs)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from qdrant_client.models import PointIdsList, Filter, FieldCondition, MatchAny
            
            client = self.client
            if client is None:
                logger.error(f"Cannot delete embeddings from collection {collection_name}: Qdrant client is not available")
                return False
            
            # Convert string IDs to UUIDs
            uuid_ids = []
            for original_id in ids:
                try:
                    # Try to parse as UUID first
                    uuid_id = uuid.UUID(original_id)
                except (ValueError, AttributeError):
                    # If not a valid UUID, generate one from the string
                    uuid_id = self._string_to_uuid(original_id)
                uuid_ids.append(str(uuid_id))
            
            # Delete points from Qdrant using PointIdsList
            client.delete(
                collection_name=collection_name,
                points_selector=PointIdsList(
                    points=uuid_ids
                )
            )
            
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
    
    def __init__(self, db_session: Session = None):
        """
        Initialize vector database service with lazy initialization.
        """
        self.embedding_model = settings.embedding_model
        self.embedding_dimension = settings.embedding_dimension
        self.top_k = settings.vector_search_top_k
        
        # Get database session
        if not db_session:
            from app.core.database import SessionLocal
            db_session = SessionLocal()
            self._own_db_session = True
        else:
            self._own_db_session = False
        
        self.db_session = db_session
        self.provider_key_service = AIProviderKeyService(db_session)
        
        # Initialize OpenAI client for embeddings
        openai_api_key = self.provider_key_service.get_provider_api_key("OpenAI")
        if openai_api_key:
            self.openai_client = OpenAI(api_key=openai_api_key)
        else:
            logger.warning("OpenAI API key not configured in database. Vector embeddings will not be available.")
        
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
                    self._vector_db = QdrantVectorDatabase()
                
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
    
    def close(self):
        """
        Close database session if created by this service.
        Should be called during service cleanup.
        """
        if self._own_db_session and self.db_session:
            try:
                self.db_session.close()
                logger.debug("Vector database service session closed")
            except Exception as e:
                logger.error(f"Error closing database session: {str(e)}")
    
    def __del__(self):
        """Ensure session is closed when service is destroyed."""
        self.close()
    
    async def generate_embedding(self, text: Union[str, List[str]]) -> Union[List[float], List[List[float]]]:
        """
        Generate embedding(s) for given text(s) using OpenAI.
        Supports both single text and bulk text processing.
        
        Args:
            text: Single text string or list of text strings to generate embeddings for
            
        Returns:
            If single text provided: List of float values representing the embedding
            If list of texts provided: List of embedding vectors (each is a list of floats)
        """
        try:
            # Handle both single string and list of strings
            is_bulk = isinstance(text, list)
            input_texts = text if is_bulk else [text]
            
            # Generate embeddings in bulk (OpenAI API supports batch processing)
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=input_texts
            )
            
            # Extract embeddings from response
            embeddings = [item.embedding for item in response.data]
            
            # Return single embedding for single input, list for bulk input
            if is_bulk:
                return embeddings
            else:
                return embeddings[0]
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
                                        top_k: Optional[int] = None,
                                        min_relevance_score: float = 0.0,
                                        content_types: Optional[List[str]] = None,
                                        diversity_factor: float = 0.0) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a conversation with advanced filtering and ranking.
        
        Enhanced search capabilities:
        - Vector similarity search with configurable relevance thresholds
        - Content type filtering (user_message, ai_response)
        - Result diversity to reduce redundancy
        - Relevance score ranking and normalization
        - Temporal relevance consideration
        
        Args:
            conversation_uuid: UUID of the conversation to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            min_relevance_score: Minimum relevance score (0.0-1.0) for filtering results
            content_types: Optional list of content types to filter by (e.g., ['user_message', 'ai_response'])
            diversity_factor: Factor for diversity scoring (0.0 = no diversity, 1.0 = maximum diversity)
            
        Returns:
            List of relevant context with metadata, ranked by relevance
        """
        try:
            # Validate query
            if not query or not query.strip():
                logger.warning(f"Empty query provided for conversation {conversation_uuid}")
                return []
            
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)
            
            # Perform vector similarity search with expanded top_k for filtering
            expanded_top_k = max((top_k or self.top_k) * 2, 20)
            similar_vectors = await self.vector_db.search_similar(
                collection_name=conversation_uuid,
                query_vector=query_embedding,
                top_k=expanded_top_k
            )
            
            if not similar_vectors:
                logger.info(f"No similar vectors found for query in conversation {conversation_uuid}")
                return []
            
            # Normalize relevance scores (convert distance to similarity score 0-1)
            normalized_results = self._normalize_relevance_scores(similar_vectors)
            
            # Filter by minimum relevance score
            filtered_results = self._filter_by_relevance_score(normalized_results, min_relevance_score)
            
            # Filter by content types if specified
            if content_types:
                filtered_results = self._filter_by_content_type(filtered_results, content_types)
            
            # Apply diversity scoring to reduce redundancy
            if diversity_factor > 0.0:
                diverse_results = self._apply_diversity_scoring(filtered_results, diversity_factor)
            else:
                diverse_results = filtered_results
            
            # Sort by relevance score (highest first)
            ranked_results = sorted(diverse_results, key=lambda x: x.get("relevance_score", 0.0), reverse=True)
            
            # Return top_k results
            final_results = ranked_results[:top_k or self.top_k]
            
            logger.info(f"Found {len(final_results)} relevant contexts for query in conversation {conversation_uuid} "
                       f"(filtered from {len(similar_vectors)} initial results)")
            return final_results
            
        except Exception as e:
            logger.error(f"Failed to search conversation context: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    def _normalize_relevance_scores(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalize distance scores to relevance scores (0-1 range).
        Lower distance = higher relevance.
        
        Args:
            results: List of search results with distance scores
            
        Returns:
            Results with added relevance_score field
        """
        try:
            if not results:
                return []
            
            distances = [r.get("distance", 1.0) for r in results]
            max_distance = max(distances) if distances else 1.0
            min_distance = min(distances) if distances else 0.0
            
            # Avoid division by zero
            distance_range = max_distance - min_distance if max_distance > min_distance else 1.0
            
            normalized_results = []
            for result in results:
                distance = result.get("distance", 1.0)
                # Convert distance to relevance score (0-1)
                if distance_range > 0:
                    relevance_score = 1.0 - ((distance - min_distance) / distance_range)
                else:
                    relevance_score = 1.0
                
                result_copy = result.copy()
                result_copy["relevance_score"] = max(0.0, min(1.0, relevance_score))
                normalized_results.append(result_copy)
            
            return normalized_results
        except Exception as e:
            logger.error(f"Failed to normalize relevance scores: {str(e)}")
            return results
    
    def _filter_by_relevance_score(self, results: List[Dict[str, Any]], 
                                  min_score: float) -> List[Dict[str, Any]]:
        """
        Filter results by minimum relevance score.
        
        Args:
            results: List of search results with relevance_score
            min_score: Minimum relevance score threshold (0.0-1.0)
            
        Returns:
            Filtered list of results
        """
        if min_score <= 0.0:
            return results
        
        filtered = [r for r in results if r.get("relevance_score", 0.0) >= min_score]
        logger.debug(f"Filtered {len(results)} results to {len(filtered)} by relevance score threshold {min_score}")
        return filtered
    
    def _filter_by_content_type(self, results: List[Dict[str, Any]], 
                               content_types: List[str]) -> List[Dict[str, Any]]:
        """
        Filter results by content type.
        
        Args:
            results: List of search results
            content_types: List of allowed content types
            
        Returns:
            Filtered list of results
        """
        filtered = [r for r in results if r.get("metadata", {}).get("content_type") in content_types]
        logger.debug(f"Filtered {len(results)} results to {len(filtered)} by content types {content_types}")
        return filtered
    
    def _apply_diversity_scoring(self, results: List[Dict[str, Any]], 
                                diversity_factor: float) -> List[Dict[str, Any]]:
        """
        Apply diversity scoring to reduce redundancy in results.
        Results with similar content are penalized to promote diversity.
        
        Args:
            results: List of search results
            diversity_factor: Factor for diversity scoring (0.0-1.0)
            
        Returns:
            Results with diversity-adjusted relevance scores
        """
        try:
            if not results or len(results) < 2:
                return results
            
            # Ensure diversity_factor is between 0 and 1
            diversity_factor = max(0.0, min(1.0, diversity_factor))
            
            diverse_results = []
            selected_indices = set()
            
            # Sort by relevance score descending
            sorted_results = sorted(results, key=lambda x: x.get("relevance_score", 0.0), reverse=True)
            
            for i, result in enumerate(sorted_results):
                if i == 0:
                    # Always select the top result
                    diverse_results.append(result)
                    selected_indices.add(i)
                else:
                    # Calculate diversity penalty based on similarity to already selected results
                    diversity_penalty = self._calculate_diversity_penalty(
                        result, 
                        [sorted_results[j] for j in selected_indices],
                        diversity_factor
                    )
                    
                    # Adjust relevance score
                    adjusted_score = result.get("relevance_score", 0.0) * (1.0 - diversity_penalty)
                    result_copy = result.copy()
                    result_copy["relevance_score"] = adjusted_score
                    result_copy["diversity_penalty"] = diversity_penalty
                    diverse_results.append(result_copy)
                    selected_indices.add(i)
            
            logger.debug(f"Applied diversity scoring with factor {diversity_factor}")
            return diverse_results
        except Exception as e:
            logger.error(f"Failed to apply diversity scoring: {str(e)}")
            return results
    
    def _calculate_diversity_penalty(self, current_result: Dict[str, Any], 
                                    selected_results: List[Dict[str, Any]],
                                    diversity_factor: float) -> float:
        """
        Calculate diversity penalty based on similarity to already selected results.
        
        Args:
            current_result: Current result being evaluated
            selected_results: Previously selected results
            diversity_factor: Factor for diversity scoring (0.0-1.0)
            
        Returns:
            Diversity penalty value (0.0-1.0)
        """
        try:
            if not selected_results:
                return 0.0
            
            current_content = current_result.get("document", "").lower()
            current_metadata = current_result.get("metadata", {})
            
            max_similarity = 0.0
            for selected in selected_results:
                selected_content = selected.get("document", "").lower()
                selected_metadata = selected.get("metadata", {})
                
                # Calculate content similarity (simple keyword overlap)
                content_similarity = self._calculate_content_similarity(current_content, selected_content)
                
                # Calculate metadata similarity
                metadata_similarity = self._calculate_metadata_similarity(current_metadata, selected_metadata)
                
                # Combine similarities
                combined_similarity = (content_similarity * 0.7) + (metadata_similarity * 0.3)
                max_similarity = max(max_similarity, combined_similarity)
            
            # Apply diversity factor to the penalty
            penalty = max_similarity * diversity_factor
            return max(0.0, min(1.0, penalty))
        except Exception as e:
            logger.error(f"Failed to calculate diversity penalty: {str(e)}")
            return 0.0
    
    def _calculate_content_similarity(self, content1: str, content2: str) -> float:
        """
        Calculate similarity between two text contents using keyword overlap.
        
        Args:
            content1: First text content
            content2: Second text content
            
        Returns:
            Similarity score (0.0-1.0)
        """
        try:
            import re
            
            # Extract keywords
            words1 = set(re.findall(r'\b\w+\b', content1.lower()))
            words2 = set(re.findall(r'\b\w+\b', content2.lower()))
            
            if not words1 or not words2:
                return 0.0
            
            # Calculate Jaccard similarity
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            
            similarity = intersection / union if union > 0 else 0.0
            return similarity
        except Exception as e:
            logger.error(f"Failed to calculate content similarity: {str(e)}")
            return 0.0
    
    def _calculate_metadata_similarity(self, metadata1: Dict[str, Any], 
                                      metadata2: Dict[str, Any]) -> float:
        """
        Calculate similarity between metadata dictionaries.
        
        Args:
            metadata1: First metadata dictionary
            metadata2: Second metadata dictionary
            
        Returns:
            Similarity score (0.0-1.0)
        """
        try:
            if not metadata1 or not metadata2:
                return 0.0
            
            # Extract key metadata fields
            fields_to_compare = ["message_id", "conversation_id", "content_type"]
            
            matches = 0
            for field in fields_to_compare:
                if metadata1.get(field) == metadata2.get(field):
                    matches += 1
            
            similarity = matches / len(fields_to_compare) if fields_to_compare else 0.0
            return similarity
        except Exception as e:
            logger.error(f"Failed to calculate metadata similarity: {str(e)}")
            return 0.0
    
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
            if success:
                logger.info(f"Stored embedding for file {file_uuid} in project {project_uuid}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to store project embedding: {str(e)}")
            return False
    
    async def search_project_context(self, project_uuid: str, query: str, 
                                    top_k: Optional[int] = None,
                                    min_relevance_score: float = 0.0,
                                    file_types: Optional[List[str]] = None,
                                    diversity_factor: float = 0.0) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a project with advanced filtering and ranking.
        
        Enhanced search capabilities:
        - Vector similarity search with configurable relevance thresholds
        - File type filtering (python, javascript, etc.)
        - Result diversity to reduce redundancy
        - Relevance score ranking and normalization
        - File metadata consideration
        
        Args:
            project_uuid: UUID of the project to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            min_relevance_score: Minimum relevance score (0.0-1.0) for filtering results
            file_types: Optional list of file types to filter by (e.g., ['python', 'javascript'])
            diversity_factor: Factor for diversity scoring (0.0 = no diversity, 1.0 = maximum diversity)
            
        Returns:
            List of relevant context with metadata, ranked by relevance
        """
        try:
            # Validate query
            if not query or not query.strip():
                logger.warning(f"Empty query provided for project {project_uuid}")
                return []
            
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)
            
            # Perform vector similarity search with expanded top_k for filtering
            expanded_top_k = max((top_k or self.top_k) * 2, 20)
            similar_vectors = await self.vector_db.search_similar(
                collection_name=project_uuid,
                query_vector=query_embedding,
                top_k=expanded_top_k
            )
            
            if not similar_vectors:
                logger.info(f"No similar vectors found for query in project {project_uuid}")
                return []
            
            # Normalize relevance scores (convert distance to similarity score 0-1)
            normalized_results = self._normalize_relevance_scores(similar_vectors)
            
            # Filter by minimum relevance score
            filtered_results = self._filter_by_relevance_score(normalized_results, min_relevance_score)
            
            # Filter by file types if specified
            if file_types:
                filtered_results = self._filter_by_file_type(filtered_results, file_types)
            
            # Apply diversity scoring to reduce redundancy
            if diversity_factor > 0.0:
                diverse_results = self._apply_diversity_scoring(filtered_results, diversity_factor)
            else:
                diverse_results = filtered_results
            
            # Sort by relevance score (highest first)
            ranked_results = sorted(diverse_results, key=lambda x: x.get("relevance_score", 0.0), reverse=True)
            
            # Return top_k results
            final_results = ranked_results[:top_k or self.top_k]
            
            logger.info(f"Found {len(final_results)} relevant contexts for query in project {project_uuid} "
                       f"(filtered from {len(similar_vectors)} initial results)")
            return final_results
            
        except Exception as e:
            logger.error(f"Failed to search project context: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    def _filter_by_file_type(self, results: List[Dict[str, Any]], 
                            file_types: List[str]) -> List[Dict[str, Any]]:
        """
        Filter results by file type.
        
        Args:
            results: List of search results
            file_types: List of allowed file types
            
        Returns:
            Filtered list of results
        """
        filtered = [r for r in results if r.get("metadata", {}).get("file_type") in file_types]
        logger.debug(f"Filtered {len(results)} results to {len(filtered)} by file types {file_types}")
        return filtered
    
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
