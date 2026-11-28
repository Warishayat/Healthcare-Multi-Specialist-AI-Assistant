import os
import tempfile
import shutil
import pytest
from pathlib import Path
from unittest import mock

# Import the module under test
import Backend.Medical_Report_Analyzer as mra

# Helper to create a temporary PDF file
def create_temp_pdf(content=b"Dummy PDF content"):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    tmp.write(content)
    tmp.close()
    return tmp.name

@pytest.fixture
def temp_pdf(tmp_path):
    pdf_path = tmp_path / "test.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%Dummy PDF")
    return str(pdf_path)

def test_save_temp_file_with_path(temp_pdf):
    # Should copy the file to temp_files directory
    temp_path = mra.save_temp_file(temp_pdf, file_type="pdf")
    assert Path(temp_path).exists()
    # Content should match original
    assert Path(temp_path).read_bytes() == Path(temp_pdf).read_bytes()
    # Clean up
    mra.cleanup_temp_file(temp_path)

def test_save_temp_file_with_bytes():
    data = b"Some binary data"
    temp_path = mra.save_temp_file(data, file_type="pdf")
    assert Path(temp_path).exists()
    assert Path(temp_path).read_bytes() == data
    mra.cleanup_temp_file(temp_path)

def test_save_temp_file_invalid_type():
    with pytest.raises(ValueError):
        mra.save_temp_file(b"data", file_type="txt")

def test_cleanup_temp_file_nonexistent(tmp_path):
    # Removing a non-existent file should not raise
    non_existent = tmp_path / "does_not_exist.tmp"
    mra.cleanup_temp_file(str(non_existent))

def test_rag_pipeline_invalid_file_type():
    with pytest.raises(ValueError):
        mra.rag_pipeline(b"data", file_type="txt")

def test_rag_pipeline_file_not_found():
    # Provide a path that does not exist
    with pytest.raises(FileNotFoundError):
        mra.rag_pipeline("nonexistent.pdf", file_type="pdf")

def test_query_medical_report_with_mock_vector_and_model():
    # Mock vector store to return predefined docs
    mock_vector = mock.Mock()
    mock_vector.similarity_search.return_value = [
        mock.Mock(page_content="Patient has high RBC count."),
        mock.Mock(page_content="RBC count normal range is 4.5-5.9 million cells per microliter.")
    ]

    # Mock model to return a dict with content
    mock_model = mock.Mock()
    mock_model.invoke.return_value = {"content": "RBC count is high."}

    response = mra.query_medical_report(mock_vector, mock_model, "What about RBC?")
    assert response == "RBC count is high."

def test_query_medical_report_model_returns_string():
    # Mock vector store
    mock_vector = mock.Mock()
    mock_vector.similarity_search.return_value = [
        mock.Mock(page_content="Some context.")
    ]

    # Mock model to return a simple string
    mock_model = mock.Mock()
    mock_model.invoke.return_value = "Answer is 42."

    response = mra.query_medical_report(mock_vector, mock_model, "What is 2+2?")
    assert response == "Answer is 42."

def test_query_medical_report_model_returns_object():
    # Mock vector store
    mock_vector = mock.Mock()
    mock_vector.similarity_search.return_value = [
        mock.Mock(page_content="Context.")
    ]

    # Mock model to return an object with .content attribute
    class DummyResponse:
        def __init__(self, content):
            self.content = content

    mock_model = mock.Mock()
    mock_model.invoke.return_value = DummyResponse("Object answer.")

    response = mra.query_medical_report(mock_vector, mock_model, "Question?")
    assert response == "Object answer."

# Ensure environment variable check works
def test_missing_gemini_api_key(monkeypatch):
    # Temporarily unset the key
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(EnvironmentError):
        # Reload the module to trigger the check
        import importlib
        importlib.reload(mra)