# claude-session-compactor

> 🗜️ Compress Claude Code conversation logs, save 60-98% storage space while preserving what matters.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

---

## 🤔 The Problem

Claude Code stores every conversation in `~/.claude/projects/` as JSONL files. After analyzing these files, we found:

| Content Type | Storage % | Value to User |
|-------------|-----------|---------------|
| Progress updates | ~60% | ❌ None |
| Repeated metadata | ~30% | ⚠️ Redundant |
| Tool results | ~6% | ⚠️ Often redundant |
| AI thinking | ~3% | ❌ Usually none |
| **Your instructions** | ~0.8% | ✅ Essential |
| **AI responses** | ~0.6% | ✅ Essential |

**98%+ of storage is consumed by content you don't need.**

---

## ✨ The Solution

`claude-session-compactor` intelligently compresses your Claude Code conversation logs:

- 🗜️ **60-98% space savings** - Remove progress, thinking, compress metadata
- 📊 **Token statistics** - Preserve usage data before it disappears
- 🔗 **Session ID retention** - Always traceable back to original conversations
- 📝 **Optional Markdown export** - Human-readable conversation summaries
- 🔒 **100% local** - Your data never leaves your machine

---

## 📦 Installation

```bash
pip install claude-session-compactor
```

Or with uv:

```bash
uv pip install claude-session-compactor
```

---

## 🚀 Quick Start

```bash
# Compress a single session
claude-compactor compress ~/.claude/projects/my-project/session.jsonl

# Compress all sessions in a project
claude-compactor compress ~/.claude/projects/my-project/ --recursive

# Preview without making changes
claude-compactor compress ~/.claude/projects/ --dry-run

# Generate usage report
claude-compactor report --type monthly
```

---

## 📊 Example Output

```
$ claude-compactor compress ~/.claude/projects/Research_zoo/

🔍 Scanning: Research_zoo
   Found 47 session files (156.3 MB total)

📦 Compressing...
   [████████████████████████████████] 47/47 sessions

📊 Results:
   ┌─────────────────────────────────────────┐
   │ Original size:     156.3 MB             │
   │ Compressed size:     4.2 MB             │
   │ Space saved:       152.1 MB (97.3%)     │
   │                                         │
   │ Sessions processed:  47                 │
   │ Total tokens:       2.4M                │
   │ Estimated cost:     $12.50              │
   └─────────────────────────────────────────┘

✅ Done! Compressed files saved to ./compressed/
```

---

## ⚙️ Options

| Option | Description |
|--------|-------------|
| `--output, -o` | Output directory (default: `./compressed/`) |
| `--backup` | Backup original files (default: on) |
| `--no-backup` | Skip backup |
| `--keep-thinking` | Preserve AI thinking process |
| `--keep-progress` | Preserve progress updates |
| `--export-md` | Also export as Markdown |
| `--dry-run` | Preview mode, no changes |
| `--verbose, -v` | Verbose output |

---

## 🔒 Data Safety

- **100% Local**: All processing happens on your machine
- **Never Uploads**: No data is sent anywhere
- **Auto Backup**: Original files are backed up by default
- **Traceable**: Session IDs are always preserved

---

## 📈 Roadmap

- [x] Core compression logic
- [x] Token statistics
- [ ] Batch processing
- [ ] Summary reports (daily/monthly/by-project)
- [ ] Markdown export
- [ ] Interactive mode (TUI)
- [ ] Semantic search
- [ ] Context generator for new sessions

---

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) first.

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

This project was born from the need to manage growing Claude Code conversation logs while preserving valuable interaction history. Special thanks to the Claude Code community for inspiration and feedback.
