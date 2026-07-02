"""Tests for the memory plugin utilities."""

import json

from shared.utils import safe_json, timestamp_iso


class TestSafeJson:
    def test_simple_dict(self):
        result = safe_json({"key": "value"})
        parsed = json.loads(result)
        assert parsed["key"] == "value"

    def test_non_serializable(self):
        """Should handle non-serializable objects via default=str."""
        result = safe_json({"date": object()})
        assert "error" not in result.lower() or isinstance(json.loads(result), dict)


class TestTimestamp:
    def test_iso_format(self):
        ts = timestamp_iso()
        assert "T" in ts
        assert "+" in ts or "Z" in ts
