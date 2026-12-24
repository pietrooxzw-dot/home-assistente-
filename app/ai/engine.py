"""Groq conversation engine with bounded, allowlisted Home Assistant tools."""
import json
from time import perf_counter
from openai import OpenAI
from app.core.config import settings
from app.integrations.home_assistant import HomeAssistantUnavailable,home_assistant
from app.memory.store import Memory,Message,save_action

SYSTEM_INSTRUCTIONS="""Você é a Home Intelligence, uma assistente doméstica pessoal. Seu foco principal é controlar dispositivos reais da casa. A lista de compras é a única função secundária do produto.
Converse em português brasileiro, naturalmente, com clareza e objetividade. Use o histórico e a memória somente quando relevantes. Não invente aparelhos, cômodos, estados, compatibilidade ou resultados. Nunca diga que executou uma ação sem ferramenta e confirmação real. Se houver mais de um aparelho possível, pergunte qual é; não escolha por suposição. Nunca solicite ou revele senhas, tokens ou chaves de API. Não transforme o produto em gerenciador de tarefas, limpeza, refeições, calendário ou produtividade. Se as ferramentas de controle não estiverem disponíveis nesta conversa, explique que a integração ainda não está configurada e não afirme que consegue executar comandos físicos.
"""

HOME_TOOLS=[
{"type":"function","function":{"name":"listar_dispositivos","description":"Lista dispositivos reais compatíveis conectados ao Home Assistant. Use para descobrir nomes e IDs antes de agir.","parameters":{"type":"object","properties":{},"additionalProperties":False}}},
{"type":"function","function":{"name":"consultar_dispositivo","description":"Consulta o estado atual de um dispositivo conhecido. Use entity_id exato obtido na lista.","parameters":{"type":"object","properties":{"entity_id":{"type":"string"}},"required":["entity_id"],"additionalProperties":False}}},
{"type":"function","function":{"name":"controlar_dispositivo","description":"Liga ou desliga um dispositivo compatível. Use apenas depois de identificar o entity_id exato. O resultado inclui verificação posterior do estado.","parameters":{"type":"object","properties":{"entity_id":{"type":"string"},"acao":{"type":"string","enum":["turn_on","turn_off"]}},"required":["entity_id","acao"],"additionalProperties":False}}}
]

class AIEngine:
    def __init__(self):
        self.client=OpenAI(api_key=settings.groq_api_key,base_url="https://api.groq.com/openai/v1") if settings.groq_api_key else None
    def diagnose(self):
        if not self.client: return {"ok":False,"code":"AI_NOT_CONFIGURED","message":"A chave GROQ_API_KEY não está configurada no serviço."}
        started=perf_counter()
        try:
            self.client.with_options(timeout=12.0,max_retries=0).chat.completions.create(model=settings.groq_model,messages=[{"role":"user","content":"Responda apenas: OK"}],max_completion_tokens=32)
            return {"ok":True,"code":"GROQ_OK","message":"A Groq recebeu a solicitação e o modelo respondeu.","model":settings.groq_model,"latency_ms":round((perf_counter()-started)*1000)}
        except Exception as error:
            status=getattr(error,"status_code",None); name=type(error).__name__
            mapping={401:("INVALID_API_KEY","A Groq recusou a autenticação."),403:("PERMISSION_DENIED","A Groq recusou a permissão."),404:("MODEL_NOT_FOUND","O modelo configurado não foi encontrado."),429:("RATE_LIMIT","A Groq limitou a solicitação.")}
            code,msg=mapping.get(status,("CONNECTION_ERROR" if name in ("APIConnectionError","APITimeoutError") else "UNKNOWN_ERROR","O teste falhou."))
            return {"ok":False,"code":code,"message":msg,"error_type":name,"model":settings.groq_model,"latency_ms":round((perf_counter()-started)*1000)}
    def _run_tool(self,name,arguments):
        try:
            args=json.loads(arguments or "{}")
            if not isinstance(args,dict): return {"ok":False,"error":"Argumentos inválidos."}
            if name=="listar_dispositivos": return {"ok":True,"devices":home_assistant.list_devices()}
            if name=="consultar_dispositivo": return {"ok":True,"device":home_assistant.get_device(str(args.get("entity_id","")))}
            if name=="controlar_dispositivo":
                eid=str(args.get("entity_id","")); action=args.get("acao")
                if action not in ("turn_on","turn_off"): return {"ok":False,"error":"Ação não permitida."}
                result=home_assistant.call_service(eid,action)
                save_action(eid,action,bool(result.get("verified")),json.dumps(result,ensure_ascii=False))
                return {"ok":bool(result.get("verified")),**result}
            return {"ok":False,"error":"Ferramenta desconhecida."}
        except (ValueError,HomeAssistantUnavailable) as err: return {"ok":False,"error":str(err)}
        except (TypeError,json.JSONDecodeError): return {"ok":False,"error":"Argumentos inválidos."}
        except Exception: return {"ok":False,"error":"A ferramenta encontrou um erro inesperado."}
    def reply(self,message,history=None,memories=None):
        if not self.client: raise RuntimeError("AI_NOT_CONFIGURED")
        memory_context=""
        if memories:
            memory_context="\n\nMEMÓRIA CENTRAL DA CASA:\n"+"\n".join(f"- {m['fact']}" for m in memories[:30])+"\nUse somente quando relevante."
        messages=[{"role":"system","content":SYSTEM_INSTRUCTIONS+memory_context}]
        messages.extend({"role":m["role"],"content":m["content"]} for m in (history or [])[-12:] if m.get("role") in ("user","assistant"))
        messages.append({"role":"user","content":message})
        tools=HOME_TOOLS if home_assistant.configured else None
        request_options={"model":settings.groq_model,"messages":messages,"max_completion_tokens":900}
        if tools:
            request_options["tools"]=tools
            request_options["tool_choice"]="auto"
        for _ in range(5):
            response=self.client.chat.completions.create(**request_options)
            assistant=response.choices[0].message
            calls=assistant.tool_calls or []
            if not calls: return (assistant.content or "").strip()
            messages.append(assistant.model_dump(exclude_none=True))
            for call in calls:
                result=self._run_tool(call.function.name,call.function.arguments or "{}")
                messages.append({"role":"tool","tool_call_id":call.id,"content":json.dumps(result,ensure_ascii=False)[:6000]})
        return "Consegui executar parte da consulta, mas atingi o limite de etapas. Divida o pedido em comandos menores."

ai_engine=AIEngine()
