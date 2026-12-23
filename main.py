"""Home Intelligence API entry point."""
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.ai.engine import ai_engine
from app.core.config import settings
from app.memory.store import get_history, initialize_memory, save_turn


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_memory()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API inicial da Home Intelligence. Ainda não controla dispositivos.",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: UUID
    mode: str = "text"


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "online",
        "stage": "conversation-memory",
    }


@app.get("/health")
def health():
    return {"status": "ok", "ai_configured": ai_engine.client is not None}


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    conversation_id = payload.conversation_id or uuid4()
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="A mensagem não pode estar vazia.")

    try:
        history = get_history(str(conversation_id))
        answer = ai_engine.reply(message, history)
        save_turn(str(conversation_id), message, answer)
        return ChatResponse(reply=answer, conversation_id=conversation_id)
    except RuntimeError as error:
        if str(error) == "AI_NOT_CONFIGURED":
            raise HTTPException(
                status_code=503,
                detail="A IA ainda não foi configurada. Configure OPENAI_API_KEY no arquivo .env do ambiente de execução.",
            )
        raise HTTPException(status_code=500, detail="Não foi possível processar a mensagem.")
    except Exception:
        raise HTTPException(status_code=502, detail="O provedor de IA não respondeu. Tente novamente mais tarde.")
