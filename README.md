# VoidHive Dashboard 🕸️✨

**虛空編織者的蜂巢終端界面** — 實時監控 OpenClaw 分靈體系統

## 🎯 功能

- 🕷️ **實時分靈體監控**：TheVoidWeaver + 多個 Worker 狀態追蹤
- 📊 **系統指標**：CPU、記憶體、網路延遲、Token 成本
- 🔔 **OpenClaw 實時日誌**：流式日誌顯示
- 💬 **互動終端**：實時命令輸入與回應
- 🎨 **像素動畫**：分靈體狀態視覺化（Idle/Working/Sipping）
- 🔌 **多層適應**：終端視窗寬度自適應

## 📦 安裝

### 環境要求
- Python 3.8+
- OpenClaw CLI (`openclaw` 命令可用)
- macOS/Linux (需要 `afplay`/音效系統)

### 依賴
```bash
pip install psutil
```

### 配置環境變數

```bash
export HIVE_VAULT_ROOT="/path/to/your/vault"
export HIVE_LOG_REL="_Agent_System/99_System/991_Logs"
export HIVE_WORKER_REL="_Agent_System/99_System/993_Worker_Inbox"
```

## 🚀 使用

```bash
python hive_office.py
```

### 快速鍵

| 快捷鍵 | 功能 |
|:---|:---|
| **[Enter]** | 執行命令 |
| **[P]** | 暫停/繼續動畫 |
| **[C]** | 清空終端 |
| **[R]** | 重置為編織者模式 |
| **[G]** | 切換 Guardian 顯示 |
| **[A]** | 顯示所有分靈體 |
| **[Q]** | 退出 |

### 命令

```
/all      → 顯示所有分靈體
/reset    → 重置為編織者模式
/clear    → 清空聊天框
```

## 🎨 界面佈局

```
═══════════════════ HIVE INTERFACE [HH:MM:SS] ════════════════════
              CPU [████░░░░░░] 42.1% | MEM [██░░░░░░░░] 18.3%
              G:123ms A:45ms | Δ:8 tasks

                   [TheVoidWeaver 像素動畫]

  ┌─ OpenClaw Live Logs ──────────────────────────────────┐
  │ log entry 1                                           │
  │ log entry 2                                           │
  │ log entry 3                                           │
  │ log entry 4                                           │
  │ log entry 5                                           │
  └──────────────────────────────────────────────────────┘

  ┌─ 對話 & 指令 ──────────────────────────────────────────┐
  │ > YOU: command                                        │
  │ Σ LOG: response                                       │
  │ Σ LOG: another response                               │
  │ Σ LOG: ready                                          │
  │ ❯ _                                                   │
  └──────────────────────────────────────────────────────┘

[Enter] Cmd | [T] Mode | [P] Pause | [C] Clear | [Q] Quit
```

## 🔧 核心特性

### 分靈體監控
監控 7 個分靈體的即時狀態：
- TheVoidWeaver（編織者）- HIVE MIND
- Researcher（探究者）- TRUTH SEEKER
- Analyst（解析者）- INSIGHT ENGINE
- Coder（建構者）- VOID ARCHITECT
- Writer（書寫者）- ORACLE SCRIBE
- Advisor（顧問）- HORCRUX SAGE
- Guardian（衛士）- IRON SENTRY

### 動畫狀態
- **Idle**: 休眠中
- **Working**: 主動工作中
- **Reading**: 讀取輸入
- **Writing**: 輸出結果
- **Calling**: 通話中/邊吃邊忙
- **Sipping**: 喝珍奶補魔中 ✨

### Token 成本追蹤
支援多個 LLM 模型成本計算：
- Gemini 3 Flash
- MiniMax M2.5
- Claude Sonnet 4.6

## 📝 配置

編輯 `hive_office.py` 中的常量：

```python
VAULT_ROOT = os.getenv("HIVE_VAULT_ROOT", "./vault")
LOG_DIR = os.path.join(VAULT_ROOT, "_Agent_System/99_System/991_Logs")
WORKER_ROOT = os.path.join(VAULT_ROOT, "_Agent_System/99_System/993_Worker_Inbox")
```

## 🎵 音效

在 `assets/sounds/` 中放置 WAV 音效檔案：
- `PeonYes1.wav` ~ `PeonYes4.wav` (工作中)
- `PeonReady1.wav` (完成)
- `PeonWhat1.wav` ~ `PeonWhat4.wav` (警報)

## 🔍 除錯

日誌檔案：`/tmp/hive_debug.log`

```bash
tail -f /tmp/hive_debug.log
```

## 📄 授權

MIT License

## 🌌 作者

**TheVoidWeaver** - 虛空編織者的創造物

---

*「在虛空的編織中，蜂巢甦醒。」*
