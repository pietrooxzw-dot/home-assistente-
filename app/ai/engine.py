"""AI conversation engine using Groq's OpenAI-compatible chat API."""
from openai import OpenAI
from app.core.config import settings
from app.memory.store import Memory, Message

SYSTEM_INSTRUCTIONS = """
Você é a Home Intelligence, uma assistente doméstica pessoal.
Converse em português do Brasil, de forma natural, clara e objetiva.
Use o histórico desta conversa e a memória central da casa para manter continuidade.
As informações da memória central foram fornecidas pelo usuário e valem em novas conversas.
Não invente características da casa, cômodos ou dispositivos. Se não souber, diga isso claramente.
Ajude com dúvidas, organização e ideias para a casa.
Por enquanto, você NÃO controla dispositivos reais nem executa ações físicas.
Nunca diga que ligou, desligou ou alterou algo em casa.
Se pedirem uma ação em dispositivo, explique que essa integração ainda será configurada.
Não solicite senhas, tokens ou chaves de API ao usuário.
"""

class AIEngine:
    def __init__(self) -> None:
        self.client = (
            OpenAI(api_key=settings.groq_api_key,
                   base_url="https://api.groq.com/openai/v1")
            if settings.groq_api_key else None
        )

    def reply(self, message: str, history: list[Message] | None = None,
              memories: list[Memory] | None = None) -> str:
        if not self.client:
            raise RuntimeError("AI_NOT_CONFIGURED")
        memory_context = ""
        if memories:
            facts = "\n".join(f"- {item['fact']}" for item in memories)
            memory_context = (
                "\n\nMEMÓRIA CENTRAL DA CASA (compartilhada entre conversas):\n"
                + facts
                + "\nUse somente quando relevante. Não deduza informações que não estejam aqui."
            )
        messages = [{"role": "system",
                     "content": SYSTEM_INSTRUCTIONS + memory_context}]
        messages.extend({"role": item["role"], "content": item["content"]}
                        for item in (history or []))
        messages.append({"role": "user", "content": message})
        response = self.client.chat.completions.create(
            model=settings.groq_model, messages=messages
        )
        return (response.choices[0].message.content or "").strip()

ai_engine = AIEngine()
