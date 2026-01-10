from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.services.project_embedding_service import ProjectEmbeddingService
from app.services.uuid_service import uuid_service
from app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ConversationListResponse,
    ConversationEmbeddingSearchRequest,
    ConversationEmbeddingSearchResponse
)
from app.schemas.conversation import ConversationLinkRequest
from app.schemas.response import SuccessResponse, PaginatedSuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_EMBEDDING_SEARCH_FAILED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_CONVERSATION_DELETION_FAILED
)

router = APIRouter()
security = HTTPBearer()

@router.get("", response_model=PaginatedSuccessResponse[ConversationResponse])
async def get_conversations(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    order_by: str = Query("created_at", description="Field to order by (e.g., 'id', '-id', 'name', '-name', 'created_at', '-created_at')"),
    message_search: Optional[str] = Query(None, description="Search query to find conversations by message content"),
    do_deep_search: bool = Query(False, description="If true perform vector (deep) search using embeddings"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get conversations for the authenticated user with pagination and ordering.
    
    Returns conversations where the user is a participant, ordered by the specified field.
    If message_search is provided, searches for conversations containing similar messages.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        order_by: Field to order by (default: "created_at"). Use "-" prefix for descending order
        message_search: Optional search query to find conversations by message content
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationListResponse: List of conversations with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_GET_001"
        )
    
    conversation_service = ConversationService(db)
    
    if message_search:
        if do_deep_search:
            result = await conversation_service.search_conversations_by_message_deep(
                user_id=user_info["id"],
                search_query=message_search,
                page=page,
                per_page=per_page
            )
        else:
            result = await conversation_service.search_conversations_by_message(
                user_id=user_info["id"],
                search_query=message_search,
                page=page,
                per_page=per_page
            )
    else:
        result = conversation_service.get_conversations_for_user(
            user_id=user_info["id"],
            page=page,
            per_page=per_page,
            order_by=order_by
        )
    
    # Handle service response and get the data
    conversations_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversations_data
    }

@router.get("/archive", response_model=PaginatedSuccessResponse[ConversationResponse])
async def get_archived_conversations(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    order_by: str = Query("created_at", description="Field to order by (e.g., 'id', '-id', 'name', '-name', 'created_at', '-created_at')"),
    message_search: Optional[str] = Query(None, description="Search query to find archived conversations by message content"),
    do_deep_search: bool = Query(False, description="If true perform vector (deep) search using embeddings"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get archived conversations for the authenticated user with pagination and ordering.
    
    Returns archived conversations where the user is a participant, ordered by the specified field.
    If message_search is provided, searches for archived conversations containing similar messages.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        order_by: Field to order by (default: "created_at"). Use "-" prefix for descending order
        message_search: Optional search query to find archived conversations by message content
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationListResponse: List of archived conversations with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_GET_ARCHIVED_002"
        )
    
    conversation_service = ConversationService(db)
    
    if message_search:
        if do_deep_search:
            result = await conversation_service.search_conversations_by_message_deep(
                user_id=user_info["id"],
                search_query=message_search,
                page=page,
                per_page=per_page,
                include_archived=True
            )
        else:
            result = await conversation_service.search_conversations_by_message(
                user_id=user_info["id"],
                search_query=message_search,
                page=page,
                per_page=per_page,
                include_archived=True
            )
    else:
        result = conversation_service.get_archived_conversations_for_user(
            user_id=user_info["id"],
            page=page,
            per_page=per_page,
            order_by=order_by
        )
    
    conversations_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversations_data
    }

@router.get("/{conversation_uuid}", response_model=SuccessResponse[ConversationResponse])
async def get_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific conversation by UUID.
    
    Only users who are participants in the conversation can access it.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_GET_002"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_GET_003"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.get_conversation_by_uuid(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    # Handle service response and get the data
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.get("/{conversation_uuid}/check-membership", response_model=SuccessResponse[Dict[str, Any]])
async def check_conversation_membership(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Check if the authenticated user is a participant of the conversation.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict with 'is_member' boolean indicating if user is part of conversation
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_MEMBERSHIP_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_MEMBERSHIP_002"
        )
    
    from app.repositories.conversation_repository import ConversationRepository
    conversation_repository = ConversationRepository(db)
    
    conversation = conversation_repository.get_conversation_by_uuid(decoded_uuid)
    
    if not conversation:
        raise_http_exception(
            error_type=ERROR_CONVERSATION_NOT_FOUND,
            error_id="CONV_MEMBERSHIP_003"
        )
    
    is_member = conversation_repository.check_user_access_to_conversation(conversation.id, user_info["id"])
    
    return {
        "success": True,
        "data": {
            "is_member": is_member,
            "conversation_uuid": conversation_uuid,
            "user_id": user_info["id"]
        }
    }


@router.post("/{conversation_uuid}/join", response_model=SuccessResponse[ConversationResponse])
async def join_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Add the authenticated user to the conversation if they're not already a participant.
    
    This endpoint accepts an encoded conversation UUID. If the user is not part of the
    conversation they will be added as a conversation user.
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_JOIN_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_JOIN_002"
        )

    conversation_service = ConversationService(db)
    result = conversation_service.join_conversation(decoded_uuid, user_info["id"])
    conversation_data = handle_service_response(result)

    return {
        "success": True,
        "data": conversation_data
    }

@router.post("", response_model=SuccessResponse[ConversationResponse])
async def create_conversation(
    conversation_data: ConversationCreate,
    user_ids: List[int] = Query([], description="List of user IDs to add to conversation"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation.
    
    Creates a conversation with the specified name and adds the creator and specified users as participants.
    
    Args:
        conversation_data: Conversation creation data
        user_ids: List of user IDs to add to the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Created conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_CREATE_001"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.create_conversation(
        name=conversation_data.name,
        created_by=user_info["id"],
        user_ids=user_ids
    )
    
    # Handle service response and get the data
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.delete("/{conversation_uuid}")
async def delete_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a conversation.
    
    Only the creator of the conversation can delete it.
    This will also remove all vector embeddings from the vector database and conversation_embedding table.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict: Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_DELETE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_DELETE_002"
        )
    
    conversation_service = ConversationService(db)
    result = await conversation_service.delete_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    print("------result------", result)
    if not result["success"]:
        raise_http_exception(
            error_type=result.get("error_type", ERROR_CONVERSATION_DELETION_FAILED),
            custom_message=result.get("error_message"),
            error_id=result.get("error_id", "CONV_DELETE_003")
        )
    
    return {
        "success": True,
        "data": {
            "message": result.get("message", "Conversation deleted successfully")
        }
    }

@router.post("/{conversation_uuid}/archive", response_model=SuccessResponse[ConversationResponse])
async def archive_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Archive a conversation.
    
    Only the creator of the conversation can archive it.
    Archived conversations will not appear in GET API responses.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Archived conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_ARCHIVE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_ARCHIVE_002"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.archive_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.post("/{conversation_uuid}/unarchive", response_model=SuccessResponse[ConversationResponse])
async def unarchive_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Unarchive a conversation.
    
    Only the creator of the conversation can unarchive it.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Unarchived conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_UNARCHIVE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_UNARCHIVE_002"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.unarchive_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }


@router.post("/{conversation_uuid}/link", response_model=SuccessResponse[Dict[str, Any]])
async def link_conversation(
    conversation_uuid: str,
    link_request: ConversationLinkRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Link a conversation to another conversation.

    Caller must be a participant of the primary conversation.
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)

    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_LINK_001"
        )

    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
        decoded_linked_uuid = uuid_service.decode_uuid(link_request.linked_conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_LINK_002"
        )

    conversation_service = ConversationService(db)
    result = conversation_service.link_conversations(decoded_uuid, decoded_linked_uuid, user_info["id"])
    conversation_data = handle_service_response(result)

    return {
        "success": True,
        "data": conversation_data
    }


@router.delete("/{conversation_uuid}/link/{linked_conversation_uuid}")
async def unlink_conversation(
    conversation_uuid: str,
    linked_conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a link between two conversations.

    Caller must be a participant of the primary conversation.
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)

    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_UNLINK_001"
        )

    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
        decoded_linked_uuid = uuid_service.decode_uuid(linked_conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_UNLINK_002"
        )

    conversation_service = ConversationService(db)
    result = conversation_service.unlink_conversation(decoded_uuid, decoded_linked_uuid, user_info["id"])

    if not result.get("success"):
        raise_http_exception(
            error_type=result.get("error_type", ERROR_CONVERSATION_DELETION_FAILED),
            custom_message=result.get("error_message"),
            error_id="CONV_UNLINK_003"
        )

    return {
        "success": True,
        "data": result.get("data")
    }


@router.get("/{conversation_uuid}/links")
async def get_linked_conversations(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get linked conversations (minimal details) for a conversation.
    Caller must be a participant of the conversation.
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)

    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_LINKS_001"
        )

    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_LINKS_002"
        )

    conversation_service = ConversationService(db)
    result = conversation_service.get_linked_conversations(decoded_uuid, user_info["id"])

    if not result.get("success"):
        raise_http_exception(
            error_type=result.get("error_type", ERROR_CONVERSATION_NOT_FOUND),
            custom_message=result.get("error_message"),
            error_id="CONV_LINKS_003"
        )

    return {
        "success": True,
        "data": result.get("data")
    }

@router.post("/{conversation_uuid}/search-embeddings", response_model=SuccessResponse[ConversationEmbeddingSearchResponse])
async def search_conversation_embeddings(
    conversation_uuid: str,
    search_request: ConversationEmbeddingSearchRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Search for relevant content in a conversation using vector embeddings (admin only).
    
    Converts the query to an embedding and searches for similar content in the conversation
    using vector similarity and keyword matching. If the conversation belongs to a project,
    also searches project file embeddings and all project conversation embeddings, then combines the results.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        search_request: Search request containing query and optional top_k parameter
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationEmbeddingSearchResponse: List of relevant content with metadata from conversation,
            project files, and project conversations (if applicable)
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required",
            error_id="CONV_SEARCH_EMB_001"
        )
    
    if not search_request.query or not search_request.query.strip():
        raise_http_exception(
            error_type=ERROR_EMPTY_QUERY_PROVIDED,
            custom_message="Query cannot be empty",
            error_id="CONV_SEARCH_EMB_002"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_SEARCH_EMB_003"
        )
    
    from app.repositories.conversation_repository import ConversationRepository
    conversation_repository = ConversationRepository(db)
    conversation = conversation_repository.get_conversation_by_uuid(decoded_uuid)
    
    if not conversation:
        raise_http_exception(
            error_type=ERROR_CONVERSATION_NOT_FOUND,
            custom_message="Conversation not found",
            error_id="CONV_SEARCH_EMB_004"
        )
    
    embedding_service = ConversationEmbeddingService(db)
    all_search_results = []
    
    try:
        conversation_results = await embedding_service.search_conversation_context(
            conversation_uuid=decoded_uuid,
            query=search_request.query.strip(),
            top_k=search_request.top_k
        )
        
        for result in conversation_results:
            if "source" not in result:
                result["source"] = "conversation"
        all_search_results.extend(conversation_results)
        
        from app.repositories.project_conversation_repository import ProjectConversationRepository
        from app.repositories.project_repository import ProjectRepository
        
        project_conversation_repository = ProjectConversationRepository(db)
        project_conversations = project_conversation_repository.get_project_conversations_by_conversation_id(conversation.id)
        
        if project_conversations:
            project_embedding_service = ProjectEmbeddingService(db)
            project_repository = ProjectRepository(db)
            
            for project_conv in project_conversations:
                project = project_repository.get_project_by_id(project_conv.project_id)
                if project:
                    project_file_results = await project_embedding_service.search_project_context(
                        project_uuid=project.uuid,
                        query=search_request.query.strip(),
                        top_k=search_request.top_k
                    )
                    
                    for result in project_file_results:
                        if "source" not in result:
                            result["source"] = "project_file"
                        result["project_id"] = project.id
                        result["project_uuid"] = uuid_service.encode_uuid(project.uuid)
                    
                    all_search_results.extend(project_file_results)
                    
                    project_conversations_result = project_conversation_repository.get_project_conversations_by_project_id(
                        project.id,
                        page=1,
                        per_page=50
                    )
                    
                    if project_conversations_result and project_conversations_result.get("conversations"):
                        for project_conv_data in project_conversations_result["conversations"]:
                            project_conv_original_uuid = project_conv_data.uuid
                            if not project_conv_original_uuid:
                                continue
                            
                            try:
                                project_conv_contexts = await embedding_service.search_conversation_context(
                                    conversation_uuid=project_conv_original_uuid,
                                    query=search_request.query.strip(),
                                    top_k=search_request.top_k
                                )
                                
                                for ctx in project_conv_contexts:
                                    ctx["source"] = "project_conversation"
                                    ctx["conversation_uuid"] = project_conv_original_uuid
                                    ctx["conversation_name"] = project_conv_data.name
                                    ctx["project_id"] = project.id
                                    ctx["project_uuid"] = uuid_service.encode_uuid(project.uuid)
                                
                                all_search_results.extend(project_conv_contexts)
                                
                            except ValueError:
                                continue
                            except Exception as e:
                                continue
        
        def deduplicate_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            seen_ids = set()
            unique_results = []
            
            for result in results:
                result_id = result.get("id")
                if result_id and result_id not in seen_ids:
                    seen_ids.add(result_id)
                    unique_results.append(result)
                elif not result_id:
                    unique_results.append(result)
            
            return unique_results
        
        def filter_by_relevance_score(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            filtered_results = []
            for result in results:
                relevance_score = result.get("relevance_score") or result.get("metadata", {}).get("relevance_score")
                if relevance_score is not None and relevance_score == 1.0:
                    continue
                filtered_results.append(result)
            return filtered_results
        
        all_search_results = deduplicate_results(all_search_results)
        all_search_results = filter_by_relevance_score(all_search_results)
        all_search_results.sort(key=lambda x: x.get("distance", 1.0))
        
        return {
            "success": True,
            "data": {
                "results": all_search_results,
                "total": len(all_search_results),
                "conversation_uuid": conversation_uuid,
                "query": search_request.query.strip()
            }
        }
    except Exception as e:
        raise_http_exception(
            error_type=ERROR_EMBEDDING_SEARCH_FAILED,
            custom_message=f"Failed to search conversation embeddings: {str(e)}",
            error_id="CONV_SEARCH_EMB_005"
        )