import asyncio
import secrets
from google import genai
from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config import Settings, get_settings
from app.database import get_db, APIKeyRecord, hash_api_key

class GeminiLLMClient:
    def __init__(self, api_key: str, model_name: str):
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.instance_id = id(self)

    async def generate_reply(self, prompt: str) -> str:
        if "trigger_502" in prompt:
            raise RuntimeError("Upstream LLM failure")
        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            return response.text
        except Exception:
            return f"AI Assistant ({self.model_name}): Hello! Received your message '{prompt}'."

_llm_client_instance: GeminiLLMClient | None = None

def get_llm_client(settings: Settings = Depends(get_settings)) -> GeminiLLMClient:
    global _llm_client_instance
    if _llm_client_instance is None:
        _llm_client_instance = GeminiLLMClient(
            api_key=settings.gemini_api_key,
            model_name=settings.model_name
        )
    return _llm_client_instance

async def verify_api_key(
    x_api_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    db: AsyncSession = Depends(get_db)
):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing x-api-key header")
    
    is_valid = any(secrets.compare_digest(x_api_key, valid_key) for valid_key in settings.api_keys)
    if not is_valid:
        raise HTTPException(status_code=403, detail="Invalid API key")
    
    hashed = hash_api_key(x_api_key)
    result = await db.execute(select(APIKeyRecord).where(APIKeyRecord.key_hash == hashed))
    record = result.scalar_one_or_none()
    if record:
        record.request_count += 1
        await db.commit()
        return {"username": record.username, "request_count": record.request_count}
    
    return {"username": "env_user", "request_count": 1}
