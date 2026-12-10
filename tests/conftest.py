import asyncio
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.main import app
from app.database import Base, get_db, APIKeyRecord, ChatSession, hash_api_key
from app.dependencies import get_llm_client

TEST_DB_URL = "sqlite+aiosqlite:///./test_data.db"
test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)

class FakeLLMClient:
    def __init__(self):
        self.instance_id = 999999

    async def generate_reply(self, prompt: str) -> str:
        if "trigger_502" in prompt:
            raise RuntimeError("Fake upstream error")
        return f"Mocked reply: {prompt}"

async def _init_tables():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        session.add(APIKeyRecord(username="test_user1", key_hash=hash_api_key("user1_secret_key_123"), request_count=0))
        session.add(ChatSession(id="session_1", history="Test history"))
        await session.commit()

async def _drop_tables():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    asyncio.run(_init_tables())
    yield
    asyncio.run(_drop_tables())

async def override_get_db():
    async with TestSessionLocal() as session:
        yield session

def override_get_llm_client():
    return FakeLLMClient()

@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_llm_client] = override_get_llm_client
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
