"""
Conversation Search Worker Service

Handles parallel processing of conversation deep search using Python workers.
Provides high-performance embedding searches across multiple conversations concurrently.
"""

from typing import Dict, List, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio
from sqlalchemy.orm import Session
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_EMBEDDING_SEARCH_FAILED,
    ERROR_SEARCH_CONTEXT_FAILED
)


class ConversationSearchWorkerService:
    """
    Service for managing parallel conversation deep search operations using workers.
    
    This service uses ThreadPoolExecutor to parallelize embedding searches across
    multiple conversations, significantly improving performance for deep search operations.
    """
    
    def __init__(self, db: Session, max_workers: int = 10):
        """
        Initialize the conversation search worker service.
        
        Args:
            db: Database session for embedding service initialization
            max_workers: Maximum number of worker threads (default: 10)
        """
        self.db = db
        self.max_workers = max_workers
        self.HIGH_RELEVANCE_THRESHOLD = 0.7
    
    async def search_conversations_parallel(
        self,
        conversations: List[Any],
        search_query: str,
        top_k_per_conversation: int = 5
    ) -> Tuple[Dict[str, Any], List[str]]:
        """
        Execute parallel embedding searches for multiple conversations using workers.
        
        Args:
            conversations: List of conversation objects to search
            search_query: The search query string
            top_k_per_conversation: Number of top results per conversation
            
        Returns:
            Tuple containing:
            - Dictionary mapping conversation UUID to search results and conversation data
            - List of error IDs for failed searches
        """
        if not conversations:
            return {}, []
        
        conversation_groups = {}
        failed_search_errors = []
        
        loop = asyncio.get_event_loop()
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            
            for conv in conversations:
                conv_uuid = str(conv.uuid)
                future = executor.submit(
                    self._search_single_conversation_worker,
                    conv_uuid,
                    search_query,
                    top_k_per_conversation
                )
                futures[future] = (conv, conv_uuid)
            
            for future in as_completed(futures):
                conv, conv_uuid = futures[future]
                try:
                    results = future.result(timeout=30)
                    
                    if isinstance(results, dict) and "success" in results and not results["success"]:
                        failed_search_errors.append(results.get("error_id", "UNKNOWN_ERROR"))
                        continue
                    
                    if not results:
                        continue
                    
                    messages = self._process_search_results(results)
                    
                    if messages:
                        conversation_groups[conv_uuid] = {
                            "conversation": conv,
                            "messages": messages
                        }
                
                except asyncio.TimeoutError:
                    failed_search_errors.append(f"WORKER_TIMEOUT_{conv_uuid}")
                except Exception as e:
                    failed_search_errors.append(f"WORKER_ERROR_{conv_uuid}_{str(e)[:20]}")
        
        return conversation_groups, failed_search_errors
    
    def _search_single_conversation_worker(
        self,
        conversation_uuid: str,
        search_query: str,
        top_k: int
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Worker function to perform embedding search on a single conversation.
        
        This function runs in a separate thread and should not be called directly.
        
        Args:
            conversation_uuid: UUID of the conversation to search
            search_query: The search query string
            top_k: Number of top results to return
            
        Returns:
            List of search results or error response dict
        """
        try:
            embedding_service = ConversationEmbeddingService(self.db)
            
            results = asyncio.run(
                embedding_service.search_conversation_context(
                    conversation_uuid=conversation_uuid,
                    query=search_query.strip(),
                    top_k=top_k
                )
            )
            
            return results if results else []
        
        except Exception as e:
            return create_error_response(
                ERROR_SEARCH_CONTEXT_FAILED,
                custom_message=f"Worker failed to search conversation {conversation_uuid}: {str(e)}",
                error_id=f"CONV_WORKER_SEARCH_001"
            )
    
    def _process_search_results(
        self,
        results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Process and filter search results based on relevance threshold.
        
        Args:
            results: Raw search results from embedding service
            
        Returns:
            List of processed messages meeting relevance threshold
        """
        processed_messages = []
        
        for res in results:
            content = res.get("content", "") or res.get("document", "")
            relevance = self._extract_relevance_score(res)
            
            if relevance < self.HIGH_RELEVANCE_THRESHOLD:
                continue
            
            msg = {
                "content": content,
                "uuid": res.get("message_uuid") or res.get("metadata", {}).get("message_uuid") or None,
                "relevance_score": relevance,
                "search_type": res.get("search_type", "vector"),
                "metadata": res.get("metadata", {})
            }
            processed_messages.append(msg)
        
        return processed_messages
    
    def _extract_relevance_score(self, result: Dict[str, Any]) -> float:
        """
        Extract and normalize relevance score from search result.
        
        Args:
            result: Search result dictionary
            
        Returns:
            Normalized relevance score between 0.0 and 1.0
        """
        try:
            if isinstance(result.get("metadata", {}), dict):
                relevance = result["metadata"].get("relevance_score")
            else:
                relevance = None
            
            if relevance is None:
                distance = result.get("distance")
                try:
                    relevance = 1.0 - float(distance) if distance is not None else 0.0
                    if relevance < 0:
                        relevance = 0.0
                except (TypeError, ValueError):
                    relevance = 0.0
            
            relevance_val = float(relevance) if relevance is not None else 0.0
            return min(max(relevance_val, 0.0), 1.0)
        
        except Exception:
            return 0.0
    
    def sort_conversations_by_relevance(
        self,
        conversation_groups: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Sort conversations by number of matching messages and top relevance score.
        
        Args:
            conversation_groups: Dictionary of conversation search groups
            
        Returns:
            List of sorted conversations with related messages
        """
        formatted_conversations = []
        
        for conv_uuid, group_data in conversation_groups.items():
            conv_dict = group_data["conversation"].to_dict()
            conv_dict["related_messages"] = sorted(
                group_data["messages"],
                key=lambda x: (x.get("relevance_score") or 0.0),
                reverse=True
            )[:20]
            formatted_conversations.append(conv_dict)
        
        formatted_conversations.sort(
            key=lambda x: (
                len(x.get("related_messages", [])),
                max((m.get("relevance_score", 0) for m in x.get("related_messages", [])), default=0)
            ),
            reverse=True
        )
        
        return formatted_conversations


__all__ = ["ConversationSearchWorkerService"]

