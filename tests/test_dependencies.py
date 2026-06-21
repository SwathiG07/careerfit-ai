import pytest
import importlib

def test_core_dependencies_can_be_imported():
    """
    Test that all top-level modules required by the codebase 
    can be imported successfully. This acts as a sanity check 
    to ensure requirements.txt captures everything needed.
    """
    core_modules = [
        "fastapi",
        "uvicorn",
        "multipart",  # python-multipart
        "pydantic",
        "pydantic_settings",
        "sqlalchemy",
        "asyncpg",
        "alembic",
        "pgvector",
        "sentence_transformers",
        "google.generativeai",
        "PyPDF2",
        "pdfplumber",
        "fitz",  # PyMuPDF
        "fpdf",  # fpdf2
        "streamlit",
        "requests",
        "plotly",
        "dotenv",  # python-dotenv
    ]
    
    missing_modules = []
    for module_name in core_modules:
        try:
            importlib.import_module(module_name)
        except ImportError:
            missing_modules.append(module_name)
            
    assert not missing_modules, f"Missing required core modules: {missing_modules}"

def test_app_starts_successfully():
    """
    Test that the main app module can be imported without errors, 
    verifying no indirect ImportErrors occur during application startup.
    """
    try:
        import app.main
    except Exception as e:
        pytest.fail(f"Failed to import app.main: {e}")
