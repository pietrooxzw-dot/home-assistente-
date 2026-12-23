"""Home Intelligence API entry point."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.ai.engine import ai_engine
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API inicial da Home Intelligence. Nesta fase, não controla dispositivos.",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str
    mode: str = "text"


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "online",
        "stage": "initial-api",
    }


@app.get("/health")
def health():
    return {"status": "ok", "ai_configured": ai_engine.client is not None}


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    try:
        answer = ai_engine.reply(payload.message.strip())
        return ChatResponse(reply=answer)
    except RuntimeError as error:
        if str(error) == "AI_NOT_CONFIGURED":
            raise HTTPException(
                status_code=503,
                detail="A IA ainda não foi configurada. Adicione OPENAI_API_KEY ao arquivo .env no ambiente de execução.",
            )
        raise HTTPException(status_code=500, detail="Não foi possível processar a mensagem.")
    except Exception:
        raise HTTPException(status_code=502, detail="O provedor de IA não respondeu. Tente novamente mais tarde.")
