"""Home Intelligence API entry point and web dashboard."""
from contextlib import asynccontextmanager
import logging
import secrets
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.ai.engine import ai_engine
from app.core.config import settings
from app.actions.house import (
    add_shopping_item, add_task, complete_task, initialize_house_actions,
    list_shopping_items, list_tasks, mark_shopping_item_bought,
)
from app.integrations.home_assistant import home_assistant
from app.memory.store import (
    delete_memory, get_full_history, get_history, get_memories,
    initialize_memory, list_conversations, save_memory, save_turn,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_memory()
    initialize_house_actions()
    yield


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("home_intelligence")

app = FastAPI(title=settings.app_name, version=settings.app_version,
              description="Assistente pessoal doméstica em desenvolvimento.",
              lifespan=lifespan)
DASHBOARD_DIR = Path(__file__).parent / "app" / "dashboard"
app.mount("/ui", StaticFiles(directory=DASHBOARD_DIR), name="dashboard")


def require_access(x_home_password: str | None = Header(default=None)):
    configured = settings.app_access_password
    if not configured:
        raise HTTPException(status_code=503, detail="Configure APP_ACCESS_PASSWORD nas variáveis de ambiente para proteger sua assistente.")
    if not x_home_password or not secrets.compare_digest(x_home_password, configured):
        raise HTTPException(status_code=401, detail="Senha de acesso incorreta ou ausente.")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: UUID
    mode: str = "text"


class ShoppingItemRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


@app.get("/")
def root():
    return FileResponse(DASHBOARD_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "ai_configured": ai_engine.client is not None, "access_protected": bool(settings.app_access_password)}


@app.get("/api/diagnostics/ai", dependencies=[Depends(require_access)])
def diagnose_ai():
    """Run a protected, real inference check against the configured AI provider."""
    return ai_engine.diagnose()


@app.get("/api/home/status", dependencies=[Depends(require_access)])
def home_status():
    """Report whether the Home Assistant bridge is configured and reachable."""
    return home_assistant.status()


@app.get("/api/home/devices", dependencies=[Depends(require_access)])
def home_devices():
    """List only supported smart-home device classes; never expose raw HA state."""
    try:
        return {"devices": home_assistant.list_devices()}
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/api/conversations", dependencies=[Depends(require_access)])
def conversations():
    return {"conversations": list_conversations()}


@app.get("/api/conversations/{conversation_id}", dependencies=[Depends(require_access)])
def conversation(conversation_id: UUID):
    history = get_full_history(str(conversation_id))
    if not history:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return {"conversation_id": conversation_id, "messages": history}


@app.get("/api/memory", dependencies=[Depends(require_access)])
def memory():
    return {"memories": get_memories()}

@app.get("/api/house/tasks", dependencies=[Depends(require_access)])
def house_tasks():
    return {"tasks": list_tasks("pending"), "completed": list_tasks("done")}


@app.get("/api/house/shopping", dependencies=[Depends(require_access)])
def house_shopping():
    return {"items": list_shopping_items("pending"), "bought": list_shopping_items("bought")}


@app.post("/api/house/shopping", dependencies=[Depends(require_access)])
def create_shopping_item(payload: ShoppingItemRequest):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Informe o nome do produto.")
    item, created = add_shopping_item(name)
    return {"item": item, "created": created}


@app.post("/api/house/shopping/{item_name}/bought", dependencies=[Depends(require_access)])
def buy_shopping_item(item_name: str):
    item = mark_shopping_item_bought(item_name)
    if item is None:
        raise HTTPException(status_code=404, detail="Item pendente não encontrado.")
    return {"item": item}


def handle_house_action(message: str) -> str | None:
    """Handle clear, deterministic household commands before asking the LLM."""
    import re

    text = " ".join(message.strip().split())
    lower = text.casefold()
    normalized = lower.strip(" .!?")

    # Shopping list: add an item.
    match = re.match(
        r"^(?:adicione|adiciona|coloque|coloca|inclua|inclui)\s+(.+?)\s+(?:na|à|a)\s+lista(?:\s+de\s+compras)?[.!?]*$",
        lower, re.IGNORECASE,
    )
    if match:
        item = text[match.start(1):match.end(1)].strip(" .!?")
        if not item:
            return "Qual item você quer adicionar à lista de compras?"
        item_names = [part.strip(" .!?") for part in re.split(r",|\s+e\s+", item, flags=re.IGNORECASE)]
        item_names = [name for name in item_names if name]
        if not item_names:
            return "Qual item você quer adicionar à lista de compras?"
        results = [add_shopping_item(name) for name in item_names]
        added = [saved["name"] for saved, created in results if created]
        existing = [saved["name"] for saved, created in results if not created]
        parts = []
        if added:
            parts.append("Adicionei " + ", ".join(f"**{name}**" for name in added) + " à lista de compras.")
        if existing:
            parts.append("Já estavam na lista: " + ", ".join(f"**{name}**" for name in existing) + ".")
        return " ".join(parts)

    if normalized in ("lista de compras", "o que falta comprar", "o que precisamos comprar",
                 "mostre a lista de compras", "listar compras"):
        items = list_shopping_items("pending")
        if not items:
            return "Sua lista de compras está vazia no momento."
        return "Itens pendentes da lista de compras:\n" + "\n".join(
            f"- {item['name']}" for item in items
        )

    match = re.match(
        r"^(?:marque|marca|assinale)\s+(.+?)\s+como\s+comprad[oa]s?[.!?]*$",
        text, re.IGNORECASE,
    ) or re.match(r"^já comprei\s+(.+?)[.!?]*$", text, re.IGNORECASE)
    if match:
        item_name = match.group(1).strip(" .!?")
        item = mark_shopping_item_bought(item_name)
        return (f"Marquei **{item['name']}** como comprado."
                if item else f"Não encontrei um único item pendente correspondente a **{item_name}**. Confira a lista de compras.")

    # Tasks: add, list, and complete.
    match = re.match(
        r"^(?:crie|cria|adicione|adiciona)\s+(?:uma\s+)?tarefa(?:\s+para)?\s+(.+?)[.!?]*$",
        text, re.IGNORECASE,
    )
    if match:
        title = match.group(1).strip(" .!?")
        if not title:
            return "Qual tarefa você quer adicionar?"
        task = add_task(title)
        return f"Tarefa adicionada: **{task['title']}**."

    if normalized in ("minhas tarefas", "quais são minhas tarefas", "quais sao minhas tarefas",
                 "listar tarefas", "o que tenho para fazer", "o que tenho pra fazer"):
        tasks = list_tasks("pending")
        if not tasks:
            return "Você não tem tarefas pendentes."
        return "Suas tarefas pendentes:\n" + "\n".join(
            f"- {task['title']}" for task in tasks
        )

    match = re.match(
        r"^(?:conclua|concluir|finalize|finalizar|marque)\s+(?:a\s+)?tarefa\s+(.+?)(?:\s+como\s+conclu[ií]da?)?[.!?]*$",
        text, re.IGNORECASE,
    )
    if match:
        title = match.group(1).strip(" .!?")
        task = complete_task(title)
        return (f"Tarefa concluída: **{task['title']}**."
                if task else f"Não encontrei uma única tarefa pendente correspondente a **{title}**.")

    return None


@app.post("/api/chat", response_model=ChatResponse, dependencies=[Depends(require_access)])
def chat(payload: ChatRequest):
    conversation_id = payload.conversation_id or uuid4()
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="A mensagem não pode estar vazia.")

    try:
        session_id = str(conversation_id)
        lower_message = message.casefold()
        remember_prefixes = ("lembre que ", "guarde que ", "memorize que ")
        forget_prefixes = ("esqueça que ", "apague da memória que ", "remova da memória que ")

        remember_prefix = next((p for p in remember_prefixes
                                if lower_message.startswith(p)), None)
        if remember_prefix:
            fact = message[len(remember_prefix):].strip()
            if len(fact) < 3:
                raise HTTPException(status_code=422, detail="Diga qual informação devo guardar.")
            if len(fact) > 500:
                raise HTTPException(status_code=422, detail="A informação deve ter até 500 caracteres.")
            created = save_memory(fact)
            answer = ("Guardei essa informação na memória central da casa."
                      if created else "Essa informação já estava na memória central.")
            save_turn(session_id, message, answer)
            return ChatResponse(reply=answer, conversation_id=conversation_id)

        forget_prefix = next((p for p in forget_prefixes
                              if lower_message.startswith(p)), None)
        if forget_prefix:
            fact = message[len(forget_prefix):].strip()
            deleted = delete_memory(fact)
            answer = ("Apaguei essa informação da memória central."
                      if deleted else "Não encontrei essa informação exata na memória central.")
            save_turn(session_id, message, answer)
            return ChatResponse(reply=answer, conversation_id=conversation_id)

        if lower_message in ("o que você lembra?", "o que voce lembra?",
                             "listar minha memória", "listar minha memoria"):
            saved = get_memories()
            answer = ("Ainda não há informações salvas na memória central."
                      if not saved else
                      "Estas são as informações que você pediu para guardar:\n"
                      + "\n".join(f"- {item['fact']}" for item in saved))
            save_turn(session_id, message, answer)
            return ChatResponse(reply=answer, conversation_id=conversation_id)

        action_answer = handle_house_action(message)
        if action_answer is not None:
            save_turn(session_id, message, action_answer)
            return ChatResponse(reply=action_answer, conversation_id=conversation_id)

        history = get_history(session_id)
        memories = get_memories()
        answer = ai_engine.reply(message, history, memories)
        save_turn(session_id, message, answer)
        return ChatResponse(reply=answer, conversation_id=conversation_id)
    except HTTPException:
        raise
    except RuntimeError as error:
        if str(error) == "AI_NOT_CONFIGURED":
            raise HTTPException(status_code=503, detail="A IA ainda não foi configurada. Configure GROQ_API_KEY nas variáveis de ambiente do serviço.")
        raise HTTPException(status_code=500, detail="Não foi possível processar a mensagem.")
    except Exception as error:
        logger.error("FALHA_GROQ tipo=%s causa=%s contexto=%s", type(error).__name__, repr(error.__cause__), repr(error.__context__), exc_info=True)
        raise HTTPException(status_code=502, detail="O provedor de IA não respondeu. Consulte os logs do serviço para identificar a causa.")
