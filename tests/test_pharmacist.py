import os
import base64
import tempfile
import builtins
import types
import pytest

from Backend import pharmacist

# Helper to create a temporary image file
def create_temp_image(content=b"fakeimage"):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    tmp.write(content)
    tmp.close()
    return tmp.name

def test_encode_image_success(tmp_path):
    # Create a dummy image file
    img_path = tmp_path / "test.jpg"
    img_path.write_bytes(b"dummydata")
    encoded = pharmacist.encode_image(str(img_path))
    assert isinstance(encoded, str)
    assert encoded == base64.b64encode(b"dummydata").decode("utf-8")

def test_encode_image_file_not_found():
    # Path that does not exist
    with pytest.raises(FileNotFoundError):
        pharmacist.encode_image("nonexistent.jpg")

def test_pharmacist_specialist_missing_params():
    # No image or query
    result = pharmacist.Pharmacist_specialist("", "")
    assert result == "Upload image and pass the query both"

def test_pharmacist_specialist_calls_groq(monkeypatch):
    # Mock the Groq client and its chat.completions.create method
    class DummyChoice:
        def __init__(self, content):
            self.message = types.SimpleNamespace(content=content)

    class DummyCompletion:
        def __init__(self, content):
            self.choices = [DummyChoice(content)]

    class DummyChat:
        def __init__(self, *args, **kwargs):
            pass
        def completions(self):
            return self

    class DummyGroq:
        def __init__(self, api_key=None):
            self.api_key = api_key
        def chat(self):
            return DummyChat()

    # Replace the Groq class in the module with DummyGroq
    monkeypatch.setattr(pharmacist, "Groq", DummyGroq)

    # Prepare dummy image and query
    img_path = create_temp_image()
    encoded = pharmacist.encode_image(img_path)
    query = "What is this medicine used for?"

    # Capture the arguments passed to chat.completions.create
    captured = {}
    def fake_create(self, model, messages, temperature):
        captured["model"] = model
        captured["messages"] = messages
        captured["temperature"] = temperature
        return DummyCompletion("Mocked response")

    monkeypatch.setattr(DummyChat, "completions", fake_create, raising=False)

    response = pharmacist.Pharmacist_specialist(encoded, query)

    # Verify that the mocked response is returned
    assert response == "Mocked response"

    # Verify that the correct model and temperature were used
    assert captured["model"] == "meta-llama/llama-4-scout-17b-16e-instruct"
    assert captured["temperature"] == 0.7

    # Verify that the messages contain the expected structure
    assert isinstance(captured["messages"], list)
    system_msg = captured["messages"][0]
    user_msg = captured["messages"][1]
    assert system_msg["role"] == "system"
    assert user_msg["role"] == "user"
    # Check that the image URL is correctly formatted
    image_url = user_msg["content"][1]["image_url"]["url"]
    assert image_url.startswith("data:image/jpeg;base64,")

    # Clean up temp file
    os.unlink(img_path)

if __name__ == "__main__":
    pytest.main([__file__])