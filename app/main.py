import json
import time
import uuid
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import Settings, get_settings
from app.database import init_db, get_db, ChatSession
from app.dependencies import get_llm_client, verify_api_key, GeminiLLMClient
from app.exceptions import http_exception_handler, global_exception_handler

logger = logging.getLogger("yoho_api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await init_db(settings.api_keys)
    yield

app = FastAPI(title="Week 5 Day 4 AI Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = round((time.time() - start_time) * 1000, 2)
    log_data = {
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": duration_ms
    }
    logger.info(json.dumps(log_data))
    response.headers["X-Request-ID"] = request_id
    return response

class ChatRequest(BaseModel):
    session_id: str
    message: str

@app.get("/health")
async def health_check(settings: Settings = Depends(get_settings)):
    return {"status": "ok", "app": settings.app_name}

@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(verify_api_key)
):
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session_obj = result.scalar_one_or_none()
    if not session_obj:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": session_obj.id, "history": session_obj.history}

@app.post("/chat")
async def chat_endpoint(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
    llm: GeminiLLMClient = Depends(get_llm_client),
    settings: Settings = Depends(get_settings),
    user: dict = Depends(verify_api_key)
):
    if len(payload.message) > 500:
        raise HTTPException(status_code=413, detail="Message too long (max 500 chars)")

    result = await db.execute(select(ChatSession).where(ChatSession.id == payload.session_id))
    session_obj = result.scalar_one_or_none()
    if not session_obj:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        reply = await llm.generate_reply(payload.message)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream LLM service failed")

    return {
        "reply": reply,
        "llm_instance_id": llm.instance_id,
        "user": user["username"],
        "request_count": user["request_count"]
    }
