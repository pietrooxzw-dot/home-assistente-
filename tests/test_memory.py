from app.memory import store


def test_history_is_saved_and_returned_in_order(tmp_path, monkeypatch):
    database = tmp_path / "test_memory.db"
    monkeypatch.setattr(store.settings, "database_path", str(database))

    store.initialize_memory()
    store.save_turn("session-1", "Oi", "Olá!")
    store.save_turn("session-1", "Como você se chama?", "Sou a Home Intelligence.")

    history = store.get_history("session-1")

    assert history == [
        {"role": "user", "content": "Oi"},
        {"role": "assistant", "content": "Olá!"},
        {"role": "user", "content": "Como você se chama?"},
        {"role": "assistant", "content": "Sou a Home Intelligence."},
    ]


def test_history_is_isolated_between_conversations(tmp_path, monkeypatch):
    database = tmp_path / "test_memory.db"
    monkeypatch.setattr(store.settings, "database_path", str(database))

    store.initialize_memory()
    store.save_turn("session-a", "Mensagem A", "Resposta A")
    store.save_turn("session-b", "Mensagem B", "Resposta B")

    assert store.get_history("session-a") == [
        {"role": "user", "content": "Mensagem A"},
        {"role": "assistant", "content": "Resposta A"},
    ]


def test_device_action_audit_is_persistent(tmp_path, monkeypatch):
    database = tmp_path / "test_memory.db"
    monkeypatch.setattr(store.settings, "database_path", str(database))

    store.initialize_memory()
    store.save_action("light.sala", "turn_on", True, '{"verified": true}')

    actions = store.get_recent_actions()
    assert len(actions) == 1
    assert actions[0]["entity_id"] == "light.sala"
    assert actions[0]["action"] == "turn_on"
    assert actions[0]["success"] is True
