"""Tests for the filesystem plugin."""

import tempfile
from pathlib import Path

import pytest

# Test the utility functions used by filesystem plugin
from shared.utils import file_hash, sanitize_path, truncate


class TestSanitizePath:
    def test_valid_path(self):
        base = Path(tempfile.gettempdir())
        result = sanitize_path(base, "test.txt")
        assert str(result).startswith(str(base.resolve()))

    def test_traversal_blocked(self):
        base = Path(tempfile.gettempdir()) / "sandbox"
        with pytest.raises(ValueError, match="escapes"):
            sanitize_path(base, "../../etc/passwd")

    def test_absolute_path_outside_base(self):
        base = Path(tempfile.gettempdir()) / "sandbox"
        with pytest.raises(ValueError, match="escapes"):
            sanitize_path(base, "/etc/passwd")


class TestTruncate:
    def test_short_text(self):
        assert truncate("hello", 100) == "hello"

    def test_long_text(self):
        text = "a" * 200
        result = truncate(text, 50)
        assert len(result) == 50
        assert result.endswith("...[truncated]")

    def test_exact_length(self):
        text = "a" * 100
        assert truncate(text, 100) == text


class TestFileHash:
    def test_hash_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("hello world")
            f.flush()
            h = file_hash(Path(f.name))
            assert len(h) == 64  # SHA-256 hex length
        Path(f.name).unlink()
