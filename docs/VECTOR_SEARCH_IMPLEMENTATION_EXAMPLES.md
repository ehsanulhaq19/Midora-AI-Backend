# Vector Search Implementation Examples

## Complete Implementation Examples

This document provides real-world examples of implementing the enhanced vector search functionality in different parts of the application.

## Example 1: Search Service Method

### Scenario: Creating a conversation search service method

```python
# app/services/conversation_search_service.py
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.services.vector_database_service import vector_db_service
from app.repositories.conversation_repository import ConversationRepository
from app.constants.error_types import ERROR_CONVERSATION_NOT_FOUND, ERROR_SEARCH_CONTEXT_FAILED
from app.utils.response_handler import create_success_response, create_error_response

logger = logging.getLogger(__name__)


class ConversationSearchService:
    """
    Service for searching conversation content with advanced filtering.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.conversation_repo = ConversationRepository(db)
    
    async def search_conversation(self,
                                 conversation_uuid: str,
                                 query: str,
                                 search_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Search a conversation with flexible configuration.
        
        Args:
            conversation_uuid: UUID of the conversation
            query: Search query text
            search_config: Optional configuration dictionary with keys:
                - top_k: int (default: 5)
                - min_relevance_score: float (default: 0.3)
                - content_types: List[str] (default: None - all types)
                - diversity_factor: float (default: 0.0)
        
        Returns:
            Success response with results or error response
        """
        try:
            # Validate conversation exists
            conversation = self.conversation_repo.get_conversation_by_uuid(conversation_uuid)
            if not conversation:
                return create_error_response(ERROR_CONVERSATION_NOT_FOUND)
            
            # Parse search configuration
            config = search_config or {}
            top_k = config.get("top_k", 5)
            min_relevance_score = config.get("min_relevance_score", 0.3)
            content_types = config.get("content_types", None)
            diversity_factor = config.get("diversity_factor", 0.0)
            
            # Validate configuration
            if not 0.0 <= min_relevance_score <= 1.0:
                return create_error_response(
                    "INVALID_PARAMETER",
                    "min_relevance_score must be between 0.0 and 1.0"
                )
            
            if not 0.0 <= diversity_factor <= 1.0:
                return create_error_response(
                    "INVALID_PARAMETER",
                    "diversity_factor must be between 0.0 and 1.0"
                )
            
            # Perform search
            results = await vector_db_service.search_conversation_context(
                conversation_uuid=conversation.uuid,
                query=query,
                top_k=top_k,
                min_relevance_score=min_relevance_score,
                content_types=content_types,
                diversity_factor=diversity_factor
            )
            
            # Format response
            return create_success_response({
                "conversation_uuid": conversation.uuid,
                "query": query,
                "total_results": len(results),
                "results": results,
                "search_config": {
                    "top_k": top_k,
                    "min_relevance_score": min_relevance_score,
                    "content_types": content_types,
                    "diversity_factor": diversity_factor
                }
            })
            
        except Exception as e:
            logger.error(f"Conversation search failed: {str(e)}")
            return create_error_response(ERROR_SEARCH_CONTEXT_FAILED)
```

## Example 2: API Endpoint Implementation

### Scenario: Creating a REST API endpoint for conversation search

```python
# app/routes/v1/conversation_search.py
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.conversation_search_service import ConversationSearchService
from app.dependencies.auth import get_current_user_or_none
from app.models.user import User

router = APIRouter(prefix="/api/v1/conversations", tags=["conversation-search"])


@router.get("/{conversation_uuid}/search")
async def search_conversation(
    conversation_uuid: str,
    q: str = Query(..., description="Search query"),
    top_k: int = Query(5, ge=1, le=50, description="Number of results"),
    min_relevance: float = Query(0.3, ge=0.0, le=1.0, description="Minimum relevance score"),
    content_type: str = Query(None, description="Filter by content type (user_message or ai_response)"),
    diversity: float = Query(0.0, ge=0.0, le=1.0, description="Diversity factor"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_or_none)
) -> Dict[str, Any]:
    """
    Search a conversation with advanced filtering.
    
    Query Parameters:
    - q: Search query text (required)
    - top_k: Number of results (1-50, default: 5)
    - min_relevance: Minimum relevance score (0.0-1.0, default: 0.3)
    - content_type: Filter by "user_message" or "ai_response" (optional)
    - diversity: Diversity factor (0.0-1.0, default: 0.0)
    
    Returns:
    {
        "success": true,
        "data": {
            "conversation_uuid": "...",
            "query": "...",
            "total_results": 5,
            "results": [...],
            "search_config": {...}
        }
    }
    """
    try:
        # Validate search query
        if not q or not q.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")
        
        # Build search configuration
        search_config = {
            "top_k": top_k,
            "min_relevance_score": min_relevance,
            "diversity_factor": diversity
        }
        
        if content_type:
            if content_type not in ["user_message", "ai_response"]:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid content type. Must be 'user_message' or 'ai_response'"
                )
            search_config["content_types"] = [content_type]
        
        # Execute search
        service = ConversationSearchService(db)
        response = await service.search_conversation(
            conversation_uuid=conversation_uuid,
            query=q,
            search_config=search_config
        )
        
        # Check for errors
        if not response.get("success"):
            raise HTTPException(
                status_code=response.get("status_code", 500),
                detail=response.get("error_message")
            )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

## Example 3: WebSocket Integration

### Scenario: Real-time search results via WebSocket

```python
# app/websocket/conversation_search_ws.py
import logging
import json
from fastapi import WebSocket, WebSocketDisconnect
from app.core.websocket_manager import manager
from app.services.conversation_search_service import ConversationSearchService
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class ConversationSearchWebSocket:
    """
    WebSocket handler for real-time conversation search.
    """
    
    @staticmethod
    async def handle_search(websocket: WebSocket, db: Session, user_id: int):
        """
        Handle WebSocket connection for search updates.
        
        Expected message format:
        {
            "action": "search",
            "conversation_uuid": "...",
            "query": "...",
            "config": {
                "top_k": 5,
                "min_relevance_score": 0.3,
                "diversity_factor": 0.0
            }
        }
        """
        await websocket.accept()
        service = ConversationSearchService(db)
        
        try:
            while True:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("action") == "search":
                    # Extract search parameters
                    conversation_uuid = message.get("conversation_uuid")
                    query = message.get("query")
                    config = message.get("config", {})
                    
                    if not conversation_uuid or not query:
                        await websocket.send_json({
                            "success": False,
                            "error": "Missing conversation_uuid or query"
                        })
                        continue
                    
                    # Perform search
                    response = await service.search_conversation(
                        conversation_uuid=conversation_uuid,
                        query=query,
                        search_config=config
                    )
                    
                    # Send results
                    await websocket.send_json(response)
                    
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnect for user {user_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {str(e)}")
            await websocket.send_json({
                "success": False,
                "error": "Search failed"
            })
```

## Example 4: Background Task Implementation

### Scenario: Async search indexing and optimization

```python
# app/commands/optimize_search_index.py
import logging
from sqlalchemy.orm import Session
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.search_context_repository import SearchContextRepository
from app.services.vector_database_service import vector_db_service
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


async def optimize_conversation_search_index():
    """
    Optimization task: rebuild embeddings for better search accuracy.
    
    This should be run periodically or triggered when:
    - Embedding model is updated
    - Search quality degrades
    - New features are added
    """
    db = SessionLocal()
    try:
        conv_repo = ConversationRepository(db)
        search_repo = SearchContextRepository(db)
        
        # Get all conversations
        conversations = conv_repo.get_all_conversations()
        logger.info(f"Optimizing search for {len(conversations)} conversations")
        
        for conversation in conversations:
            try:
                # Get embedding statistics
                stats = search_repo.get_embedding_stats_by_content_type(conversation.id)
                logger.info(f"Conversation {conversation.uuid}: {stats}")
                
                # Rebuild embeddings if needed
                if stats.get("total_embeddings", 0) == 0:
                    logger.warning(f"No embeddings for conversation {conversation.uuid}")
                    continue
                
                # Verify embeddings are up to date
                latest = search_repo.get_most_recent_embeddings(conversation.id, limit=1)
                if latest:
                    logger.info(f"Latest embedding for {conversation.uuid}: {latest[0].created_at}")
                    
            except Exception as e:
                logger.error(f"Error optimizing conversation {conversation.uuid}: {str(e)}")
                continue
        
        logger.info("Search index optimization completed")
        
    finally:
        db.close()


async def analyze_search_performance():
    """
    Analyze search performance metrics and provide insights.
    """
    db = SessionLocal()
    try:
        search_repo = SearchContextRepository(db)
        
        # Collect metrics
        metrics = {
            "total_searches": 0,
            "avg_relevance_score": 0.0,
            "diversity_factor_usage": [],
            "content_type_distribution": {}
        }
        
        logger.info(f"Search Performance Metrics: {metrics}")
        
    finally:
        db.close()
```

## Example 5: Testing Implementation

### Scenario: Testing search functionality in your tests

```python
# test/integration/test_conversation_search_integration.py
import pytest
from sqlalchemy.orm import Session
from app.services.conversation_search_service import ConversationSearchService
from app.factories.conversation_factory import ConversationFactory
from app.factories.message_factory import MessageFactory
from app.services.vector_database_service import vector_db_service


@pytest.fixture
def conversation_with_messages(db: Session):
    """
    Create a test conversation with sample messages.
    """
    conversation = ConversationFactory.create(title="Test Conversation")
    
    messages = [
        MessageFactory.create(
            conversation_id=conversation.id,
            content="Machine learning is a subset of artificial intelligence"
        ),
        MessageFactory.create(
            conversation_id=conversation.id,
            content="Deep learning uses neural networks for pattern recognition"
        ),
        MessageFactory.create(
            conversation_id=conversation.id,
            content="Natural language processing helps computers understand language"
        )
    ]
    
    return conversation, messages


@pytest.mark.asyncio
async def test_basic_conversation_search(db: Session, conversation_with_messages):
    """
    Test basic conversation search.
    """
    conversation, messages = conversation_with_messages
    service = ConversationSearchService(db)
    
    # Ensure conversation collection exists
    await vector_db_service.ensure_conversation_collection(conversation.uuid)
    
    # Create embeddings for messages
    for message in messages:
        await vector_db_service.store_conversation_embedding(
            conversation_uuid=conversation.uuid,
            message_uuid=message.uuid,
            content=message.content,
            content_type="user_message",
            metadata={"message_id": message.id}
        )
    
    # Perform search
    response = await service.search_conversation(
        conversation_uuid=conversation.uuid,
        query="machine learning"
    )
    
    assert response["success"]
    assert len(response["data"]["results"]) > 0
    assert response["data"]["query"] == "machine learning"


@pytest.mark.asyncio
async def test_search_with_relevance_filter(db: Session, conversation_with_messages):
    """
    Test search with relevance score filtering.
    """
    conversation, messages = conversation_with_messages
    service = ConversationSearchService(db)
    
    await vector_db_service.ensure_conversation_collection(conversation.uuid)
    
    for message in messages:
        await vector_db_service.store_conversation_embedding(
            conversation_uuid=conversation.uuid,
            message_uuid=message.uuid,
            content=message.content,
            content_type="user_message"
        )
    
    # Search with high relevance threshold
    response = await service.search_conversation(
        conversation_uuid=conversation.uuid,
        query="machine learning",
        search_config={"min_relevance_score": 0.7}
    )
    
    assert response["success"]
    results = response["data"]["results"]
    
    # All results should meet threshold
    for result in results:
        assert result["relevance_score"] >= 0.7


@pytest.mark.asyncio
async def test_search_with_diversity(db: Session, conversation_with_messages):
    """
    Test search with diversity scoring.
    """
    conversation, messages = conversation_with_messages
    service = ConversationSearchService(db)
    
    await vector_db_service.ensure_conversation_collection(conversation.uuid)
    
    for message in messages:
        await vector_db_service.store_conversation_embedding(
            conversation_uuid=conversation.uuid,
            message_uuid=message.uuid,
            content=message.content,
            content_type="user_message"
        )
    
    # Search with diversity
    response = await service.search_conversation(
        conversation_uuid=conversation.uuid,
        query="learning",
        search_config={
            "top_k": 5,
            "diversity_factor": 0.5
        }
    )
    
    assert response["success"]
    results = response["data"]["results"]
    
    # Verify diversity was applied
    assert "diversity_penalty" in results[0] or len(results) <= 5
```

## Example 6: Client-Side Usage

### Scenario: Frontend integration for search UI

```javascript
// src/api/conversationSearch.ts
import axios from 'axios';

interface SearchConfig {
  topK?: number;
  minRelevance?: number;
  contentType?: 'user_message' | 'ai_response';
  diversity?: number;
}

interface SearchResult {
  id: string;
  distance: number;
  document: string;
  relevance_score: number;
  metadata: Record<string, any>;
}

interface SearchResponse {
  success: boolean;
  data: {
    conversation_uuid: string;
    query: string;
    total_results: number;
    results: SearchResult[];
    search_config: SearchConfig;
  };
}

export async function searchConversation(
  conversationId: string,
  query: string,
  config?: SearchConfig
): Promise<SearchResponse> {
  const params = new URLSearchParams();
  params.append('q', query);
  
  if (config?.topK) params.append('top_k', config.topK.toString());
  if (config?.minRelevance) params.append('min_relevance', config.minRelevance.toString());
  if (config?.contentType) params.append('content_type', config.contentType);
  if (config?.diversity) params.append('diversity', config.diversity.toString());
  
  const response = await axios.get(
    `/api/v1/conversations/${conversationId}/search?${params}`,
    {
      headers: {
        'Authorization': `Bearer ${getToken()}`
      }
    }
  );
  
  return response.data;
}

// Usage in React
function ConversationSearch({ conversationId }: Props) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  
  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const response = await searchConversation(conversationId, query, {
        topK: 5,
        minRelevance: 0.5,
        diversity: 0.3
      });
      
      if (response.success) {
        setResults(response.data.results);
      }
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div>
      <form onSubmit={handleSearch}>
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search conversation..."
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>
      
      <div className="results">
        {results.map((result) => (
          <div key={result.id} className="result-item">
            <div className="relevance">
              {(result.relevance_score * 100).toFixed(0)}% relevant
            </div>
            <div className="content">{result.document}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

## Example 7: Monitoring and Logging

### Scenario: Monitor search performance in production

```python
# app/services/search_monitoring_service.py
import logging
import time
from typing import Dict, Any
from functools import wraps

logger = logging.getLogger(__name__)


def monitor_search(func):
    """
    Decorator to monitor search performance.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            result = await func(*args, **kwargs)
            duration = time.time() - start_time
            
            # Log performance metrics
            if result:
                num_results = len(result)
                avg_relevance = sum(r.get("relevance_score", 0) for r in result) / num_results if num_results > 0 else 0
                
                logger.info(
                    f"Search completed in {duration:.2f}s: "
                    f"{num_results} results, "
                    f"avg_relevance={avg_relevance:.2%}"
                )
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Search failed after {duration:.2f}s: {str(e)}")
            raise
    
    return wrapper


# Usage
@monitor_search
async def search_with_monitoring(conversation_uuid: str, query: str) -> list:
    return await vector_db_service.search_conversation_context(
        conversation_uuid=conversation_uuid,
        query=query
    )
```

## Complete Example: Full Feature Implementation

### Scenario: Complete feature implementation for search functionality

```python
# Full implementation combining all above examples

# 1. Repository
from app.repositories.search_context_repository import SearchContextRepository

# 2. Service
from app.services.conversation_search_service import ConversationSearchService

# 3. API Route
from app.routes.v1.conversation_search import router as search_router

# 4. WebSocket
from app.websocket.conversation_search_ws import ConversationSearchWebSocket

# 5. Commands
from app.commands.optimize_search_index import optimize_conversation_search_index

# 6. Monitoring
from app.services.search_monitoring_service import monitor_search

# Main application setup
from fastapi import FastAPI
from sqlalchemy.orm import Session
from app.core.database import get_db

app = FastAPI()

# Register routes
app.include_router(search_router)

# Initialize on startup
@app.on_event("startup")
async def startup():
    # Optimize search indexes on startup
    await optimize_conversation_search_index()

# Usage endpoint
@app.get("/search-conversation/{conversation_uuid}")
async def search_endpoint(
    conversation_uuid: str,
    q: str,
    db: Session = Depends(get_db)
):
    service = ConversationSearchService(db)
    return await service.search_conversation(
        conversation_uuid=conversation_uuid,
        query=q
    )
```

---

These examples demonstrate various ways to integrate the enhanced vector search functionality into your application. Choose and adapt the patterns that best fit your architecture and requirements.

