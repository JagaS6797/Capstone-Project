from typing import Any

from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI

from app.core.config import settings

_model_kwargs: dict[str, Any] = {}
_extra_body: dict[str, Any] | None = None

if settings.litellm_user_id:
    _model_kwargs["user"] = settings.litellm_user_id
    _extra_body = {"metadata": {"litellm_user_id": settings.litellm_user_id}}

chat_llm = ChatOpenAI(
    model=settings.llm_model,
    base_url=settings.litellm_proxy_url,
    api_key=settings.litellm_api_key,
    timeout=60,
    max_retries=2,
    temperature=0,
    model_kwargs=_model_kwargs,
    extra_body=_extra_body,
)

vision_client = AsyncOpenAI(
    base_url=settings.litellm_proxy_url,
    api_key=settings.litellm_api_key,
    timeout=90,
    max_retries=2,
)

__all__ = ["chat_llm", "vision_client"]
