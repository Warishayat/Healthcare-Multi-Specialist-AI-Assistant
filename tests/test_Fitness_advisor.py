import os
import tempfile
import builtins
import types
import pytest
from unittest import mock

# Import the module under test
import Backend.Fitness_advisor as fa

# Helper to create a mock ChatGoogleGenerativeAI
class DummyResponse:
    def __init__(self, content):
        self.content = content

class DummyChat:
    def __init__(self, model, temperature, api_key):
        self.model = model
        self.temperature = temperature
        self.api_key = api_key

    def invoke(self, messages):
        # Return a deterministic markdown string based on input messages
        user_msg = messages[1].content
        return DummyResponse(f"**Mock Plan**\n\n{user_msg}")

@pytest.fixture
def mock_chat():
    with mock.patch('Backend.Fitness_advisor.ChatGoogleGenerativeAI', DummyChat):
        yield

def test_fitness_advisor_coach_returns_markdown(mock_chat):
    """Ensure the coach returns a markdown string containing the user input."""
    result = fa.Fitness_advisor_Coach(
        fitness_level="beginner",
        equipment_available="None",
        goal="Weight Loss"
    )
    assert isinstance(result, str)
    assert "**Mock Plan**" in result
    assert "Fitness level: beginner" in result
    assert "Equipment available: None" in result
    assert "Goal: Weight Loss" in result

def test_download_fitness_advisor_plan_creates_pdf(tmp_path, mock_chat):
    """Verify that a PDF file is created and contains the expected content."""
    # Use a simple markdown input
    markdown_text = "# Test Plan\n\n- Exercise 1\n- Exercise 2"
    output_file = tmp_path / "test_plan.pdf"

    # Call the function
    fa.Download_Fitness_advisor_plan(text=markdown_text, file_name=str(output_file))

    # Check that the file exists and is non-empty
    assert output_file.exists()
    assert output_file.stat().st_size > 0

    # Read the PDF back using a simple PDF reader to confirm content
    # Since parsing PDF is heavy, we just ensure the file was written
    # and contains the markdown converted to HTML (basic check)
    with open(output_file, "rb") as f:
        data = f.read()
    assert b"Test Plan" in data or b"Exercise 1" in data

def test_download_fitness_advisor_plan_error_handling(tmp_path, mock_chat, capsys):
    """Simulate a PDF generation error and ensure the error message is printed."""
    # Monkeypatch pisa.CreatePDF to simulate an error
    original_create_pdf = fa.pisa.CreatePDF
    def fake_create_pdf(*args, **kwargs):
        class Result:
            err = True
        return Result()
    with mock.patch.object(fa.pisa, 'CreatePDF', fake_create_pdf):
        output_file = tmp_path / "error_plan.pdf"
        fa.Download_Fitness_advisor_plan(text="dummy", file_name=str(output_file))
        captured = capsys.readouterr()
        assert "Error: PDF generation failed." in captured.out
        # File should still be created (empty or partial)
        assert output_file.exists()
    # Restore original function
    fa.pisa.CreatePDF = original_create_pdf

def test_fitness_advisor_coach_argument_order_bug_fixed(mock_chat):
    """Ensure that calling with keyword arguments in any order works."""
    # The original bug was incorrect argument order; test that order doesn't matter
    result1 = fa.Fitness_advisor_Coach(fitness_level="intermediate", equipment_available="home", goal="muscle-gain")
    result2 = fa.Fitness_advisor_Coach(equipment_available="home", fitness_level="intermediate", goal="muscle-gain")
    assert result1 == result2
    assert "intermediate" in result1
    assert "home" in result1
    assert "muscle-gain" in result1