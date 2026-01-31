# claude-session-compactor 專案規格書

> **版本**：v0.1.0 (Draft)
> **建立日期**：2026-01-31
> **狀態**：規劃中

---

## 📋 目錄

1. [專案背景](#專案背景)
2. [問題陳述](#問題陳述)
3. [目標使用者](#目標使用者)
4. [核心功能](#核心功能)
5. [技術規格](#技術規格)
6. [資料結構](#資料結構)
7. [CLI 介面設計](#cli-介面設計)
8. [開發路線圖](#開發路線圖)
9. [設計原則](#設計原則)

---

## 專案背景

Claude Code 是 Anthropic 推出的 CLI 工具，讓開發者可以在終端機中與 Claude AI 互動。每次對話都會以 JSONL 格式儲存在 `~/.claude/projects/` 目錄下。

### 儲存結構

```
~/.claude/
├── settings.json                    # 全域設定
├── projects/
│   └── {project-path-hash}/
│       ├── {session-uuid-1}.jsonl   # 對話紀錄 1
│       ├── {session-uuid-2}.jsonl   # 對話紀錄 2
│       └── ...
└── ...
```

### 發現的問題

經過分析，我們發現：

| 內容類型 | 佔比 | 對使用者的價值 |
|---------|------|---------------|
| Progress（執行進度） | ~60% | ❌ 無價值 |
| Metadata（重複欄位） | ~30% | ⚠️ 可壓縮 |
| Tool Results（讀檔結果） | ~6% | ⚠️ 可壓縮 |
| Thinking（AI 思考） | ~3% | ❌ 通常無價值 |
| User Instructions | ~0.8% | ✅ 必須保留 |
| Assistant Output | ~0.6% | ✅ 必須保留 |

**結論**：98% 以上的儲存空間被「對使用者無價值」的內容佔據。

---

## 問題陳述

1. **儲存空間快速膨脹**：重度使用者的對話紀錄可達數 GB
2. **無官方工具**：Claude Code 沒有提供壓縮或清理功能
3. **Token 統計不持久化**：使用量資料隨時間消失，無法回溯分析
4. **開源空白**：現有工具專注「可讀性導出」，非「儲存優化」

---

## 目標使用者

### 主要使用者

- **Claude Code 開發者**：每天使用 Claude Code 進行程式開發
- **AI 研究工作者**：使用 Claude 進行研究、寫作，產出大量對話紀錄

### 使用者需求

1. 節省儲存空間（60-98% 壓縮率）
2. 保留重要內容（指令 + 輸出）
3. 保存 Token 使用統計
4. 能追溯回原始對話（透過 Session ID）
5. 方便未來搜尋與分類

---

## 核心功能

### v1.0 必要功能

| 功能 | 說明 | 優先級 |
|------|------|--------|
| **JSONL 壓縮** | 刪除 progress、thinking，壓縮 metadata | P0 |
| **Session ID 保留** | 壓縮後仍可追溯原始對話 | P0 |
| **Token 統計保存** | 計算並儲存每個 session 的 token 使用量 | P0 |
| **彙總報表** | 按日/月/專案生成統計報表 | P1 |
| **備份機制** | 壓縮前自動備份原檔 | P1 |
| **Markdown 導出** | 可選輸出人類可讀格式 | P2 |

### 未來功能（v2.0+）

- 自動標籤/分類
- 語意搜尋
- Context 生成器（為新對話產生背景摘要）

---

## 技術規格

### 開發語言

- **Python 3.10+**

### 依賴套件（暫定）

```
click          # CLI 框架
rich           # 終端美化輸出
pydantic       # 資料驗證
orjson         # 高效 JSON 解析
tiktoken       # Token 計算（OpenAI 相容）
```

### 安裝方式

```bash
pip install claude-session-compactor
```

或

```bash
uv pip install claude-session-compactor
```

---

## 資料結構

### 壓縮後檔案格式 (.jsonl.compact)

```jsonl
{"_meta": {"version": "1.0", "session_id": "b9f1c599-...", "project": "Research_zoo", "created_at": "2026-01-15T10:30:00", "compressed_at": "2026-01-31T14:20:00", "source_file": "~/.claude/projects/.../b9f1c599.jsonl", "token_stats": {"total_input": 125000, "total_output": 48000, "by_type": {"user": 8500, "assistant_text": 32000, "thinking": 45000, "tool_use": 12000, "tool_result": 75500}}, "compression_settings": {"keep_thinking": false, "keep_progress": false, "keep_tool_results": "summary"}}}
{"type": "user", "timestamp": "2026-01-15T10:30:15", "content": "請幫我分析這個專案的架構"}
{"type": "assistant", "timestamp": "2026-01-15T10:30:45", "content": "好的，我來分析這個專案..."}
...
```

### 彙總報表格式 (summary/*.json)

```json
{
  "type": "daily",
  "date": "2026-01-31",
  "sessions": [
    {
      "session_id": "b9f1c599-...",
      "project": "Research_zoo",
      "duration_minutes": 45,
      "token_stats": {
        "input": 125000,
        "output": 48000,
        "total": 173000
      },
      "estimated_cost_usd": 1.095
    }
  ],
  "totals": {
    "sessions_count": 12,
    "total_tokens": 850000,
    "total_cost_usd": 5.42
  }
}
```

---

## CLI 介面設計

### 基本命令

```bash
# 壓縮單一檔案
claude-compactor compress session.jsonl

# 壓縮整個目錄
claude-compactor compress ~/.claude/projects/ --recursive

# 互動模式
claude-compactor interactive

# 生成報表
claude-compactor report --type monthly --month 2026-01

# 查看統計
claude-compactor stats
```

### 主要選項

```bash
--output, -o        # 輸出目錄（預設：./compressed/）
--backup            # 備份原檔（預設：開啟）
--no-backup         # 不備份
--keep-thinking     # 保留 AI 思考過程
--keep-progress     # 保留執行進度
--keep-tool-results # 保留工具執行結果（完整）
--export-md         # 同時輸出 Markdown
--dry-run           # 預覽模式，不實際執行
--verbose, -v       # 詳細輸出
```

### 輸出範例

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
   Backups saved to ./backups/
```

---

## 開發路線圖

### Phase 1: MVP (v0.1.0)

- [ ] 專案結構建立
- [ ] 核心壓縮邏輯
- [ ] Token 計算功能
- [ ] 基本 CLI 介面
- [ ] 單檔處理

### Phase 2: Core Features (v1.0.0)

- [ ] 批次處理
- [ ] 備份機制
- [ ] 彙總報表
- [ ] Markdown 導出
- [ ] PyPI 發布

### Phase 3: Enhancement (v1.5.0)

- [ ] 互動模式 (TUI)
- [ ] 自動分類標籤
- [ ] 設定檔支援

### Phase 4: Advanced (v2.0.0)

- [ ] 語意搜尋
- [ ] Context 生成器
- [ ] 視覺化儀表板

---

## 設計原則

### 1. 資料安全第一

- ✅ 100% 本地處理，永不上傳資料
- ✅ 原始檔案預設備份
- ✅ Session ID 永久保留，確保可追溯

### 2. 可逆操作

- 壓縮是「有損」的，但保留足夠資訊可追溯
- 備份機制確保原始資料可恢復

### 3. 漸進式壓縮

- 預設「適度壓縮」，平衡空間與資訊保留
- 提供選項調整壓縮程度

### 4. 開發者友善

- 清晰的 CLI 介面
- 詳細的文件
- 可程式化使用（Python API）

---

## 附錄：相關專案比較

| 專案 | 用途 | 與本專案的差異 |
|------|------|---------------|
| claude-conversation-extractor | 導出為 Markdown | 不壓縮、不節省空間 |
| Thicc | LLM context 壓縮 | 壓縮「送給 AI 的內容」，非儲存優化 |
| claude-JSONL-browser | 對話瀏覽 | 純瀏覽，不修改檔案 |

**本專案的獨特價值**：唯一專注於「儲存空間優化」的 Claude Code 對話紀錄處理工具。

---

## 變更紀錄

| 版本 | 日期 | 說明 |
|------|------|------|
| 0.1.0 | 2026-01-31 | 初版規格書 |
