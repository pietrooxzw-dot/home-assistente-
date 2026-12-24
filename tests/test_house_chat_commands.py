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


def test_chat_command_creates_and_completes_task(tmp_path, monkeypatch):
    setup_database(tmp_path, monkeypatch)

    created = main.handle_house_action("Crie uma tarefa para regar as plantas")
    assert "tarefa adicionada" in created.lower()
    assert len(house.list_tasks()) == 1

    completed = main.handle_house_action("Conclua a tarefa regar as plantas")
    assert "tarefa concluída" in completed.lower()
    assert house.list_tasks() == []
    assert len(house.list_tasks("done")) == 1


def test_exact_user_phrase_adds_leite_to_shopping_list(tmp_path, monkeypatch):
    setup_database(tmp_path, monkeypatch)

    reply = main.handle_house_action("Adicione leite à lista de compras.")

    assert "leite" in reply.lower()
    items = house.list_shopping_items()
    assert len(items) == 1
    assert items[0]["name"].casefold() == "leite"
