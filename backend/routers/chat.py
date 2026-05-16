"""
聊天路由模块
提供流式聊天接口（SSE）和会话管理接口

SSE 格式说明：
  每个数据块格式为: data: {"content": "...", "done": false}\n\n
  完成信号格式为:   data: {"content": "", "done": true, "session_id": "..."}\n\n
  前端按 \n\n 分割，解析 JSON 即可

后续扩展提示：
- 这里可以接入千牛 WebSocket：把 generate() 中的 yield 替换为 ws.send()
- 这里可以接入淘宝 OpenAPI 消息回调：收到回调后调用 llm_service，再通过千牛推送回复
- 这里可以增加多店铺路由：根据 request.shop_id 选择对应的知识库和提示词
"""
import json
import logging
from typing import AsyncGenerator, Dict, List

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from config import settings
from models.schemas import ChatRequest
from services.llm_service import llm_service
from services.prompt_service import build_system_prompt, get_welcome_message
from services.rag_service import rag_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["聊天"])

# -----------------------------------------------------------------------
# 内存会话存储
# 生产环境建议替换为 Redis（支持过期清理、多实例共享）
# 后续接入千牛时，session_id 可以对应千牛的买家旺旺 ID
# -----------------------------------------------------------------------
_conversations: Dict[str, List[Dict]] = {}


def _get_history(session_id: str) -> List[Dict]:
    """读取会话历史消息"""
    return _conversations.get(session_id, [])


def _append(session_id: str, role: str, content: str) -> None:
    """追加一条消息到历史，超出上限时自动裁剪头部"""
    if session_id not in _conversations:
        _conversations[session_id] = []

    _conversations[session_id].append({"role": role, "content": content})

    # 保留最近 N 条，防止 token 超限
    limit = settings.MAX_HISTORY_MESSAGES
    if len(_conversations[session_id]) > limit:
        _conversations[session_id] = _conversations[session_id][-limit:]


# -----------------------------------------------------------------------
# 聊天接口（流式 SSE）
# -----------------------------------------------------------------------
@router.post("/chat")
async def chat(request: ChatRequest):
    """
    流式聊天接口

    请求体: ChatRequest
    响应:   text/event-stream（SSE）

    前端处理示例（JS）:
        const resp = await fetch('/api/chat', { method: 'POST', ... });
        const reader = resp.body.getReader();
        // 逐块读取并解析 JSON
    """
    # ---- 1. 先把用户消息写入历史 ----
    _append(request.session_id, "user", request.message)

    # ---- 2. RAG 检索（可禁用）----
    rag_context = ""
    if request.use_rag:
        try:
            chunks = await rag_service.retrieve(request.message)
            rag_context = rag_service.format_context(chunks)
        except Exception as exc:
            logger.warning(f"RAG 检索异常（跳过）: {exc}")

    # ---- 3. 构建系统提示词（含知识库上下文）----
    system_prompt = build_system_prompt(rag_context=rag_context)

    # ---- 4. 取历史消息（含本条用户消息）----
    messages = _get_history(request.session_id)

    # ---- 5. 流式生成并推送 SSE ----
    async def generate() -> AsyncGenerator[str, None]:
        full_reply: List[str] = []

        try:
            async for token in llm_service.stream_chat(messages, system_prompt):
                full_reply.append(token)
                payload = json.dumps(
                    {"content": token, "done": False},
                    ensure_ascii=False,
                )
                yield f"data: {payload}\n\n"

            # 回复结束：存入历史 + 发送完成信号
            reply_text = "".join(full_reply)
            _append(request.session_id, "assistant", reply_text)

            done_payload = json.dumps(
                {"content": "", "done": True, "session_id": request.session_id},
                ensure_ascii=False,
            )
            yield f"data: {done_payload}\n\n"

        except Exception as exc:
            logger.error(f"流式生成异常: {exc}")
            err_payload = json.dumps(
                {"content": "", "done": True, "error": str(exc)},
                ensure_ascii=False,
            )
            yield f"data: {err_payload}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # 禁用 Nginx 缓冲，确保实时推送
            "Connection": "keep-alive",
        },
    )


# -----------------------------------------------------------------------
# 欢迎语
# -----------------------------------------------------------------------
@router.get("/chat/welcome")
async def welcome():
    """返回客服欢迎语"""
    return {"message": get_welcome_message()}


# -----------------------------------------------------------------------
# 会话管理
# -----------------------------------------------------------------------
@router.delete("/chat/history/{session_id}")
async def clear_history(session_id: str):
    """清空指定会话的历史（用户点"清除聊天"时调用）"""
    _conversations.pop(session_id, None)
    return {"success": True, "message": f"会话 {session_id} 已清空"}


@router.get("/chat/sessions")
async def list_sessions():
    """列出所有活跃会话（调试 / 运维用，生产环境可加权限保护）"""
    return {
        "total": len(_conversations),
        "sessions": [
            {"session_id": sid, "messages_count": len(msgs)}
            for sid, msgs in _conversations.items()
        ],
    }
