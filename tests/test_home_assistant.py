from app.integrations.home_assistant import HomeAssistantBridge


def test_status_is_disabled_without_credentials(monkeypatch):
    bridge = HomeAssistantBridge()
    bridge.base_url = None
    bridge.token = None
    assert bridge.status() == {
        "configured": False, "reachable": False, "state": "not_configured"
    }


def test_device_list_filters_unsupported_entities(monkeypatch):
    bridge = HomeAssistantBridge()
    bridge.base_url = "http://homeassistant.local:8123"
    bridge.token = "test-token"
    bridge._request = lambda path: [
        {"entity_id": "light.sala", "state": "on",
         "attributes": {"friendly_name": "Luz da sala"}},
        {"entity_id": "sensor.temperatura", "state": "24",
         "attributes": {"friendly_name": "Temperatura"}},
        {"entity_id": "media_player.tv_sala", "state": "off",
         "attributes": {}},
    ]
    devices = bridge.list_devices()
    assert [item["entity_id"] for item in devices] == [
        "light.sala", "media_player.tv_sala"
    ]


def test_only_allowlisted_services_are_accepted():
    bridge = HomeAssistantBridge()
    try:
        bridge.call_service("light.sala", "delete")
    except ValueError:
        pass
    else:
        raise AssertionError("Arbitrary service must be rejected")


def test_invalid_entity_domains_are_rejected():
    bridge = HomeAssistantBridge()
    try:
        bridge.call_service("lock.porta", "turn_off")
    except ValueError:
        pass
    else:
        raise AssertionError("Unsupported entity domain must be rejected")
