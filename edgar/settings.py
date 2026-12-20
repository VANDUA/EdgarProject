# This file holds Edgar's config and commands

from pathlib import Path
import re

APP_DIR = Path(__file__).resolve().parent.parent
SPRITE_DIR = APP_DIR / "RAVEN_SPRITES"

NOTES_FILE = Path.home() / ".edgar_companion_notes.json"
CHECKLIST_FILE = Path.home() / ".edgar_companion_checklist.json"
MEMORY_FILE = Path.home() / ".edgar_companion_memory.json"
DEVELOPER_SETTINGS_FILE = Path.home() / ".edgar_companion_developer.json"
SCRIPTS_FILE = Path.home() / ".edgar_companion_scripts.json"
UI_TEXT_FILE = Path.home() / ".edgar_companion_ui_text.json"
CUSTOM_TOOLS_FILE = Path.home() / ".edgar_companion_tools.json"
INDEX_DATABASE = Path.home() / ".edgar_companion_search.sqlite3"
SEARCH_PAGE_SIZE = 200
IGNORED_SEARCH_DIRECTORIES = frozenset(
    {
        "$recycle.bin",
        "$windows.~bt",
        "system volume information",
        "windows.old",
        "winsxs",
        "softwaredistribution",
        "node_modules",
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".venv",
        "venv",
        ".cache",
        "cache",
        "caches",
        "temp",
        "tmp",
    }
)

# Desktop companion layout
TRANSPARENT_COLOR = "#ff00ff"
COMPANION_WIDTH = 340
TEXT_WIDTH = 292
SPRITE_SIZE = 190
CHAT_WIDTH = 520
CHAT_HEIGHT = 480

# UI theme
COLORS = {
    "background": "#191426",
    "panel": "#261d38",
    "panel_light": "#382b50",
    "accent": "#d8b45a",
    "text": "#f5f0e6",
    "muted": "#b9adc8",
    "user_bubble": "#49365e",
    "assistant_bubble": "#302641",
}

# Sprite sequences, keyed by animation name
ANIMATIONS = {
    "idle": [
        "Idle_1",
        "Idle_2",
        "Idle_3",
        "Idle_4",
        "Blink",
        "Sit",
        "Idle_5",
    ],
    "idle_look": ["Idle_1", "Look_Left", "Idle_2", "Look_Right", "Idle_3"],
    "blink": ["Blink"],
    "happy": ["Happy", "Happy_2", "Blink"],
    "angry": ["Angry"],
    "sad": ["Sad"],
    "shocked": ["Shocked"],
    "curious": ["Curious", "Look_Left", "Look_Right"],
    "confused": ["Curious", "Confused", "Dizzy"],
    "excited": ["Excited", "Happy_2", "Excited"],
    "surprised": ["Surprised", "Curious"],
    "think": ["Think", "Idea", "Think"],
    "tired": ["Tired", "Weary", "Blink"],
    "sleep": ["Sleep", "Dream", "Sleep"],
    "stretch": ["Flap_1", "Flap_2", "Flap_3"],
    "preen": ["Wave_2"],
    "sit": ["Sit"],
    "wave": ["Wave_1", "Wave_2", "Wave_1"],
    "point": ["Point"],
    "drink": ["Drink"],
    "read": ["Read"],
    "present": ["Look_Left", "Look_Right", "Present"],
    "laugh": ["Laugh", "Happy_2"],
    "sing": ["Sing"],
    "magic": ["Magic"],
    "look_left": ["Look_Left"],
    "look_right": ["Look_Right"],
    "turn_left": ["Turn_Back", "Look_Left"],
    "turn_right": ["Turn_Back", "Look_Right"],
    "walk": ["Walk_1", "Walk_2", "Walk_3", "Walk_4", "Walk_5"],
    "run": ["Run_1", "Run_2", "Run_1"],
    "jump": ["Take_Off", "Flap_1", "Flap_2", "Idle_1"],
    "fall": ["Fall"],
    "land": ["Fall", "Idle_1"],
    "take_off": ["Take_Off", "Flap_1"],
    "fly": ["Take_Off", "Flap_1", "Flap_2", "Flap_3", "Hover", "Flap_2"],
    "hover": ["Hover", "Flap_2", "Hover"],
}

ANIMATION_FRAME_DELAYS = {
    "idle": 620,
    "idle_look": 580,
    "blink": 140,
    "happy": 420,
    "angry": 520,
    "sad": 680,
    "shocked": 380,
    "curious": 520,
    "confused": 520,
    "excited": 350,
    "surprised": 420,
    "think": 700,
    "tired": 700,
    "sleep": 1000,
    "stretch": 400,
    "preen": 700,
    "sit": 650,
    "wave": 300,
    "point": 450,
    "drink": 700,
    "read": 560,
    "present": 560,
    "laugh": 320,
    "sing": 500,
    "magic": 500,
    "look_left": 550,
    "look_right": 550,
    "turn_left": 500,
    "turn_right": 500,
    "walk": 145,
    "run": 85,
    "jump": 280,
    "fall": 450,
    "land": 400,
    "take_off": 220,
    "fly": 150,
    "hover": 420,
}

# Durations are milliseconds. None means there is no timed cutoff.
ANIMATION_DURATIONS = {
    "idle": None,
    "idle_look": 4800,
    "blink": 550,
    "happy": 2600,
    "angry": 3000,
    "sad": 4500,
    "shocked": 1800,
    "curious": 3500,
    "confused": 4000,
    "excited": 2500,
    "surprised": 2000,
    "think": 6500,
    "tired": 6500,
    "sleep": None,
    "stretch": 5000,
    "preen": 7500,
    "sit": 9000,
    "wave": 2200,
    "point": 2800,
    "drink": 7000,
    "read": 22000,
    "present": 6500,
    "laugh": 2400,
    "sing": 7000,
    "magic": 7000,
    "look_left": 2000,
    "look_right": 2000,
    "turn_left": 2800,
    "turn_right": 2800,
    "walk": None,
    "run": None,
    "jump": 2600,
    "fall": 1800,
    "land": 2000,
    "take_off": 2800,
    "fly": 9000,
    "hover": 6500,
}

LOOPING_ANIMATIONS = {
    "idle_look",
    "happy",
    "curious",
    "confused",
    "excited",
    "surprised",
    "think",
    "tired",
    "sleep",
    "stretch",
    "wave",
    "present",
    "laugh",
    "fly",
    "hover",
}

# Phrases that request a sprite animation
ANIMATION_COMMANDS = {
    "angry": "angry",
    "blink": "blink",
    "confused": "confused",
    "curious": "curious",
    "drink": "drink",
    "excited": "excited",
    "fall": "fall",
    "fly": "fly",
    "happy": "happy",
    "hover": "hover",
    "idle": "idle",
    "jump": "jump",
    "land": "land",
    "laugh": "laugh",
    "magic": "magic",
    "look around": "idle_look",
    "look left": "look_left",
    "look right": "look_right",
    "point": "point",
    "preen": "preen",
    "present": "present",
    "read": "read",
    "run": "run",
    "run across the screen": "run",
    "sad": "sad",
    "sing": "sing",
    "shocked": "shocked",
    "sit": "sit",
    "sleep": "sleep",
    "stretch": "stretch",
    "surprised": "surprised",
    "take off": "take_off",
    "think": "think",
    "tired": "tired",
    "turn left": "turn_left",
    "turn right": "turn_right",
    "walk": "walk",
    "walk across the screen": "walk",
    "wave": "wave",
}

ANIMATION_COMMAND_PREFIXES = (
    "",
    "please ",
    "edgar ",
    "make edgar ",
    "please make edgar ",
    "can you ",
    "could you ",
    "can you make edgar ",
    "could you make edgar ",
    "play ",
    "show ",
    "perform ",
    "do ",
)

# Local assistant command phrases and patterns
HELP_COMMANDS = {
    "help",
    "help me",
    "commands",
    "list commands",
    "show commands",
    "what can you do",
    "what can you help with",
    "what can you help me with",
}
WEB_SEARCH_PREFIXES = (
    r"search\s+(?:(?:the|on)\s+)?(?:web|internet|online|google)(?:\s+for)?",
    r"(?:web|internet|online)\s+search(?:\s+for)?",
    r"look\s+up",
    r"find\s+(?:online|on\s+google)(?:\s+for)?",
    r"google",
)
APPLICATION_COMMANDS = {
    "browser": "https://www.google.com",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "microsoft edge": "msedge.exe",
    "firefox": "firefox.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "notepad": "notepad.exe",
    "text editor": "notepad.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "paint": "mspaint.exe",
    "task manager": "taskmgr.exe",
    "terminal": "wt.exe",
    "command prompt": "cmd.exe",
    "powershell": "powershell.exe",
}
ACCESS_ERRORS_MARKER = "\nAccess errors:\n"
LIST_NOTES_COMMANDS = {
    "show notes",
    "edit notes",
    "open notes",
    "list notes",
    "my notes",
    "show my notes",
}
LIST_CHECKLIST_COMMANDS = {
    "checklist",
    "show checklist",
    "list checklist",
    "my checklist",
}
TIME_PATTERN = re.compile(r"\b(time|clock)\b")
DATE_PATTERN = re.compile(r"\b(date|today|day)\b")
TIMER_PATTERN = re.compile(
    r"\b(?:set\s+)?(?:a\s+)?timer(?:\s+for)?\s+(\d+)\s+(seconds?|minutes?)\b"
)
NOTE_PATTERN = re.compile(
    r"^(?:remember(?:\s+to)?|add\s+(?:a\s+)?note|note)\s+(.+)$",
    flags=re.IGNORECASE,
)
CHECKLIST_ADD_PATTERN = re.compile(
    r"^(?:(?:add\s+(?:to\s+checklist|checklist\s+item)|"
    r"checklist\s+add|add\s+checklist\s+item)\s+(?P<leading>.+)|"
    r"add\s+(?P<trailing>.+?)\s+to\s+(?:my\s+)?checklist)$",
    flags=re.IGNORECASE,
)
CHECKLIST_DONE_PATTERN = re.compile(
    r"^(?:check\s+off|complete|finish|"
    r"mark\s+(?:the\s+)?(?:checklist\s+)?(?:item\s+)?)\s+"
    r"(?:checklist\s+item\s+)?(.+)$",
    flags=re.IGNORECASE,
)
CHECKLIST_EDIT_PATTERN = re.compile(
    r"^(?:edit|update|change|rename)\s+(?P<old>.+?)\s+"
    r"in\s+(?:(?:my|the)\s+)?checklist\s+(?:to|as)\s+(?P<new>.+)$"
    r"|^(?:edit|update|change|rename)\s+(?:checklist\s+item\s+)?"
    r"(?P<leading>.+?)\s+(?:to|as)\s+(?P<replacement>.+)$",
    flags=re.IGNORECASE,
)
NOTE_REMOVE_PATTERN = re.compile(
    r"^(?:remove|delete|forget)\s+(?:(?:the|a)\s+)?"
    r"(?:note\s+(?P<leading>.+)|(?P<trailing>.+?)\s+from\s+(?:(?:my|the)\s+)?notes?)$",
    flags=re.IGNORECASE,
)
CHECKLIST_REMOVE_PATTERN = re.compile(
    r"^(?:remove|delete)\s+(?:(?:the|a)\s+)?"
    r"(?:checklist\s+item\s+(?P<leading>.+)|"
    r"(?P<trailing>.+?)\s+from\s+(?:(?:my|the)\s+)?checklist)$",
    flags=re.IGNORECASE,
)

# Behaviors Edgar may perform while the chat window is closed
AUTONOMOUS_ANIMATIONS = (
    "idle_look",
    "blink",
    "happy",
    "angry",
    "sad",
    "shocked",
    "curious",
    "confused",
    "excited",
    "surprised",
    "think",
    "tired",
    "sleep",
    "stretch",
    "preen",
    "sit",
    "wave",
    "point",
    "drink",
    "read",
    "present",
    "laugh",
    "look_left",
    "look_right",
    "turn_left",
    "turn_right",
    "jump",
    "hover",
)
