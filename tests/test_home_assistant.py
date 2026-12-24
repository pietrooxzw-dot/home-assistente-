from app.integrations.home_assistant import HomeAssistantBridge


def test_status_is_disabled_without_credentials():
    bridge = HomeAssistantBridge()
    bridge.base_url = None
    bridge.token = None
    assert bridge.status() == {
        "configured": False, "reachable": False, "state": "not_configured"
    }


def test_device_list_filters_unsupported_entities():
    bridge = HomeAssistantBridge()
    bridge.base_url = "http://homeassistant.local:8123"
    bridge.token = "test-token"
    bridge._request = lambda path, method="GET", payload=None: [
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


def test_call_service_verifies_state_after_action():
    bridge = HomeAssistantBridge()
    bridge.base_url = "http://homeassistant.local:8123"
    bridge.token = "test-token"
    requests = []

    def fake_request(path, method="GET", payload=None):
        requests.append((path, method))
        if path.startswith("/api/services/"):
            return []
        return {
            "entity_id": "light.sala",
            "state": "on",
            "attributes": {"friendly_name": "Luz da sala"},
        }

    bridge._request = fake_request
    result = bridge.call_service("light.sala", "turn_on")

    assert result["accepted"] is True
    assert result["verified"] is True
    assert result["state"] == "on"
    assert len(requests) == 2
    assert requests[0][1] == "POST"
    assert requests[1][0] == "/api/states/light.sala"


def test_call_service_does_not_claim_success_when_state_did_not_change():
    bridge = HomeAssistantBridge()
    bridge.base_url = "http://homeassistant.local:8123"
    bridge.token = "test-token"

    def fake_request(path, method="GET", payload=None):
        if path.startswith("/api/services/"):
            return []
        return {
            "entity_id": "light.sala",
            "state": "off",
            "attributes": {"friendly_name": "Luz da sala"},
        }

    bridge._request = fake_request
    result = bridge.call_service("light.sala", "turn_on")

    assert result["accepted"] is True
    assert result["verified"] is False
    assert result["expected_state"] == "on"
