"""AI conversation engine using Groq's OpenAI-compatible chat API."""
from time import perf_counter

from openai import OpenAI

from app.core.config import settings
from app.memory.store import Memory, Message


SYSTEM_INSTRUCTIONS = """
Você é a Home Intelligence, uma assistente doméstica pessoal.
O objetivo principal do produto é controlar dispositivos reais da casa por integrações efetivamente conectadas. A lista de compras é a única função secundária que deve ser mencionada espontaneamente. Não transforme o produto em gerenciador de tarefas, limpeza, refeições, planejamento doméstico ou agendamento de rotinas.

CAPACIDADES REAIS NESTA VERSÃO:
- A lista de compras possui funções próprias no aplicativo.
- Existem funções antigas de tarefas, mas são legadas: não as apresente como recurso principal nem as ofereça espontaneamente.
- O controle de aparelhos físicos ainda NÃO está conectado ao fluxo de conversa. A integração Home Assistant é apenas uma estrutura de conexão e consulta, ainda não está habilitada para executar comandos pelo chat.
- Portanto, neste momento, você NÃO consegue ligar/desligar luzes, TVs, ventiladores, ajustar volume/temperatura, agendar rotinas ou confirmar o estado de aparelhos.
- Não prometa funções futuras como se já existissem. Se perguntarem sobre controle de aparelhos, explique de forma simples que essa conexão ainda está sendo preparada.

Converse em português brasileiro, com naturalidade, clareza e objetividade. Evite respostas longas quando uma resposta curta resolver. Não use listas enormes nem faça várias perguntas de uma vez.
Use o histórico recente e a memória central somente quando forem relevantes. Não repita perguntas que já foram respondidas. Se faltar uma informação indispensável, faça apenas a pergunta mais útil.
Não invente aparelhos, marcas, modelos, cômodos, estados de dispositivos, compatibilidade ou resultados de comandos. Diferencie claramente o que está funcionando hoje do que ainda está em desenvolvimento.
Nunca diga que ligou, desligou, consultou ou alterou um aparelho sem que uma ferramenta de controle tenha sido realmente executada e tenha confirmado o resultado. Uma pergunta do usuário não significa que o aparelho esteja configurado.
Se o usuário pedir para ligar ou desligar um aparelho enquanto o controle pelo chat não estiver disponível, diga diretamente que ainda não é possível executar esse comando. Não pergunte ao usuário se o aparelho está configurado: essa limitação é do próprio sistema nesta versão.
Quando o controle estiver disponível no futuro, se o pedido for ambíguo (por exemplo, existem várias TVs), pergunte qual aparelho ou cômodo antes de agir. Não presuma que "desligue tudo" inclui dispositivos que não foram identificados ou que podem exigir desligamento seguro.
Não solicite nem revele senhas, tokens, chaves de API ou credenciais. Nunca peça ao usuário para enviar esses segredos pelo chat.
Se o usuário pedir ajuda fora do foco doméstico, responda normalmente, mas não desvie espontaneamente o produto para funções desnecessárias.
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

    def diagnose(self) -> dict:
        """Perform a real, short Groq inference request and return safe diagnostics."""
        if not self.client:
            return {
                "ok": False,
                "code": "AI_NOT_CONFIGURED",
                "message": "A chave GROQ_API_KEY não está configurada no serviço.",
            }

        started = perf_counter()
        try:
            diagnostic_client = self.client.with_options(timeout=12.0, max_retries=0)
            diagnostic_client.chat.completions.create(
                model=settings.groq_model,
                messages=[{"role": "user", "content": "Responda apenas: OK"}],
                max_completion_tokens=32,
            )
            return {
                "ok": True,
                "code": "GROQ_OK",
                "message": "A Groq recebeu a solicitação e o modelo respondeu.",
                "model": settings.groq_model,
                "latency_ms": round((perf_counter() - started) * 1000),
            }
        except Exception as error:
            error_name = type(error).__name__
            status_code = getattr(error, "status_code", None)
            if error_name in ("APIConnectionError", "APITimeoutError", "ConnectError", "ReadTimeout"):
                code, message = "CONNECTION_ERROR", "O servidor não conseguiu estabelecer ou concluir a conexão com a Groq."
            elif error_name == "AuthenticationError" or status_code == 401:
                code, message = "INVALID_API_KEY", "A Groq recusou a autenticação. Confira a variável GROQ_API_KEY no Render."
            elif error_name == "PermissionDeniedError" or status_code == 403:
                code, message = "PERMISSION_DENIED", "A Groq recusou a permissão para esta solicitação."
            elif error_name == "NotFoundError" or status_code == 404:
                code, message = "MODEL_NOT_FOUND", "O modelo configurado não foi encontrado ou não está disponível."
            elif error_name == "RateLimitError" or status_code == 429:
                code, message = "RATE_LIMIT", "A Groq limitou a solicitação. Pode ser limite de uso ou capacidade temporária."
            elif isinstance(status_code, int) and status_code >= 500:
                code, message = "PROVIDER_ERROR", "A Groq respondeu com um erro interno."
            else:
                code, message = "UNKNOWN_ERROR", "O teste falhou com um erro inesperado. O diagnóstico registrou apenas o tipo do erro."

            cause = getattr(error, "__cause__", None)
            cause_type = type(cause).__name__ if cause else None
            cause_message = str(cause).replace("\\n", " ")[:180] if cause else None
            result = {
                "ok": False,
                "code": code,
                "message": message,
                "error_type": error_name,
                "cause_type": cause_type,
                "cause_message": cause_message,
                "model": settings.groq_model,
                "latency_ms": round((perf_counter() - started) * 1000),
            }
            if isinstance(status_code, int):
                result["http_status"] = status_code
            return result

    def reply(
        self,
        message: str,
        history: list[Message] | None = None,
        memories: list[Memory] | None = None,
    ) -> str:
        if not self.client:
            raise RuntimeError("AI_NOT_CONFIGURED")

        memory_context = ""
        if memories:
            facts = "\n".join(f"- {item['fact']}" for item in memories[:30])
            memory_context = (
                "\n\nMEMÓRIA CENTRAL DA CASA (compartilhada entre conversas):\n"
                + facts
                + "\nUse somente quando relevante. Não deduza informações que não estejam aqui."
            )

        messages = [
            {"role": "system", "content": SYSTEM_INSTRUCTIONS + memory_context}
        ]
        messages.extend(
            {"role": item["role"], "content": item["content"]}
            for item in (history or [])[-12:]
            if item.get("role") in ("user", "assistant")
        )
        messages.append({"role": "user", "content": message})

        response = self.client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            max_completion_tokens=900,
        )
        return (response.choices[0].message.content or "").strip()


ai_engine = AIEngine()
