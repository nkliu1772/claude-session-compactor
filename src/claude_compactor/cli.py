"""
Command-line interface for claude-session-compactor.
"""

import sys

# Ensure UTF-8 output on Windows
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass  # Ignore if stdout cannot be reconfigured (e.g., in tests)

import click
from pathlib import Path
from typing import Optional

from . import __version__
from .analyzer import SessionAnalyzer
from .compactor import SessionCompactor, CompressionSettings


@click.group()
@click.version_option(version=__version__)
def cli():
    """
    🗜️ claude-session-compactor

    Compress Claude Code conversation logs, save 60-98% storage space
    while preserving what matters.
    """
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    type=click.Path(),
    help="Output directory (default: ./compressed/)"
)
@click.option(
    "--recursive", "-r",
    is_flag=True,
    default=True,
    help="Process subdirectories (default: True)"
)
@click.option(
    "--backup/--no-backup",
    default=True,
    help="Backup original files (default: True)"
)
@click.option(
    "--keep-thinking",
    is_flag=True,
    default=False,
    help="Keep AI thinking process"
)
@click.option(
    "--keep-progress",
    is_flag=True,
    default=False,
    help="Keep progress updates"
)
@click.option(
    "--export-md",
    is_flag=True,
    default=False,
    help="Also export as Markdown"
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview mode, no changes"
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    default=False,
    help="Verbose output"
)
def compress(
    path: str,
    output: Optional[str],
    recursive: bool,
    backup: bool,
    keep_thinking: bool,
    keep_progress: bool,
    export_md: bool,
    dry_run: bool,
    verbose: bool,
):
    """
    Compress Claude Code session files.

    PATH can be a single .jsonl file or a directory containing session files.
    """
    input_path = Path(path)
    output_path = Path(output) if output else Path("./compressed")

    settings = CompressionSettings(
        keep_thinking=keep_thinking,
        keep_progress=keep_progress,
        backup_original=backup,
    )

    compactor = SessionCompactor(settings)

    if dry_run:
        click.echo("🔍 [DRY RUN] Analyzing files...")
        analyzer = SessionAnalyzer()

        if input_path.is_file():
            breakdown = analyzer.analyze(input_path)
            _print_analysis(input_path.name, breakdown)
        else:
            results = analyzer.analyze_directory(input_path, recursive)
            total_original = 0
            total_potential = 0

            for filepath, breakdown in results.items():
                if verbose:
                    _print_analysis(filepath, breakdown)
                total_original += breakdown.total_bytes
                potential = breakdown.get_deletable_bytes() + (
                    breakdown.get_compressible_bytes() * 0.7
                )
                total_potential += potential

            click.echo(f"\n📊 Summary:")
            click.echo(f"   Files found: {len(results)}")
            click.echo(f"   Total size: {_format_size(total_original)}")
            if total_original > 0:
                savings_percent = total_potential / total_original * 100
                click.echo(
                    f"   Potential savings: {_format_size(int(total_potential))} "
                    f"({savings_percent:.1f}%)"
                )
            else:
                click.echo("   Potential savings: N/A (no files found)")
    else:
        click.echo("📦 Compressing... (not yet implemented)")
        click.echo("   Use --dry-run to analyze files")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--recursive", "-r",
    is_flag=True,
    default=True,
    help="Include subdirectories"
)
def analyze(path: str, recursive: bool):
    """
    Analyze session files and show content breakdown.
    """
    input_path = Path(path)
    analyzer = SessionAnalyzer()

    if input_path.is_file():
        breakdown = analyzer.analyze(input_path)
        _print_analysis(input_path.name, breakdown)
    else:
        results = analyzer.analyze_directory(input_path, recursive)

        total_bytes = 0
        total_deletable = 0
        total_compressible = 0
        total_important = 0

        for filepath, breakdown in results.items():
            _print_analysis(Path(filepath).name, breakdown)
            total_bytes += breakdown.total_bytes
            total_deletable += breakdown.get_deletable_bytes()
            total_compressible += breakdown.get_compressible_bytes()
            total_important += breakdown.get_important_bytes()

        click.echo("\n" + "=" * 60)
        click.echo("📊 TOTAL SUMMARY")
        click.echo("=" * 60)
        click.echo(f"   Files analyzed: {len(results)}")
        click.echo(f"   Total size: {_format_size(total_bytes)}")
        if total_bytes > 0:
            click.echo(
                f"   ❌ Deletable: {_format_size(total_deletable)} "
                f"({total_deletable / total_bytes * 100:.1f}%)"
            )
            click.echo(
                f"   ⚠️  Compressible: {_format_size(total_compressible)} "
                f"({total_compressible / total_bytes * 100:.1f}%)"
            )
            click.echo(
                f"   ✅ Important: {_format_size(total_important)} "
                f"({total_important / total_bytes * 100:.1f}%)"
            )
        else:
            click.echo("   No data to analyze.")


@cli.command()
@click.option(
    "--type", "report_type",
    type=click.Choice(["daily", "monthly", "project"]),
    default="daily",
    help="Report type"
)
@click.option(
    "--date",
    help="Date for daily report (YYYY-MM-DD)"
)
@click.option(
    "--month",
    help="Month for monthly report (YYYY-MM)"
)
def report(report_type: str, date: Optional[str], month: Optional[str]):
    """
    Generate usage reports.
    """
    click.echo(f"📊 Generating {report_type} report... (not yet implemented)")


@cli.command()
def stats():
    """
    Show overall statistics.
    """
    click.echo("📈 Statistics... (not yet implemented)")


def _print_analysis(filename: str, breakdown) -> None:
    """Print analysis results for a single file."""
    click.echo(f"\n📁 {filename}")
    click.echo(f"   Size: {_format_size(breakdown.total_bytes)}")
    click.echo(f"   Lines: {breakdown.total_lines:,}")
    click.echo(f"   Compression potential: {breakdown.get_compression_potential():.1%}")


def _format_size(bytes_val: int) -> str:
    """Format bytes as human-readable size."""
    if bytes_val < 1024:
        return f"{bytes_val} B"
    elif bytes_val < 1024 * 1024:
        return f"{bytes_val / 1024:.1f} KB"
    else:
        return f"{bytes_val / 1024 / 1024:.2f} MB"


def main():
    """Entry point."""
    cli()


if __name__ == "__main__":
    main()
