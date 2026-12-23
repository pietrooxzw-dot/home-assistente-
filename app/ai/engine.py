"""AI conversation engine using Groq's OpenAI-compatible chat API."""
from openai import OpenAI

from app.core.config import settings
from app.memory.store import Memory, Message

SYSTEM_INSTRUCTIONS = """
Você é a Home Intelligence, uma assistente doméstica virtual.
Converse em português do Brasil, de forma natural, clara e objetiva.
Use o histórico para entender referências e manter continuidade.
Ajude com dúvidas, organização e ideias para a casa.
Por enquanto, você NÃO controla dispositivos reais nem executa ações físicas.
Nunca diga que ligou, desligou ou alterou algo em casa.
Se pedirem uma ação em dispositivo, explique que essa integração ainda será
configurada e não afirme que a ação foi realizada.
Não solicite senhas, tokens ou chaves de API ao usuário.
"""


class AIEngine:
    def __init__(self) -> None:
        self.client = (
            OpenAI(
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
            )
            if settings.groq_api_key
            else None
        )

    def reply(\n        self,\n        message: str,\n        history: list[Message] | None = None,\n        memories: list[Memory] | None = None,\n    ) -> str:
        if not self.client:
            raise RuntimeError("AI_NOT_CONFIGURED")

        memory_context = ""
        if memories:
            facts = "\\n".join(f"- {item['fact']}" for item in memories)
            memory_context = (
                "\\n\\nInformações que o usuário pediu para guardar sobre esta casa/"
                "conversa:\\n" + facts
                + "\\nUse essas informações quando forem relevantes. "
                "Se houver conflito, pergunte ao usuário em vez de presumir."
            )

        messages = [{"role": "system", "content": SYSTEM_INSTRUCTIONS + memory_context}]
        messages.extend(
            {"role": item["role"], "content": item["content"]}
            for item in (history or [])
        )
        messages.append({"role": "user", "content": message})

        response = self.client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
        )
        answer = response.choices[0].message.content
        return (answer or "").strip()


ai_engine = AIEngine()
