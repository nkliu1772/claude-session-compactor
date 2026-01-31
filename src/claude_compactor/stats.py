"""
Token statistics calculation and storage.
"""

import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class TokenStats:
    """Token usage statistics for a session."""

    session_id: str
    project: str
    created_at: Optional[str] = None
    calculated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    # Token counts
    total_input_tokens: int = 0
    total_output_tokens: int = 0

    # Breakdown by type
    user_tokens: int = 0
    assistant_text_tokens: int = 0
    thinking_tokens: int = 0
    tool_use_tokens: int = 0
    tool_result_tokens: int = 0

    # Estimated cost (USD)
    estimated_input_cost: float = 0.0
    estimated_output_cost: float = 0.0

    @property
    def total_tokens(self) -> int:
        """Total tokens used."""
        return self.total_input_tokens + self.total_output_tokens

    @property
    def total_cost(self) -> float:
        """Total estimated cost."""
        return self.estimated_input_cost + self.estimated_output_cost

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


@dataclass
class DailySummary:
    """Daily token usage summary."""

    date: str
    sessions: list[TokenStats] = field(default_factory=list)

    @property
    def total_sessions(self) -> int:
        return len(self.sessions)

    @property
    def total_tokens(self) -> int:
        return sum(s.total_tokens for s in self.sessions)

    @property
    def total_cost(self) -> float:
        return sum(s.total_cost for s in self.sessions)

    def to_dict(self) -> dict:
        return {
            "type": "daily",
            "date": self.date,
            "sessions_count": self.total_sessions,
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost, 4),
            "sessions": [s.to_dict() for s in self.sessions],
        }


@dataclass
class MonthlySummary:
    """Monthly token usage summary."""

    year: int
    month: int
    daily_summaries: list[DailySummary] = field(default_factory=list)

    @property
    def total_sessions(self) -> int:
        return sum(d.total_sessions for d in self.daily_summaries)

    @property
    def total_tokens(self) -> int:
        return sum(d.total_tokens for d in self.daily_summaries)

    @property
    def total_cost(self) -> float:
        return sum(d.total_cost for d in self.daily_summaries)

    def to_dict(self) -> dict:
        return {
            "type": "monthly",
            "year": self.year,
            "month": self.month,
            "sessions_count": self.total_sessions,
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost, 4),
            "daily_breakdown": [d.to_dict() for d in self.daily_summaries],
        }


class TokenCalculator:
    """
    Calculate token counts from session content.

    Note: This uses character-based estimation since we don't have
    access to Claude's exact tokenizer. Approximately 4 chars = 1 token.
    """

    # Rough character to token ratio
    CHARS_PER_TOKEN = 4

    # Claude pricing (as of 2026-01)
    # Input: $3 per million tokens
    # Output: $15 per million tokens
    INPUT_COST_PER_MILLION = 3.0
    OUTPUT_COST_PER_MILLION = 15.0

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count from text."""
        if not text:
            return 0
        return max(1, len(text) // self.CHARS_PER_TOKEN)

    def estimate_tokens_from_chars(self, char_count: int) -> int:
        """Estimate token count from character count (memory efficient)."""
        if char_count <= 0:
            return 0
        return max(1, char_count // self.CHARS_PER_TOKEN)

    def calculate_cost(
        self, input_tokens: int, output_tokens: int
    ) -> tuple[float, float]:
        """
        Calculate estimated cost.

        Returns:
            Tuple of (input_cost, output_cost) in USD
        """
        input_cost = (input_tokens / 1_000_000) * self.INPUT_COST_PER_MILLION
        output_cost = (output_tokens / 1_000_000) * self.OUTPUT_COST_PER_MILLION
        return input_cost, output_cost

    def calculate_from_breakdown(
        self,
        session_id: str,
        project: str,
        user_chars: int,
        assistant_chars: int,
        thinking_chars: int,
        tool_use_chars: int,
        tool_result_chars: int,
        created_at: Optional[str] = None,
    ) -> TokenStats:
        """
        Calculate token stats from character counts.

        Args:
            session_id: Session UUID
            project: Project name
            user_chars: Characters in user messages
            assistant_chars: Characters in assistant text output
            thinking_chars: Characters in thinking blocks
            tool_use_chars: Characters in tool use definitions
            tool_result_chars: Characters in tool results

        Returns:
            TokenStats with calculated values
        """
        # Use memory-efficient estimation (no string allocation)
        user_tokens = self.estimate_tokens_from_chars(user_chars)
        assistant_tokens = self.estimate_tokens_from_chars(assistant_chars)
        thinking_tokens = self.estimate_tokens_from_chars(thinking_chars)
        tool_use_tokens = self.estimate_tokens_from_chars(tool_use_chars)
        tool_result_tokens = self.estimate_tokens_from_chars(tool_result_chars)

        # Input = user messages + tool results
        total_input = user_tokens + tool_result_tokens
        # Output = assistant text + thinking + tool use
        total_output = assistant_tokens + thinking_tokens + tool_use_tokens

        input_cost, output_cost = self.calculate_cost(total_input, total_output)

        return TokenStats(
            session_id=session_id,
            project=project,
            created_at=created_at,
            total_input_tokens=total_input,
            total_output_tokens=total_output,
            user_tokens=user_tokens,
            assistant_text_tokens=assistant_tokens,
            thinking_tokens=thinking_tokens,
            tool_use_tokens=tool_use_tokens,
            tool_result_tokens=tool_result_tokens,
            estimated_input_cost=round(input_cost, 6),
            estimated_output_cost=round(output_cost, 6),
        )


class SummaryManager:
    """Manage summary files for token statistics."""

    def __init__(self, summary_dir: Path):
        self.summary_dir = Path(summary_dir)
        self.daily_dir = self.summary_dir / "daily"
        self.monthly_dir = self.summary_dir / "monthly"
        self.project_dir = self.summary_dir / "by_project"

        # Create directories
        for d in [self.daily_dir, self.monthly_dir, self.project_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_daily(self, summary: DailySummary) -> Path:
        """Save daily summary."""
        filepath = self.daily_dir / f"{summary.date}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(summary.to_dict(), f, ensure_ascii=False, indent=2)
        return filepath

    def save_monthly(self, summary: MonthlySummary) -> Path:
        """Save monthly summary."""
        filename = f"{summary.year}-{summary.month:02d}.json"
        filepath = self.monthly_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(summary.to_dict(), f, ensure_ascii=False, indent=2)
        return filepath

    def load_daily(self, date: str) -> Optional[DailySummary]:
        """Load daily summary if exists."""
        filepath = self.daily_dir / f"{date}.json"
        if not filepath.exists():
            return None

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Reconstruct DailySummary
        sessions = [TokenStats(**s) for s in data.get("sessions", [])]
        return DailySummary(date=date, sessions=sessions)
