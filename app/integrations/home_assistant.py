"""Allowlisted Home Assistant REST bridge with post-action state verification."""
import json, re, time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from app.core.config import settings

SUPPORTED_DOMAINS={"light","fan","media_player"}
SAFE_SERVICES={"turn_on","turn_off"}
_ENTITY_ID=re.compile(r"^(light|fan|media_player)\.[a-z0-9_]+$")

class HomeAssistantUnavailable(RuntimeError): pass

class HomeAssistantBridge:
    def __init__(self):
        self.base_url=settings.home_assistant_url
        self.token=settings.home_assistant_token
        self.timeout=settings.home_assistant_timeout
    @property
    def configured(self): return bool(self.base_url and self.token)
    def _request(self,path,method="GET",payload=None):
        if not self.configured: raise HomeAssistantUnavailable("A integração com o Home Assistant ainda não foi configurada.")
        if not self.base_url.startswith(("http://","https://")): raise HomeAssistantUnavailable("O endereço configurado para o Home Assistant é inválido.")
        body=json.dumps(payload).encode("utf-8") if payload is not None else None
        req=Request(self.base_url+path,data=body,method=method,headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json","Accept":"application/json"})
        try:
            with urlopen(req,timeout=self.timeout) as resp:
                raw=resp.read()
                return json.loads(raw.decode("utf-8")) if raw else None
        except HTTPError as err:
            if err.code in (401,403): raise HomeAssistantUnavailable("O Home Assistant recusou a autenticação.") from None
            if err.code==404: raise HomeAssistantUnavailable("O dispositivo ou recurso solicitado não foi encontrado.") from None
            raise HomeAssistantUnavailable(f"Home Assistant respondeu com HTTP {err.code}.") from None
        except (URLError,TimeoutError,OSError,ValueError):
            raise HomeAssistantUnavailable("Não foi possível alcançar o Home Assistant.") from None
    def status(self):
        if not self.configured: return {"configured":False,"reachable":False,"state":"not_configured"}
        try:
            result=self._request("/api/")
            return {"configured":True,"reachable":True,"state":"connected","message":result.get("message","API disponível") if isinstance(result,dict) else "API disponível"}
        except HomeAssistantUnavailable as err:
            return {"configured":True,"reachable":False,"state":"unreachable","message":str(err)}
    def list_devices(self):
        states=self._request("/api/states")
        devices=[]
        for item in states if isinstance(states,list) else []:
            eid=item.get("entity_id","")
            domain=eid.split(".",1)[0] if "." in eid else ""
            if domain not in SUPPORTED_DOMAINS or not _ENTITY_ID.fullmatch(eid): continue
            attrs=item.get("attributes") or {}
            devices.append({"entity_id":eid,"name":attrs.get("friendly_name") or eid,"domain":domain,"state":item.get("state","unknown")})
        return devices
    def get_device(self,entity_id):
        if not _ENTITY_ID.fullmatch(entity_id or ""): raise ValueError("Dispositivo não permitido.")
        item=self._request("/api/states/"+entity_id)
        if not isinstance(item,dict): raise HomeAssistantUnavailable("O Home Assistant retornou um estado inválido.")
        attrs=item.get("attributes") or {}
        return {"entity_id":entity_id,"name":attrs.get("friendly_name") or entity_id,"domain":entity_id.split(".",1)[0],"state":item.get("state","unknown")}
    def call_service(self,entity_id,service):
        if service not in SAFE_SERVICES or not _ENTITY_ID.fullmatch(entity_id or ""): raise ValueError("Dispositivo ou comando não permitido.")
        domain=entity_id.split(".",1)[0]
        self._request(f"/api/services/{domain}/{service}",method="POST",payload={"entity_id":entity_id})
        expected="on" if service=="turn_on" else "off"
        device=None
        for attempt in range(5):
            if attempt: time.sleep(.35)
            device=self.get_device(entity_id)
            if (device["state"]==expected or (domain=="media_player" and service=="turn_on" and device["state"] in {"idle","playing","paused","buffering"})):
                return {"accepted":True,"verified":True,**device}
        return {"accepted":True,"verified":False,**device,"expected_state":expected}

home_assistant=HomeAssistantBridge()
