"""AI conversation engine. This module does not control home devices."""
from openai import OpenAI

from app.core.config import settings
from app.memory.store import Message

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
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def reply(self, message: str, history: list[Message] | None = None) -> str:
        if not self.client:
            raise RuntimeError("AI_NOT_CONFIGURED")

        conversation_input = [
            {"role": item["role"], "content": item["content"]}
            for item in (history or [])
        ]
        conversation_input.append({"role": "user", "content": message})

        response = self.client.responses.create(
            model=settings.openai_model,
            instructions=SYSTEM_INSTRUCTIONS,
            input=conversation_input,
        )
        return response.output_text.strip()


ai_engine = AIEngine()
