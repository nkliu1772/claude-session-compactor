"""
Tests for the SessionAnalyzer.
"""

import json
import tempfile
from pathlib import Path

import pytest

from claude_compactor.analyzer import SessionAnalyzer, ContentBreakdown


class TestContentBreakdown:
    """Tests for ContentBreakdown dataclass."""

    def test_get_deletable_bytes(self):
        breakdown = ContentBreakdown(
            progress_bytes=1000,
            thinking_bytes=500,
        )
        assert breakdown.get_deletable_bytes() == 1500

    def test_get_compressible_bytes(self):
        breakdown = ContentBreakdown(
            metadata_bytes=300,
            tool_result_bytes=200,
            tool_use_bytes=100,
        )
        assert breakdown.get_compressible_bytes() == 600

    def test_get_important_bytes(self):
        breakdown = ContentBreakdown(
            user_instruction_bytes=100,
            assistant_text_bytes=200,
        )
        assert breakdown.get_important_bytes() == 300

    def test_compression_potential(self):
        breakdown = ContentBreakdown(
            total_bytes=1000,
            progress_bytes=500,
            thinking_bytes=100,
            metadata_bytes=200,
        )
        # Deletable: 600, Compressible: 200 * 0.7 = 140
        # Potential: (600 + 140) / 1000 = 0.74
        assert 0.7 < breakdown.get_compression_potential() < 0.8


class TestSessionAnalyzer:
    """Tests for SessionAnalyzer."""

    def test_analyze_empty_file(self, tmp_path):
        """Test analyzing an empty file."""
        test_file = tmp_path / "empty.jsonl"
        test_file.write_text("")

        analyzer = SessionAnalyzer()
        breakdown = analyzer.analyze(test_file)

        assert breakdown.total_bytes == 0
        assert breakdown.total_lines == 0

    def test_analyze_progress_message(self, tmp_path):
        """Test analyzing a file with progress messages."""
        test_file = tmp_path / "progress.jsonl"
        messages = [
            {"type": "progress", "content": "Loading..."},
            {"type": "progress", "content": "Processing..."},
        ]
        content = "\n".join(json.dumps(m) for m in messages)
        test_file.write_text(content)

        analyzer = SessionAnalyzer()
        breakdown = analyzer.analyze(test_file)

        assert breakdown.total_lines == 2
        assert breakdown.progress_bytes > 0

    def test_analyze_user_message(self, tmp_path):
        """Test analyzing user messages."""
        test_file = tmp_path / "user.jsonl"
        message = {
            "type": "user",
            "message": {
                "content": "Hello, please help me with this task."
            }
        }
        test_file.write_text(json.dumps(message))

        analyzer = SessionAnalyzer()
        breakdown = analyzer.analyze(test_file)

        assert breakdown.user_bytes > 0
        assert breakdown.user_instruction_bytes > 0

    def test_analyze_assistant_message_with_thinking(self, tmp_path):
        """Test analyzing assistant messages with thinking."""
        test_file = tmp_path / "assistant.jsonl"
        message = {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "thinking", "thinking": "Let me think..."},
                    {"type": "text", "text": "Here is my response."},
                ]
            }
        }
        test_file.write_text(json.dumps(message))

        analyzer = SessionAnalyzer()
        breakdown = analyzer.analyze(test_file)

        assert breakdown.assistant_bytes > 0
        assert breakdown.thinking_bytes > 0
        assert breakdown.assistant_text_bytes > 0
