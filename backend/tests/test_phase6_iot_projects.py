import pytest
from fastapi.testclient import TestClient

def test_phase6_iot_project_generation_and_hardware_specs(client: TestClient):
    # 1. Register test user
    reg_res = client.post("/api/v1/auth/register", json={
        "email": "iot_architect@example.com",
        "password": "SecurePassword123!",
        "full_name": "IoT Embedded Specialist"
    })
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # 2. Test ESP32 IoT Project Generation
    esp32_payload = {
        "title": "ESP32 Industrial Air Quality Node",
        "description": "Continuous VOC and particulate matter environmental monitor with FreeRTOS multitasking and cloud sync.",
        "category": "Embedded / IoT",
        "difficulty": "Intermediate",
        "target_skills": ["C++", "ESP32", "FreeRTOS", "MQTT"],
        "is_iot": True,
        "hardware_target": "ESP32"
    }
    esp32_res = client.post("/api/v1/projects/generate", json=esp32_payload, headers=auth_headers)
    assert esp32_res.status_code == 201
    esp32_data = esp32_res.json()
    assert esp32_data["is_iot"] is True
    assert len(esp32_data["hardware_components"]) >= 3
    assert len(esp32_data["pin_configuration"]) >= 4
    assert len(esp32_data["wiring_table"]) >= 4
    assert esp32_data["circuit_diagram_ascii"] is not None
    assert "ESP32" in esp32_data["circuit_diagram_ascii"]
    assert any(f["file_path"].endswith(".cpp") for f in esp32_data["files"])
    assert any(f["file_path"] == "simulation/wokwi.toml" for f in esp32_data["files"])

    # 3. Test Raspberry Pi IoT Gateway Generation
    rpi_payload = {
        "title": "Raspberry Pi Industrial Edge Gateway",
        "description": "Local telemetry aggregation node with I2C/SPI sensor sampling, relay control, and SQLite caching.",
        "category": "Embedded / IoT",
        "difficulty": "Advanced",
        "target_skills": ["Python", "Raspberry Pi", "Linux", "MQTT", "I2C"],
        "is_iot": True,
        "hardware_target": "Raspberry Pi"
    }
    rpi_res = client.post("/api/v1/projects/generate", json=rpi_payload, headers=auth_headers)
    assert rpi_res.status_code == 201
    rpi_data = rpi_res.json()
    assert rpi_data["is_iot"] is True
    assert any("Raspberry Pi" in comp["component"] for comp in rpi_data["hardware_components"])
    assert any("Pin 1" in p["pin"] for p in rpi_data["pin_configuration"])
    assert "RASPBERRY PI" in rpi_data["circuit_diagram_ascii"]
    assert any("telemetry_daemon.py" in f["file_path"] for f in rpi_data["files"])

    # 4. Test STM32 Microcontroller Project Generation
    stm32_payload = {
        "title": "STM32 Low-Power IMU Vibration Monitor",
        "description": "Ultra-low power asset tracker with motion detection, one-wire temperature probe, and deep-sleep cycling.",
        "category": "Embedded / IoT",
        "difficulty": "Advanced",
        "target_skills": ["C", "STM32", "ARM Cortex-M", "CMSIS"],
        "is_iot": True,
        "hardware_target": "STM32"
    }
    stm32_res = client.post("/api/v1/projects/generate", json=stm32_payload, headers=auth_headers)
    assert stm32_res.status_code == 201
    stm32_data = stm32_res.json()
    assert stm32_data["is_iot"] is True
    assert any("STM32" in comp["component"] for comp in stm32_data["hardware_components"])
    assert any("PB8" in p["pin"] for p in stm32_data["pin_configuration"])
    assert "STM32" in stm32_data["circuit_diagram_ascii"]

    # 5. Test Arduino Uno Sensor Project Generation
    arduino_payload = {
        "title": "Arduino Climate Station & Alert Buzzer",
        "description": "Compact climate monitor with DHT22, I2C LCD readout, and active threshold buzzer alarm.",
        "category": "Embedded / IoT",
        "difficulty": "Beginner",
        "target_skills": ["C++", "Arduino", "Sensors", "Electronics"],
        "is_iot": True,
        "hardware_target": "Arduino"
    }
    arduino_res = client.post("/api/v1/projects/generate", json=arduino_payload, headers=auth_headers)
    assert arduino_res.status_code == 201
    arduino_data = arduino_res.json()
    assert arduino_data["is_iot"] is True
    assert any("Arduino Uno" in comp["component"] for comp in arduino_data["hardware_components"])
    assert "ARDUINO" in arduino_data["circuit_diagram_ascii"]
    assert any(f["file_path"].endswith(".ino") for f in arduino_data["files"])

    # 6. Verify IoT Project Retrieval by ID
    esp32_id = esp32_data["id"]
    get_res = client.get(f"/api/v1/projects/{esp32_id}", headers=auth_headers)
    assert get_res.status_code == 200
    retrieved = get_res.json()
    assert retrieved["id"] == esp32_id
    assert retrieved["is_iot"] is True
    assert retrieved["circuit_diagram_ascii"] is not None
    assert len(retrieved["hardware_components"]) > 0
    assert len(retrieved["pin_configuration"]) > 0
    assert len(retrieved["wiring_table"]) > 0
