from fastapi import APIRouter

from app.core.exceptions import AppError
from app.db.database import (
    create_conversation,
    get_conversation,
    init_db,
    list_conversations,
)
from app.schemas.conversation import ConversationCreate, ConversationResponse
from app.schemas.response import ApiResponse, success_response


router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
)


@router.post("", response_model=ApiResponse[ConversationResponse])
def create_conversation_api(
    request: ConversationCreate,
) -> ApiResponse[ConversationResponse]:
    """创建会话。"""
    init_db()

    conversation = create_conversation(request.title)

    return success_response(
        data=ConversationResponse(**conversation),
    )


@router.get("", response_model=ApiResponse[list[ConversationResponse]])
def list_conversations_api() -> ApiResponse[list[ConversationResponse]]:
    """查询会话列表。"""
    init_db()

    conversations = [
        ConversationResponse(**item)
        for item in list_conversations()
    ]

    return success_response(data=conversations)


@router.get("/{conversation_id}", response_model=ApiResponse[ConversationResponse])
def get_conversation_api(
    conversation_id: int,
) -> ApiResponse[ConversationResponse]:
    """根据 ID 查询单个会话。"""
    init_db()

    conversation = get_conversation(conversation_id)

    if conversation is None:
        raise AppError(code=4041, message="会话不存在")

    return success_response(
        data=ConversationResponse(**conversation),
    )