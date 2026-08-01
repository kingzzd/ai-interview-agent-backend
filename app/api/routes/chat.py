from fastapi import APIRouter

from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.response import ApiResponse, success_response
from app.services.llm_client import chat_with_llm

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ApiResponse[ChatResponse])
def chat(request: ChatRequest) -> ApiResponse[ChatResponse]:
    """聊天接口，调用真实 LLM 返回回答。"""
    answer = chat_with_llm(request.message)
    return success_response(data=ChatResponse(answer=answer))