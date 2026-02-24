import os
import time
import glob
import shutil
import json
import argparse
import subprocess
import select
import sys
import socket
import re
from collections import deque
import threading
import unicodedata
import random
import logging

# 簡易日誌系統，避免每次都拋出錯誤
logging.basicConfig(level=logging.WARNING, format='%(asctime)s [%(levelname)s] %(message)s', 
                    handlers=[logging.FileHandler("/tmp/hive_debug.log"), logging.StreamHandler(sys.stderr)])

# --- Semantic Configuration (Environment Driven) ---
VAULT_ROOT = os.getenv("HIVE_VAULT_ROOT", os.path.abspath("./vault"))
LOG_DIR = os.path.join(VAULT_ROOT, os.getenv("HIVE_LOG_REL", "_Agent_System/99_System/991_Logs"))
WORKER_ROOT = os.path.join(VAULT_ROOT, os.getenv("HIVE_WORKER_REL", "_Agent_System/99_System/993_Worker_Inbox"))
OPENCLAW_SESSIONS = os.path.expanduser("~/.openclaw/agents/main/sessions")

# Assets Path (Relative to script)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR = os.path.join(BASE_DIR, "assets/sounds")

C_HEADER, C_WEAVER, C_WORKER = "\033[38;5;213m", "\033[38;5;51m", "\033[38;5;48m"
C_GUARDIAN, C_LOG, C_WARN = "\033[38;5;33m", "\033[38;5;244m", "\033[38;5;214m"
C_ACTIVE, C_SYSTEM, C_CHAT_USR = "\033[38;5;227m", "\033[38;5;141m", "\033[38;5;81m"
C_CHAT_SYS, C_FATAL, C_TIME = "\033[38;5;121m", "\033[38;5;197m", "\033[38;5;249m"
C_TOTAL, C_RESET, C_MONEY = "\033[38;5;201m", "\033[0m", "\033[38;5;190m"

B_TL, B_TR, B_BL, B_BR, B_H, B_V = "┏", "┓", "┗", "┛", "━", "┃"

AGENTS_CONFIG = [
    {"id": "1", "key": "weaver", "name": "TheVoidWeaver", "title": "HIVE MIND", "icon": "🕷️", "color": C_WEAVER, "path": "TheVoidWeaver"},
    {"id": "2", "key": "researcher", "name": "Researcher", "title": "TRUTH SEEKER", "icon": "🔍", "color": C_WORKER, "path": "TheVoidResearcher"},
    {"id": "3", "key": "analyst", "name": "Analyst", "title": "INSIGHT ENGINE", "icon": "📈", "color": C_WORKER, "path": "TheVoidAnalyst"},
    {"id": "4", "key": "coder", "name": "Coder", "title": "VOID ARCHITECT", "icon": "💻", "color": C_WORKER, "path": "TheVoidCoder"},
    {"id": "5", "key": "writer", "name": "Writer", "title": "ORACLE SCRIBE", "icon": "✍️", "color": C_WORKER, "path": "TheVoidWriter"},
    {"id": "6", "key": "advisor", "name": "Advisor", "title": "HORCRUX SAGE", "icon": "🎓", "color": C_HEADER, "path": "TheVoidAdvisor"},
    {"id": "7", "key": "guardian", "name": "Guardian", "title": "IRON SENTRY", "icon": "🛡️", "color": C_GUARDIAN, "path": "TheVoidGuardian"},
]

MODEL_RATES = {
    "gemini-3-flash": {"in": 0.05 / 1e6, "out": 0.2 / 1e6},
    "MiniMax-M2.5": {"in": 0.01 / 1e6, "out": 0.03 / 1e6},
    "claude-sonnet-4-6": {"in": 2.0 / 1e6, "out": 8.0 / 1e6},
    "default": {"in": 0.1 / 1e6, "out": 0.4 / 1e6}
}

VISIBLE_AGENTS = set(["weaver"])  # 預設只顯示編織者，可用 /all 展開全員
CHAT_HISTORY = deque(maxlen=5)
OPENCLAW_LOGS = deque(maxlen=5)  # OpenClaw 實時日誌（精簡 5 行）
CMD_INPUT, UI_MODE, GLOBAL_TASK_TOTAL, FRAME_TICK = "", "NORMAL", 0, 0
ESTIMATED_COST = 0.0
PAUSED = False
LAST_LOG_SIZE = 0
AGENT_LAST_STATES = {}
NET_LATENCY = {"google": -1, "anthropic": -1}
WORKSPACE_DELTA = 0
OPENCLAW_PROCESS = None  # 用於儲存 openclaw logs --follow 的進程

PIXEL_ART = {
    "weaver": {
        "idle": [
            ["  ╱⠖⠒⠒⠖╲  ", "  ⢠⠶⠶⠶⢶⡄  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀  ", "  虛空午睡中..  "],
            ["   🕸️  🕸️   ", "  ⢰⠶⠶⠶⠶⡆  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀  ", "  虛空午睡中..  "],
            ["  ⠋⠙⠋⠙⠋⠙  ", "  ⢠⠶⠶⠶⢶⡄  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀  ", "  虛空午睡中..  "]
        ],
        "working": [
            ["╱⠖⠒⠢⠒⠖╲  ", " ⠶⢄⣾⣿⣷⣠⠶ ", "  ⢀⣼⣿⣿⣧⢀  ", " ⢠⠟⢋⣉⣉⡙⠻⡄ ", " ⠸⠶⠾⠿⠿⠷⠶⠇ ", "  編織數據中...  "],
            ["  ⢰⠶⠶⠶⠶⡆  ", " ⠶⢄⣾⣿⣷⣠⠶ ", "  ⢀⣼⣿⣿⣧⢀  ", " ⢠⠟⢋⣉⣉⡙⠻⡄ ", " ⠸⠶⠾⠿⠿⠷⠶⠇ ", "  編織數據中...  "],
            ["  ⢠⡶⠶⠶⢶⡄  ", " ⠶⢄⣾⣿⣷⣠⠶ ", "  ⢀⣼⣿⣿⣧⢀  ", " ⢠⠟⢋⣉⣉⡙⠻⡄ ", " ⠸⠶⠾⠿⠿⠷⠶⠇ ", "  編織數據中...  "]
        ],
        "calling": [
            ["  ⢠⡶⠶⠶⢶⡄ ✆ ", " ⠶⢄⠙⠿⠋⣠⠶  ", " ⠾⢄⢠⣶⡄⣠⠾  ", "  ⢀⣼⣿⣿⣧⢀   ", "  ⠙⠻⠿⠿⠟⠋ 🥣 ", "  邊忙邊吃拉麵..  "],
            ["  ⢰⠶⠶⠶⠶⡆ ✆ ", " ⠶⢄⠙⠿⠋⣠⠶  ", " ⠾⢄⢠⣶⡄⣠⠾  ", "  ⢀⣼⣿⣿⣧⢀   ", "  ⠙⠻⠿⠿⠟⠋ 🍜 ", "  邊忙邊吃拉麵..  "]
        ],
        "sipping": [
            ["  ╱⠖⠒⠒⠖╲  ", "  ⢠⠶⠶⠶⢶⡄  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀🥤 ", "  喝珍奶補魔中..  "],
            ["   🕸️  🕸️   ", "  ⢰⠶⠶⠶⠶⡆  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀🧋 ", "  喝珍奶補魔中..  "],
            ["  ⠋⠙⠋⠙⠋⠙  ", "  ⢠⠶⠶⠶⢶⡄  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀🧉 ", "  喝珍奶補魔中..  "],
            ["  ╱⠖⠒⠒⠖╲  ", "  ⢰⠶⠶⠶⠶⡆  ", " ⢠⠟  ⡆  ⠻⡄ ", "⠶⠷⠤⢄⣾⣿⣷⡠⠤⠾⠶", "  ⢀⣴⣿⣿⣧⡀🥤 ", "  喝珍奶補魔中..  "]
        ]
    },
    "researcher": {
        "idle": [["  🔍   ", " ╱⠛⠿╲ ", " ⢯⣿⡿⡆ ", " ⠘⠛⠛⠋ ", "  ⢀⣀  ", "  靜觀其變..  "]],
        "reading": [["  📊   ", " ╱⠒⠒╲ ", " ⢸⠿⠿⢸ ", " ⠘⠒⠒⠋ ", "  ⢀⣀  ", "  深度探究..  "]],
        "writing": [["  📝   ", " ╱⠶⠶╲ ", " ⢸⣿⣿⢸ ", " ⠘⠶⠶⠋ ", "  ⢀⣀  ", "  紀錄發現..  "]]
    },
    "analyst": {
        "idle": [["  📈   ", " ╱⠒⠒╲ ", " ⢸⠿⠿⢸ ", " ⠘⠒⠒⠋ ", "  ⢀⣀  ", "  分析靜默..  "]],
        "reading": [["  💹   ", " ╱⠓⠓╲ ", " ⢸⣿⣿⢸ ", " ⠘⠓⠓⠋ ", "  ⢀⣀  ", "  數據流入..  "]],
        "writing": [["  🎯   ", " ╱⠣⠣╲ ", " ⢸⠿⠿⢸ ", " ⠘⠣⠣⠋ ", "  ⢀⣀  ", "  洞察成形..  "]]
    },
    "coder": {
        "idle": [["  💻   ", " ╱⠗⠗╲ ", " ⢸⠿⠿⢸ ", " ⠘⠗⠗⠋ ", "  ⢀⣀  ", "  代碼休眠..  "]],
        "reading": [["  🔨   ", " ╱⠢⠢╲ ", " ⢸⣿⣿⢸ ", " ⠘⠢⠢⠋ ", "  ⢀⣀  ", "  編譯進行..  "]],
        "writing": [["  ⚙️    ", " ╱⠤⠤╲ ", " ⢸⠿⠿⢸ ", " ⠘⠤⠤⠋ ", "  ⢀⣀  ", "  建構術式..  "]]
    },
    "default": {
        "idle": [["      ", "  ⢀⣀  ", "  ⢸⣿  ", "  ⢸⣿  ", "  ⠘⠃  ", "      "]],
        "reading": [["  🔍  ", " ⣴⣶⣶⣦ ", " ⠙⢿⣿⠋ ", " ⣠⣾⣿⣄ ", " ⠙⠛⠛⠋ ", "      "]],
        "writing": [["  ✍️  ", "   ⣠   ", "  ⣴⣿   ", " ⣼⣿⠃   ", " ⠙⠋    ", "      "]]
    }
}

def trigger_peon(event="work"):
    try:
        if not os.path.exists(SOUNDS_DIR): return
        mapping = {
            "work": ["PeonYes1.wav", "PeonYes2.wav", "PeonYes3.wav", "PeonYes4.wav"],
            "complete": ["PeonReady1.wav"],
            "alert": ["PeonWhat1.wav", "PeonWhat2.wav", "PeonWhat3.wav", "PeonWhat4.wav"],
            "ready": ["PeonReady1.wav"]
        }
        files = mapping.get(event, ["PeonYes1.wav"])
        target = os.path.join(SOUNDS_DIR, random.choice(files))
        if os.path.exists(target):
            subprocess.Popen(["afplay", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e: 
        logging.debug(f"Sound play failed ({event}): {e}")

def visible_len(s):
    try:
        stripped = re.sub(r'\033\[[0-9;]*m', '', s)
        width = 0
        for c in stripped:
            w = unicodedata.east_asian_width(c)
            if w in ('W', 'F'): width += 2
            else: width += 1
        return width
    except Exception as e:
        logging.debug(f"Visible length calc failed: {e}")
        return len(s)

def align_text(text, width, mode='left'):
    try:
        v = visible_len(text)
        diff = max(0, width - v)
        if mode == 'left': return text + (" " * diff)
        if mode == 'right': return (" " * diff) + text
        l = diff // 2
        r = diff - l
        return (" " * l) + text + (" " * r)
    except Exception as e:
        logging.debug(f"Text align failed: {e}")
        return text

def make_gauge(p, w=10, colors=(C_WORKER, C_WARN, C_FATAL)):
    try:
        f = int((max(0, min(100, p)) / 100) * w)
        c = colors[0] if p < 30 else (colors[1] if p < 70 else colors[2])
        return "[" + c + "█" * f + C_LOG + "░" * (w - f) + C_RESET + "]"
    except Exception as e:
        logging.debug(f"Gauge render failed: {e}")
        return "[ERR]"

def get_sys_metrics():
    try:
        import psutil
        return psutil.cpu_percent(), psutil.virtual_memory().percent
    except Exception as e: 
        logging.debug(f"System metrics unavailable: {e}")
        return 0.0, 0.0

def update_network_latency():
    global NET_LATENCY
    targets = {"google": "generativelanguage.googleapis.com", "anthropic": "api.anthropic.com"}
    for key, host in targets.items():
        try:
            start = time.time()
            socket.create_connection((host, 443), timeout=1.5)
            NET_LATENCY[key] = int((time.time() - start) * 1000)
        except Exception as e: 
            NET_LATENCY[key] = -1
            logging.debug(f"Network ping {key} failed: {e}")

def get_workspace_pulse():
    global WORKSPACE_DELTA
    try:
        now = time.time()
        count = 0
        if os.path.exists(WORKER_ROOT):
            for root, dirs, files in os.walk(WORKER_ROOT):
                for f in files:
                    if f.endswith(".md"):
                        try:
                            if now - os.path.getmtime(os.path.join(root, f)) < 900: # 15 mins
                                count += 1
                        except Exception as e:
                            logging.debug(f"File stat failed {f}: {e}")
        WORKSPACE_DELTA = count
    except Exception as e: 
        logging.debug(f"Workspace pulse failed: {e}")

def get_weaver_live_status():
    session_json_path = os.path.join(OPENCLAW_SESSIONS, "sessions.json")
    if not os.path.exists(session_json_path): return None, None, 0
    try:
        with open(session_json_path, 'r') as f:
            data = json.load(f)
            main_data = data.get("agent:main:main", {})
            model = main_data.get("model", "main")
            updated_at = main_data.get("updatedAt", 0) / 1000.0
            diff = time.time() - updated_at
            age_str = "just now" if diff < 10 else (f"{int(diff)}s ago" if diff < 60 else f"{int(diff/60)}m ago")
            return age_str, model, updated_at
    except Exception as e: 
        logging.debug(f"Weaver status fetch failed: {e}")
        return None, None, 0

def update_live_feed():
    global LAST_LOG_SIZE
    try:
        if not os.path.exists(LOG_DIR): return
        learn_dir = os.path.join(LOG_DIR, "9911_Learning_Log")
        if not os.path.exists(learn_dir): return
        files = glob.glob(os.path.join(learn_dir, "*.md"))
        if not files: return
        latest_file = max(files, key=os.path.getmtime)
        size = os.path.getsize(latest_file)
        if size < LAST_LOG_SIZE: LAST_LOG_SIZE = 0
        if size == LAST_LOG_SIZE: return
        with open(latest_file, 'r') as f:
            f.seek(LAST_LOG_SIZE)
            new_lines = f.readlines()
            LAST_LOG_SIZE = size
            for line in new_lines:
                line = line.strip()
                if not line or line.startswith('#'): continue
                CHAT_HISTORY.append({"type": "sys", "text": line})
    except Exception as e: 
        logging.debug(f"Live feed update failed: {e}")

def get_token_usage_and_cost():
    global ESTIMATED_COST
    session_json_path = os.path.join(OPENCLAW_SESSIONS, "sessions.json")
    if not os.path.exists(session_json_path): return "0% LOAD", 0.0
    total_cost, active_sessions = 0.0, 0
    try:
        with open(session_json_path, 'r') as f:
            data = json.load(f)
            for key, session in data.items():
                sid = session.get("sessionId")
                if not sid: continue
                if (time.time() - session.get("updatedAt", 0)/1000.0) < 300: active_sessions += 1
                jsonl_path = os.path.join(OPENCLAW_SESSIONS, f"{sid}.jsonl")
                if os.path.exists(jsonl_path):
                    res = subprocess.run(["tail", "-n", "10", jsonl_path], capture_output=True, text=True)
                    for line in reversed(res.stdout.splitlines()):
                        try:
                            msg = json.loads(line)
                            if msg.get("type") == "usage":
                                usage = msg.get("usage", {})
                                model = msg.get("model", "default")
                                p_tokens = usage.get("prompt_tokens", 0) or usage.get("input_tokens", 0)
                                c_tokens = usage.get("completion_tokens", 0) or usage.get("output_tokens", 0)
                                rate = MODEL_RATES.get(model, MODEL_RATES["default"])
                                total_cost += (p_tokens * rate["in"]) + (c_tokens * rate["out"])
                                break
                        except Exception as e:
                            logging.debug(f"Usage parse failed: {e}")
                            continue
        ESTIMATED_COST = total_cost
        return f"{min(100, active_sessions * 25)}% LOAD", ESTIMATED_COST
    except Exception as e: 
        logging.debug(f"Token usage fetch failed: {e}")
        return "SYNCING", 0.0

def get_agent_status(agent):
    global GLOBAL_TASK_TOTAL
    try:
        la, count, act_type, ext_info = 0, 0, "Idle", ""
        if agent["key"] == "weaver":
            age_str, model, session_mtime = get_weaver_live_status()
            la = session_mtime
            if age_str and ("just now" in age_str or "s ago" in age_str):
                return C_ACTIVE + f"● ONLINE: {model or 'main'}" + C_RESET, age_str, 0, "calling"
        fp = os.path.join(WORKER_ROOT, agent["path"])
        if os.path.exists(fp):
            for d in ["Inbox", "Outbox", "Processed"]:
                p = os.path.join(fp, d)
                if os.path.exists(p):
                    fs = [f for f in glob.glob(os.path.join(p, "**/*.md"), recursive=True) if os.path.isfile(f) and os.path.getsize(f) > 0]
                    count += len(fs)
                    if fs:
                        latest_f = max(fs, key=os.path.getmtime)
                        mtime = os.path.getmtime(latest_f)
                        if mtime > la:
                            la = mtime
                            act_type = "Reading" if d == "Inbox" else ("Writing" if d == "Outbox" else "Finished")
        GLOBAL_TASK_TOTAL += count
        if la == 0 and agent["key"] != "weaver": return C_LOG + "○ OFFLINE" + C_RESET, "N/A", 9999, "idle"
        df = time.time() - la
        ts = f"{int(df)}s" if df < 60 else (f"{int(df/60)}m" if df < 3600 else ">1h")
        state_key = "idle"
        if df < 60:
            state_key = "calling" if "Online" in act_type or "Chatting" in act_type else ("reading" if "Reading" in act_type else "writing")
            st = f"● {act_type}: {ext_info}" if ext_info else f"● {act_type}"
            return C_ACTIVE + (st[:19] + ".." if len(st) > 22 else st) + C_RESET, ts, df, state_key
        elif df < 600: return C_WEAVER + "● ACTIVE" + C_RESET, ts, df, "working"
        if agent["key"] == "weaver":
            # 每 5 秒有三分之一的機會進入喝珍奶狀態（隨機）
            sip_chance = hash(int(time.time() // 5)) % 3
            if sip_chance == 0 and df > 60:
                state_key = "sipping"
        return C_LOG + "○ IDLE" + C_RESET, ts, df, state_key
    except Exception as e: 
        logging.debug(f"Agent status check failed for {agent.get('key')}: {e}")
        return "ERR", "N/A", 0, "idle"

def render_agent_card(agent):
    global AGENT_LAST_STATES
    try:
        st, ts, df, state_key = get_agent_status(agent)
        last_s = AGENT_LAST_STATES.get(agent["key"])
        if last_s != state_key:
            AGENT_LAST_STATES[agent["key"]] = state_key
            if last_s:
                if state_key in ("working", "reading", "writing"): trigger_peon("work")
                elif state_key == "idle" and last_s in ("working", "reading", "writing"): trigger_peon("complete")
                elif state_key == "calling": trigger_peon("alert")
        c, card = agent["color"], []
        card.append(c + B_TL + B_H*26 + B_TR + C_RESET)
        card.append(c + B_V + C_RESET + align_text(f" {agent['icon']} {agent['name']}", 26) + c + B_V + C_RESET)
        card.append(c + B_V + C_RESET + C_TIME + align_text(agent['title'], 26, 'center') + C_RESET + c + B_V + C_RESET)
        asset = PIXEL_ART.get(agent["key"], PIXEL_ART["default"])
        frames = asset.get(state_key, asset.get("idle", PIXEL_ART["default"]["idle"]))
        px_rows = frames[FRAME_TICK % len(frames)]
        for row in px_rows:
            card.append(c + B_V + C_RESET + align_text(row, 26, 'center') + c + B_V + C_RESET)
        card.append(c + B_V + C_RESET + align_text(f" {st}", 26) + c + B_V + C_RESET)
        gauge, sync = make_gauge(100 - (df/10) if df < 3600 else 0, 12), f"{C_TIME}t {ts:>4}{C_RESET}"
        card.append(c + B_V + C_RESET + align_text(f" {sync} {gauge} ", 26) + c + B_V + C_RESET)
        card.append(c + B_BL + B_H*26 + B_BR + C_RESET)
        return card
    except Exception as e:
        logging.error(f"Card render failed for {agent.get('key')}: {e}")
        return [f"[RENDER ERR]"]

def render_openclaw_logs_box(tw):
    try:
        bw = tw - 4  # 自適應寬度，留 2 邊各 2 格空白
        pad = " " * 2
        hdr = " OpenClaw Live Logs "
        res = [pad + C_WEAVER + B_TL + B_H*2 + hdr + B_H*max(0, bw - visible_len(hdr) - 2) + B_TR + C_RESET]
        for line in list(OPENCLAW_LOGS):
            # 縮短長行
            if visible_len(line) > bw - 6: 
                line = line[:bw-10] + "..."
            res.append(pad + C_WEAVER + B_V + C_RESET + align_text(f" {C_TIME}{line}{C_RESET}", bw) + C_WEAVER + B_V + C_RESET)
        res.append(pad + C_WEAVER + B_BL + B_H*bw + B_BR + C_RESET)
        return res
    except Exception as e:
        logging.error(f"OpenClaw logs render failed: {e}")
        return [f"{C_FATAL}[LOGS RENDER ERR]{C_RESET}"]

def render_box(tw):
    try:
        bw = tw - 4  # 自適應寬度，留 2 邊各 2 格空白
        pad = " " * 2
        hdr = " 對話 & 指令 "
        res = [pad + C_SYSTEM + B_TL + B_H*2 + hdr + B_H*max(0, bw - visible_len(hdr) - 2) + B_TR + C_RESET]
        for m in list(CHAT_HISTORY):
            pre = (C_CHAT_USR + "> YOU:" + C_RESET) if m["type"] == "user" else (C_CHAT_SYS + "Σ LOG:" + C_RESET)
            txt = m["text"]
            if visible_len(txt) > bw - 12: txt = txt[:bw-15] + "..."
            res.append(pad + C_SYSTEM + B_V + C_RESET + align_text(f" {pre} {txt}", bw) + C_SYSTEM + B_V + C_RESET)
        cur = (C_ACTIVE + "❯" + C_RESET + " ") if UI_MODE == "NORMAL" else (C_FATAL + "CTRL ❯" + C_RESET + " ")
        it = " " + cur + CMD_INPUT + ("_" if int(time.time()*2)%2==0 else " ")
        res.append(pad + C_SYSTEM + B_V + C_RESET + align_text(it, bw) + C_SYSTEM + B_V + C_RESET)
        res.append(pad + C_SYSTEM + B_BL + B_H*bw + B_BR + C_RESET)
        return res
    except Exception as e:
        logging.error(f"Box render failed: {e}")
        return [f"{C_FATAL}[BOX RENDER ERR]{C_RESET}"]

def render_all():
    global GLOBAL_TASK_TOTAL
    try:
        tw, _ = shutil.get_terminal_size((100, 30))
        GLOBAL_TASK_TOTAL = 0
        header = f"━ HIVE INTERFACE ━ [{time.strftime('%H:%M:%S')}] ━"
        lines = ["\033[H", align_text(C_HEADER + header + C_RESET, tw, 'center')]
        cp, me = get_sys_metrics()
        usage_str, cost = get_token_usage_and_cost()
        g_p = f"{C_WEAVER}G:{NET_LATENCY['google']}ms{C_RESET}" if NET_LATENCY['google']>0 else f"{C_FATAL}G:OFF{C_RESET}"
        a_p = f"{C_HEADER}A:{NET_LATENCY['anthropic']}ms{C_RESET}" if NET_LATENCY['anthropic']>0 else f"{C_FATAL}A:OFF{C_RESET}"
        stats = f"CPU {make_gauge(cp, 6)} {C_TIME}{cp:>4.1f}%{C_RESET} | MEM {make_gauge(me, 6)} {C_TIME}{me:>4.1f}%{C_RESET} | {g_p} {a_p} | Δ:{C_ACTIVE}{WORKSPACE_DELTA}{C_RESET}"
        lines.append(align_text(stats, tw, 'center'))
        lines.append(C_LOG + B_H * tw + C_RESET)
        vis = [a for a in AGENTS_CONFIG if a["key"] in VISIBLE_AGENTS]
        cd = [render_agent_card(a) for a in vis]
        for i in range(0, len(cd), 3):
            chunk = cd[i:i+3]
            for r in range(12): 
                row = "  ".join([c[r] if r < len(c) else "" for c in chunk])
                lines.append(align_text(row, tw, 'center'))
            lines.append("")
        summary = f"{C_TOTAL}Σ TASKS: {GLOBAL_TASK_TOTAL}{C_RESET} | {C_MONEY}Σ COST: ${cost:.4f}{C_RESET} | {C_WEAVER}LOAD: {usage_str}{C_RESET}"
        lines.append(align_text(summary, tw, 'center') + "\n")
        # 上下顯示：OpenClaw Logs（上）+ 對話框（下）
        logs_box = render_openclaw_logs_box(tw)
        chat_box = render_box(tw)
        lines.extend(logs_box)
        lines.append("")  # 間隔行
        lines.extend(chat_box)
        ctrl = f"{C_LOG}[Enter] Cmd | [T] Mode | [P] Pause | [C] Clear | [R] Reset | [G] Guardian | [A] All | [Q] Quit{C_RESET}"
        lines.append("\n" + align_text(ctrl, tw, 'center'))
        return "\n".join(lines)
    except Exception as e:
        logging.error(f"Render all failed: {e}")
        return f"{C_FATAL}[FATAL RENDER ERROR]{C_RESET}"

def openclaw_logs_worker():
    """持續運行 openclaw logs --follow 並讀取實時日誌"""
    global OPENCLAW_PROCESS
    try:
        OPENCLAW_PROCESS = subprocess.Popen(
            ["openclaw", "logs", "--follow"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        for line in OPENCLAW_PROCESS.stdout:
            try:
                line = line.strip()
                if line:
                    # 移除 ANSI 色碼
                    clean_line = re.sub(r'\033\[[0-9;]*m', '', line)
                    OPENCLAW_LOGS.append(clean_line)
            except Exception as e:
                logging.debug(f"Log line parse failed: {e}")
    except Exception as e:
        logging.error(f"OpenClaw logs worker failed: {e}")
        OPENCLAW_LOGS.append(f"[ERROR] {str(e)[:40]}")

def network_worker():
    while True:
        try:
            update_network_latency()
            get_workspace_pulse()
        except Exception as e:
            logging.debug(f"Network worker iteration failed: {e}")
        time.sleep(10)

def main():
    global CMD_INPUT, UI_MODE, FRAME_TICK, PAUSED
    if not os.path.exists(VAULT_ROOT):
        logging.warning(f"VAULT_ROOT not found: {VAULT_ROOT}")
    CHAT_HISTORY.append({"type": "sys", "text": "Hive Interface Initialized."})
    OPENCLAW_LOGS.append("Connecting to OpenClaw logs stream...")
    trigger_peon("ready")
    threading.Thread(target=network_worker, daemon=True).start()
    threading.Thread(target=openclaw_logs_worker, daemon=True).start()
    import tty, termios
    fd = sys.stdin.fileno()
    try: old = termios.tcgetattr(fd)
    except Exception as e: 
        logging.warning(f"Terminal attr read failed: {e}")
        old = None
    try:
        tty.setcbreak(fd)
        while True:
            FRAME_TICK += 1
            if not PAUSED:
                update_live_feed()
                sys.stdout.write(render_all()); sys.stdout.flush()
            dr, _, _ = select.select([sys.stdin], [], [], 0.1)  # 提升至 10 FPS
            if dr:
                try:
                    char = sys.stdin.read(1)
                    if char in ("\n", "\r"):
                        if CMD_INPUT.strip():
                            cmd = CMD_INPUT.strip().lower()
                            if cmd == "/clear": CHAT_HISTORY.clear()
                            elif cmd == "/all": VISIBLE_AGENTS.update([a["key"] for a in AGENTS_CONFIG])
                            elif cmd == "/reset": VISIBLE_AGENTS.clear(); VISIBLE_AGENTS.add("weaver"); VISIBLE_AGENTS.add("guardian")
                            else: CHAT_HISTORY.append({"type": "user", "text": CMD_INPUT})
                        CMD_INPUT = ""
                    elif char == "\x7f": CMD_INPUT = CMD_INPUT[:-1]
                    elif char.lower() == "q" and UI_MODE == "NORMAL": break
                    elif char.lower() == "t": UI_MODE = "CONTROL" if UI_MODE == "NORMAL" else "NORMAL"
                    elif char.lower() == "p": 
                        PAUSED = not PAUSED
                        CHAT_HISTORY.append({"type": "sys", "text": "⏸️ Display paused." if PAUSED else "▶️ Display resumed."})
                    elif char.lower() == "c": 
                        CHAT_HISTORY.clear()
                        CHAT_HISTORY.append({"type": "sys", "text": "✨ Console cleared."})
                    elif char.lower() == "r": 
                        VISIBLE_AGENTS.clear()
                        VISIBLE_AGENTS.add("weaver")
                        CHAT_HISTORY.append({"type": "sys", "text": "🔄 已重置為編織者模式。"})
                    elif char.lower() == "g":
                        if "guardian" in VISIBLE_AGENTS:
                            VISIBLE_AGENTS.remove("guardian")
                            CHAT_HISTORY.append({"type": "sys", "text": "🛡️ Guardian 已隱藏。"})
                        else:
                            VISIBLE_AGENTS.add("guardian")
                            CHAT_HISTORY.append({"type": "sys", "text": "🛡️ Guardian 已顯示。"})
                    elif char.lower() == "a":
                        VISIBLE_AGENTS.update([agent["key"] for agent in AGENTS_CONFIG])
                        CHAT_HISTORY.append({"type": "sys", "text": "📡 已顯示全員。"})
                    elif ord(char) >= 32: CMD_INPUT += char
                except Exception as e:
                    logging.error(f"Input handling failed: {e}")
            sys.stdout.write("\033[J")
    except KeyboardInterrupt: 
        logging.info("Interrupted by user")
    except Exception as e:
        logging.error(f"Main loop failed: {e}")
    finally:
        try:
            if old: termios.tcsetattr(fd, termios.TCSADRAIN, old)
        except: pass
        # 清理 OpenClaw 日誌進程
        try:
            if OPENCLAW_PROCESS:
                OPENCLAW_PROCESS.terminate()
                OPENCLAW_PROCESS.wait(timeout=2)
        except:
            pass
        print("\nSession Terminated.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logging.error(f"Fatal error in main: {e}")
        print(f"\n❌ FATAL ERROR: {e}")
        print(f"📋 Debug log: /tmp/hive_debug.log")
