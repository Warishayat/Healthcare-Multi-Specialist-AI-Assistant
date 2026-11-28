import os
import base64
import builtins
import types
import pytest
from unittest import mock

# Import the module under test
import Backend.Dental_Module as dm

# Helper to create a temporary file
@pytest.fixture
def temp_image(tmp_path):
    path = tmp_path / "test.jpg"
    path.write_bytes(b"fakeimagecontent")
    return str(path)

def test_encode_image_success(temp_image):
    """Should return base64 string for existing file."""
    encoded = dm.encode_image(temp_image)
    assert isinstance(encoded, str)
    assert encoded == base64.b64encode(b"fakeimagecontent").decode("utf-8")

def test_encode_image_file_not_found():
    """Should raise FileNotFoundError when file does not exist."""
    with pytest.raises(FileNotFoundError) as exc:
        dm.encode_image("nonexistent.jpg")
    assert "Image file not found" in str(exc.value)

def test_encode_image_exception(monkeypatch):
    """Should re‑raise any exception after logging."""
    def bad_open(*args, **kwargs):
        raise ValueError("bad")
    monkeypatch.setattr(builtins, "open", bad_open)
    with pytest.raises(ValueError):
        dm.encode_image("any.jpg")

def test_dental_specialist_missing_params():
    """Return error message when either param missing."""
    assert dm.Dental_Specialist("", "query") == "Upload image and pass the query both"
    assert dm.Dental_Specialist("img", "") == "Upload image and pass the query both"

def test_dental_specialist_api_call(monkeypatch):
    """Ensure Groq client is called with correct arguments and response returned."""
    # Mock the Groq client and its chat.completions.create method
    mock_completion = types.SimpleNamespace(
        choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="diagnosis"))]
    )
    mock_chat = mock.Mock()
    mock_chat.completions.create.return_value = mock_completion
    mock_client = mock.Mock()
    mock_client.chat = mock_chat

    # Patch the Groq constructor to return our mock client
    monkeypatch.setattr(dm, "Groq", lambda api_key: mock_client)

    # Call the function
    result = dm.Dental_Specialist("encodedimage", "I have a toothache")
    assert result == "diagnosis"

    # Verify that the messages were constructed correctly
    expected_user_content = "I have a toothache\nImage: data:image/jpeg;base64,encodedimage"
    mock_chat.completions.create.assert_called_once()
    args, kwargs = mock_chat.completions.create.call_args
    assert kwargs["model"] == "meta-llama/llama-4-scout-17b-16e-instruct"
    assert kwargs["temperature"] == 0.7
    # Check that the user message contains the expected content
    user_msg = kwargs["messages"][1]["content"]
    assert user_msg == expected_user_content

def test_dental_specialist_api_error(monkeypatch):
    """If the API call raises an exception, the function should print an error and return None."""
    mock_chat = mock.Mock()
    mock_chat.completions.create.side_effect = RuntimeError("API failure")
    mock_client = mock.Mock()
    mock_client.chat = mock_chat
    monkeypatch.setattr(dm, "Groq", lambda api_key: mock_client)

    with mock.patch("builtins.print") as mock_print:
        result = dm.Dental_Specialist("img", "query")
        assert result is None
        mock_print.assert_called_with("You have some issue at API failure")

def test_main_block(monkeypatch, tmp_path):
    """Test the __main__ block logic without actual API call."""
    # Create a dummy image file
    img_path = tmp_path / "dental.jfif"
    img_path.write_bytes(b"content")
    # Patch os.path.exists to return True for our image path
    monkeypatch.setattr(os.path, "exists", lambda p: str(p) == str(img_path))
    # Patch encode_image to return a known string
    monkeypatch.setattr(dm, "encode_image", lambda image_path: "encoded")
    # Patch Dental_Specialist to return a known response
    monkeypatch.setattr(dm, "Dental_Specialist", lambda encode_img, query: "response")
    # Capture print output
    with mock.patch("builtins.print") as mock_print:
        dm.__main__()  # invoke the main block
        # Verify that the response was printed
        mock_print.assert_any_call("Dental Specialist response:")
        mock_print.assert_any_call("response")