import hashlib
from sqlalchemy import Column, Integer, String, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = "sqlite+aiosqlite:///./app_data.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class APIKeyRecord(Base):
    __tablename__ = "api_keys"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    key_hash = Column(String, unique=True, index=True)
    request_count = Column(Integer, default=0)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = Column(String, primary_key=True, index=True)
    history = Column(String, default="")

def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()

async def init_db(api_keys: list[str]):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSessionLocal() as session:
        for idx, key in enumerate(api_keys[:2], start=1):
            hashed = hash_api_key(key)
            result = await session.execute(select(APIKeyRecord).where(APIKeyRecord.key_hash == hashed))
            if not result.scalar_one_or_none():
                session.add(APIKeyRecord(username=f"user_{idx}", key_hash=hashed, request_count=0))
        
        res_sess = await session.execute(select(ChatSession).where(ChatSession.id == "session_1"))
        if not res_sess.scalar_one_or_none():
            session.add(ChatSession(id="session_1", history="Initial session"))
        
        await session.commit()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
