"""
LLM 服务模块
封装 DeepSeek / OpenAI / Claude 三种大模型，对外暴露统一的流式异步接口
切换模型只需修改 .env 中的 LLM_PROVIDER 即可，业务代码零改动

后续可扩展：
- 通义千问 (Qwen)：兼容 OpenAI 接口，改 base_url 即可
- 文心一言 (ERNIE)：需要单独 SDK
- 智谱 ChatGLM：提供 OpenAI 兼容接口
- 本地 Ollama：base_url 改为 http://localhost:11434/v1
"""
import logging
from typing import AsyncGenerator, List, Dict

from config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    大模型服务类（单例使用）
    统一的流式输出接口，屏蔽不同提供商的 SDK 差异
    """

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        logger.info(f"LLM 服务初始化，当前提供商: {self.provider}")

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncGenerator[str, None]:
        """
        流式聊天统一入口

        Args:
            messages:       历史对话消息列表 [{"role": "user/assistant", "content": "..."}]
            system_prompt:  系统提示词（客服角色定义 + 知识库上下文）
            temperature:    温度（0~1，越高越随机；客服场景建议 0.6~0.8）
            max_tokens:     最大输出 token 数

        Yields:
            str: 逐个 token 文本片段

        # 接入新模型提示：
        # 1. 在 config.py 加入对应配置项
        # 2. 在此新增 elif 分支，实现 _stream_{provider} 方法
        # 3. 修改 .env 中的 LLM_PROVIDER
        """
        if self.provider == "deepseek":
            async for token in self._stream_openai_compat(
                messages, system_prompt, temperature, max_tokens,
                api_key=settings.DEEPSEEK_API_KEY,
                base_url=settings.DEEPSEEK_BASE_URL,
                model=settings.DEEPSEEK_MODEL,
            ):
                yield token

        elif self.provider == "openai":
            async for token in self._stream_openai_compat(
                messages, system_prompt, temperature, max_tokens,
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
                model=settings.OPENAI_MODEL,
            ):
                yield token

        elif self.provider == "claude":
            async for token in self._stream_claude(
                messages, system_prompt, temperature, max_tokens
            ):
                yield token

        else:
            raise ValueError(f"不支持的 LLM 提供商: {self.provider}，请检查 LLM_PROVIDER 配置")

    # ------------------------------------------------------------------
    # OpenAI / DeepSeek 兼容接口（两者共用同一套代码）
    # ------------------------------------------------------------------
    async def _stream_openai_compat(
        self,
        messages: List[Dict],
        system_prompt: str,
        temperature: float,
        max_tokens: int,
        api_key: str,
        base_url: str,
        model: str,
    ) -> AsyncGenerator[str, None]:
        """
        OpenAI 兼容协议流式输出
        DeepSeek / OpenAI / 通义千问 / 本地 Ollama 均可用此方法

        # 后续接入逆向接口提示：
        # 只需把 base_url 改为第三方中转 API 地址即可
        # 例如: base_url = "https://your-proxy.com/v1"
        """
        try:
            from openai import AsyncOpenAI

            if not api_key:
                raise ValueError(f"API Key 未配置，请在 .env 中设置对应的 API Key")

            client = AsyncOpenAI(api_key=api_key, base_url=base_url)

            full_messages = [
                {"role": "system", "content": system_prompt},
                *messages,
            ]

            stream = await client.chat.completions.create(
                model=model,
                messages=full_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except ImportError:
            raise RuntimeError("请安装 openai: pip install openai")
        except Exception as e:
            logger.error(f"[{self.provider}] 流式调用失败: {e}")
            yield f"\n[系统提示：AI 服务暂时不可用，请稍后重试]"

    # ------------------------------------------------------------------
    # Anthropic Claude
    # ------------------------------------------------------------------
    async def _stream_claude(
        self,
        messages: List[Dict],
        system_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncGenerator[str, None]:
        """
        Claude 流式输出
        注意：Claude API 中 system 是独立参数，不放在 messages 列表里
        """
        try:
            from anthropic import AsyncAnthropic

            if not settings.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY 未配置")

            client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

            # 过滤掉 messages 中可能混入的 system 角色（Claude 不接受）
            claude_messages = [m for m in messages if m.get("role") != "system"]

            async with client.messages.stream(
                model=settings.CLAUDE_MODEL,
                system=system_prompt,
                messages=claude_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            ) as stream:
                async for text in stream.text_stream:
                    yield text

        except ImportError:
            raise RuntimeError("请安装 anthropic: pip install anthropic")
        except Exception as e:
            logger.error(f"[claude] 流式调用失败: {e}")
            yield f"\n[系统提示：AI 服务暂时不可用，请稍后重试]"

    async def chat_once(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str,
    ) -> str:
        """
        非流式调用（一次性返回完整文本）
        适用于：意图识别、内部工具调用、情绪分析等后台任务
        """
        tokens = []
        async for token in self.stream_chat(messages, system_prompt):
            tokens.append(token)
        return "".join(tokens)


# 全局单例，其他模块直接导入使用
llm_service = LLMService()
