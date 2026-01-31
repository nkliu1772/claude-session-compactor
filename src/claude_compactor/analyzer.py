"""
Analyze Claude Code session files to understand content breakdown.
"""

import json
from pathlib import Path
from dataclasses import dataclass, field
from collections import defaultdict
from typing import Optional


@dataclass
class ContentBreakdown:
    """Breakdown of content types in a session file."""

    total_bytes: int = 0
    total_lines: int = 0

    # By message type
    progress_bytes: int = 0
    user_bytes: int = 0
    assistant_bytes: int = 0
    other_bytes: int = 0

    # Content details
    thinking_bytes: int = 0
    assistant_text_bytes: int = 0
    tool_use_bytes: int = 0
    tool_result_bytes: int = 0
    user_instruction_bytes: int = 0
    metadata_bytes: int = 0

    def get_deletable_bytes(self) -> int:
        """Return bytes that can be safely deleted."""
        return self.progress_bytes + self.thinking_bytes

    def get_compressible_bytes(self) -> int:
        """Return bytes that can be compressed."""
        return self.metadata_bytes + self.tool_result_bytes + self.tool_use_bytes

    def get_important_bytes(self) -> int:
        """Return bytes that should be preserved."""
        return self.user_instruction_bytes + self.assistant_text_bytes

    def get_compression_potential(self) -> float:
        """Return potential compression ratio (0-1)."""
        if self.total_bytes == 0:
            return 0
        deletable = self.get_deletable_bytes()
        compressible = self.get_compressible_bytes() * 0.7  # Assume 70% reduction
        return (deletable + compressible) / self.total_bytes


class SessionAnalyzer:
    """
    Analyze Claude Code session files.

    Usage:
        analyzer = SessionAnalyzer()
        breakdown = analyzer.analyze("session.jsonl")
        print(f"Compression potential: {breakdown.get_compression_potential():.1%}")
    """

    # Metadata fields that repeat in every message
    REPEATED_METADATA_FIELDS = [
        "parentUuid",
        "isSidechain",
        "userType",
        "cwd",
        "sessionId",
        "version",
        "gitBranch",
        "uuid",
        "timestamp",
        "requestId",
        "thinkingMetadata",
        "permissionMode",
        "slug",
        "toolUseID",
        "parentToolUseID",
        "isSnapshotUpdate",
    ]

    def analyze(self, filepath: Path) -> ContentBreakdown:
        """
        Analyze a single session file.

        Args:
            filepath: Path to the JSONL file

        Returns:
            ContentBreakdown with detailed statistics
        """
        filepath = Path(filepath)
        breakdown = ContentBreakdown()

        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                breakdown.total_lines += 1
                line_bytes = len(line.encode("utf-8"))
                breakdown.total_bytes += line_bytes

                try:
                    obj = json.loads(line)
                    self._analyze_message(obj, line_bytes, breakdown)
                except json.JSONDecodeError:
                    breakdown.other_bytes += line_bytes

        return breakdown

    def _analyze_message(
        self, obj: dict, line_bytes: int, breakdown: ContentBreakdown
    ) -> None:
        """Analyze a single message and update breakdown."""
        msg_type = obj.get("type", "unknown")

        # Count metadata overhead
        metadata_bytes = self._count_metadata_bytes(obj)
        breakdown.metadata_bytes += metadata_bytes

        if msg_type == "progress":
            breakdown.progress_bytes += line_bytes

        elif msg_type == "user":
            breakdown.user_bytes += line_bytes
            self._analyze_user_message(obj, breakdown)

        elif msg_type == "assistant":
            breakdown.assistant_bytes += line_bytes
            self._analyze_assistant_message(obj, breakdown)

        else:
            breakdown.other_bytes += line_bytes

    def _count_metadata_bytes(self, obj: dict) -> int:
        """Count bytes used by repeated metadata fields."""
        total = 0
        for field in self.REPEATED_METADATA_FIELDS:
            if field in obj:
                field_json = json.dumps({field: obj[field]}, ensure_ascii=False)
                total += len(field_json.encode("utf-8"))
        return total

    def _analyze_user_message(self, obj: dict, breakdown: ContentBreakdown) -> None:
        """Analyze user message content."""
        message = obj.get("message", {})
        content = message.get("content", "")

        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and item.get("type") == "tool_result":
                    result_content = item.get("content", "")
                    breakdown.tool_result_bytes += len(
                        str(result_content).encode("utf-8")
                    )
                else:
                    breakdown.user_instruction_bytes += len(
                        str(item).encode("utf-8")
                    )
        else:
            breakdown.user_instruction_bytes += len(str(content).encode("utf-8"))

    def _analyze_assistant_message(
        self, obj: dict, breakdown: ContentBreakdown
    ) -> None:
        """Analyze assistant message content."""
        message = obj.get("message", {})
        content = message.get("content", [])

        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    item_json = json.dumps(item, ensure_ascii=False)
                    item_bytes = len(item_json.encode("utf-8"))
                    item_type = item.get("type", "")

                    if item_type == "thinking":
                        breakdown.thinking_bytes += item_bytes
                    elif item_type == "text":
                        breakdown.assistant_text_bytes += item_bytes
                    elif item_type == "tool_use":
                        breakdown.tool_use_bytes += item_bytes

    def analyze_directory(
        self, dirpath: Path, recursive: bool = True
    ) -> dict[str, ContentBreakdown]:
        """
        Analyze all session files in a directory.

        Args:
            dirpath: Directory path
            recursive: Include subdirectories

        Returns:
            Dict mapping file paths to their breakdowns
        """
        dirpath = Path(dirpath)
        pattern = "**/*.jsonl" if recursive else "*.jsonl"
        results = {}

        for jsonl_file in dirpath.glob(pattern):
            if jsonl_file.suffix == ".compact":
                continue
            results[str(jsonl_file)] = self.analyze(jsonl_file)

        return results
