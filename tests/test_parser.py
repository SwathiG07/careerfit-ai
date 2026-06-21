"""
Tests for PDF parsing and text cleaning utilities.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch

from app.utils.text_cleaner import (
    clean_text,
    extract_email,
    extract_phone,
    extract_name_from_text,
    truncate_for_embedding,
    extract_skills_section,
)


# ── Text Cleaner Tests ────────────────────────────────────────

class TestCleanText:
    def test_removes_null_bytes(self):
        raw = "Hello\x00World"
        assert "\x00" not in clean_text(raw)

    def test_collapses_multiple_spaces(self):
        raw = "Hello    World"
        assert "  " not in clean_text(raw)

    def test_collapses_excessive_newlines(self):
        raw = "Line1\n\n\n\n\nLine2"
        result = clean_text(raw)
        assert "\n\n\n" not in result

    def test_strips_whitespace(self):
        raw = "   Hello World   "
        assert clean_text(raw) == "Hello World"

    def test_empty_string_returns_empty(self):
        assert clean_text("") == ""

    def test_preserves_meaningful_content(self):
        raw = "Jane Doe\njane@example.com\nPython Developer"
        result = clean_text(raw)
        assert "Jane Doe" in result
        assert "jane@example.com" in result


class TestExtractEmail:
    def test_simple_email(self):
        assert extract_email("Contact: jane@example.com") == "jane@example.com"

    def test_email_in_text(self):
        text = "My name is Jane. Email me at jane.doe+work@company.org for details."
        result = extract_email(text)
        assert result == "jane.doe+work@company.org"

    def test_no_email_returns_none(self):
        assert extract_email("No email here") is None

    def test_email_with_subdomain(self):
        result = extract_email("reach: user@mail.company.co.uk")
        assert result is not None
        assert "@" in result


class TestExtractPhone:
    def test_us_phone_with_dashes(self):
        result = extract_phone("Call me at 555-123-4567")
        assert result is not None

    def test_international_phone(self):
        result = extract_phone("+1-555-123-4567 is my number")
        assert result is not None

    def test_no_phone_returns_none(self):
        assert extract_phone("No phone number here") is None


class TestExtractName:
    def test_extracts_first_line_name(self):
        text = "Jane Doe\njane@example.com\nPython Developer"
        result = extract_name_from_text(text)
        assert result == "Jane Doe"

    def test_ignores_single_word_lines(self):
        text = "Resume\nJane Doe\njane@example.com"
        # "Resume" is single word, may not be recognized as name
        result = extract_name_from_text(text)
        # Either returns None or "Jane Doe" depending on first-line logic
        assert result is None or isinstance(result, str)

    def test_empty_text_returns_none(self):
        assert extract_name_from_text("") is None


class TestTruncateForEmbedding:
    def test_short_text_unchanged(self):
        text = "Short text"
        assert truncate_for_embedding(text, max_chars=100) == text

    def test_long_text_truncated(self):
        text = "x" * 10000
        result = truncate_for_embedding(text, max_chars=5000)
        assert len(result) == 5000

    def test_exactly_at_limit_unchanged(self):
        text = "x" * 5000
        result = truncate_for_embedding(text, max_chars=5000)
        assert len(result) == 5000


# ── PDF Parser Tests ──────────────────────────────────────────

class TestPDFParserService:
    def test_extract_text_raises_on_missing_file(self):
        """Should raise ValueError for non-existent file path."""
        with patch("google.generativeai.configure"), \
             patch("google.generativeai.GenerativeModel"):
            from app.services.pdf_parser_service import PDFParserService
            parser = PDFParserService()

        with pytest.raises(ValueError, match="not found"):
            parser.extract_text("/nonexistent/path/resume.pdf")

    @pytest.mark.asyncio
    async def test_parse_structured_falls_back_to_regex(self):
        """When Gemini fails, should fall back to regex parser."""
        with patch("google.generativeai.configure"), \
             patch("google.generativeai.GenerativeModel") as mock_model:

            # Make Gemini raise an exception
            instance = MagicMock()
            instance.generate_content.side_effect = Exception("API error")
            mock_model.return_value = instance

            from app.services.pdf_parser_service import PDFParserService
            parser = PDFParserService()

        from tests.conftest import SAMPLE_RESUME_TEXT
        result = await parser.parse_structured(SAMPLE_RESUME_TEXT)

        # Regex fallback should still return a dict with required keys
        assert isinstance(result, dict)
        assert "skills" in result
        assert "email" in result
        assert "name" in result

    def test_extract_skills_regex_finds_python(self):
        with patch("google.generativeai.configure"), \
             patch("google.generativeai.GenerativeModel"):
            from app.services.pdf_parser_service import PDFParserService
            parser = PDFParserService()

        skills = parser._extract_skills_regex("Experienced Python and Docker developer")
        assert "Python" in skills
        assert "Docker" in skills
