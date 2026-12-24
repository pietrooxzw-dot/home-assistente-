from app.actions import house


def test_shopping_items_are_persistent_and_can_be_marked_bought(tmp_path, monkeypatch):
    monkeypatch.setattr(house.settings, "database_path", str(tmp_path / "house.db"))
    house.initialize_house_actions()

    item, created = house.add_shopping_item("Leite")
    assert created is True
    assert item["name"] == "Leite"
    assert len(house.list_shopping_items()) == 1

    bought = house.mark_shopping_item_bought("leite")
    assert bought["status"] == "bought"
    assert house.list_shopping_items() == []
    assert len(house.list_shopping_items("bought")) == 1


def test_duplicate_shopping_item_is_not_added_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(house.settings, "database_path", str(tmp_path / "house.db"))
    house.initialize_house_actions()

    _, first_created = house.add_shopping_item("Pão")
    _, second_created = house.add_shopping_item("pão")

    assert first_created is True
    assert second_created is False
    assert len(house.list_shopping_items()) == 1


def test_tasks_can_be_created_listed_and_completed(tmp_path, monkeypatch):
    monkeypatch.setattr(house.settings, "database_path", str(tmp_path / "house.db"))
    house.initialize_house_actions()

    task = house.add_task("Regar as plantas")
    assert task["status"] == "pending"
    assert len(house.list_tasks()) == 1

    completed = house.complete_task("regar as plantas")
    assert completed["status"] == "done"
    assert house.list_tasks() == []
    assert len(house.list_tasks("done")) == 1
