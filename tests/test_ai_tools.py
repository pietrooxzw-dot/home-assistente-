import json
from types import SimpleNamespace

from app.ai import engine
from app.memory import store


def test_tool_rejects_unsupported_action():
    result = engine.ai_engine._run_tool(
        "controlar_dispositivo",
        json.dumps({"entity_id": "light.sala", "acao": "delete"}),
    )
    assert result == {"ok": False, "error": "Ação não permitida."}


def test_tool_control_records_verified_result(tmp_path, monkeypatch):
    monkeypatch.setattr(store.settings, "database_path", str(tmp_path / "actions.db"))
    store.initialize_memory()

    fake_ha = SimpleNamespace(
        call_service=lambda entity_id, action: {
            "accepted": True, "verified": True, "entity_id": entity_id,
            "action": action, "state": "on",
        }
    )
    monkeypatch.setattr(engine, "home_assistant", fake_ha)

    result = engine.ai_engine._run_tool(
        "controlar_dispositivo",
        json.dumps({"entity_id": "light.sala", "acao": "turn_on"}),
    )

    assert result["ok"] is True
    actions = store.get_recent_actions()
    assert len(actions) == 1
    assert actions[0]["entity_id"] == "light.sala"
    assert actions[0]["success"] is True


def test_unknown_tool_does_not_execute():
    result = engine.ai_engine._run_tool("executar_qualquer_coisa", "{}")
    assert result == {"ok": False, "error": "Ferramenta desconhecida."}
