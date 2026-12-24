import main
from app.actions import house


def setup_database(tmp_path, monkeypatch):
    monkeypatch.setattr(house.settings, "database_path", str(tmp_path / "commands.db"))
    house.initialize_house_actions()


def test_chat_command_adds_and_lists_multiple_shopping_items(tmp_path, monkeypatch):
    setup_database(tmp_path, monkeypatch)

    reply = main.handle_house_action("Adicione leite e pão à lista de compras")

    assert "leite" in reply.lower()
    assert "pão" in reply.lower()
    assert [item["name"] for item in house.list_shopping_items()] == ["leite", "pão"]
    listed = main.handle_house_action("O que falta comprar?")
    assert "leite" in listed.lower()
    assert "pão" in listed.lower()


def test_task_requests_are_not_handled_as_house_features():
    assert main.handle_house_action("Crie uma tarefa para regar as plantas") is None


def test_exact_user_phrase_adds_leite_to_shopping_list(tmp_path, monkeypatch):
    setup_database(tmp_path, monkeypatch)

    reply = main.handle_house_action("Adicione leite à lista de compras.")

    assert "leite" in reply.lower()
    items = house.list_shopping_items()
    assert len(items) == 1
    assert items[0]["name"].casefold() == "leite"
