"""
Core compression logic for Claude Code session files.
"""

import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Iterator
from datetime import datetime


@dataclass
class CompressionSettings:
    """Settings for compression behavior."""

    keep_thinking: bool = False
    keep_progress: bool = False
    keep_tool_results: str = "summary"  # "full", "summary", "none"
    backup_original: bool = True


@dataclass
class CompressionResult:
    """Result of compressing a session file."""

    session_id: str
    original_size: int
    compressed_size: int
    messages_original: int
    messages_compressed: int
    token_stats: dict = field(default_factory=dict)

    @property
    def compression_ratio(self) -> float:
        """Return compression ratio (0-1, lower is better)."""
        if self.original_size == 0:
            return 0
        return self.compressed_size / self.original_size

    @property
    def space_saved(self) -> int:
        """Return bytes saved."""
        return self.original_size - self.compressed_size

    @property
    def space_saved_percent(self) -> float:
        """Return percentage of space saved."""
        return (1 - self.compression_ratio) * 100


class SessionCompactor:
    """
    Compress Claude Code session JSONL files.

    Usage:
        compactor = SessionCompactor()
        result = compactor.compress("session.jsonl", "output.jsonl.compact")
    """

    def __init__(self, settings: Optional[CompressionSettings] = None):
        self.settings = settings or CompressionSettings()

    def compress(
        self,
        input_path: Path,
        output_path: Optional[Path] = None,
    ) -> CompressionResult:
        """
        Compress a single session file.

        Args:
            input_path: Path to the input JSONL file
            output_path: Path for output file (default: input_path + .compact)

        Returns:
            CompressionResult with statistics
        """
        input_path = Path(input_path)
        if output_path is None:
            output_path = input_path.with_suffix(".jsonl.compact")

        # TODO: Implement compression logic
        raise NotImplementedError("Compression logic not yet implemented")

    def compress_directory(
        self,
        input_dir: Path,
        output_dir: Optional[Path] = None,
        recursive: bool = True,
    ) -> Iterator[CompressionResult]:
        """
        Compress all session files in a directory.

        Args:
            input_dir: Directory containing JSONL files
            output_dir: Output directory (default: ./compressed/)
            recursive: Process subdirectories

        Yields:
            CompressionResult for each processed file
        """
        input_dir = Path(input_dir)
        if output_dir is None:
            output_dir = Path("./compressed")

        pattern = "**/*.jsonl" if recursive else "*.jsonl"

        for jsonl_file in input_dir.glob(pattern):
            # Skip already compressed files
            if jsonl_file.suffix == ".compact":
                continue

            relative_path = jsonl_file.relative_to(input_dir)
            output_path = output_dir / relative_path.with_suffix(".jsonl.compact")
            output_path.parent.mkdir(parents=True, exist_ok=True)

            yield self.compress(jsonl_file, output_path)

    def _should_keep_message(self, message: dict) -> bool:
        """Determine if a message should be kept."""
        msg_type = message.get("type", "")

        # Always remove progress unless explicitly kept
        if msg_type == "progress" and not self.settings.keep_progress:
            return False

        # Handle assistant messages
        if msg_type == "assistant":
            content = message.get("message", {}).get("content", [])
            if isinstance(content, list):
                # Filter out thinking if not keeping
                if not self.settings.keep_thinking:
                    content = [
                        item for item in content
                        if not (isinstance(item, dict) and item.get("type") == "thinking")
                    ]
                    message["message"]["content"] = content

        return True

    def _compress_metadata(self, message: dict) -> dict:
        """Remove redundant metadata fields."""
        # Fields that appear in every message but aren't needed for archives
        redundant_fields = [
            "parentUuid",
            "isSidechain",
            "userType",
            "cwd",
            "version",
            "thinkingMetadata",
            "permissionMode",
            "isSnapshotUpdate",
        ]

        for field in redundant_fields:
            message.pop(field, None)

        return message
