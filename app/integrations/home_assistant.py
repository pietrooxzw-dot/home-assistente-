"""Small, allowlisted Home Assistant REST bridge.

The bridge stays inactive until URL and long-lived access token are configured
as server-side environment variables. Secrets are never returned by status APIs.
"""
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings

SUPPORTED_DOMAINS = {"light", "fan", "media_player"}
SAFE_SERVICES = {"turn_on", "turn_off"}
_ENTITY_ID = re.compile(r"^(light|fan|media_player)\\.[a-z0-9_]+$")


class HomeAssistantUnavailable(RuntimeError):
    pass


class HomeAssistantBridge:
    def __init__(self):
        self.base_url = settings.home_assistant_url
        self.token = settings.home_assistant_token
        self.timeout = settings.home_assistant_timeout

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.token)

    def _request(self, path: str, method: str = "GET", payload=None):
        if not self.configured:
            raise HomeAssistantUnavailable("A integração com o Home Assistant ainda não foi configurada.")
        if not self.base_url.startswith(("http://", "https://")):
            raise HomeAssistantUnavailable("O endereço configurado para o Home Assistant é inválido.")
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else None
        except HTTPError as error:
            if error.code in (401, 403):
                raise HomeAssistantUnavailable("O Home Assistant recusou a autenticação.") from None
            raise HomeAssistantUnavailable(f"Home Assistant respondeu com HTTP {error.code}.") from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise HomeAssistantUnavailable("Não foi possível alcançar o Home Assistant.") from None

    def status(self) -> dict:
        if not self.configured:
            return {"configured": False, "reachable": False, "state": "not_configured"}
        try:
            result = self._request("/api/")
            return {
                "configured": True,
                "reachable": True,
                "state": "connected",
                "message": result.get("message", "API disponível") if isinstance(result, dict) else "API disponível",
            }
        except HomeAssistantUnavailable as error:
            return {"configured": True, "reachable": False, "state": "unreachable", "message": str(error)}

    def list_devices(self) -> list[dict]:
        states = self._request("/api/states")
        devices = []
        for item in states if isinstance(states, list) else []:
            entity_id = item.get("entity_id", "")
            domain = entity_id.split(".", 1)[0] if "." in entity_id else ""
            if domain not in SUPPORTED_DOMAINS or not _ENTITY_ID.fullmatch(entity_id):
                continue
            attributes = item.get("attributes") or {}
            devices.append({
                "entity_id": entity_id,
                "name": attributes.get("friendly_name") or entity_id,
                "domain": domain,
                "state": item.get("state", "unknown"),
            })
        return devices

    def call_service(self, entity_id: str, service: str) -> dict:
        """Safe primitive for future confirmed actions; never accepts arbitrary services."""
        if service not in SAFE_SERVICES or not _ENTITY_ID.fullmatch(entity_id or ""):
            raise ValueError("Dispositivo ou comando não permitido.")
        domain = entity_id.split(".", 1)[0]
        result = self._request(f"/api/services/{domain}/{service}", method="POST",
                               payload={"entity_id": entity_id})
        return {"accepted": True, "result": result}


home_assistant = HomeAssistantBridge()
