"""
CareerFit AI — Text Cleaner Utility

Text normalization, extraction, and cleaning functions.
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def clean_text(raw: str) -> str:
    """
    Normalize whitespace and remove junk characters from raw text.

    Args:
        raw: Raw text extracted from PDF.

    Returns:
        Cleaned, normalized string.
    """
    if not raw:
        return ""

    # Remove null bytes and control characters (except newlines/tabs)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", raw)

    # Collapse multiple spaces into one
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)

    return text.strip()


def extract_email(text: str) -> Optional[str]:
    """
    Extract the first email address found in text.

    Args:
        text: Input text.

    Returns:
        Email string or None.
    """
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
    """
    Extract the first phone number found in text.

    Handles formats: +1-555-123-4567, (555) 123-4567, 555.123.4567, etc.

    Args:
        text: Input text.

    Returns:
        Phone string or None.
    """
    pattern = (
        r"(\+?\d{1,3}[\s\-.]?)?"   # optional country code
        r"(\(?\d{3}\)?[\s\-.]?)"    # area code
        r"\d{3}[\s\-.]?\d{4}"       # local number
    )
    match = re.search(pattern, text)
    return match.group(0).strip() if match else None


def extract_name_from_text(text: str) -> Optional[str]:
    """
    Attempt to extract a candidate name from the first line of resume text.

    Args:
        text: Resume text.

    Returns:
        Name string from the first non-empty line, or None.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines:
        first = lines[0]
        # Likely a name: 2-5 words, each capitalized, no digits
        if re.match(r"^[A-Za-z\s\.\-]{2,60}$", first) and len(first.split()) >= 2:
            return first
    return None


def truncate_for_embedding(text: str, max_chars: int = 5000) -> str:
    """
    Truncate text to fit within model token limits.

    Args:
        text: Input text.
        max_chars: Maximum character count.

    Returns:
        Truncated text.
    """
    if len(text) <= max_chars:
        return text
    logger.debug("Text truncated from %d to %d chars for embedding.", len(text), max_chars)
    return text[:max_chars]


def extract_skills_section(text: str) -> str:
    """
    Attempt to extract the skills section from resume text.

    Args:
        text: Full resume text.

    Returns:
        Skills section text, or full text if section not found.
    """
    skill_headers = re.compile(
        r"\b(skills?|technical skills?|core competencies|technologies|expertise)\b",
        re.IGNORECASE,
    )
    lines = text.splitlines()
    start_idx = None

    for i, line in enumerate(lines):
        if skill_headers.search(line):
            start_idx = i
            break

    if start_idx is None:
        return text

    # Collect up to 30 lines after the header
    section_lines = lines[start_idx : start_idx + 30]
    return "\n".join(section_lines)
