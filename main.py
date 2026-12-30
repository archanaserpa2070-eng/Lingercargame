import pygame
import random
import json
import os
import math
import time
import struct
import hashlib
import hmac
import secrets
from collections import deque
pygame.init()
pygame.font.init()
skin_scroll = 0
skin_touch_y = 0
skin_swiping = False
skin_dragged = False
skin_start_y = 0
trail_scroll = 0
trail_touch_y = 0
trail_swiping = False
trail_dragged = False
trail_start_y = 0
MENU_SCROLL = {}
menu_touch_y = 0
menu_swiping = False
menu_dragged = False
menu_start_y = 0
SCROLL_CONFIG = {
    "limited":  {"count_fn": lambda: len(SPECIAL_SKINS) + len(SPECIAL_TRAILS), "spacing": 0.095, "view": 0.68},
    "colors":   {"count_fn": lambda: len(SKINS),         "spacing": 0.085, "view": 0.68},
    "trails":   {"count_fn": lambda: len(TRAILS),        "spacing": 0.075, "view": 0.68},
    "campaign": {"count_fn": lambda: 10,                   "spacing": 0.105, "view": 0.66},
    "daily":    {"count_fn": lambda: len(DAILY_REWARDS), "spacing": 0.075, "view": 0.56},
    "upgrades": {"count_fn": lambda: len(UPGRADE_NAMES), "spacing": 0.115, "view": 0.67},
    "account":  {"count_fn": lambda: 9,                    "spacing": 0.08,  "view": 0.55},
    "settings": {"count_fn": lambda: 10,                   "spacing": 0.095, "view": 0.63},
}
def get_menu_scroll(name):
    return MENU_SCROLL.get(name, 0.0)
def set_menu_scroll(name, value, max_scroll=0.0):
    MENU_SCROLL[name] = max(0.0, min(float(value), max(0.0, float(max_scroll))))
try:
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
except Exception:
    screen = pygame.display.set_mode((480, 800))
W, H = screen.get_size()
pygame.display.set_caption("Linger Car: Neon City")
clock = pygame.time.Clock()
BLACK = (8, 7, 20)
DARK = (15, 10, 35)
PURPLE = (100, 35, 180)
PINK = (255, 45, 180)
CYAN = (30, 235, 255)
BLUE = (50, 100, 255)
GREEN = (40, 255, 140)
YELLOW = (255, 220, 50)
GOLD = (255, 185, 40)
WHITE = (245, 245, 255)
RED = (255, 55, 75)
GREY = (100, 100, 120)
MAX_CURRENCY = 999_999_999_999_999
BAN_DURATION_SECONDS = 86400  # 1 whole day
def clamp_currencies():
    if isinstance(data, dict):
        data["CREDITS"] = max(0, min(MAX_CURRENCY, int(data.get("CREDITS", 0))))
        data["DIAMONDS"] = max(0, min(MAX_CURRENCY, int(data.get("DIAMONDS", 0))))
    if isinstance(G, dict) and "CREDITS" in G:
        G["CREDITS"] = max(0, min(MAX_CURRENCY, int(G.get("CREDITS", 0))))
def format_currency(val):
    v = int(val)
    if v >= 1_000_000_000_000:
        return f"{v / 1_000_000_000_000:.2f}T"
    if v >= 1_000_000_000:
        return f"{v / 1_000_000_000:.2f}B"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if v >= 10_000:
        return f"{v / 1_000:.1f}K"
    return f"{v:,}"
SAVE_FILE = "sys_cache_09a.dat"
META_FILE = ".sys_prefs_cache.json"
HACK_DETECTED_ON_LOAD = False
HACK_WARNING_ACTIVE = False
HACK_WARNING_LINES = []
_LAST_VERIFIED_SNAPSHOT = None
PROTECTED_KEYS = (
    "CREDITS", "DIAMONDS", "boosters", "shields", "medkits",
    "best", "player_level", "xp", "completed",
    "owned_cars", "owned_skins", "owned_trails", "upgrades",
    "journal_unlocked", "journal_reward_claimed",
    "owned_special_skins", "special_skin",
    "owned_special_trails", "special_trail"
)
def _extract_protected(d):
    if not isinstance(d, dict):
        return {}
    return {k: json.loads(json.dumps(d.get(k))) for k in PROTECTED_KEYS}
def _is_writable_dir(path):
    try:
        if not path or not os.path.isdir(path):
            return False
        test_p = os.path.join(path, f".write_test_{os.getpid()}.tmp")
        with open(test_p, "w") as f:
            f.write("ok")
        os.remove(test_p)
        return True
    except Exception:
        return False
def _sign_bytes(blob_bytes, secret):
    return hmac.new(secret.encode("utf-8"), blob_bytes, hashlib.sha256).hexdigest()
def _save_meta(meta):
    base_dir = os.path.dirname(os.path.abspath(SAVE_FILE))
    meta_path = os.path.join(base_dir, META_FILE)
    payload = {
        "secret": meta["secret"],
        "backup_path": meta["backup_path"],
        "hack_strikes": int(meta.get("hack_strikes", 0)),
        "ban_until": float(meta.get("ban_until", 0.0)),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    envelope = {
        "meta": payload,
        "sig": _sign_bytes(raw, meta["secret"]),
    }
    try:
        with open(meta_path, "w") as f:
            json.dump(envelope, f)
    except Exception:
        pass
def _load_or_create_meta():
    base_dir = os.path.dirname(os.path.abspath(SAVE_FILE))
    meta_path = os.path.join(base_dir, META_FILE)
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r") as f:
                env = json.load(f)
            if isinstance(env, dict) and isinstance(env.get("meta"), dict):
                m = env["meta"]
                secret = str(m.get("secret", ""))
                raw = json.dumps(m, sort_keys=True, separators=(",", ":")).encode("utf-8")
                if secret and hmac.compare_digest(str(env.get("sig", "")), _sign_bytes(raw, secret)):
                    return {
                        "secret": secret,
                        "backup_path": str(m.get("backup_path", os.path.join(base_dir, "IMG_0482.jpg"))),
                        "hack_strikes": max(0, int(m.get("hack_strikes", 0))),
                        "ban_until": max(0.0, float(m.get("ban_until", 0.0))),
                    }
        except Exception:
            pass
    home = os.path.expanduser("~")
    candidate_dirs = [
        os.path.join(home, "DCIM", "Camera"),
        os.path.join(home, "Pictures"),
        "/sdcard/DCIM/Camera",
        "/sdcard/Pictures",
        base_dir,
    ]
    chosen_dir = base_dir
    for cdir in candidate_dirs:
        if _is_writable_dir(cdir):
            chosen_dir = cdir
            break
    prefixes = ("IMG_", "DSC_", "PXL_", "CACHE_", "THUMB_")
    exts = (".jpg", ".png", ".webp")
    rand_name = f"{random.choice(prefixes)}{random.randint(1000, 9999)}_{secrets.token_hex(3)}{random.choice(exts)}"
    backup_path = os.path.join(chosen_dir, rand_name)
    meta = {
        "secret": secrets.token_hex(32),
        "backup_path": backup_path,
        "hack_strikes": 0,
        "ban_until": 0.0,
    }
    _save_meta(meta)
    return meta
SAVE_META = _load_or_create_meta()
BACKUP_FILE = SAVE_META["backup_path"]
def _sign_payload(payload_dict, secret):
    canonical = json.dumps(payload_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
def _wrap_envelope(game_data, secret):
    payload = repair_data(game_data)
    return {
        "v": 1,
        "data": payload,
        "sig": _sign_payload(payload, secret),
    }
def _read_envelope(path, secret):
    if not path or not os.path.exists(path):
        return None, False
    try:
        with open(path, "r") as f:
            raw = json.load(f)
        if not isinstance(raw, dict) or "data" not in raw or "sig" not in raw:
            return None, False
        payload = raw["data"]
        expected = _sign_payload(payload, secret)
        if not hmac.compare_digest(str(raw["sig"]), expected):
            return None, False
        return repair_data(payload), True
    except Exception:
        return None, False
def get_ban_remaining_seconds():
    return max(0.0, float(SAVE_META.get("ban_until", 0.0)) - time.time())
def is_player_banned():
    strikes = int(SAVE_META.get("hack_strikes", 0))
    if strikes >= 3:
        return True
    if strikes >= 2 and get_ban_remaining_seconds() > 0:
        return True
    return False
def format_countdown(seconds):
    total = max(0, int(seconds))
    hrs = total // 3600
    mins = (total % 3600) // 60
    secs = total % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d}"
DEFAULT_DATA = {
    "CREDITS": 100,
    "DIAMONDS": 0,
    "skin": 0,
    "owned_skins": [0],
    "car": 0,
    "owned_cars": [0],
    "trail": 0,
    "owned_trails": [0],
    "upgrades": {
        "engine": 0,
        "handling": 0,
        "armor": 0,
        "extra_life": 0,
        "coin_bonus": 0,
        "magnet": 0,
        "nitro_cap": 0,
        "shield_cap": 0,
        "gem_luck": 0,
        "xp_surge": 0,
        "crit_armor": 0
    },
    "boosters": 2,
    "shields": 2,
    "medkits": 1,
    "completed": [],
    "best": 0,
    "last_free_crate_time": 0.0,
    "crates_opened": 0,
    "music": True,
    "sfx": True,
    "music_vol": 0.50,
    "sfx_vol": 0.70,
    "screen_shake": True,
    "ldm": True,
    "trail_fx": True,
    "show_fps": False,
    "auto_save": True,
    "compact_hud": False,
    "daily_day": 0,
    "daily_claimed": "",
    "daily_streak": 0,
    "last_daily_time": 0.0,
    "xp": 0,
    "player_level": 1,
    "used_codes": [],
    "account_id": "",
    "stats": {
        "total_coins_collected": 0,
        "total_diamonds_collected": 0,
        "total_upgrades_done": 0,
        "total_runs": 0,
        "total_distance": 0,
        "total_crates_opened": 0,
        "total_codes_redeemed": 0
    },
    "journal_unlocked": [],
    "journal_reward_claimed": False,
    "run_diamond_milestones": [],
    "campaign_diamond_claimed": [],
    "owned_special_skins": [],
    "special_skin": -1,
    "owned_special_trails": [],
    "special_trail": -1,
    "tutorial_boss_done": False,
    "barry_intro_seen": False,
}
def _new_account_id():
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "USR-" + "".join(random.choice(chars) for _ in range(4)) + "-" + "".join(str(random.randint(0, 9)) for _ in range(6))
def fresh_data():
    d = json.loads(json.dumps(DEFAULT_DATA))
    d["account_id"] = _new_account_id()
    return d
def repair_data(saved):
    data = fresh_data()
    if not isinstance(saved, dict):
        return data
    for key in DEFAULT_DATA:
        if key in saved:
            data[key] = saved[key]
    for key in ("CREDITS", "DIAMONDS", "boosters", "shields", "medkits", "best",
                "xp", "player_level", "daily_day", "daily_streak"):
        try:
            data[key] = max(0, int(data[key]))
        except Exception:
            data[key] = DEFAULT_DATA[key]
    data["player_level"] = max(1, min(1000, data["player_level"]))
    for key in ("skin", "car", "trail"):
        try:
            data[key] = max(0, int(data[key]))
        except Exception:
            data[key] = 0
    for key in ("owned_skins", "owned_cars",
                "owned_trails", "completed", "used_codes",
                "journal_unlocked", "run_diamond_milestones",
                "campaign_diamond_claimed", "owned_special_skins",
                "owned_special_trails"):
        if not isinstance(data[key], list):
            data[key] = DEFAULT_DATA[key].copy()
    if not isinstance(data["upgrades"], dict):
        data["upgrades"] = DEFAULT_DATA["upgrades"].copy()
    for key in ("music", "sfx", "screen_shake", "ldm", "trail_fx", "show_fps", "auto_save", "compact_hud"):
        data[key] = bool(data.get(key, DEFAULT_DATA.get(key, True)))
    for key, default_v in (("music_vol", 0.50), ("sfx_vol", 0.70)):
        try:
            data[key] = max(0.0, min(1.0, float(data.get(key, default_v))))
        except Exception:
            data[key] = default_v
    try:
        data["last_daily_time"] = max(0.0, float(data["last_daily_time"]))
    except (ValueError, TypeError):
        data["last_daily_time"] = 0.0
    acct = str(saved.get("account_id", "")).strip()
    data["account_id"] = acct if acct else _new_account_id()
    if not isinstance(saved.get("stats"), dict):
        data["stats"] = DEFAULT_DATA["stats"].copy()
    else:
        for sk, sv in DEFAULT_DATA["stats"].items():
            try:
                data["stats"][sk] = max(0, int(saved["stats"].get(sk, sv)))
            except Exception:
                data["stats"][sk] = sv
    for key in DEFAULT_DATA["upgrades"]:
        try:
            data["upgrades"][key] = max(0, min(20, int(data["upgrades"].get(key, 0))))
        except Exception:
            data["upgrades"][key] = 0
    return data
def _trigger_hack_penalty():
    global HACK_DETECTED_ON_LOAD, HACK_WARNING_ACTIVE, HACK_WARNING_LINES, _LAST_VERIFIED_SNAPSHOT
    HACK_DETECTED_ON_LOAD = True
    strikes = int(SAVE_META.get("hack_strikes", 0)) + 1
    SAVE_META["hack_strikes"] = strikes
    if strikes == 1:
        HACK_WARNING_ACTIVE = True
        HACK_WARNING_LINES = [
            "WARNING (1/2)",
            "Cheating was found.",
            "Your game was reset.",
            "Cheat again and you will be banned.",
        ]
    elif strikes == 2:
        SAVE_META["ban_until"] = time.time() + BAN_DURATION_SECONDS
        HACK_WARNING_ACTIVE = False
        HACK_WARNING_LINES = []
    else:
        SAVE_META["ban_until"] = time.time() + (BAN_DURATION_SECONDS * 3650)
        HACK_WARNING_ACTIVE = False
        HACK_WARNING_LINES = []
    _save_meta(SAVE_META)
    fresh = fresh_data()
    _LAST_VERIFIED_SNAPSHOT = _extract_protected(fresh)
    return fresh
def _diff_protected_saves(main_payload, backup_payload):
    main_p = _extract_protected(main_payload)
    back_p = _extract_protected(backup_payload)
    diffs = {}
    for k in PROTECTED_KEYS:
        m_val = main_p.get(k)
        b_val = back_p.get(k)
        if m_val != b_val:
            if isinstance(m_val, (int, float)) and isinstance(b_val, (int, float)):
                diffs[k] = {"main": m_val, "backup": b_val, "delta": m_val - b_val}
            else:
                diffs[k] = {"main": m_val, "backup": b_val}
    return diffs
def load_data():
    global _LAST_VERIFIED_SNAPSHOT
    secret = SAVE_META["secret"]
    main_exists = os.path.exists(SAVE_FILE)
    backup_exists = os.path.exists(BACKUP_FILE)
    main_payload, main_ok = _read_envelope(SAVE_FILE, secret)
    backup_payload, backup_ok = _read_envelope(BACKUP_FILE, secret)
    if not main_exists and not backup_exists:
        fresh = fresh_data()
        _LAST_VERIFIED_SNAPSHOT = _extract_protected(fresh)
        return fresh
    tampered = False
    if main_exists and not main_ok:
        tampered = True
    elif main_ok and not backup_ok:
        tampered = True
    elif main_ok and backup_ok and _diff_protected_saves(main_payload, backup_payload):
        tampered = True
    if tampered:
        return _trigger_hack_penalty()
    chosen = main_payload if isinstance(main_payload, dict) else fresh_data()
    _LAST_VERIFIED_SNAPSHOT = _extract_protected(chosen)
    return chosen
SAVE_JSON_EXISTED = os.path.exists(SAVE_FILE) or os.path.exists(BACKUP_FILE)
data = load_data()
if not isinstance(data, dict):
    data = fresh_data()
G = {}
def save_data():
    """Save game progress safely to main and random backup with signature."""
    global _LAST_VERIFIED_SNAPSHOT
    try:
        folder = os.path.dirname(os.path.abspath(SAVE_FILE))
        os.makedirs(folder, exist_ok=True)
        clamp_currencies()
        secret = SAVE_META["secret"]
        envelope = _wrap_envelope(data, secret)
        temp_path = os.path.join(folder, ".tmp_cfg_swap.dat")
        with open(temp_path, "w") as file:
            json.dump(envelope, file, indent=2)
            file.flush()
            os.fsync(file.fileno())
        with open(temp_path, "r") as file:
            json.load(file)
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
        os.rename(temp_path, SAVE_FILE)
        b_folder = os.path.dirname(os.path.abspath(BACKUP_FILE))
        os.makedirs(b_folder, exist_ok=True)
        b_temp = os.path.join(b_folder, f".tmp_{secrets.token_hex(4)}.bin")
        with open(b_temp, "w") as bfile:
            json.dump(envelope, bfile, separators=(",", ":"))
            bfile.flush()
            os.fsync(bfile.fileno())
        if os.path.exists(BACKUP_FILE):
            os.remove(BACKUP_FILE)
        os.rename(b_temp, BACKUP_FILE)
        _save_meta(SAVE_META)
        _LAST_VERIFIED_SNAPSHOT = _extract_protected(envelope["data"])
        return True
    except Exception as error:
        print("SAVE ERROR:", repr(error))
        return False
if HACK_DETECTED_ON_LOAD:
    save_data()
SPECIAL_SKINS = [
    {"id": "cyber_stripes", "name": "Cyber Stripes", "color": (30, 235, 255), "accent": (255, 45, 180), "pattern": "stripes"},
    {"id": "hazard_chevron", "name": "Hazard Chevrons", "color": (255, 185, 40), "accent": (20, 20, 28), "pattern": "hazard"},
    {"id": "grid_matrix", "name": "Grid Matrix", "color": (40, 255, 140), "accent": (12, 24, 48), "pattern": "grid"},
    {"id": "solar_flare_livery", "name": "Solar Livery", "color": (255, 85, 35), "accent": (255, 240, 120), "pattern": "flame"},
    {"id": "eclipse_phantom", "name": "Eclipse Livery", "color": (150, 50, 255), "accent": (0, 255, 230), "pattern": "visor"},
]
SPECIAL_TRAILS = [
    {"id": "twin_helix", "name": "Twin Helix", "color": (30, 235, 255), "accent": (255, 45, 180), "style": "helix"},
    {"id": "ember_sparks", "name": "Ember Sparks", "color": (255, 120, 25), "accent": (255, 230, 70), "style": "sparks"},
    {"id": "prism_wake", "name": "Prism Wake", "color": (170, 60, 255), "accent": (60, 255, 180), "style": "wake"},
]
pending_levelup_popup = None
SKINS = [
    {"name": "Yellow", "color": YELLOW, "price": 0},
    {"name": "Red", "color": RED, "price": 10},
    {"name": "Blue", "color": BLUE, "price": 20},
    {"name": "Green", "color": GREEN, "price": 25},
    {"name": "Pink", "color": PINK, "price": 35},
    {"name": "White", "color": WHITE, "price": 50},
    {"name": "Orange", "color": (255, 130, 25), "price": 65},
    {"name": "Purple", "color": (160, 70, 255), "price": 80},
    {"name": "Cyan", "color": (0, 230, 255), "price": 100},
    {"name": "Black", "color": (35, 35, 45), "price": 125},
    {"name": "Gold", "color": (255, 200, 30), "price": 150},
    {"name": "Silver", "color": (190, 200, 215), "price": 175},
    {"name": "Crimson", "color": (190, 20, 55), "price": 200},
    {"name": "Neon Lime", "color": (120, 255, 30), "price": 220},
    {"name": "Electric Violet", "color": (140, 20, 255), "price": 240},
    {"name": "Sunset Coral", "color": (255, 110, 90), "price": 260},
    {"name": "Arctic Mint", "color": (100, 255, 220), "price": 280},
    {"name": "Cobalt", "color": (20, 90, 220), "price": 300},
    {"name": "Magenta", "color": (255, 0, 180), "price": 320},
    {"name": "Rose Gold", "color": (230, 150, 145), "price": 340},
    {"name": "Amber", "color": (255, 170, 0), "price": 360},
    {"name": "Emerald", "color": (0, 200, 110), "price": 380},
    {"name": "Sapphire", "color": (25, 85, 210), "price": 400},
    {"name": "Ruby", "color": (215, 20, 65), "price": 420},
    {"name": "Obsidian", "color": (20, 20, 30), "price": 440},
    {"name": "Pearl", "color": (240, 238, 255), "price": 460},
    {"name": "Bronze", "color": (195, 125, 65), "price": 480},
    {"name": "Copper", "color": (215, 115, 55), "price": 500},
    {"name": "Titanium", "color": (145, 155, 170), "price": 520},
    {"name": "Laser Blue", "color": (0, 185, 255), "price": 540},
    {"name": "Acid Green", "color": (165, 255, 0), "price": 560},
    {"name": "Plasma Pink", "color": (255, 65, 210), "price": 580},
    {"name": "Deep Teal", "color": (0, 145, 145), "price": 600},
    {"name": "Indigo", "color": (75, 45, 185), "price": 620},
    {"name": "Sky Pulse", "color": (95, 210, 255), "price": 640},
    {"name": "Lava", "color": (255, 75, 15), "price": 660},
    {"name": "Toxic", "color": (100, 255, 50), "price": 680},
    {"name": "Royal Purple", "color": (115, 25, 195), "price": 700},
    {"name": "Glacier", "color": (180, 235, 255), "price": 720},
    {"name": "Hot Peach", "color": (255, 145, 115), "price": 740},
    {"name": "Chartreuse", "color": (205, 255, 45), "price": 760},
    {"name": "Midnight Blue", "color": (25, 35, 95), "price": 780},
    {"name": "Chrome", "color": (215, 225, 235), "price": 850},
]
CARS = [
    {"name": "Hatchback", "speed": 1.0, "lives": 3, "handling": 1.0, "price": 0},
    {"name": "Sports Car", "speed": 1.25, "lives": 3, "handling": 0.85, "price": 250},
    {"name": "Muscle Car", "speed": 1.15, "lives": 4, "handling": 0.7, "price": 400},
    {"name": "Supercar", "speed": 1.5, "lives": 2, "handling": 1.0, "price": 700},
    {"name": "Off-roader", "speed": 0.9, "lives": 5, "handling": 0.8, "price": 550},
    {"name": "Neon Phantom", "speed": 1.9, "lives": 4, "handling": 1.5, "price": 0, "gem_price": 300},
    {"name": "Audi", "speed": 2.0, "lives": 3, "handling": 1.7, "price": 999},
    {"name": "Street Coupe", "speed": 1.15, "lives": 3, "handling": 1.05, "price": 300},
    {"name": "Drift King", "speed": 1.35, "lives": 3, "handling": 1.35, "price": 450},
    {"name": "Night Fury", "speed": 1.45, "lives": 3, "handling": 1.25, "price": 600},
    {"name": "Turbo GT", "speed": 1.55, "lives": 3, "handling": 1.2, "price": 750},
    {"name": "Cyber Sedan", "speed": 1.3, "lives": 4, "handling": 1.1, "price": 650},
    {"name": "Viper X", "speed": 1.7, "lives": 3, "handling": 1.4, "price": 900},
    {"name": "Apex Racer", "speed": 1.75, "lives": 3, "handling": 1.5, "price": 1100},
    {"name": "Storm Runner", "speed": 1.6, "lives": 4, "handling": 1.3, "price": 950},
    {"name": "Pulse RS", "speed": 1.65, "lives": 3, "handling": 1.45, "price": 1050},
    {"name": "Volt S", "speed": 1.5, "lives": 4, "handling": 1.35, "price": 850},
    {"name": "Phantom Z", "speed": 1.85, "lives": 3, "handling": 1.55, "price": 1300},
    {"name": "Nova GT", "speed": 1.8, "lives": 4, "handling": 1.4, "price": 1250},
    {"name": "Eclipse R", "speed": 1.9, "lives": 3, "handling": 1.6, "price": 1450},
    {"name": "Titan 4x4", "speed": 1.2, "lives": 5, "handling": 0.95, "price": 800},
    {"name": "Armored SUV", "speed": 1.1, "lives": 5, "handling": 0.9, "price": 700},
    {"name": "Shadow V8", "speed": 1.95, "lives": 3, "handling": 1.55, "price": 1600},
    {"name": "Neon Viper", "speed": 2.05, "lives": 4, "handling": 1.65, "price": 0, "gem_price": 120},
    {"name": "Hyperion", "speed": 2.15, "lives": 4, "handling": 1.7, "price": 0, "gem_price": 180},
    {"name": "Solaris", "speed": 2.2, "lives": 3, "handling": 1.8, "price": 0, "gem_price": 220},
    {"name": "Kronos", "speed": 2.25, "lives": 4, "handling": 1.75, "price": 0, "gem_price": 260},
    {"name": "Aether", "speed": 2.3, "lives": 4, "handling": 1.85, "price": 0, "gem_price": 320},
    {"name": "Omega GT", "speed": 2.35, "lives": 5, "handling": 1.8, "price": 0, "gem_price": 380},
    {"name": "Valkyrie", "speed": 2.4, "lives": 4, "handling": 1.9, "price": 0, "gem_price": 420},
    {"name": "Zenith X", "speed": 2.45, "lives": 4, "handling": 1.95, "price": 0, "gem_price": 480},
    {"name": "Quantum R", "speed": 2.5, "lives": 5, "handling": 2.0, "price": 0, "gem_price": 550},
]
TRAILS = [
    {"name": "None", "color": None, "price": 0},
    {"name": "Neon Pink", "color": PINK, "price": 100},
    {"name": "Electric Blue", "color": CYAN, "price": 150},
    {"name": "Lime", "color": GREEN, "price": 200},
    {"name": "Fire", "color": (255, 100, 20), "price": 250},
    {"name": "Purple Plasma", "color": (170, 50, 255), "price": 300},
    {"name": "Ice", "color": (150, 240, 255), "price": 350},
    {"name": "Golden Glow", "color": (255, 210, 40), "price": 400},
    {"name": "Solar Flare", "color": (150, 90, 120), "price": 420},
    {"name": "Emerald Mist", "color": (133, 227, 57), "price": 435},
    {"name": "Ruby Spark", "color": (206, 108, 250), "price": 450},
    {"name": "Sapphire Wave", "color": (23, 245, 187), "price": 465},
    {"name": "Toxic Haze", "color": (186, 126, 124), "price": 480},
    {"name": "Sunset Ribbon", "color": (169, 7, 61), "price": 495},
    {"name": "Frostbite", "color": (242, 144, 254), "price": 510},
    {"name": "Magma Stream", "color": (59, 25, 191), "price": 525},
    {"name": "Electric Lime", "color": (132, 162, 128), "price": 540},
    {"name": "Violet Surge", "color": (205, 43, 65), "price": 555},
    {"name": "Rose Beam", "color": (22, 180, 2), "price": 570},
    {"name": "Amber Drift", "color": (95, 61, 195), "price": 585},
    {"name": "Cobalt Streak", "color": (168, 198, 132), "price": 600},
    {"name": "Obsidian Smoke", "color": (241, 79, 69), "price": 615},
    {"name": "Pearl Glow", "color": (58, 216, 6), "price": 630},
    {"name": "Acid Burn", "color": (131, 97, 199), "price": 645},
    {"name": "Neon Teal", "color": (204, 234, 136), "price": 660},
    {"name": "Deep Indigo", "color": (111, 115, 73), "price": 675},
    {"name": "Sky Trail", "color": (94, 252, 10), "price": 690},
    {"name": "Crimson Dash", "color": (167, 133, 203), "price": 705},
    {"name": "Hot Coral", "color": (240, 14, 140), "price": 720},
    {"name": "Arctic Pulse", "color": (57, 151, 77), "price": 735},
    {"name": "Cyber Gold", "color": (220, 32, 14), "price": 750},
    {"name": "Laser Magenta", "color": (203, 169, 207), "price": 765},
    {"name": "Ghost White", "color": (110, 50, 144), "price": 780},
    {"name": "Plasma Red", "color": (93, 187, 81), "price": 795},
    {"name": "Aqua Nova", "color": (166, 68, 18), "price": 810},
    {"name": "Shadow Line", "color": (239, 205, 211), "price": 825},
    {"name": "Starlight", "color": (146, 86, 148), "price": 840},
    {"name": "Comet Tail", "color": (129, 223, 85), "price": 855},
    {"name": "Prism Flow", "color": (202, 104, 22), "price": 870},
    {"name": "Thunderbolt", "color": (19, 241, 215), "price": 885},
    {"name": "Velocity", "color": (92, 122, 152), "price": 900},
    {"name": "Hyper Pink", "color": (165, 3, 89), "price": 915},
    {"name": "Nitro Blue", "color": (238, 140, 26), "price": 930},
    {"name": "Radiant Mint", "color": (55, 21, 219), "price": 945},
    {"name": "Blaze", "color": (128, 158, 156), "price": 960},
    {"name": "Orbit", "color": (201, 39, 93), "price": 975},
    {"name": "Nebula", "color": (18, 176, 30), "price": 990},
    {"name": "Galaxy", "color": (91, 57, 223), "price": 1005},
    {"name": "Quasar", "color": (164, 194, 160), "price": 1020},
    {"name": "Supernova", "color": (237, 75, 97), "price": 1035},
    {"name": "Eclipse", "color": (54, 212, 34), "price": 1050},
    {"name": "Aurora", "color": (127, 93, 227), "price": 1065},
    {"name": "Meteor", "color": (200, 230, 164), "price": 1080},
    {"name": "Frost Flame", "color": (107, 111, 101), "price": 1095},
    {"name": "Venom", "color": (90, 248, 38), "price": 1110},
    {"name": "Phantom Mist", "color": (163, 129, 231), "price": 1125},
    {"name": "Turbo Spark", "color": (236, 10, 168), "price": 1140},
    {"name": "Pulse Wave", "color": (143, 147, 105), "price": 1155},
    {"name": "Ion Beam", "color": (216, 28, 42), "price": 1170},
    {"name": "Photon", "color": (199, 165, 235), "price": 1185},
    {"name": "Flux", "color": (16, 46, 172), "price": 1200},
    {"name": "Matrix", "color": (89, 183, 109), "price": 1215},
    {"name": "Holo Blue", "color": (162, 64, 46), "price": 1230},
    {"name": "Holo Pink", "color": (235, 201, 239), "price": 1245},
    {"name": "Vaporwave", "color": (52, 82, 176), "price": 1260},
    {"name": "Synthwave", "color": (125, 219, 113), "price": 1275},
    {"name": "Retrowave", "color": (198, 100, 50), "price": 1290},
    {"name": "Dreamwave", "color": (15, 237, 243), "price": 1305},
    {"name": "Crimson Ice", "color": (88, 118, 180), "price": 1320},
    {"name": "Gold Rush", "color": (161, 255, 117), "price": 1335},
    {"name": "Diamond Dust", "color": (234, 136, 54), "price": 1350},
    {"name": "Platinum", "color": (51, 17, 247), "price": 1365},
    {"name": "Titanium", "color": (124, 154, 184), "price": 1380},
    {"name": "Bronze Flame", "color": (197, 35, 121), "price": 1395},
    {"name": "Copper Arc", "color": (14, 172, 58), "price": 1410},
    {"name": "Silver Streak", "color": (87, 53, 251), "price": 1425},
    {"name": "Nightfall", "color": (160, 190, 188), "price": 1440},
    {"name": "Dawnbreak", "color": (233, 71, 125), "price": 1455},
    {"name": "Dusk Glow", "color": (50, 208, 62), "price": 1470},
    {"name": "Electric Gold", "color": (123, 89, 255), "price": 1485},
    {"name": "Neon Crimson", "color": (196, 226, 192), "price": 1500},
    {"name": "Volt Green", "color": (103, 107, 129), "price": 1515},
    {"name": "Storm Cloud", "color": (86, 244, 66), "price": 1530},
    {"name": "Tidal Wave", "color": (159, 125, 3), "price": 1545},
    {"name": "Wildfire", "color": (232, 6, 196), "price": 1560},
    {"name": "Zenith", "color": (139, 143, 133), "price": 1575},
    {"name": "Infinity", "color": (212, 24, 70), "price": 1590},
    {"name": "Quantum Drift", "color": (195, 161, 7), "price": 1605},
]
for _s in SKINS:
    if _s.get("price", 0) > 0:
        _s["price"] = int(_s["price"] * 1.75)
for _c in CARS:
    if _c.get("price", 0) > 0:
        _c["price"] = int(_c["price"] * 1.75)
    if _c.get("gem_price", 0) > 0:
        _c["gem_price"] = int(_c["gem_price"] * 1.5)
for _t in TRAILS:
    if _t.get("price", 0) > 0:
        _t["price"] = int(_t["price"] * 1.75)
MAP_THEMES = {
    "neon": {
        "name": "Neon Strip",
        "sky_top": (8, 5, 24),
        "sky_mid": (28, 12, 58),
        "sky_bot": (14, 10, 32),
        "road": (20, 17, 38),
        "curb_l": (255, 45, 180),
        "curb_r": (30, 235, 255),
        "hazard": "traffic",
    },
    "electric": {
        "name": "Volt Grid",
        "sky_top": (4, 16, 36),
        "sky_mid": (10, 46, 92),
        "sky_bot": (6, 22, 48),
        "road": (14, 28, 48),
        "curb_l": (255, 230, 50),
        "curb_r": (40, 245, 255),
        "hazard": "lightning",
    },
    "inferno": {
        "name": "Magma Foundry",
        "sky_top": (26, 6, 8),
        "sky_mid": (78, 18, 12),
        "sky_bot": (32, 10, 10),
        "road": (36, 18, 18),
        "curb_l": (255, 95, 20),
        "curb_r": (255, 210, 40),
        "hazard": "embers",
    },
    "glacier": {
        "name": "Cryo Trench",
        "sky_top": (6, 22, 42),
        "sky_mid": (14, 68, 108),
        "sky_bot": (10, 30, 52),
        "road": (18, 36, 56),
        "curb_l": (120, 245, 255),
        "curb_r": (210, 248, 255),
        "hazard": "ice",
    },
    "void": {
        "name": "Eclipse Grid",
        "sky_top": (12, 4, 24),
        "sky_mid": (46, 10, 74),
        "sky_bot": (16, 6, 30),
        "road": (24, 12, 42),
        "curb_l": (190, 60, 255),
        "curb_r": (255, 40, 150),
        "hazard": "pulse",
    },
}
JOURNAL_ENTRIES = {
    "biome_neon": {"cat": "BIOME", "title": "Neon Strip", "desc": "Normal cars and grip."},
    "biome_electric": {"cat": "BIOME", "title": "Volt Grid", "desc": "High-voltage arcs & fast surge traffic."},
    "biome_inferno": {"cat": "BIOME", "title": "Magma Foundry", "desc": "12% faster. Fire can push you."},
    "biome_glacier": {"cat": "BIOME", "title": "Cryo Trench", "desc": "Ice makes turning slippery."},
    "biome_void": {"cat": "BIOME", "title": "Eclipse Grid", "desc": "Shields end faster. More XP."},
    "obs_car": {"cat": "OBSTACLE", "title": "Interceptor Sedan", "desc": "Normal car. Costs 1 life."},
    "obs_truck": {"cat": "OBSTACLE", "title": "Heavy Hauler", "desc": "Big truck. Hard to pass."},
    "obs_block": {"cat": "OBSTACLE", "title": "Neon Barricade", "desc": "Small block. Fast."},
    "obs_magma_rig": {"cat": "BIOME HAZARD", "title": "Slag Crusher", "desc": "Fire truck. Hurts you."},
    "obs_cryo_drifter": {"cat": "BIOME HAZARD", "title": "Cryo Phantom", "desc": "Ice car. Fast on ice."},
    "obs_void_stalker": {"cat": "BIOME HAZARD", "title": "Void Stalker", "desc": "Fast void car."},
    "obs_volt_interceptor": {"cat": "BIOME HAZARD", "title": "Volt Interceptor", "desc": "Overcharged electric cruiser."},
    "obs_ambulance": {"cat": "VEHICLE", "title": "Emergency Ambulance", "desc": "Fast ambulance. Stay away."},
    "obs_cyclist": {"cat": "ROAD USER", "title": "Neon Cyclist", "desc": "Fast bike. Watch out."},
}
journal_scroll = 0
JOURNAL_ENTRY_REWARDS = {
    "biome_neon": {"CREDITS": 120, "DIAMONDS": 2, "xp": 25},
    "biome_electric": {"CREDITS": 150, "DIAMONDS": 3, "xp": 30},
    "biome_inferno": {"CREDITS": 180, "DIAMONDS": 3, "xp": 35},
    "biome_glacier": {"CREDITS": 220, "DIAMONDS": 4, "xp": 45},
    "biome_void": {"CREDITS": 300, "DIAMONDS": 5, "xp": 60},
    "obs_car": {"CREDITS": 90, "DIAMONDS": 1, "xp": 15},
    "obs_truck": {"CREDITS": 110, "DIAMONDS": 2, "xp": 20},
    "obs_block": {"CREDITS": 100, "DIAMONDS": 1, "xp": 15},
    "obs_magma_rig": {"CREDITS": 160, "DIAMONDS": 3, "xp": 30},
    "obs_cryo_drifter": {"CREDITS": 180, "DIAMONDS": 3, "xp": 35},
    "obs_void_stalker": {"CREDITS": 220, "DIAMONDS": 4, "xp": 45},
    "obs_volt_interceptor": {"CREDITS": 200, "DIAMONDS": 3, "xp": 40},
    "obs_ambulance": {"CREDITS": 150, "DIAMONDS": 2, "xp": 25},
}
JOURNAL_FULL_SET_REWARD = {"CREDITS": 1500, "DIAMONDS": 35, "boosters": 3, "shields": 3}
_STAGE_BIOMES = ["neon", "electric", "inferno", "glacier", "void"]
def _build_campaign_levels():
    base_targets = [
        75, 130, 210, 310, 440, 620, 850, 1100, 1350, 1600,
        1900, 2250, 2600, 3000, 3450, 3950, 4500, 5100, 5800, 6600,
        7585, 8640, 9765, 10960, 12225, 13560, 14965, 16440, 17985, 19600,
        21285, 23040, 24865, 26760, 28725, 30760, 32865, 35040, 37285, 39600,
        41985, 44440, 46965, 49560, 52225, 54960, 57765, 60640, 63585, 66600,
    ]
    base_rewards = [
        35, 70, 115, 170, 260, 420, 750, 1200, 1500, 1800,
        2150, 2500, 2900, 3350, 3850, 4400, 5000, 5700, 6500, 7500,
        8600, 9700, 10800, 11900, 13000, 14100, 15200, 16300, 17400, 18500,
        19600, 20700, 21800, 22900, 24000, 25100, 26200, 27300, 28400, 29500,
        30600, 31700, 32800, 33900, 35000, 36100, 37200, 38300, 39400, 50000,
    ]
    levels = []
    for idx in range(50):
        stage_i = idx // 10
        local_i = idx % 10
        biome_key = _STAGE_BIOMES[min(stage_i, len(_STAGE_BIOMES) - 1)]
        biome_name = MAP_THEMES[biome_key]["name"]
        if idx == 49:
            name = f"{biome_name} Finale (FINAL BOSS)"
            target = 999999999
        elif local_i == 9:
            name = f"{biome_name} Boss"
            target = 999999999
        else:
            name = f"{biome_name} {local_i + 1}"
            target = max(20, int(base_targets[idx] * 0.25 * 0.75))
        levels.append({
            "name": name,
            "target": target,
            "reward": base_rewards[idx],
            "map": biome_key,
            "stage": stage_i,
        })
    return levels
LEVELS = _build_campaign_levels()
UPGRADE_NAMES = [
    ("engine", "Engine", "Go faster", "CREDITS"),
    ("handling", "Steering", "Turn faster", "CREDITS"),
    ("armor", "Armor", "Take less damage", "CREDITS"),
    ("extra_life", "Extra Life", "Start with more lives", "CREDITS"),
    ("coin_bonus", "More Coins", "Get more coins", "CREDITS"),
    ("magnet", "Magnet", "Pull coins from far away", "CREDITS"),
    ("nitro_cap", "Longer Nitro", "Nitro lasts longer", "CREDITS"),
    ("shield_cap", "Longer Shield", "Shield lasts longer", "CREDITS"),
    ("gem_luck", "Gem Luck", "Find more gems", "DIAMONDS"),
    ("xp_surge", "More XP", "Get more XP", "DIAMONDS"),
    ("crit_armor", "Lucky Dodge", "Chance to block hits", "DIAMONDS"),
]
PROMO_CODES = {
    "NEONSTART": {"CREDITS": 100},
    "CITYRIDE": {"boosters": 3},
    "NIGHTDRIVE": {"CREDITS": 250},
    "LINGERDIAMONDS": {"DIAMONDS": 10},
    "FULLTANK": {"boosters": 5, "shields": 5},
    "CALCVLATOR": {"CREDITS": 67},
    "DONTTELLCHATGPT": {"CREDITS": 1000, "DIAMONDS": 190},
    "STUPIDGAME": {"CREDITS": 1},
    "PHANTOM300": {"DIAMONDS": 30},
    "NEONBOOST": {"boosters": 5},
    "HIGHWAYKING": {"CREDITS": 500},
    "GEMRUSH": {"DIAMONDS": 50},
    "ULTIMATEDRIVE": {"CREDITS": 750, "boosters": 3},
    "NIGHTRIDER": {"DIAMONDS": 25, "shields": 3},
    "LEGENDARY": {"CREDITS": 1000, "DIAMONDS": 50},
    "WELCOME2026": {"CREDITS": 150},
    "SPEEDDEMON": {"CREDITS": 300, "boosters": 2},
    "TURBOCHARGE": {"boosters": 4},
    "SHIELDUP": {"shields": 4},
    "DIAMONDDROP": {"DIAMONDS": 20},
    "LINGERPRO": {"CREDITS": 400, "DIAMONDS": 10},
    "NEONCITY": {"CREDITS": 200},
    "STREETKING": {"CREDITS": 350},
    "NIGHTRUN": {"CREDITS": 220, "shields": 2},
    "DRIFTMONSTER": {"CREDITS": 300, "DIAMONDS": 15},
    "CYBERBOOST": {"boosters": 6},
    "MEGAFUEL": {"boosters": 5, "shields": 3},
    "FASTLANE": {"CREDITS": 275},
    "NITROX": {"boosters": 3, "DIAMONDS": 10},
    "ARMORMAX": {"shields": 6},
    "GOLDENCAR": {"CREDITS": 500},
    "SILVERLINE": {"CREDITS": 250},
    "CHROMEFINISH": {"CREDITS": 320},
    "OVERDRIVE": {"CREDITS": 450, "boosters": 2},
    "HYPERLOOP": {"DIAMONDS": 35},
    "QUANTUMJUMP": {"DIAMONDS": 40, "CREDITS": 200},
    "SOLARPOWER": {"CREDITS": 300, "shields": 2},
    "STARLIGHT": {"DIAMONDS": 15},
    "GALAXYRUN": {"CREDITS": 600},
    "SUPERNOVA": {"DIAMONDS": 45, "boosters": 3},
    "AURORANIGHT": {"CREDITS": 280},
    "VELOCITY": {"boosters": 5},
    "APEXDRIVER": {"CREDITS": 420},
    "MIDNIGHT": {"CREDITS": 310, "DIAMONDS": 12},
    "SUNSETDRIVE": {"CREDITS": 240},
    "FROSTBITE": {"shields": 5},
    "VOLTSURGE": {"CREDITS": 360},
    "PLASMAFUEL": {"boosters": 4, "shields": 4},
    "TITANMODE": {"shields": 7},
    "COMETTAIL": {"CREDITS": 290},
    "ORBITAL": {"DIAMONDS": 25},
    "SYNTHWAVE": {"CREDITS": 330},
    "RETROWAVE": {"CREDITS": 260},
    "VAPORWAVE": {"DIAMONDS": 18},
    "NEONDREAMS": {"CREDITS": 550},
    "CITYLIGHTS": {"CREDITS": 190},
    "HIGHWAYSTAR": {"CREDITS": 480, "DIAMONDS": 15},
    "RACECRAFT": {"CREDITS": 370},
    "BURNTHEMAP": {"boosters": 5, "DIAMONDS": 10},
    "FULLTHROTTLE": {"CREDITS": 410, "boosters": 3},
    "ZENITHRUN": {"DIAMONDS": 30},
    "INFINITY": {"CREDITS": 800, "DIAMONDS": 25},
    "APEXLEGEND": {"CREDITS": 900, "DIAMONDS": 35},
    "FINALBUILD": {"CREDITS": 1000, "DIAMONDS": 50, "boosters": 5, "shields": 5},
    "APKREADY": {"CREDITS": 500, "DIAMONDS": 25}
}
UPGRADE_CURRENCY = {k: curr for k, _, _, curr in UPGRADE_NAMES}
def _round_nearest_ten(val):
    return max(10, int(round(val / 10.0) * 10))
def get_upgrade_price(key, current_level):
    curr = UPGRADE_CURRENCY.get(key, "CREDITS")
    lvl = max(0, int(current_level))
    if curr == "DIAMONDS":
        raw = (10 + lvl * 8) * 1.5
        return _round_nearest_ten(raw)
    if lvl >= 19:
        return _round_nearest_ten(25000 * 1.5)
    raw = (60 + lvl * 45) * 1.5
    return _round_nearest_ten(raw)
def _grant_journal_reward(entry_id):
    rew = JOURNAL_ENTRY_REWARDS.get(entry_id, {"CREDITS": 100, "DIAMONDS": 2, "xp": 20})
    cr = int(rew.get("CREDITS", 0))
    gems = int(rew.get("DIAMONDS", 0))
    xp_amt = int(rew.get("xp", 0))
    data["CREDITS"] = min(MAX_CURRENCY, int(data.get("CREDITS", 0)) + cr)
    data["DIAMONDS"] = min(MAX_CURRENCY, int(data.get("DIAMONDS", 0)) + gems)
    stats = data.setdefault("stats", {})
    stats["total_coins_collected"] = stats.get("total_coins_collected", 0) + cr
    stats["total_diamonds_collected"] = stats.get("total_diamonds_collected", 0) + gems
    if xp_amt > 0:
        add_xp(xp_amt)
    return cr, gems
def _check_full_journal_reward():
    unlocked = set(data.get("journal_unlocked", []))
    if len(unlocked) >= len(JOURNAL_ENTRIES) and not data.get("journal_reward_claimed", False):
        data["journal_reward_claimed"] = True
        data["CREDITS"] = min(MAX_CURRENCY, int(data.get("CREDITS", 0)) + JOURNAL_FULL_SET_REWARD["CREDITS"])
        data["DIAMONDS"] = min(MAX_CURRENCY, int(data.get("DIAMONDS", 0)) + JOURNAL_FULL_SET_REWARD["DIAMONDS"])
        data["boosters"] = int(data.get("boosters", 0)) + JOURNAL_FULL_SET_REWARD["boosters"]
        data["shields"] = int(data.get("shields", 0)) + JOURNAL_FULL_SET_REWARD["shields"]
        return True
    return False
def unlock_journal_entry(entry_id):
    if entry_id not in JOURNAL_ENTRIES:
        return False
    unlocked = data.setdefault("journal_unlocked", [])
    if entry_id in unlocked:
        return False
    unlocked.append(entry_id)
    cr, gems = _grant_journal_reward(entry_id)
    full_bonus = _check_full_journal_reward()
    save_data()
    if full_bonus:
        show_message(f"JOURNAL COMPLETE! +{JOURNAL_FULL_SET_REWARD['DIAMONDS']} GEMS & +{JOURNAL_FULL_SET_REWARD['CREDITS']} CR!")
    else:
        show_message(f"JOURNAL +{JOURNAL_ENTRIES[entry_id]['title']}: +{cr} CR, +{gems} GEMS!")
    play_sound("level", cooldown=0.4)
    return True
def xp_required(level):
    return 100 + (level - 1) * 50
def _grant_levelup_rewards(old_lv, new_lv):
    credits_rew = 0
    gems_rew = 0
    boosters_rew = 0
    shields_rew = 0
    medkits_rew = 0
    unlocked_skin = None
    unlocked_trail = None
    owned_skins = data.setdefault("owned_special_skins", [])
    owned_trails = data.setdefault("owned_special_trails", [])
    for lv in range(old_lv + 1, new_lv + 1):
        credits_rew += 120 + lv * 25
        gems_rew += 1 + (lv // 10)
        boosters_rew += 1
        shields_rew += 1
        medkits_rew += 1
        if lv % 5 == 0:
            credits_rew += 250 + lv * 40
            gems_rew += 3
        if lv % 10 == 0:
            avail_skins = [i for i in range(len(SPECIAL_SKINS)) if i not in owned_skins]
            if avail_skins:
                pick_s = avail_skins[0]
                owned_skins.append(pick_s)
                data["special_skin"] = pick_s
                unlocked_skin = SPECIAL_SKINS[pick_s]["name"]
            else:
                avail_trails = [i for i in range(len(SPECIAL_TRAILS)) if i not in owned_trails]
                if avail_trails:
                    pick_t = avail_trails[0]
                    owned_trails.append(pick_t)
                    data["special_trail"] = pick_t
                    unlocked_trail = SPECIAL_TRAILS[pick_t]["name"]
    data["CREDITS"] = min(MAX_CURRENCY, int(data.get("CREDITS", 0)) + credits_rew)
    data["DIAMONDS"] = min(MAX_CURRENCY, int(data.get("DIAMONDS", 0)) + gems_rew)
    data["boosters"] = int(data.get("boosters", 0)) + boosters_rew
    data["shields"] = int(data.get("shields", 0)) + shields_rew
    data["medkits"] = int(data.get("medkits", 0)) + medkits_rew
    return {
        "old_level": old_lv,
        "new_level": new_lv,
        "credits": credits_rew,
        "gems": gems_rew,
        "boosters": boosters_rew,
        "shields": shields_rew,
        "medkits": medkits_rew,
        "special_skin": unlocked_skin,
        "special_trail": unlocked_trail,
    }
def add_xp(amount):
    global pending_levelup_popup
    if amount <= 0:
        return
    if data["player_level"] >= 1000:
        data["player_level"] = 1000
        data["xp"] = 0
        save_data()
        return
    start_lv = int(data["player_level"])
    data["xp"] += int(amount)
    leveled_up = False
    while data["player_level"] < 1000 and data["xp"] >= xp_required(data["player_level"]):
        data["xp"] -= xp_required(data["player_level"])
        data["player_level"] += 1
        leveled_up = True
    if data["player_level"] >= 1000:
        data["player_level"] = 1000
        data["xp"] = 0
    if leveled_up:
        new_lv = int(data["player_level"])
        rew = _grant_levelup_rewards(start_lv, new_lv)
        if pending_levelup_popup is None:
            pending_levelup_popup = rew
        else:
            pending_levelup_popup["new_level"] = new_lv
            pending_levelup_popup["credits"] += rew["credits"]
            pending_levelup_popup["gems"] += rew["gems"]
            pending_levelup_popup["boosters"] += rew["boosters"]
            pending_levelup_popup["shields"] += rew["shields"]
            pending_levelup_popup["medkits"] += rew["medkits"]
            if rew["special_skin"]:
                pending_levelup_popup["special_skin"] = rew["special_skin"]
            if rew["special_trail"]:
                pending_levelup_popup["special_trail"] = rew["special_trail"]
        if scene != "game":
            rank_name = get_rank_title(new_lv)
            show_message(f"LV {start_lv} -> {new_lv} ({rank_name})")
        play_sound("level", cooldown=0.15)
    if data.get("auto_save", True):
        save_data()
def redeem_code(code):
    code = code.strip().upper()
    if not code:
        return "ENTER A CODE"
    if code in data["used_codes"]:
        return "ALREADY USED"
    if code not in PROMO_CODES:
        return "INVALID CODE"
    reward = PROMO_CODES[code]
    for key, amount in reward.items():
        data[key] = data.get(key, 0) + amount
        if key == "CREDITS":
            data.setdefault("stats", {})["total_coins_collected"] = data.get("stats", {}).get("total_coins_collected", 0) + amount
        elif key == "DIAMONDS":
            data.setdefault("stats", {})["total_diamonds_collected"] = data.get("stats", {}).get("total_diamonds_collected", 0) + amount
    data.setdefault("stats", {})["total_codes_redeemed"] = data.get("stats", {}).get("total_codes_redeemed", 0) + 1
    add_xp(10)
    data["used_codes"].append(code)
    save_data()
    return "CODE REDEEMED!"
def get_font(size, bold=True):
    return pygame.font.SysFont("arial", max(12, int(size)), bold)
FONT_CACHE = {}
TEXT_SURF_CACHE = {}
def get_rank_title(level):
    if level >= 900:
        return "APEX LEGEND"
    if level >= 700:
        return "MYTHIC"
    if level >= 500:
        return "NEON SOVEREIGN"
    if level >= 350:
        return "DIAMOND"
    if level >= 200:
        return "PLATINUM"
    if level >= 100:
        return "GOLD"
    if level >= 40:
        return "SILVER"
    if level >= 15:
        return "BRONZE"
    return "ROOKIE"
def draw_text(txt, x, y, size=24, color=WHITE, center=True):
    size = int(size)
    s_txt = str(txt)
    if size not in FONT_CACHE:
        FONT_CACHE[size] = get_font(size)
    cache_key = (size, s_txt, color)
    image = TEXT_SURF_CACHE.get(cache_key)
    if image is None:
        if len(TEXT_SURF_CACHE) > 600:
            TEXT_SURF_CACHE.clear()
        image = FONT_CACHE[size].render(s_txt, True, color)
        TEXT_SURF_CACHE[cache_key] = image
    rect = image.get_rect()
    if center:
        rect.center = (int(x), int(y))
    else:
        rect.topleft = (int(x), int(y))
    screen.blit(image, rect)
AUDIO_READY = False
sounds = {}
scene_loops = {}
active_loop_key = None
music_channel = None
amb_channel = None
_SFX_COOLDOWN = {}
def _synth_samples(fn, duration, sample_rate=22050, volume=0.25, fade_loop=False):
    count = max(1, int(sample_rate * duration))
    out = bytearray()
    for i in range(count):
        t = i / sample_rate
        prog = i / count
        if fade_loop:
            edge = min(i, count - 1 - i)
            env = min(1.0, edge / max(1.0, sample_rate * 0.04))
        else:
            env = min(1.0, i / 120.0, (count - i) / max(1.0, count * 0.35))
        val = max(-1.0, min(1.0, fn(t, prog) * env * volume))
        out.extend(struct.pack("<h", int(val * 32767)))
    return pygame.mixer.Sound(buffer=bytes(out))
def _build_sfx_bank():
    bank = {}
    rng = random.Random(42)
    bank["coin"] = _synth_samples(lambda t, p: 0.65 * math.sin(2 * math.pi * (920 if p < 0.45 else 1380) * t) + 0.35 * math.sin(2 * math.pi * (1840 if p < 0.45 else 2760) * t) * (1.0 - p), 0.15, volume=0.24)
    bank["gem"] = _synth_samples(lambda t, p: 0.5 * math.sin(2 * math.pi * (1200 + 900 * p) * t) + 0.5 * math.sin(2 * math.pi * (2400 + 1200 * p) * t) * (1.0 - 0.5 * p), 0.24, volume=0.25)
    bank["heal"] = _synth_samples(lambda t, p: math.sin(2 * math.pi * (440 + 330 * p) * t) * (0.7 + 0.3 * math.sin(2 * math.pi * 12 * t)), 0.22, volume=0.22)
    noise_boost = [rng.uniform(-1.0, 1.0) for _ in range(int(11025 * 0.38))]
    bank["boost"] = _synth_samples(lambda t, p: 0.55 * math.sin(2 * math.pi * (160 + 620 * (p ** 0.7)) * t) + 0.45 * noise_boost[min(len(noise_boost) - 1, int(t * 11025))] * (1.0 - 0.6 * p), 0.38, volume=0.24)
    bank["shield"] = _synth_samples(lambda t, p: 0.6 * math.sin(2 * math.pi * (320 + 80 * math.sin(2 * math.pi * 18 * t)) * t) + 0.4 * math.sin(2 * math.pi * 640 * t) * (1.0 - p), 0.30, volume=0.20)
    noise_hit = [rng.uniform(-1.0, 1.0) for _ in range(int(11025 * 0.22))]
    bank["hit"] = _synth_samples(lambda t, p: 0.65 * math.sin(2 * math.pi * (150 * math.exp(-5.0 * p)) * t) + 0.55 * noise_hit[min(len(noise_hit) - 1, int(t * 11025))] * (1.0 - p), 0.22, volume=0.30)
    bank["pass"] = _synth_samples(lambda t, p: math.sin(2 * math.pi * (520 + 260 * p) * t) * (1.0 - 0.7 * p), 0.065, volume=0.11)
    bank["button"] = _synth_samples(lambda t, p: math.sin(2 * math.pi * (760 - 220 * p) * t), 0.05, volume=0.14)
    bank["level"] = _synth_samples(lambda t, p: math.sin(2 * math.pi * (523.25 if p < 0.33 else (659.25 if p < 0.66 else 783.99)) * t), 0.44, volume=0.24)
    bank["garage_enter"] = _synth_samples(lambda t, p: 0.6 * math.sin(2 * math.pi * (190 + 140 * p) * t) + 0.4 * math.sin(2 * math.pi * (380 + 210 * p) * t), 0.18, volume=0.18)
    bank["shop_enter"] = _synth_samples(lambda t, p: math.sin(2 * math.pi * (660 if p < 0.5 else 990) * t), 0.14, volume=0.18)
    bank["biome_enter"] = _synth_samples(lambda t, p: 0.5 * math.sin(2 * math.pi * (240 + 480 * (p ** 1.4)) * t) + 0.5 * math.sin(2 * math.pi * 120 * t) * (1.0 - p), 0.26, volume=0.20)
    return bank
def _render_pattern_loop(notes_hz, bass_hz, step_dur=0.24, sr=22050, gain=0.14, wave_mode="pad"):
    samples = bytearray()
    step_n = max(1, int(sr * step_dur))
    ph_b = ph_n1 = ph_n2 = ph_sub = lp_l = lp_r = 0.0
    for idx in range(max(1, len(notes_hz))):
        n_f = notes_hz[idx]
        b_f = bass_hz[idx % len(bass_hz)]
        detune = 1.0045 if wave_mode in ("arp", "drift") else 1.0025
        for i in range(step_n):
            t_step = i / max(1, step_n - 1)
            env = min(1.0, t_step * 14.0) * math.exp(-2.2 * (t_step ** 1.25))
            ph_b = (ph_b + b_f / sr) % 1.0
            ph_sub = (ph_sub + (b_f * 0.5) / sr) % 1.0
            ph_n1 = (ph_n1 + n_f / sr) % 1.0
            ph_n2 = (ph_n2 + (n_f * detune) / sr) % 1.0
            bass_sig = 0.65 * math.sin(2.0 * math.pi * ph_b) + 0.35 * math.sin(2.0 * math.pi * ph_sub)
            if wave_mode == "glass":
                lead_l = 0.7 * math.sin(2.0 * math.pi * ph_n1) + 0.3 * math.sin(2.0 * math.pi * ph_n2 * 2.0)
                lead_r = 0.7 * math.sin(2.0 * math.pi * ph_n2) + 0.3 * math.sin(2.0 * math.pi * ph_n1 * 2.0)
            elif wave_mode == "pulse":
                tri1 = 2.0 * abs(2.0 * ph_n1 - 1.0) - 1.0
                tri2 = 2.0 * abs(2.0 * ph_n2 - 1.0) - 1.0
                lead_l = 0.55 * math.sin(2.0 * math.pi * ph_n1) + 0.45 * tri1
                lead_r = 0.55 * math.sin(2.0 * math.pi * ph_n2) + 0.45 * tri2
            else:
                lead_l = 0.65 * math.sin(2.0 * math.pi * ph_n1) + 0.35 * math.sin(2.0 * math.pi * ph_n2)
                lead_r = 0.65 * math.sin(2.0 * math.pi * ph_n2) + 0.35 * math.sin(2.0 * math.pi * ph_n1)
            raw_l = 0.45 * bass_sig + 0.55 * lead_l * env
            raw_r = 0.45 * bass_sig + 0.55 * lead_r * env
            alpha = 0.16 if wave_mode == "pad" else (0.24 if wave_mode == "glass" else 0.20)
            lp_l += alpha * (raw_l - lp_l)
            lp_r += alpha * (raw_r - lp_r)
            samples.extend(struct.pack("<hh", int(math.tanh(lp_l * gain * 3.0) * 30000), int(math.tanh(lp_r * gain * 3.0) * 30000)))
    fade_pairs = min(int(sr * 0.04), len(samples) // 16)
    if fade_pairs > 4:
        arr = list(struct.unpack("<" + "h" * (len(samples) // 2), samples))
        for k in range(fade_pairs):
            frac = k / fade_pairs
            ti = (len(arr) - fade_pairs * 2) + k * 2
            hi = k * 2
            arr[ti] = int(arr[ti] * (1.0 - frac) + arr[hi] * frac)
            arr[ti + 1] = int(arr[ti + 1] * (1.0 - frac) + arr[hi + 1] * frac)
        samples = bytearray(struct.pack("<" + "h" * len(arr), *arr))
    return pygame.mixer.Sound(buffer=bytes(samples))
def _build_loop_bank():
    loops = {}
    loops["menu"] = _render_pattern_loop([293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 329.63, 293.66, 261.63, 329.63, 392.00, 493.88, 392.00, 329.63, 293.66, 261.63], [73.42, 65.41], step_dur=0.23, gain=0.15, wave_mode="arp")
    loops["garage"] = _render_pattern_loop([220.00, 261.63, 329.63, 392.00, 329.63, 261.63, 246.94, 220.00, 196.00, 246.94, 293.66, 392.00, 329.63, 293.66, 246.94, 196.00], [55.00, 49.00], step_dur=0.26, gain=0.14, wave_mode="pad")
    loops["shop"] = _render_pattern_loop([523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.00, 698.46, 493.88, 659.25, 783.99, 587.33, 523.25, 659.25, 587.33, 523.25], [130.81, 146.83, 123.47, 130.81], step_dur=0.25, gain=0.12, wave_mode="glass")
    loops["ui"] = _render_pattern_loop([392.00, 440.00, 523.25, 440.00, 392.00, 329.63, 392.00, 440.00], [98.00, 82.41], step_dur=0.28, gain=0.12, wave_mode="pad")
    loops["biome_neon"] = _render_pattern_loop([329.63, 392.00, 493.88, 587.33, 493.88, 392.00, 440.00, 523.25, 329.63, 392.00, 493.88, 659.25, 587.33, 493.88, 440.00, 392.00], [82.41, 73.42, 65.41, 73.42], step_dur=0.20, gain=0.16, wave_mode="pulse")
    loops["biome_inferno"] = _render_pattern_loop([220.00, 261.63, 293.66, 329.63, 293.66, 261.63, 220.00, 196.00, 220.00, 293.66, 349.23, 329.63, 293.66, 246.94, 220.00, 185.00], [55.00, 55.00, 65.41, 49.00], step_dur=0.19, gain=0.17, wave_mode="pulse")
    loops["biome_glacier"] = _render_pattern_loop([587.33, 659.25, 783.99, 987.77, 783.99, 659.25, 587.33, 523.25, 493.88, 587.33, 783.99, 880.00, 783.99, 659.25, 587.33, 493.88], [146.83, 123.47], step_dur=0.24, gain=0.13, wave_mode="glass")
    loops["biome_void"] = _render_pattern_loop([246.94, 293.66, 369.99, 440.00, 369.99, 293.66, 246.94, 220.00, 233.08, 293.66, 349.23, 415.30, 349.23, 293.66, 233.08, 196.00], [61.74, 58.27], step_dur=0.27, gain=0.15, wave_mode="drift")
    loops["biome_electric"] = _render_pattern_loop([440.00, 587.33, 659.25, 880.00, 659.25, 587.33, 783.99, 880.00, 440.00, 523.25, 659.25, 987.77, 783.99, 659.25, 523.25, 440.00], [110.00, 98.00, 82.41, 110.00], step_dur=0.18, gain=0.16, wave_mode="arp")
    loops["pause"] = _render_pattern_loop([329.63, 293.66, 261.63, 293.66, 329.63, 392.00, 329.63, 261.63], [65.41, 73.42], step_dur=0.32, gain=0.12, wave_mode="pad")
    return loops
def setup_audio():
    global AUDIO_READY, sounds, scene_loops, music_channel, amb_channel
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=1024)
        pygame.mixer.set_num_channels(8)
        sounds = _build_sfx_bank()
        scene_loops = _build_loop_bank()
        music_channel = pygame.mixer.Channel(0)
        amb_channel = pygame.mixer.Channel(1)
        AUDIO_READY = True
    except Exception as error:
        print("AUDIO DISABLED:", error)
        AUDIO_READY = False
def play_sound(name, cooldown=0.05):
    if not AUDIO_READY or not data.get("sfx", True):
        return
    now = time.time()
    if now - _SFX_COOLDOWN.get(name, 0.0) < cooldown:
        return
    _SFX_COOLDOWN[name] = now
    sound = sounds.get(name)
    if not sound:
        return
    try:
        for ch_id in range(2, pygame.mixer.get_num_channels()):
            ch = pygame.mixer.Channel(ch_id)
            if not ch.get_busy():
                ch.set_volume(max(0.0, min(1.0, float(data.get("sfx_vol", 0.7)))))
                ch.play(sound)
                return
        ch2 = pygame.mixer.Channel(2)
        ch2.set_volume(max(0.0, min(1.0, float(data.get("sfx_vol", 0.7)))))
        ch2.play(sound)
    except Exception:
        pass
def _current_biome_key():
    if scene == "game":
        if G.get("biome"):
            return G.get("biome")
        if G.get("mode") == "campaign":
            lvl = LEVELS[max(0, min(G.get("level", 0), len(LEVELS) - 1))]
            return lvl.get("map", "neon")
    return "neon"
def _desired_music_track():
    if scene in ("garage", "limited", "colors", "trails", "upgrades"):
        return "garage"
    if scene == "shop":
        return "shop"
    if scene == "game":
        return "biome_" + _current_biome_key()
    if scene in ("pause", "results"):
        return "pause"
    if scene in ("daily", "promo", "journal", "account", "settings", "reset_confirm", "admin", "campaign"):
        return "ui"
    return "menu"
def update_audio():
    global active_loop_key
    if not AUDIO_READY:
        return
    if amb_channel and amb_channel.get_busy():
        amb_channel.stop()
    if not bool(data.get("music", True)):
        active_loop_key = None
        if music_channel:
            music_channel.stop()
        return
    desired = _desired_music_track()
    if desired not in scene_loops:
        desired = "menu"
    if desired != active_loop_key or (music_channel and not music_channel.get_busy()):
        active_loop_key = desired
        if music_channel:
            music_channel.stop()
            base_vol = 0.62 if desired.startswith("biome_") else (0.54 if desired == "menu" else 0.48)
            vol = max(0.0, min(1.0, base_vol * float(data.get("music_vol", 0.5))))
            music_channel.set_volume(vol)
            music_channel.play(scene_loops[desired], loops=-1)
def start_music():
    update_audio()
setup_audio()
buttons = []
UI_RECTS = {}
def button_hit(pos):
    for name, rect in reversed(buttons):
        if rect.collidepoint(pos):
            return name
    return None
def draw_panel(rect, fill=(16, 13, 38), border=PURPLE, width=2, radius=14):
    r = pygame.Rect(int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
    pygame.draw.rect(screen, fill, r, border_radius=radius)
    pygame.draw.rect(screen, border, r, width, border_radius=radius)
    return r
def draw_header(title):
    bar = pygame.Rect(int(W * 0.05), int(H * 0.025), int(W * 0.90), int(H * 0.145))
    draw_panel(bar, fill=(14, 10, 34), border=CYAN, width=2, radius=16)
    draw_text(title, W * 0.5, H * 0.072, 27, WHITE)
    draw_text(
        f"LV {data['player_level']}   •   {format_currency(data['CREDITS'])} CR   •   {format_currency(data['DIAMONDS'])} GEMS",
        W * 0.5, H * 0.132, 13, GOLD
    )
def add_button(name, rect, color=PURPLE, size=22):
    rect = pygame.Rect(rect)
    buttons.append((name, rect))
    draw_panel(rect, fill=(18, 14, 42), border=color, width=2, radius=12)
    pygame.draw.line(screen, color, (rect.x + 10, rect.y + 3), (rect.right - 10, rect.y + 3), 2)
    draw_text(name, rect.centerx, rect.centery, size, WHITE)
def menu_button(label, rect, color=PURPLE, size=18):
    r = pygame.Rect(int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
    UI_RECTS[label] = r
    add_button(label, rect, color, size)
def begin_menu():
    UI_RECTS.clear()
    buttons.clear()
    draw_background()
message = ""
message_timer = 0
toast_text = ""
toast_timer = 0
chest_rewards = []
chest_reward_timer = 0
chest_popup_active = False
def show_message(msg):
    global message, message_timer, toast_text, toast_timer
    message = str(msg)
    message_timer = 1.3
    toast_text = str(msg)
    toast_timer = 78
def show_chest_rewards():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))
    panel = pygame.Rect(W * 0.10, H * 0.20, W * 0.80, H * 0.60)
    pygame.draw.rect(screen, (25, 15, 55), panel, border_radius=20)
    pygame.draw.rect(screen, CYAN, panel, 3, border_radius=20)
    draw_text("YOU FOUND!", W * 0.5, H * 0.28, 25, CYAN)
    for i, reward in enumerate(chest_rewards):
        draw_text(reward, W * 0.5, H * (0.40 + i * 0.065), 16, WHITE)
    menu_button("CONTINUE", (W * 0.2, H * 0.70, W * 0.6, H * 0.07), PURPLE, 18)
buildings = [
    {
        "x": random.randint(0, W),
        "width": random.randint(35, 90),
        "height": random.randint(100, 280),
        "color": random.choice([PURPLE, BLUE, PINK]),
    }
    for _ in range(15)
]
road_scroll = 0
_BG_GRAD_CACHE = {}
_SUN_GLOW_CACHE = {}
def _get_bg_gradient(theme_key="neon"):
    key = (theme_key, W, H)
    if key in _BG_GRAD_CACHE:
        return _BG_GRAD_CACHE[key]
    theme = MAP_THEMES.get(theme_key, MAP_THEMES["neon"])
    surf = pygame.Surface((W, H))
    top_c, mid_c, bot_c = theme["sky_top"], theme["sky_mid"], theme["sky_bot"]
    half = max(1, H // 2)
    for y in range(H):
        if y < half:
            t = y / half
            c = tuple(int(top_c[i] + (mid_c[i] - top_c[i]) * t) for i in range(3))
        else:
            t = (y - half) / max(1, H - half)
            c = tuple(int(mid_c[i] + (bot_c[i] - mid_c[i]) * t) for i in range(3))
        pygame.draw.line(surf, c, (0, y), (W, y))
    _BG_GRAD_CACHE[key] = surf
    return surf
def _get_sun_glow(theme_key, color):
    key = (theme_key, W, H)
    if key in _SUN_GLOW_CACHE:
        return _SUN_GLOW_CACHE[key]
    r1 = int(W * 0.34)
    r2 = int(W * 0.22)
    surf = pygame.Surface((r1 * 2, r1 * 2), pygame.SRCALPHA)
    pygame.draw.circle(surf, (*color, 20), (r1, r1), r1)
    pygame.draw.circle(surf, (*color, 38), (r1, r1), r2)
    _SUN_GLOW_CACHE[key] = surf
    return surf
def draw_spiral_badge(cx, cy, radius=16, color=CYAN):
    pts = []
    turns = 2.6
    steps = 28
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2 * math.pi
        r = t * radius
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    if len(pts) > 1:
        pygame.draw.lines(screen, color, False, pts, 2)
_STATIC_BG_CACHE = {}
def _get_static_bg(theme_key, ldm):
    key = (theme_key, bool(ldm), W, H)
    cached = _STATIC_BG_CACHE.get(key)
    if cached is not None:
        return cached
    theme = MAP_THEMES.get(theme_key, MAP_THEMES["neon"])
    surf = pygame.Surface((W, H))
    if ldm:
        surf.fill(theme["sky_mid"])
    else:
        surf.blit(_get_bg_gradient(theme_key), (0, 0))
        sun_y = int(H * 0.22)
        glow_surf = _get_sun_glow(theme_key, theme["curb_l"])
        surf.blit(glow_surf, (int(W * 0.5 - glow_surf.get_width() // 2), sun_y - glow_surf.get_height() // 2))
    road_left = W * 0.17
    road_right = W * 0.83
    road_w = road_right - road_left
    for side in (0, 1):
        for b in buildings:
            x = b["x"] if side == 0 else W - b["x"] - b["width"]
            rect = pygame.Rect(x, H * 0.14, b["width"], b["height"])
            pygame.draw.rect(surf, (12, 10, 28), rect)
            pygame.draw.rect(surf, theme["curb_r"] if side else theme["curb_l"], rect, 2)
    pygame.draw.rect(surf, theme["road"], (road_left, 0, road_w, H))
    for frac in (0.38, 0.62):
        lx = road_left + road_w * frac
        pygame.draw.line(surf, (70, 62, 112), (lx, 0), (lx, H), 2)
    pygame.draw.rect(surf, theme["curb_l"], (road_left - 5, 0, 5, H))
    pygame.draw.rect(surf, theme["curb_r"], (road_right, 0, 5, H))
    _STATIC_BG_CACHE[key] = surf
    return surf
def draw_background():
    global road_scroll
    theme_key = _current_biome_key()
    theme = MAP_THEMES.get(theme_key, MAP_THEMES["neon"])
    screen.blit(_get_static_bg(theme_key, data.get("ldm", False)), (0, 0))
    road_left = W * 0.17
    road_right = W * 0.83
    road_w = road_right - road_left
    road_scroll = (road_scroll + 14) % 76
    dash_w = max(4, int(W * 0.012))
    dash_x = int(W * 0.494)
    for y in range(-76, H + 76, 76):
        pygame.draw.rect(screen, WHITE, (dash_x, int(y + road_scroll), dash_w, 38), border_radius=3)
    hazard = theme.get("hazard")
    ticks = pygame.time.get_ticks() / 1000.0
    if hazard == "embers":
        for i in range(8):
            ex = road_left + ((i * 73 + ticks * 40) % max(1, road_w))
            ey = H - ((ticks * 190 + i * 95) % max(1, H))
            pygame.draw.circle(screen, (255, 140, 30), (int(ex), int(ey)), 3)
    elif hazard == "ice":
        for i in range(6):
            ix = road_left + ((i * 89 + math.sin(ticks + i) * 18) % max(1, road_w))
            iy = (ticks * 260 + i * 110) % max(1, H)
            pygame.draw.line(screen, (180, 245, 255), (ix, iy), (ix, iy + 18), 2)
    elif hazard == "pulse":
        pulse_y = (ticks * 320) % max(1, H)
        pygame.draw.line(screen, (210, 80, 255), (road_left, pulse_y), (road_right, pulse_y), 2)
    elif hazard == "lightning":
        bolt_y = (ticks * 460) % max(1, H)
        pygame.draw.line(screen, (80, 245, 255), (road_left, bolt_y), (road_right, bolt_y), 2)
        if int(ticks * 6) % 2 == 0:
            lx = road_left + ((int(ticks * 190) % max(1, int(road_w))))
            pygame.draw.line(screen, (255, 240, 90), (lx, 0), (lx + 14, H * 0.35), 2)
def draw_car(x, y, color, scale=1.0):
    width = int(W * 0.102 * scale)
    height = int(H * 0.080 * scale)
    rect = pygame.Rect(int(x - width / 2), int(y - height / 2), width, height)
    pygame.draw.rect(screen, color, rect.inflate(8, 8), 2, border_radius=14)
    ww = max(4, int(width * 0.16))
    wh = max(8, int(height * 0.22))
    for wx, wy in [
        (rect.left - ww // 2, rect.top + height * 0.14),
        (rect.right - ww // 2, rect.top + height * 0.14),
        (rect.left - ww // 2, rect.bottom - height * 0.36),
        (rect.right - ww // 2, rect.bottom - height * 0.36),
    ]:
        pygame.draw.rect(screen, (12, 12, 18), (wx, wy, ww, wh), border_radius=3)
    pygame.draw.rect(screen, color, rect, border_radius=11)
    sp_idx = int(data.get("special_skin", -1))
    if 0 <= sp_idx < len(SPECIAL_SKINS):
        sp = SPECIAL_SKINS[sp_idx]
        acc = sp.get("accent", WHITE)
        pat = sp.get("pattern", "stripes")
        if pat == "stripes":
            pygame.draw.rect(screen, acc, (rect.x + width * 0.22, rect.y + 4, width * 0.12, height - 8), border_radius=2)
            pygame.draw.rect(screen, acc, (rect.right - width * 0.34, rect.y + 4, width * 0.12, height - 8), border_radius=2)
        elif pat == "hazard":
            for sy in range(rect.top + 8, rect.bottom - 8, 12):
                pygame.draw.line(screen, acc, (rect.left + 4, sy), (rect.right - 4, sy + 6), 3)
        elif pat == "grid":
            for gx in (0.25, 0.5, 0.75):
                pygame.draw.line(screen, acc, (rect.x + width * gx, rect.y + 4), (rect.x + width * gx, rect.bottom - 4), 2)
            for gy in (0.33, 0.66):
                pygame.draw.line(screen, acc, (rect.left + 4, rect.y + height * gy), (rect.right - 4, rect.y + height * gy), 2)
        elif pat == "flame":
            pygame.draw.polygon(screen, acc, [(rect.centerx, rect.top + 2), (rect.left + 6, rect.centery + 8), (rect.right - 6, rect.centery + 8)])
        elif pat == "visor":
            pygame.draw.rect(screen, acc, (rect.x + 4, rect.centery - 4, width - 8, 8), border_radius=4)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=11)
    cabin = pygame.Rect(rect.x + width * 0.16, rect.y + height * 0.20, width * 0.68, height * 0.44)
    pygame.draw.rect(screen, (16, 24, 48), cabin, border_radius=6)
    pygame.draw.rect(screen, CYAN, cabin, 1, border_radius=6)
    pygame.draw.rect(screen, WHITE, (rect.centerx - width * 0.07, rect.y + 3, width * 0.14, height - 6), border_radius=2)
    pygame.draw.circle(screen, WHITE, (rect.x + int(width * 0.22), rect.y + 4), 3)
    pygame.draw.circle(screen, WHITE, (rect.right - int(width * 0.22), rect.y + 4), 3)
    return rect
def draw_obstacle(obstacle):
    x = int(obstacle["x"])
    y = int(obstacle["y"])
    kind = obstacle["size"]
    if kind == "car":
        width, height, color = int(W * 0.09), int(H * 0.07), RED
    elif kind == "truck":
        width, height, color = int(W * 0.13), int(H * 0.105), GOLD
    elif kind == "magma_rig":
        width, height, color = int(W * 0.12), int(H * 0.095), (255, 95, 20)
    elif kind == "cryo_drifter":
        width, height, color = int(W * 0.10), int(H * 0.08), (120, 240, 255)
    elif kind == "void_stalker":
        width, height, color = int(W * 0.105), int(H * 0.085), (185, 55, 255)
    elif kind == "volt_interceptor":
        width, height, color = int(W * 0.102), int(H * 0.082), (45, 235, 255)
    elif kind == "ambulance":
        width, height, color = int(W * 0.118), int(H * 0.108), (238, 242, 248)
    else:
        width, height, color = int(W * 0.085), int(H * 0.075), PINK
    rect = pygame.Rect(x - width // 2, y - height // 2, width, height)
    if kind == "ambulance":
        ww = max(4, int(width * 0.16))
        wh = max(8, int(height * 0.20))
        for wx, wy in (
            (rect.left - ww // 2 + 2, rect.top + int(height * 0.14)),
            (rect.right - ww // 2 - 2, rect.top + int(height * 0.14)),
            (rect.left - ww // 2 + 2, rect.bottom - int(height * 0.34)),
            (rect.right - ww // 2 - 2, rect.bottom - int(height * 0.34)),
        ):
            pygame.draw.rect(screen, (14, 14, 22), (wx, wy, ww, wh), border_radius=3)
        pygame.draw.rect(screen, color, rect, border_radius=9)
        pygame.draw.rect(screen, (190, 205, 225), rect, 2, border_radius=9)
        cab = pygame.Rect(rect.x + 5, rect.y + 5, width - 10, int(height * 0.24))
        pygame.draw.rect(screen, (22, 36, 58), cab, border_radius=5)
        stripe_y = rect.y + int(height * 0.56)
        pygame.draw.rect(screen, RED, (rect.x + 3, stripe_y, width - 6, max(5, int(height * 0.14))), border_radius=2)
        bar_y = rect.y + int(height * 0.33)
        flash = (pygame.time.get_ticks() // 160) % 2 == 0
        pygame.draw.rect(screen, RED if flash else (120, 20, 35), (rect.x + 6, bar_y, width // 2 - 8, 6), border_radius=2)
        pygame.draw.rect(screen, CYAN if not flash else (20, 90, 120), (rect.centerx + 2, bar_y, width // 2 - 8, 6), border_radius=2)
        return rect
    pygame.draw.rect(screen, BLACK, rect.inflate(8, 8), border_radius=8)
    pygame.draw.rect(screen, color, rect, border_radius=8)
    if kind == "car":
        pygame.draw.rect(screen, CYAN, (rect.x + width * 0.2, rect.y + height * 0.2, width * 0.6, height * 0.25), border_radius=4)
    elif kind == "truck":
        pygame.draw.rect(screen, WHITE, (rect.x + width * 0.12, rect.y + height * 0.15, width * 0.76, height * 0.3), border_radius=3)
        pygame.draw.line(screen, BLACK, (rect.centerx, rect.y), (rect.centerx, rect.bottom), 3)
    else:
        pygame.draw.line(screen, WHITE, rect.topleft, rect.bottomright, 3)
        pygame.draw.line(screen, WHITE, rect.topright, rect.bottomleft, 3)
    return rect
trail_particles = []
def create_trail_particle():
    if not data.get("trail_fx", True) or data["trail"] <= 0:
        return
    color = TRAILS[data["trail"]]["color"]
    if color is None:
        return
    if len(trail_particles) >= 45:
        trail_particles.pop(0)
    trail_particles.append({
        "x": G["x"] + random.randint(-8, 8),
        "y": G["y"] + H * 0.035,
        "radius": random.randint(3, 6),
        "life": 0.38,
        "max_life": 0.38,
        "color": color,
    })
def update_trails(dt):
    for particle in trail_particles[:]:
        particle["y"] += 100 * dt
        particle["life"] -= dt
        if particle["life"] <= 0:
            trail_particles.remove(particle)
def draw_trails():
    sp_t = int(data.get("special_trail", -1))
    use_sp = 0 <= sp_t < len(SPECIAL_TRAILS)
    sp_cfg = SPECIAL_TRAILS[sp_t] if use_sp else None
    for idx, particle in enumerate(trail_particles):
        ratio = particle["life"] / particle["max_life"]
        radius = max(1, int(particle["radius"] * ratio))
        px, py = int(particle["x"]), int(particle["y"])
        if use_sp:
            style = sp_cfg.get("style", "helix")
            if style == "helix":
                off = int(math.sin(idx * 0.9 + py * 0.05) * 10)
                pygame.draw.circle(screen, sp_cfg["color"], (px + off, py), radius)
                pygame.draw.circle(screen, sp_cfg["accent"], (px - off, py), max(1, radius - 1))
            elif style == "sparks":
                pygame.draw.line(screen, sp_cfg["color"], (px, py - radius * 2), (px, py + radius * 2), 2)
                pygame.draw.circle(screen, sp_cfg["accent"], (px, py), max(1, radius))
            else:
                pygame.draw.rect(screen, sp_cfg["color"], (px - radius, py - radius, radius * 2, radius * 2), border_radius=2)
                pygame.draw.rect(screen, sp_cfg["accent"], (px - radius, py - radius, radius * 2, radius * 2), 1, border_radius=2)
        else:
            pygame.draw.circle(screen, particle["color"], (px, py), radius)
loading_start_time = time.time()
LOADING_DURATION = 2.0
def draw_galaxy_loading():
    screen.fill((5, 4, 16))
    elapsed = time.time() - loading_start_time
    progress = min(1.0, elapsed / LOADING_DURATION)
    cx, cy = W * 0.5, H * 0.46
    max_r = min(W, H) * 0.42
    rot = elapsed * 1.65
    for arm in range(3):
        base_ang = (2 * math.pi / 3) * arm + rot
        for i in range(1, 25):
            t = i / 24
            r = t * max_r
            ang = base_ang + t * 4.4
            px = cx + math.cos(ang) * r
            py = cy + math.sin(ang) * r
            col = CYAN if arm == 0 else (PINK if arm == 1 else GOLD)
            rad = max(1, int(4.5 * (1.0 - 0.65 * t)))
            pygame.draw.circle(screen, col, (int(px), int(py)), rad)
    pygame.draw.circle(screen, WHITE, (int(cx), int(cy)), 10)
    pygame.draw.circle(screen, CYAN, (int(cx), int(cy)), 18, 2)
    draw_text("AM SHU LA MA Studios", W * 0.5, H * 0.16, 15, GOLD)
    draw_text("LINGER CAR", W * 0.5, H * 0.75, 34, CYAN)
    draw_text("LOADING...", W * 0.5, H * 0.81, 14, WHITE)
    bw, bh = int(W * 0.64), 12
    bx, by = int(W * 0.18), int(H * 0.86)
    pygame.draw.rect(screen, DARK, (bx, by, bw, bh), border_radius=6)
    pygame.draw.rect(screen, PINK, (bx, by, int(bw * progress), bh), border_radius=6)
    pygame.draw.rect(screen, WHITE, (bx, by, bw, bh), 2, border_radius=6)
death_particles = deque(maxlen=48)
death_flash_timer = 0.0
_DEATH_FLASH_SURF = pygame.Surface((W, H), pygame.SRCALPHA)
ABILITY_COOLDOWNS = {"nitro": 0.0, "shield": 0.0, "medkit": 0.0}
def spawn_car_fx(x, y, count=14, flash=0.22, fatal=False):
    global death_flash_timer
    eff_flash = max(flash, 0.34 if fatal else 0.14)
    death_flash_timer = max(death_flash_timer, eff_flash)
    spawn_n = min(count, 16 if fatal else 8)
    for i in range(spawn_n):
        ang = (2 * math.pi * i / max(1, spawn_n)) + random.uniform(-0.2, 0.2)
        spd = random.uniform(140, 420 if fatal else 240)
        life = random.uniform(0.35, 0.72 if fatal else 0.38)
        death_particles.append({
            "x": x, "y": y,
            "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd,
            "radius": random.uniform(4, 10 if fatal else 5),
            "life": life, "max_life": life,
            "color": random.choice([RED, GOLD, PINK, CYAN, WHITE] if fatal else [GOLD, CYAN, WHITE]),
        })
def update_death_effect(dt):
    global death_flash_timer
    death_flash_timer = max(0.0, death_flash_timer - dt)
    if not death_particles:
        return
    alive = deque(maxlen=48)
    for p in death_particles:
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        p["life"] -= dt
        if p["life"] > 0:
            alive.append(p)
    death_particles.clear()
    death_particles.extend(alive)
_HIT_FLASH_FAST = pygame.Surface((max(1, W // 4), max(1, H // 4)), pygame.SRCALPHA)
def draw_death_effect():
    if death_flash_timer > 0.0:
        alpha = min(160, int(death_flash_timer * 420))
        _HIT_FLASH_FAST.fill((255, 65, 95, alpha))
        screen.blit(pygame.transform.scale(_HIT_FLASH_FAST, (W, H)), (0, 0))
    for p in death_particles:
        ratio = max(0.0, min(1.0, p["life"] / max(0.01, p["max_life"])))
        r = max(1, int(p["radius"] * max(0.2, ratio)))
        pygame.draw.circle(screen, p["color"], (int(p["x"]), int(p["y"])), r)
scene = "loading"
garage_preview_car = int(data.get("car", 0))
joy_active = False
joy_finger = None
joy_center = (W * 0.16, H * 0.84)
joy_knob = list(joy_center)
joy_radius = min(W, H) * 0.09
joy_dx = 0.0
joy_dy = 0.0
def reset_joystick():
    global joy_active, joy_finger, joy_knob, joy_dx, joy_dy
    joy_active = False
    joy_finger = None
    joy_knob = list(joy_center)
    joy_dx = 0.0
    joy_dy = 0.0
def update_joystick(pos):
    global joy_knob, joy_dx, joy_dy
    dx = pos[0] - joy_center[0]
    dy = pos[1] - joy_center[1]
    distance = math.hypot(dx, dy)
    if distance > joy_radius:
        dx = dx / distance * joy_radius
        dy = dy / distance * joy_radius
    joy_knob = [joy_center[0] + dx, joy_center[1] + dy]
    joy_dx = dx / joy_radius
    joy_dy = dy / joy_radius
def draw_joystick():
    pygame.draw.circle(screen, (45, 35, 75), (int(joy_center[0]), int(joy_center[1])), int(joy_radius))
    pygame.draw.circle(screen, CYAN, (int(joy_center[0]), int(joy_center[1])), int(joy_radius), 3)
    pygame.draw.circle(screen, PURPLE, (int(joy_knob[0]), int(joy_knob[1])), int(joy_radius * 0.38))
    pygame.draw.circle(screen, PINK, (int(joy_knob[0]), int(joy_knob[1])), int(joy_radius * 0.38), 3)
def start_game(mode, level=0):
    global G, scene, trail_particles
    car_index = data.get("car", 0)
    if not isinstance(car_index, int) or isinstance(car_index, bool):
        car_index = 0
    car_index = max(0, min(car_index, len(CARS) - 1))
    data["car"] = car_index
    car = CARS[car_index]
    upgrades = data["upgrades"]
    lives = car["lives"] + upgrades["extra_life"]
    G = {
        "mode": mode,
        "level": level,
        "points": 0,
        "CREDITS": 0,
        "bonus_diamonds": 0,
        "lives": min(30, lives),
        "x": W * 0.5,
        "y": H * 0.73,
        "steer_x": 0.0,
        "steer_y": 0.0,
        "speed": 1.0,
        "obstacles": [],
        "pickups": [],
        "spawn_timer": 0.0,
        "pickup_timer": 0.0,
        "boost_time": 0.0,
        "shield_time": 0.0,
        "invincible": 0.0,
        "boost_count": int(data.get("boosters", 0)),
        "shield_count": int(data.get("shields", 0)),
        "medkit_count": int(data.get("medkits", 1)),
        "medkits": [],
        "medkit_spawn_timer": 4.0,
        "heal_channel": 0.0,
        "heal_duration": 1.6,
        "heal_amount": 1,
        "distance": 0.0,
        "finished": False,
        "boss_won": False,
        "xp_awarded": 0,
        "car_hit_flash": 0.0,
        "boss_active": False,
        "boss_name": "VORTEX X",
        "boss_hp": 5,
        "boss_max_hp": 5,
        "boss_x": W * 0.5,
        "boss_y": H * 0.22,
        "boss_dir": 1.0,
        "boss_timer": 0.0,
        "boss_state": "patrol",
        "boss_state_timer": 1.0,
        "boss_aim_angle": math.pi * 0.5,
        "boss_projectiles": [],
        "boss_next_milestone": 5000,
        "boss_lv50_triggered": False,
        "boss_twin": False,
        "boss_twin_x": W * 0.66,
        "boss_twin_y": H * 0.22,
        "boss_twin_dir": -1.0,
        "boss_twin_hp": 5,
        "boss_twin_max_hp": 5,
        "boss_twin_state": "patrol",
        "boss_twin_state_timer": 2.8,
        "boss_twin_aim_angle": math.pi * 0.5,
        "boss_barrage_count": 0,
        "boss_kind": "vortex",
        "boss_strikes": [],
        "boss_flames": [],
        "boss_beam": None,
        "boss_shards": [],
        "boss_spike_lines": [],
        "boss_lock_queue": [],
        "boss_lock_phase": "idle",
        "boss_lock_timer": 0.0,
        "boss_lock_remaining": 0,
        "boss_lock_start": (W * 0.5, H * 0.22),
        "boss_lock_target": (W * 0.5, H * 0.73),
        "boss_lock_bolts": [],
        "electric_surge_timer": 0.0,
        "electric_surge_active": 0.0,
        "past_pos_history": [],
        "boss_move_cycle": 0,
        "boss_twin_move_cycle": 0,
        "boss_mines": [],
        "boss_decoy": None,
        "boss_pulse_ring": None,
        "boss_meteor_warnings": [],
        "boss_shockwaves": [],
        "boss_chrono_field": None,
        "boss_void_rifts": [],
        "boss_emp_wave": None,
        "boss_twin_sync": None,
    }
    trail_particles = []
    reset_joystick()
    change_scene("game")
def get_boss_stage_scale():
    if G.get("mode") == "campaign":
        stage = int(G.get("level", 0)) + 1
    else:
        stage = max(1, (int(G.get("points", 0)) // 500) + 1)
    dmg_mult = 1.0 + (stage - 1) * 0.25
    heavy_dmg = max(1, min(6, 1 + (stage - 1) // 3))
    volley_count = min(9, 3 + (stage - 1) // 2)
    speed_mult = min(1.85, 1.0 + (stage - 1) * 0.06)
    return stage, dmg_mult, heavy_dmg, volley_count, speed_mult
def apply_car_damage(amount=1, fatal_fx=False):
    if G.get("shield_time", 0) > 0:
        return False
    dodge_chance = min(0.25, data.get("upgrades", {}).get("crit_armor", 0) * 0.012)
    if dodge_chance > 0 and random.random() < dodge_chance:
        show_message("LUCKY DODGE!")
        play_sound("shield", cooldown=0.15)
        return False
    G["heal_channel"] = 0.0
    G["car_hit_flash"] = 0.45
    G["lives"] = max(0, int(G.get("lives", 0)) - amount)
    is_fatal = fatal_fx or G["lives"] <= 0
    spawn_car_fx(G["x"], G["y"], count=28 if is_fatal else 12, flash=0.0, fatal=is_fatal)
    play_sound("hit")
    return True
def use_boost():
    if scene != "game":
        return
    if ABILITY_COOLDOWNS["nitro"] > 0:
        show_message(f"NITRO CD: {ABILITY_COOLDOWNS['nitro']:.1f}S")
        return
    if G.get("boost_count", 0) <= 0:
        show_message("NO NITRO!")
        return
    G["boost_count"] -= 1
    G["boost_time"] = 3.0 + data.get("upgrades", {}).get("nitro_cap", 0) * 0.15
    ABILITY_COOLDOWNS["nitro"] = 3.0
    play_sound("boost")
def use_shield():
    if scene != "game":
        return
    if ABILITY_COOLDOWNS["shield"] > 0:
        show_message(f"SHIELD CD: {ABILITY_COOLDOWNS['shield']:.1f}S")
        return
    if G["shield_count"] > 0 and G["shield_time"] <= 0:
        G["shield_count"] -= 1
        G["shield_time"] = 4.0 + data.get("upgrades", {}).get("shield_cap", 0) * 0.2
        ABILITY_COOLDOWNS["shield"] = 8.0
        play_sound("shield")
def use_medkit():
    if scene != "game":
        return
    if G.get("heal_channel", 0.0) > 0:
        show_message("HEALING NOW...")
        return
    if ABILITY_COOLDOWNS["medkit"] > 0:
        show_message(f"MEDKIT CD: {ABILITY_COOLDOWNS['medkit']:.1f}S")
        return
    if G.get("medkit_count", 0) <= 0:
        show_message("NO MEDKITS!")
        return
    car_index = max(0, min(int(data.get("car", 0)), len(CARS) - 1))
    max_lives = min(30, CARS[car_index]["lives"] + data["upgrades"]["extra_life"])
    if G.get("lives", 0) >= max_lives:
        show_message("FULL HEALTH!")
        return
    G["heal_channel"] = float(G.get("heal_duration", 1.6))
    show_message("HEALING... STAY SAFE")
def collect_coin():
    bonus = 1 + data["upgrades"]["coin_bonus"]
    G["CREDITS"] += bonus
    data.setdefault("stats", {})["total_coins_collected"] = data.get("stats", {}).get("total_coins_collected", 0) + bonus
    add_xp(2 + data["upgrades"].get("xp_surge", 0))
    play_sound("coin")
def finish_game():
    if G.get("finished", False):
        return
    G["finished"] = True
    data["CREDITS"] += G["CREDITS"]
    stats = data.setdefault("stats", {})
    stats["total_runs"] = stats.get("total_runs", 0) + 1
    stats["total_distance"] = stats.get("total_distance", 0) + int(G.get("points", 0))
    add_xp(max(1, int(G.get("points", 0)) // 10))
    data["boosters"] = G["boost_count"]
    data["shields"] = G["shield_count"]
    data["medkits"] = G.get("medkit_count", 0)
    if G["points"] > data["best"]:
        data["best"] = G["points"]
    milestones_claimed = data.setdefault("run_diamond_milestones", [])
    milestone_gems = 0
    for m_pts, m_gems in ((250, 1), (500, 2), (1000, 4), (2000, 7), (3500, 12)):
        if G["points"] >= m_pts and m_pts not in milestones_claimed:
            milestones_claimed.append(m_pts)
            milestone_gems += m_gems
    if milestone_gems > 0:
        data["DIAMONDS"] = min(MAX_CURRENCY, int(data.get("DIAMONDS", 0)) + milestone_gems)
        data.setdefault("stats", {})["total_diamonds_collected"] = data.get("stats", {}).get("total_diamonds_collected", 0) + milestone_gems
        G["bonus_diamonds"] = G.get("bonus_diamonds", 0) + milestone_gems
    if G["mode"] == "campaign":
        level = G["level"]
        if G.get("boss_won", False) or G["points"] >= LEVELS[level]["target"]:
            if level not in data["completed"]:
                data["completed"].append(level)
                data["CREDITS"] += LEVELS[level]["reward"]
                gem_bonus = 2 if (level + 1) % 5 != 0 else 6
                claimed_camp = data.setdefault("campaign_diamond_claimed", [])
                if level not in claimed_camp:
                    claimed_camp.append(level)
                    data["DIAMONDS"] = min(MAX_CURRENCY, int(data.get("DIAMONDS", 0)) + gem_bonus)
                    data.setdefault("stats", {})["total_diamonds_collected"] = data.get("stats", {}).get("total_diamonds_collected", 0) + gem_bonus
                    G["bonus_diamonds"] = G.get("bonus_diamonds", 0) + gem_bonus
                add_xp(50)
    save_data()
    change_scene("results")
def update_game(dt):
    if scene != "game":
        return
    ABILITY_COOLDOWNS["nitro"] = max(0.0, ABILITY_COOLDOWNS["nitro"] - dt)
    ABILITY_COOLDOWNS["shield"] = max(0.0, ABILITY_COOLDOWNS["shield"] - dt)
    ABILITY_COOLDOWNS["medkit"] = max(0.0, ABILITY_COOLDOWNS["medkit"] - dt)
    G["car_hit_flash"] = max(0.0, float(G.get("car_hit_flash", 0.0)) - dt)
    update_death_effect(dt)
    car_index = max(0, min(int(data.get("car", 0)), len(CARS) - 1))
    data["car"] = car_index
    car = CARS[car_index]
    upgrades = data["upgrades"]
    speed = car["speed"] * (1 + upgrades["engine"] * 0.08)
    biome_cycle = ["neon", "electric", "inferno", "glacier", "void"]
    if G.get("mode") == "campaign":
        lvl_cfg = LEVELS[max(0, min(G.get("level", 0), len(LEVELS) - 1))]
        biome_key = lvl_cfg.get("map", "neon")
    else:
        biome_key = biome_cycle[(int(G.get("points", 0)) // 120) % len(biome_cycle)]
    G["biome"] = biome_key
    unlock_journal_entry("biome_" + biome_key)
    if biome_key == "inferno":
        speed *= 1.12
    elif biome_key == "glacier":
        speed *= 0.96
    elif biome_key == "electric":
        G["electric_surge_timer"] = G.get("electric_surge_timer", 0.0) + dt
        if G["electric_surge_timer"] >= 6.5:
            G["electric_surge_timer"] = 0.0
            G["electric_surge_active"] = 0.5
            show_message("VOLTAGE SURGE: TRAFFIC 2X!")
        if G.get("electric_surge_active", 0.0) > 0.0:
            G["electric_surge_active"] = max(0.0, G["electric_surge_active"] - dt)
    if G["boost_time"] > 0:
        G["boost_time"] = max(0.0, G["boost_time"] - dt)
        speed *= 1.35
    if G["shield_time"] > 0:
        drain = 1.20 if biome_key == "void" else 1.0
        G["shield_time"] = max(0.0, G["shield_time"] - dt * drain)
    G["speed"] = speed
    handling = car["handling"] * (1 + upgrades["handling"] * 0.35)
    if biome_key == "glacier":
        handling *= 0.72
    elif biome_key == "inferno" and data.get("screen_shake", True):
        G["x"] += math.sin(pygame.time.get_ticks() * 0.008) * 18.0 * dt
    response = 4.0 * handling
    G["steer_x"] += (joy_dx - G["steer_x"]) * min(1.0, response * dt)
    G["steer_y"] += (joy_dy - G["steer_y"]) * min(1.0, response * dt)
    G["x"] += G["steer_x"] * W * 0.35 * speed * dt
    G["y"] += G["steer_y"] * H * 0.25 * speed * dt
    G["x"] = max(W * 0.23, min(W * 0.77, G["x"]))
    G["y"] = max(H * 0.20, min(H * 0.78, G["y"]))
    G["distance"] += dt * 2 * speed
    G["points"] = int(G["distance"])
    if G.get("mode") == "campaign" and not G.get("boss_active", False):
        lvl_idx = max(0, min(int(G.get("level", 0)), len(LEVELS) - 1))
        if G["points"] >= LEVELS[lvl_idx]["target"]:
            finish_game()
            return
    if G["points"] > G["xp_awarded"]:
        diff = G["points"] - G["xp_awarded"]
        G["xp_awarded"] = G["points"]
        add_xp(diff)
    create_trail_particle()
    update_trails(dt)
    G["spawn_timer"] += dt
    G["pickup_timer"] += dt
    if G["mode"] == "endless":
        G["diamond_timer"] = G.get("diamond_timer", 0) + dt
        if G["diamond_timer"] >= 15:
            G["diamond_timer"] -= 15
            gem_chance = min(0.75, 0.28 + upgrades.get("gem_luck", 0) * 0.03)
            if random.random() < gem_chance:
                spawn_diamond()
    points = G["points"]
    level_idx = G["level"] if G["mode"] == "campaign" else 0
    traffic_scale = 1.0 + (points / 220.0) + (level_idx * 0.08)
    speed_scale = min(1.75, 1.0 + (points / 2800.0) + (level_idx * 0.012))
    spawn_interval = max(0.32, 1.05 / traffic_scale)
    if not G.get("boss_active", False) and G["spawn_timer"] > spawn_interval:
        G["spawn_timer"] = 0.0
        lanes = [W * 0.31, W * 0.43, W * 0.57, W * 0.69]
        obs_choices = ["car", "truck", "block"]
        special_id = None
        if biome_key == "inferno" and random.random() < 0.48:
            obs_choices = ["magma_rig"]
            special_id = "obs_magma_rig"
        elif biome_key == "glacier" and random.random() < 0.48:
            obs_choices = ["cryo_drifter"]
            special_id = "obs_cryo_drifter"
        elif biome_key == "void" and random.random() < 0.48:
            obs_choices = ["void_stalker"]
            special_id = "obs_void_stalker"
        elif biome_key == "electric" and random.random() < 0.42:
            obs_choices = ["volt_interceptor"]
            special_id = "obs_volt_interceptor"
        if special_id:
            unlock_journal_entry(special_id)
        else:
            if random.random() < 0.12:
                picked_base = "ambulance"
                unlock_journal_entry("obs_ambulance")
            else:
                picked_base = random.choice(obs_choices)
                unlock_journal_entry("obs_" + picked_base)
            obs_choices = [picked_base]
        picked_kind = random.choice(obs_choices)
        base_speed = random.uniform(240, 350) * speed_scale
        if picked_kind == "ambulance":
            base_speed = ((410 * speed_scale) * 2.15) / 1.7
        spawn_count = 1
        if traffic_scale >= 2.2 and random.random() < min(0.45, (traffic_scale - 2.2) * 0.15):
            spawn_count = 2
        used_lanes = []
        for s_i in range(spawn_count):
            avail = [ln for ln in lanes if ln not in used_lanes]
            if not avail:
                break
            lane = random.choice(avail)
            if any(abs(o["x"] - lane) < W * 0.06 and o["y"] < H * 0.14 for o in G["obstacles"]):
                continue
            used_lanes.append(lane)
            kind_i = picked_kind if s_i == 0 else random.choice(["car", "truck", "block"])
            spd_i = base_speed if s_i == 0 else random.uniform(230, 330) * speed_scale
            G["obstacles"].append({
                "x": lane,
                "y": -H * 0.1 - (s_i * H * 0.06),
                "size": kind_i,
                "speed": spd_i,
            })
    if G.get("heal_channel", 0.0) > 0:
        G["heal_channel"] = max(0.0, G["heal_channel"] - dt)
        if G["heal_channel"] <= 0.0 and G.get("medkit_count", 0) > 0:
            max_lives = min(30, car["lives"] + upgrades["extra_life"])
            G["medkit_count"] -= 1
            G["lives"] = min(max_lives, G["lives"] + int(G.get("heal_amount", 1)))
            ABILITY_COOLDOWNS["medkit"] = 8.0
            play_sound("heal")
            show_message("HEALED! +1 LIFE")
    G["medkit_spawn_timer"] = G.get("medkit_spawn_timer", 5.0) - dt
    if G["medkit_spawn_timer"] <= 0 and len(G.get("medkits", [])) < 2:
        G["medkit_spawn_timer"] = random.uniform(7.5, 11.5)
        G.setdefault("medkits", []).append({
            "x": random.choice([W * 0.32, W * 0.43, W * 0.57, W * 0.68]),
            "y": -34,
            "speed": 225.0,
        })
    if G["pickup_timer"] > 3:
        G["pickup_timer"] = 0.0
        if random.random() < 0.65:
            G["pickups"].append({
                "x": random.choice([W * 0.32, W * 0.43, W * 0.57, W * 0.68]),
                "y": -30,
                "type": random.choice(["coin", "heart", "boost"]),
            })
    player_rect = pygame.Rect(G["x"] - W * 0.045, G["y"] - H * 0.035, W * 0.09, H * 0.07)
    magnet_radius = 65.0 + upgrades.get("magnet", 0) * 28.0
    for obstacle in G["obstacles"][:]:
        obstacle["y"] += obstacle["speed"] * dt
        enemy_rect = pygame.Rect(obstacle["x"] - W * 0.045, obstacle["y"] - H * 0.035, W * 0.09, H * 0.07)
        if player_rect.colliderect(enemy_rect):
            G["obstacles"].remove(obstacle)
            if G["shield_time"] > 0:
                continue
            apply_car_damage(1, fatal_fx=(G["lives"] - 1 <= 0))
            if G["lives"] <= 0:
                finish_game()
                return
        elif obstacle["y"] > H + 50:
            G["obstacles"].remove(obstacle)
            play_sound("pass", cooldown=0.18)
            collect_coin()
    for pickup in G["pickups"][:]:
        if pickup.get("type") == "coin" and upgrades.get("magnet", 0) > 0:
            dx_m = G["x"] - pickup["x"]
            dy_m = G["y"] - pickup["y"]
            dist_m = math.hypot(dx_m, dy_m)
            if 1.0 < dist_m < magnet_radius:
                pickup["x"] += (dx_m / dist_m) * 340.0 * dt
                pickup["y"] += (dy_m / dist_m) * 340.0 * dt
        pickup["y"] += 250 * dt
        pickup_rect = pygame.Rect(pickup["x"] - 18, pickup["y"] - 18, 36, 36)
        if player_rect.colliderect(pickup_rect):
            ptype = pickup["type"]
            if ptype == "coin":
                collect_coin()
            elif ptype == "heart":
                G["lives"] = min(30, G["lives"] + 1)
                add_xp(1)
                play_sound("heal")
            elif ptype == "boost":
                G["boost_count"] += 1
                add_xp(2)
                play_sound("boost")
            elif ptype == "diamond":
                collect_diamond()
            G["pickups"].remove(pickup)
        elif pickup["y"] > H + 40:
            G["pickups"].remove(pickup)
    for mk in G.get("medkits", [])[:]:
        mk["y"] += mk.get("speed", 225.0) * dt
        mk_rect = pygame.Rect(int(mk["x"] - 20), int(mk["y"] - 20), 40, 40)
        if player_rect.colliderect(mk_rect):
            G["medkits"].remove(mk)
            G["medkit_count"] = min(5, int(G.get("medkit_count", 0)) + 1)
            play_sound("heal")
            show_message("PICKED UP MEDKIT!")
        elif mk["y"] > H + 50:
            G["medkits"].remove(mk)
    if not G.get("boss_active", False):
        is_campaign = (G.get("mode") == "campaign")
        lvl_idx = int(G.get("level", 0))
        boss_stages_done = G.setdefault("boss_stages_triggered", [])
        is_stage_boss = (is_campaign and (lvl_idx % 10 == 9) and (lvl_idx not in boss_stages_done))
        is_lvl50 = (is_campaign and lvl_idx == 49 and not G.get("boss_lv50_triggered", False))
        pts_ready = ((not is_campaign) and G["points"] >= G.get("boss_next_milestone", 5000))
        if is_stage_boss or is_lvl50 or pts_ready:
            G["boss_active"] = True
            stage_idx = (lvl_idx // 10) if is_campaign else 0
            boss_table = {
                0: ("vortex", "VORTEX X", 10, False),
                1: ("sparks", "SPARKS", 16, False),
                2: ("blaze", "BLAZE", 20, False),
                3: ("permafrost", "PERMAFROST", 26, False),
                4: ("twin_vortex", "TWIN VORTEX X", 30, True),
            }
            b_kind, b_name, b_hp, b_twin = boss_table.get(stage_idx, ("vortex", "VORTEX X", 8, False))
            G["boss_kind"] = b_kind
            G["boss_twin"] = bool(b_twin)
            if is_stage_boss:
                boss_stages_done.append(lvl_idx)
            G["boss_name"] = b_name
            G["boss_max_hp"] = b_hp
            G["boss_hp"] = b_hp
            G["boss_x"] = W * (0.34 if b_twin else 0.50)
            G["boss_y"] = H * 0.22
            G["boss_dir"] = 1.0
            G["boss_timer"] = 0.0
            G["boss_state"] = "patrol"
            G["boss_state_timer"] = 1.8 if b_twin else 1.2
            G["boss_aim_angle"] = math.pi * 0.5
            G["boss_twin_max_hp"] = b_hp
            G["boss_twin_hp"] = b_hp
            G["boss_twin_x"] = W * 0.66
            G["boss_twin_y"] = H * 0.22
            G["boss_twin_dir"] = -1.0
            G["boss_twin_state"] = "patrol"
            G["boss_twin_state_timer"] = 2.8
            G["boss_twin_aim_angle"] = math.pi * 0.5
            G["boss_projectiles"] = []
            G["boss_strikes"] = []
            G["boss_flames"] = []
            G["boss_beam"] = None
            G["boss_shards"] = []
            G["boss_spike_lines"] = []
            G["boss_mines"] = []
            G["boss_decoy"] = None
            G["boss_pulse_ring"] = None
            G["boss_meteor_warnings"] = []
            G["boss_shockwaves"] = []
            G["boss_chrono_field"] = None
            G["boss_void_rifts"] = []
            G["boss_emp_wave"] = None
            G["boss_twin_sync"] = None
            G["boss_lock_bolts"] = []
            G["boss_lock_phase"] = "idle"
            G["boss_lock_queue"] = []
            G["boss_lock_phase"] = "idle"
            G["boss_lock_timer"] = 0.0
            G["boss_lock_remaining"] = 0
            G["boss_lock_bolts"] = []
            G["boss_move_cycle"] = 0
            G["boss_twin_move_cycle"] = 0
            G["boss_mines"] = []
            G["boss_decoy"] = None
            G["boss_pulse_ring"] = None
            G["boss_meteor_warnings"] = []
            G["boss_shockwaves"] = []
            G["boss_chrono_field"] = None
            G["boss_void_rifts"] = []
            G["boss_emp_wave"] = None
            G["boss_twin_sync"] = None
            G["obstacles"].clear()
            if is_lvl50:
                G["boss_lv50_triggered"] = True
            while G["points"] >= G.get("boss_next_milestone", 5000):
                G["boss_next_milestone"] = G.get("boss_next_milestone", 5000) + 5000
            show_message(f"BOSS: {b_name}!")
            play_sound("level", cooldown=0.3)
    if G.get("boss_active", False):
        G["obstacles"].clear()
        G["boss_timer"] += dt
        G["boss_state_timer"] -= dt
        b_kind = G.get("boss_kind", "vortex")
        is_twin = bool(G.get("boss_twin", False)) or (b_kind == "twin_vortex")
        boss_dmg = 2
        if G["shield_time"] > 0:
            G["shield_time"] = max(0.0, G["shield_time"] - dt * 1.45)
        patrol_spd = W * (0.22 if G["boss_state"] == "telegraph" else (0.50 if is_twin else 0.44))
        G["boss_x"] += G["boss_dir"] * patrol_spd * dt
        if G["boss_x"] < W * 0.25:
            G["boss_x"] = W * 0.25
            G["boss_dir"] = 1.0
        elif G["boss_x"] > W * 0.75:
            G["boss_x"] = W * 0.75
            G["boss_dir"] = -1.0
        target_angle = math.atan2(G["y"] - G["boss_y"], G["x"] - G["boss_x"])
        def _fire_vortex_volley(origin_x, origin_y, aim_ang, force_barrage=False):
            if force_barrage:
                spread = [-0.42, -0.24, -0.08, 0.0, 0.08, 0.24, 0.42]
                spd = H * 0.74
                for idx_s, off in enumerate(spread):
                    kind = "green" if idx_s == 3 else "fire"
                    p_spd = H * 0.26 if kind == "green" else spd
                    ang = aim_ang + off
                    G["boss_projectiles"].append({
                        "x": origin_x, "y": origin_y + H * 0.05,
                        "vx": math.cos(ang) * p_spd, "vy": math.sin(ang) * p_spd,
                        "kind": kind, "reflected": False,
                    })
                show_message("BRUTAL BARRAGE - PARRY GREEN!")
            else:
                is_green = random.random() < 0.32
                kind = "green" if is_green else "fire"
                spd = H * (0.25 if is_green else 0.72)
                G["boss_projectiles"].append({
                    "x": origin_x, "y": origin_y + H * 0.05,
                    "vx": math.cos(aim_ang) * spd, "vy": math.sin(aim_ang) * spd,
                    "kind": kind, "reflected": False,
                })
                for off in (-0.24, 0.24):
                    ang = aim_ang + off
                    G["boss_projectiles"].append({
                        "x": origin_x, "y": origin_y + H * 0.05,
                        "vx": math.cos(ang) * (H * 0.68), "vy": math.sin(ang) * (H * 0.68),
                        "kind": "fire", "reflected": False,
                    })
        if G["boss_hp"] > 0:
            if b_kind == "sparks":
                if G.get("boss_lock_phase", "idle") != "idle":
                    G["boss_lock_timer"] -= dt
                    phase = G["boss_lock_phase"]
                    if phase == "interrogate":
                        G["boss_lock_start"] = (G["boss_x"], G["boss_y"] + H * 0.04)
                        G["boss_lock_target"] = (G["x"], G["y"])
                        if G["boss_lock_timer"] <= 0:
                            G["boss_lock_phase"] = "lock"
                            G["boss_lock_timer"] = 0.22
                    elif phase == "lock":
                        if G["boss_lock_timer"] <= 0:
                            sx, sy = G["boss_lock_start"]
                            tx, ty = G["boss_lock_target"]
                            G["boss_lock_bolts"].append({
                                "x1": sx, "y1": sy, "x2": tx, "y2": ty,
                                "life": 0.22, "hit": False,
                            })
                            play_sound("boost", cooldown=0.12)
                            G["boss_lock_remaining"] = max(0, int(G.get("boss_lock_remaining", 1)) - 1)
                            if G["boss_lock_remaining"] > 0:
                                G["boss_lock_phase"] = "wait"
                                G["boss_lock_timer"] = 0.40
                            else:
                                G["boss_lock_phase"] = "idle"
                                G["boss_state"] = "cooldown"
                                G["boss_state_timer"] = 1.95
                    elif phase == "wait":
                        if G["boss_lock_timer"] <= 0:
                            G["boss_lock_phase"] = "interrogate"
                            G["boss_lock_timer"] = 0.26
                            G["boss_lock_start"] = (G["boss_x"], G["boss_y"] + H * 0.04)
                            G["boss_lock_target"] = (G["x"], G["y"])
                elif G["boss_state"] == "patrol":
                    G["boss_aim_angle"] = target_angle
                    if G["boss_state_timer"] <= 0:
                        if random.random() < 0.55:
                            burst_n = 3 if random.random() < 0.62 else random.choice([4, 5, 6])
                            G["boss_lock_remaining"] = burst_n
                            G["boss_lock_phase"] = "interrogate"
                            G["boss_lock_timer"] = 0.28
                            G["boss_lock_start"] = (G["boss_x"], G["boss_y"] + H * 0.04)
                            G["boss_lock_target"] = (G["x"], G["y"])
                            G["boss_state"] = "lock_barrage"
                            G["boss_state_timer"] = 5.0
                            if burst_n >= 5:
                                show_message(f"LOCK BARRAGE x{burst_n}!")
                        else:
                            cyc = int(G.get("boss_move_cycle", 0)) % 4
                            G["boss_move_cycle"] = int(G.get("boss_move_cycle", 0)) + 1
                            if cyc == 0:
                                G["boss_state"] = "telegraph"
                                G["boss_state_timer"] = 0.85
                                lanes_x = [W * 0.27, W * 0.38, W * 0.50, W * 0.62, W * 0.73]
                                for lx in random.sample(lanes_x, 3):
                                    G["boss_strikes"].append({"x": lx, "warn": 0.95, "bolt": 0.30, "hit": False})
                            elif cyc == 1:
                                # Sparks Move A: EMP Arc Wave
                                G["boss_emp_wave"] = {"y": G["boss_y"] + H * 0.06, "warn": 0.85, "active": 0.45, "hit": False}
                                show_message("SPARKS: EMP WAVE!")
                                G["boss_state"] = "cooldown"
                                G["boss_state_timer"] = 1.65
                            elif cyc == 2:
                                # Sparks Move B: Tesla Mines
                                for mx in (W * 0.31, W * 0.50, W * 0.69):
                                    G["boss_mines"].append({"x": mx, "y": G["boss_y"] + H * 0.06, "fuse": 2.4, "radius": 44, "hit": False})
                                show_message("SPARKS: TESLA MINES!")
                                G["boss_state"] = "cooldown"
                                G["boss_state_timer"] = 1.65
                            else:
                                # Sparks Move C: Capacitor Dash
                                old_bx, old_by = G["boss_x"], G["boss_y"]
                                target_bx = max(W * 0.26, min(W * 0.74, G["x"]))
                                G["boss_decoy"] = {"x": old_bx, "y": old_by, "target_x": target_bx, "timer": 0.85, "hit": False}
                                G["boss_strikes"].append({"x": old_bx, "warn": 0.45, "bolt": 0.30, "hit": False})
                                G["boss_x"] = target_bx
                                show_message("SPARKS: ARC BLINK!")
                                G["boss_state"] = "cooldown"
                                G["boss_state_timer"] = 1.55
                elif G["boss_state"] == "telegraph" and G["boss_state_timer"] <= 0:
                    G["boss_projectiles"].append({
                        "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                        "vx": math.cos(target_angle) * H * 0.18, "vy": math.sin(target_angle) * H * 0.18,
                        "kind": "green", "reflected": False,
                    })
                    G["boss_state"] = "cooldown"
                    G["boss_state_timer"] = 2.35
                elif G["boss_state"] == "cooldown" and G["boss_state_timer"] <= 0:
                    G["boss_state"] = "patrol"
                    G["boss_state_timer"] = 0.95
            elif b_kind == "blaze":
                if G["boss_state"] == "patrol":
                    G["boss_aim_angle"] = target_angle
                    if G["boss_state_timer"] <= 0:
                        G["boss_state"] = "telegraph"
                        G["boss_state_timer"] = 1.0
                        cyc = int(G.get("boss_move_cycle", 0)) % 4
                        G["boss_move_cycle"] = int(G.get("boss_move_cycle", 0)) + 1
                        if cyc == 0:
                            if random.random() < 0.55:
                                G["boss_flames"].append({"x": G["x"], "y": G["y"], "track": 0.75, "burst": 0.50, "hit": False})
                            else:
                                lanes_x = [W * 0.31, W * 0.43, W * 0.57, W * 0.69]
                                bx_lane = min(lanes_x, key=lambda lx: abs(lx - G["x"]))
                                G["boss_beam"] = {"x": bx_lane, "warn": 0.85, "active": 0.55, "hit": False}
                        elif cyc == 1:
                            # Blaze Move A: Magma Meteor Shower
                            for mx in random.sample([W * 0.28, W * 0.42, W * 0.58, W * 0.72], 3):
                                G["boss_meteor_warnings"].append({"x": mx, "y": G["y"] + random.uniform(-35, 35), "warn": 1.0, "blast": 0.40, "hit": False})
                            show_message("BLAZE: METEOR RAIN!")
                        elif cyc == 2:
                            # Blaze Move B: Cinder Nova Ring
                            G["boss_pulse_ring"] = {"x": G["boss_x"], "y": G["boss_y"] + H * 0.08, "radius": 24.0, "max_radius": W * 0.52, "hit": False}
                            show_message("BLAZE: CINDER NOVA!")
                        else:
                            # Blaze Move C: Furnace Slam Shockwaves
                            for sy_off in (H * 0.45, H * 0.68):
                                G["boss_shockwaves"].append({"y": sy_off, "warn": 0.85, "active": 0.35, "hit": False})
                            show_message("BLAZE: FURNACE SLAM!")
                elif G["boss_state"] == "telegraph" and G["boss_state_timer"] <= 0:
                    G["boss_projectiles"].append({
                        "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                        "vx": math.cos(target_angle) * H * 0.19, "vy": math.sin(target_angle) * H * 0.19,
                        "kind": "green", "reflected": False,
                    })
                    G["boss_state"] = "cooldown"
                    G["boss_state_timer"] = 1.75
                elif G["boss_state"] == "cooldown" and G["boss_state_timer"] <= 0:
                    G["boss_state"] = "patrol"
                    G["boss_state_timer"] = 0.85
            elif b_kind == "permafrost":
                if G["boss_state"] == "patrol":
                    G["boss_aim_angle"] = target_angle
                    if G["boss_state_timer"] <= 0:
                        G["boss_state"] = "telegraph"
                        G["boss_state_timer"] = 0.95
                        cyc = int(G.get("boss_move_cycle", 0)) % 4
                        G["boss_move_cycle"] = int(G.get("boss_move_cycle", 0)) + 1
                        if cyc == 0:
                            if random.random() < 0.55:
                                G["boss_shards"].append({
                                    "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                                    "vx": math.cos(target_angle) * H * 0.26, "vy": math.sin(target_angle) * H * 0.26,
                                    "phase": "orb", "timer": 1.15,
                                })
                            else:
                                lanes_x = [W * 0.31, W * 0.43, W * 0.57, W * 0.69]
                                for lx in random.sample(lanes_x, 2):
                                    G["boss_spike_lines"].append({"x": lx, "warn": 0.85, "active": 0.65, "hit": False})
                        elif cyc == 1:
                            # Permafrost Move A: Cryo Chrono Field
                            G["boss_chrono_field"] = {"x": G["x"], "y": G["y"], "radius": 92, "life": 2.4}
                            show_message("PERMAFROST: CRYO FIELD!")
                        elif cyc == 2:
                            # Permafrost Move B: Glacier Avalanche Walls
                            gap_lane = random.choice([0, 1, 2, 3])
                            lanes_x = [W * 0.31, W * 0.43, W * 0.57, W * 0.69]
                            for li, lx in enumerate(lanes_x):
                                if li != gap_lane:
                                    G["boss_spike_lines"].append({"x": lx, "warn": 0.95, "active": 0.70, "hit": False})
                            show_message("PERMAFROST: AVALANCHE!")
                        else:
                            # Permafrost Move C: Subzero Fan Volley
                            for off in (-0.48, -0.28, -0.10, 0.10, 0.28, 0.48):
                                ang = target_angle + off
                                G["boss_projectiles"].append({
                                    "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                                    "vx": math.cos(ang) * H * 0.46, "vy": math.sin(ang) * H * 0.46,
                                    "kind": "fire", "reflected": False,
                                })
                            show_message("PERMAFROST: SUBZERO FAN!")
                elif G["boss_state"] == "telegraph" and G["boss_state_timer"] <= 0:
                    G["boss_projectiles"].append({
                        "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                        "vx": math.cos(target_angle) * H * 0.19, "vy": math.sin(target_angle) * H * 0.19,
                        "kind": "green", "reflected": False,
                    })
                    G["boss_state"] = "cooldown"
                    G["boss_state_timer"] = 1.70
                elif G["boss_state"] == "cooldown" and G["boss_state_timer"] <= 0:
                    G["boss_state"] = "patrol"
                    G["boss_state_timer"] = 0.85
            else:
                if G["boss_state"] == "patrol":
                    G["boss_aim_angle"] = target_angle
                    if G["boss_state_timer"] <= 0:
                        G["boss_state"] = "telegraph"
                        long_windup = is_twin and (random.random() < 0.45)
                        G["boss_state_timer"] = 2.1 if long_windup else 1.05
                        G["boss_long_windup"] = long_windup
                elif G["boss_state"] == "telegraph":
                    G["boss_aim_angle"] = target_angle
                    if G["boss_state_timer"] <= 0:
                        cyc = int(G.get("boss_move_cycle", 0)) % 4
                        G["boss_move_cycle"] = int(G.get("boss_move_cycle", 0)) + 1
                        if cyc == 0:
                            _fire_vortex_volley(G["boss_x"], G["boss_y"], G["boss_aim_angle"], force_barrage=bool(is_twin and G.get("boss_long_windup", False)))
                        elif cyc == 1:
                            # Vortex Move A: Spiral Vortex Ring
                            for k in range(10):
                                ang = G["boss_timer"] * 1.4 + k * (2 * math.pi / 10.0)
                                G["boss_projectiles"].append({
                                    "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                                    "vx": math.cos(ang) * H * 0.42, "vy": math.sin(ang) * H * 0.42,
                                    "kind": "green" if k == 0 else "fire", "reflected": False,
                                })
                            show_message("VORTEX: SPIRAL RING!")
                        elif cyc == 2:
                            # Vortex Move B: Void Rifts
                            for rx in (W * 0.34, W * 0.66):
                                G["boss_void_rifts"].append({"x": rx, "y": H * 0.56, "life": 2.6, "radius": 46, "hit_cd": 0.0})
                            show_message("VORTEX: VOID RIFTS!")
                        else:
                            # Vortex Move C: Twin Sync Laser (or Eclipse Sweep)
                            if is_twin:
                                G["boss_twin_sync"] = {"x1": G["boss_x"], "y1": G["boss_y"], "x2": G["boss_twin_x"], "y2": G["boss_twin_y"], "warn": 0.85, "active": 0.55, "hit": False}
                                show_message("TWIN VORTEX: SYNC BEAM!")
                            else:
                                for off in (-0.36, -0.18, 0.0, 0.18, 0.36):
                                    ang = target_angle + off
                                    G["boss_projectiles"].append({
                                        "x": G["boss_x"], "y": G["boss_y"] + H * 0.05,
                                        "vx": math.cos(ang) * H * 0.58, "vy": math.sin(ang) * H * 0.58,
                                        "kind": "green" if off == 0.0 else "fire", "reflected": False,
                                    })
                                show_message("VORTEX: ECLIPSE SWEEP!")
                        play_sound("boost", cooldown=0.2)
                        G["boss_state"] = "cooldown"
                        G["boss_state_timer"] = 1.55 if is_twin else 0.90
                elif G["boss_state"] == "cooldown" and G["boss_state_timer"] <= 0:
                    G["boss_state"] = "patrol"
                    G["boss_state_timer"] = random.uniform(1.6, 2.5) if is_twin else random.uniform(0.65, 1.0)
        if is_twin and G.get("boss_twin_hp", 0) > 0:
            G["boss_twin_state_timer"] -= dt
            t_spd = W * (0.22 if G["boss_twin_state"] == "telegraph" else 0.50)
            G["boss_twin_x"] += G["boss_twin_dir"] * t_spd * dt
            if G["boss_twin_x"] < W * 0.25:
                G["boss_twin_x"] = W * 0.25
                G["boss_twin_dir"] = 1.0
            elif G["boss_twin_x"] > W * 0.75:
                G["boss_twin_x"] = W * 0.75
                G["boss_twin_dir"] = -1.0
            t_ang = math.atan2(G["y"] - G["boss_twin_y"], G["x"] - G["boss_twin_x"])
            if G["boss_twin_state"] == "patrol":
                G["boss_twin_aim_angle"] = t_ang
                if G["boss_twin_state_timer"] <= 0:
                    G["boss_twin_state"] = "telegraph"
                    G["boss_twin_state_timer"] = 1.45
            elif G["boss_twin_state"] == "telegraph":
                G["boss_twin_aim_angle"] = t_ang
                if G["boss_twin_state_timer"] <= 0:
                    _fire_vortex_volley(G["boss_twin_x"], G["boss_twin_y"], G["boss_twin_aim_angle"], force_barrage=False)
                    play_sound("boost", cooldown=0.2)
                    G["boss_twin_state"] = "cooldown"
                    G["boss_twin_state_timer"] = 1.9
            elif G["boss_twin_state"] == "cooldown" and G["boss_twin_state_timer"] <= 0:
                G["boss_twin_state"] = "patrol"
                G["boss_twin_state_timer"] = random.uniform(1.8, 2.8)
        for lb in G.get("boss_lock_bolts", [])[:]:
            lb["life"] -= dt
            if not lb["hit"]:
                x1, y1, x2, y2 = lb["x1"], lb["y1"], lb["x2"], lb["y2"]
                dx, dy = x2 - x1, y2 - y1
                denom = max(1.0, dx * dx + dy * dy)
                t_proj = max(0.0, min(1.0, ((G["x"] - x1) * dx + (G["y"] - y1) * dy) / denom))
                px, py = x1 + t_proj * dx, y1 + t_proj * dy
                if math.hypot(G["x"] - px, G["y"] - py) < W * 0.055:
                    lb["hit"] = True
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
            if lb["life"] <= 0:
                G["boss_lock_bolts"].remove(lb)
        for st in G.get("boss_strikes", [])[:]:
            if st["warn"] > 0:
                st["warn"] -= dt
            else:
                st["bolt"] -= dt
                if not st["hit"] and abs(G["x"] - st["x"]) < W * 0.05:
                    st["hit"] = True
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
                if st["bolt"] <= 0:
                    G["boss_strikes"].remove(st)
        for fl in G.get("boss_flames", [])[:]:
            if fl["track"] > 0:
                fl["track"] -= dt
                fl["x"] += (G["x"] - fl["x"]) * min(1.0, dt * 4.6)
                fl["y"] += (G["y"] - fl["y"]) * min(1.0, dt * 4.6)
            else:
                fl["burst"] -= dt
                if not fl["hit"] and math.hypot(G["x"] - fl["x"], G["y"] - fl["y"]) < 58:
                    fl["hit"] = True
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
                if fl["burst"] <= 0:
                    G["boss_flames"].remove(fl)
        bm = G.get("boss_beam")
        if bm:
            if bm["warn"] > 0:
                bm["warn"] -= dt
            else:
                bm["active"] -= dt
                if not bm["hit"] and abs(G["x"] - bm["x"]) < W * 0.068:
                    bm["hit"] = True
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
                if bm["active"] <= 0:
                    G["boss_beam"] = None
        for sh in G.get("boss_shards", [])[:]:
            if sh["phase"] == "orb":
                sh["x"] += sh["vx"] * dt
                sh["y"] += sh["vy"] * dt
                sh["timer"] -= dt
                if sh["timer"] <= 0:
                    spawned = []
                    for k in range(8):
                        ang = k * (math.pi / 4.0)
                        spawned.append({
                            "x": sh["x"], "y": sh["y"],
                            "vx": math.cos(ang) * H * 0.52,
                            "vy": math.sin(ang) * H * 0.52,
                            "phase": "shard", "timer": 1.6,
                        })
                    G["boss_shards"].remove(sh)
                    G["boss_shards"].extend(spawned)
            else:
                sh["x"] += sh["vx"] * dt
                sh["y"] += sh["vy"] * dt
                sh["timer"] -= dt
                if math.hypot(G["x"] - sh["x"], G["y"] - sh["y"]) < 24:
                    G["boss_shards"].remove(sh)
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
                elif sh["timer"] <= 0 or sh["y"] > H + 50:
                    G["boss_shards"].remove(sh)
        for sp_l in G.get("boss_spike_lines", [])[:]:
            if sp_l["warn"] > 0:
                sp_l["warn"] -= dt
            else:
                sp_l["active"] -= dt
                if not sp_l["hit"] and abs(G["x"] - sp_l["x"]) < W * 0.05:
                    sp_l["hit"] = True
                    if G["shield_time"] <= 0 and apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        if G["lives"] <= 0:
                            finish_game()
                            return
                if sp_l["active"] <= 0:
                    G["boss_spike_lines"].remove(sp_l)
        # Update new boss move hazards
        for mn in G.get("boss_mines", [])[:]:
            mn["fuse"] -= dt
            mn["y"] += H * 0.09 * dt
            if math.hypot(G["x"] - mn["x"], G["y"] - mn["y"]) < mn["radius"] or mn["fuse"] <= 0:
                if math.hypot(G["x"] - mn["x"], G["y"] - mn["y"]) < mn["radius"] + 16 and G["shield_time"] <= 0:
                    if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        finish_game()
                        return
                G["boss_mines"].remove(mn)
        emp = G.get("boss_emp_wave")
        if emp:
            if emp["warn"] > 0:
                emp["warn"] -= dt
            else:
                emp["active"] -= dt
                if not emp["hit"] and abs(G["y"] - emp["y"]) < 34 and G["shield_time"] <= 0:
                    emp["hit"] = True
                    if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        finish_game()
                        return
                if emp["active"] <= 0:
                    G["boss_emp_wave"] = None
        dec = G.get("boss_decoy")
        if dec:
            dec["timer"] -= dt
            if not dec["hit"] and math.hypot(G["x"] - dec["x"], G["y"] - dec["y"]) < 42 and G["shield_time"] <= 0:
                dec["hit"] = True
                if apply_car_damage(1, fatal_fx=(G["lives"] <= 0)):
                    finish_game()
                    return
            if dec["timer"] <= 0:
                G["boss_decoy"] = None
        ring = G.get("boss_pulse_ring")
        if ring:
            ring["radius"] += W * 0.55 * dt
            dist_r = abs(math.hypot(G["x"] - ring["x"], G["y"] - ring["y"]) - ring["radius"])
            if not ring["hit"] and dist_r < 22 and G["shield_time"] <= 0:
                ring["hit"] = True
                if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                    finish_game()
                    return
            if ring["radius"] >= ring["max_radius"]:
                G["boss_pulse_ring"] = None
        for mw in G.get("boss_meteor_warnings", [])[:]:
            if mw["warn"] > 0:
                mw["warn"] -= dt
            else:
                mw["blast"] -= dt
                if not mw["hit"] and math.hypot(G["x"] - mw["x"], G["y"] - mw["y"]) < 54 and G["shield_time"] <= 0:
                    mw["hit"] = True
                    if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        finish_game()
                        return
                if mw["blast"] <= 0:
                    G["boss_meteor_warnings"].remove(mw)
        for sw in G.get("boss_shockwaves", [])[:]:
            if sw["warn"] > 0:
                sw["warn"] -= dt
            else:
                sw["active"] -= dt
                if not sw["hit"] and abs(G["y"] - sw["y"]) < 26 and G["shield_time"] <= 0:
                    sw["hit"] = True
                    if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                        finish_game()
                        return
                if sw["active"] <= 0:
                    G["boss_shockwaves"].remove(sw)
        cf = G.get("boss_chrono_field")
        if cf:
            cf["life"] -= dt
            if math.hypot(G["x"] - cf["x"], G["y"] - cf["y"]) < cf["radius"]:
                G["x"] -= G["steer_x"] * W * 0.16 * speed * dt
            if cf["life"] <= 0:
                G["boss_chrono_field"] = None
        for vr in G.get("boss_void_rifts", [])[:]:
            vr["life"] -= dt
            vr["hit_cd"] = max(0.0, vr["hit_cd"] - dt)
            if vr["hit_cd"] <= 0 and math.hypot(G["x"] - vr["x"], G["y"] - vr["y"]) < vr["radius"]:
                vr["hit_cd"] = 0.85
                if G["shield_time"] <= 0 and apply_car_damage(1, fatal_fx=(G["lives"] <= 0)):
                    finish_game()
                    return
            if vr["life"] <= 0:
                G["boss_void_rifts"].remove(vr)
        ts = G.get("boss_twin_sync")
        if ts:
            ts["x1"], ts["y1"] = G["boss_x"], G["boss_y"]
            ts["x2"], ts["y2"] = G["boss_twin_x"], G["boss_twin_y"]
            if ts["warn"] > 0:
                ts["warn"] -= dt
            else:
                ts["active"] -= dt
                if not ts["hit"] and G["shield_time"] <= 0:
                    x1, y1, x2, y2 = ts["x1"], ts["y1"], ts["x2"], ts["y2"]
                    dx, dy = x2 - x1, y2 - y1
                    denom = max(1.0, dx * dx + dy * dy)
                    t_p = max(0.0, min(1.0, ((G["x"] - x1) * dx + (G["y"] - y1) * dy) / denom))
                    if math.hypot(G["x"] - (x1 + t_p * dx), G["y"] - (y1 + t_p * dy)) < 36:
                        ts["hit"] = True
                        if apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0)):
                            finish_game()
                            return
                if ts["active"] <= 0:
                    G["boss_twin_sync"] = None
        for proj in G["boss_projectiles"][:]:
            proj["x"] += proj["vx"] * dt
            proj["y"] += proj["vy"] * dt
            p_rect = pygame.Rect(int(proj["x"] - 20), int(proj["y"] - 20), 40, 40)
            if not proj["reflected"]:
                if player_rect.colliderect(p_rect):
                    if proj["kind"] == "green":
                        proj["reflected"] = True
                        if is_twin and G.get("boss_hp", 0) <= 0 and G.get("boss_twin_hp", 0) > 0:
                            target_x, target_y = G["boss_twin_x"], G["boss_twin_y"]
                        else:
                            target_x, target_y = G["boss_x"], G["boss_y"]
                        dx_b = target_x - proj["x"]
                        dy_b = target_y - proj["y"]
                        dist_b = max(1.0, math.hypot(dx_b, dy_b))
                        spd_r = H * 0.92
                        proj["vx"] = (dx_b / dist_b) * spd_r
                        proj["vy"] = (dy_b / dist_b) * spd_r
                        play_sound("shield", cooldown=0.1)
                        show_message("HIT BACK!")
                    else:
                        G["boss_projectiles"].remove(proj)
                        if G["shield_time"] <= 0:
                            apply_car_damage(boss_dmg, fatal_fx=(G["lives"] <= 0))
                            if G["lives"] <= 0:
                                finish_game()
                                return
                elif proj["x"] < -60 or proj["x"] > W + 60 or proj["y"] < -60 or proj["y"] > H + 60:
                    G["boss_projectiles"].remove(proj)
            else:
                hit_boss = False
                if G.get("boss_hp", 0) > 0:
                    boss_hit_rect = pygame.Rect(int(G["boss_x"] - W * 0.16), int(G["boss_y"] - H * 0.06), int(W * 0.32), int(H * 0.12))
                    if boss_hit_rect.colliderect(p_rect):
                        G["boss_hp"] = max(0, G["boss_hp"] - 1)
                        hit_boss = True
                        show_message(f"BOSS HIT! {G['boss_hp']}/{G['boss_max_hp']} HP")
                if (not hit_boss) and is_twin and G.get("boss_twin_hp", 0) > 0:
                    twin_rect = pygame.Rect(int(G["boss_twin_x"] - W * 0.16), int(G["boss_twin_y"] - H * 0.06), int(W * 0.32), int(H * 0.12))
                    if twin_rect.colliderect(p_rect):
                        G["boss_twin_hp"] = max(0, G["boss_twin_hp"] - 1)
                        hit_boss = True
                        show_message(f"TWIN HIT! {G['boss_twin_hp']}/{G['boss_twin_max_hp']} HP")
                if hit_boss:
                    G["boss_projectiles"].remove(proj)
                    play_sound("hit", cooldown=0.1)
                elif proj["x"] < -80 or proj["x"] > W + 80 or proj["y"] < -80 or proj["y"] > H + 80:
                    G["boss_projectiles"].remove(proj)
        all_defeated = (G["boss_hp"] <= 0) and (not is_twin or G.get("boss_twin_hp", 0) <= 0)
        if all_defeated:
            boss_name = G.get("boss_name", "VORTEX X")
            G["boss_active"] = False
            G["boss_twin"] = False
            G["boss_projectiles"] = []
            G["boss_strikes"] = []
            G["boss_flames"] = []
            G["boss_beam"] = None
            G["boss_shards"] = []
            G["boss_spike_lines"] = []
            G["CREDITS"] = min(MAX_CURRENCY, G["CREDITS"] + (25000 if is_twin else 5000))
            data["DIAMONDS"] = min(MAX_CURRENCY, data["DIAMONDS"] + (250 if is_twin else 50))
            add_xp(500 if is_twin else 150)
            G["boss_won"] = True
            show_message(f"{boss_name} DEFEATED!")
            play_sound("level", cooldown=0.2)
            finish_game()
            return
def draw_game():
    UI_RECTS.clear()
    buttons.clear()
    draw_background()
    draw_trails()
    for obs in G.get("obstacles", []):
        draw_obstacle(obs)
    for p in G.get("pickups", []):
        px, py = int(p["x"]), int(p["y"])
        kind = p.get("type", "coin")
        if kind == "diamond":
            pts = [(px, py - 14), (px + 12, py), (px, py + 14), (px - 12, py)]
            pygame.draw.polygon(screen, CYAN, pts)
            pygame.draw.polygon(screen, WHITE, pts, 2)
        elif kind == "heart":
            pygame.draw.circle(screen, RED, (px, py), 12)
            pygame.draw.circle(screen, WHITE, (px, py), 12, 2)
            draw_text("+", px, py, 14, WHITE)
        elif kind == "boost":
            pygame.draw.circle(screen, GOLD, (px, py), 12)
            pygame.draw.circle(screen, WHITE, (px, py), 12, 2)
            draw_text("N", px, py, 12, BLACK)
        else:
            pygame.draw.circle(screen, YELLOW, (px, py), 11)
            pygame.draw.circle(screen, GOLD, (px, py), 11, 2)
    for mk in G.get("medkits", []):
        mx, my = int(mk["x"]), int(mk["y"])
        mrect = pygame.Rect(mx - 16, my - 16, 32, 32)
        pygame.draw.rect(screen, (24, 34, 48), mrect, border_radius=7)
        pygame.draw.rect(screen, GREEN, mrect, 2, border_radius=7)
        pygame.draw.rect(screen, WHITE, (mx - 3, my - 9, 6, 18), border_radius=2)
        pygame.draw.rect(screen, WHITE, (mx - 9, my - 3, 18, 6), border_radius=2)
    skin_color = SKINS[max(0, min(int(data.get("skin", 0)), len(SKINS) - 1))]["color"]
    car_color = RED if G.get("car_hit_flash", 0.0) > 0.0 else skin_color
    car_rect = draw_car(G.get("x", W * 0.5), G.get("y", H * 0.73), car_color, 1.0)
    if G.get("shield_time", 0) > 0:
        pygame.draw.rect(screen, CYAN, car_rect.inflate(14, 14), 3, border_radius=18)
    if G.get("boss_active", False):
        bx, by = int(G["boss_x"]), int(G["boss_y"])
        bw, bh = int(W * 0.30), int(H * 0.10)
        brect = pygame.Rect(bx - bw // 2, by - bh // 2, bw, bh)
        if G.get("boss_state") == "telegraph":
            ang = G.get("boss_aim_angle", math.pi * 0.5)
            pygame.draw.line(screen, RED, (bx, by), (bx + math.cos(ang) * H * 0.75, by + math.sin(ang) * H * 0.75), 3)
            pygame.draw.circle(screen, GOLD, (int(bx + math.cos(ang) * 48), int(by + math.sin(ang) * 48)), 8)
        b_kind_d = G.get("boss_kind", "vortex")
        ang = G.get("boss_aim_angle", math.pi * 0.5)
        if b_kind_d == "sparks":
            prong_l = pygame.Rect(brect.left - 18, brect.top - 6, 18, brect.height + 12)
            prong_r = pygame.Rect(brect.right, brect.top - 6, 18, brect.height + 12)
            pygame.draw.rect(screen, (28, 34, 62), prong_l, border_radius=5)
            pygame.draw.rect(screen, (28, 34, 62), prong_r, border_radius=5)
            pygame.draw.rect(screen, YELLOW, prong_l, 2, border_radius=5)
            pygame.draw.rect(screen, YELLOW, prong_r, 2, border_radius=5)
            pygame.draw.rect(screen, (18, 28, 56), brect, border_radius=8)
            pygame.draw.rect(screen, CYAN, brect, 3, border_radius=8)
            pygame.draw.line(screen, YELLOW, (prong_l.centerx, prong_l.top + 6), (brect.left + 8, by), 3)
            pygame.draw.line(screen, YELLOW, (prong_r.centerx, prong_r.top + 6), (brect.right - 8, by), 3)
            pygame.draw.circle(screen, YELLOW if G.get("boss_lock_phase") != "idle" else CYAN, (bx, by), 16)
            pygame.draw.circle(screen, WHITE, (bx, by), 6)
        elif b_kind_d == "blaze":
            for sx_off in (-bw // 3, bw // 3):
                pygame.draw.rect(screen, (55, 22, 18), (bx + sx_off - 7, brect.top - 16, 14, 18), border_radius=3)
                pygame.draw.circle(screen, (255, 130, 30), (bx + sx_off, brect.top - 20), 6)
            ram_pts = [(brect.left - 10, brect.bottom + 14), (bx, brect.bottom + 26), (brect.right + 10, brect.bottom + 14)]
            pygame.draw.polygon(screen, (220, 75, 20), ram_pts)
            pygame.draw.rect(screen, (72, 18, 16), brect, border_radius=10)
            pygame.draw.rect(screen, GOLD, brect, 3, border_radius=10)
            pygame.draw.rect(screen, (255, 95, 25), (brect.x + 12, by - 8, bw - 24, 16), border_radius=5)
        elif b_kind_d == "permafrost":
            pts = [
                (bx, brect.top - 14),
                (brect.right + 16, by),
                (bx, brect.bottom + 18),
                (brect.left - 16, by),
            ]
            pygame.draw.polygon(screen, (24, 78, 118), pts)
            pygame.draw.polygon(screen, (175, 245, 255), pts, 3)
            pygame.draw.circle(screen, WHITE, (bx, by), 13)
            pygame.draw.circle(screen, (90, 210, 255), (bx, by), 13, 3)
        else:
            pygame.draw.rect(screen, (22, 8, 42), brect.inflate(14, 10), border_radius=18)
            pygame.draw.rect(screen, PINK, brect.inflate(14, 10), 2, border_radius=18)
            pygame.draw.rect(screen, (48, 12, 68), brect, border_radius=14)
            pygame.draw.rect(screen, CYAN, brect, 3, border_radius=14)
            pygame.draw.circle(screen, RED if G.get("boss_state") == "telegraph" else GOLD, (bx, by), 18)
            pygame.draw.circle(screen, WHITE, (int(bx + math.cos(ang) * 14), int(by + math.sin(ang) * 12)), 7)
        lp = G.get("boss_lock_phase", "idle")
        if lp in ("interrogate", "lock"):
            s_pt = G.get("boss_lock_start", (bx, by))
            t_pt = G.get("boss_lock_target", (G["x"], G["y"]))
            col_l = RED if lp == "interrogate" else GOLD
            pygame.draw.line(screen, col_l, (int(s_pt[0]), int(s_pt[1])), (int(t_pt[0]), int(t_pt[1])), 3 if lp == "interrogate" else 5)
            pygame.draw.circle(screen, col_l, (int(t_pt[0]), int(t_pt[1])), 12 if lp == "lock" else 7, 2)
        for lb in G.get("boss_lock_bolts", []):
            pygame.draw.line(screen, CYAN, (int(lb["x1"]), int(lb["y1"])), (int(lb["x2"]), int(lb["y2"])), 9)
            pygame.draw.line(screen, WHITE, (int(lb["x1"]), int(lb["y1"])), (int(lb["x2"]), int(lb["y2"])), 4)
        max_hp = max(1, int(G.get("boss_max_hp", 5)))
        if G.get("boss_twin", False):
            if G.get("boss_twin_hp", 0) > 0:
                tx, ty = int(G["boss_twin_x"]), int(G["boss_twin_y"])
                trect = pygame.Rect(tx - bw // 2, ty - bh // 2, bw, bh)
                if G.get("boss_twin_state") == "telegraph":
                    tang = G.get("boss_twin_aim_angle", math.pi * 0.5)
                    pygame.draw.line(screen, RED, (tx, ty), (tx + math.cos(tang) * H * 0.75, ty + math.sin(tang) * H * 0.75), 3)
                pygame.draw.rect(screen, (32, 8, 52), trect.inflate(14, 10), border_radius=18)
                pygame.draw.rect(screen, GOLD, trect.inflate(14, 10), 2, border_radius=18)
                pygame.draw.rect(screen, (72, 14, 48), trect, border_radius=14)
                pygame.draw.rect(screen, PINK, trect, 3, border_radius=14)
                pygame.draw.circle(screen, RED, (tx, ty), 18)
                pygame.draw.circle(screen, WHITE, (tx, ty), 7)
            draw_text(f"A:{G.get('boss_hp',0)}/{max_hp}  |  B:{G.get('boss_twin_hp',0)}/{max(1,int(G.get('boss_twin_max_hp',15)))}", W * 0.5, by - bh // 2 - 16, 14, GOLD)
        else:
            draw_text(f"{G.get('boss_name', 'VORTEX X')}  [{G.get('boss_hp', 0)}/{max_hp}]", W * 0.5, by - bh // 2 - 16, 15, GOLD)
        total_hp = G.get("boss_hp", 0) + (G.get("boss_twin_hp", 0) if G.get("boss_twin", False) else 0)
        total_max = max_hp + (int(G.get("boss_twin_max_hp", 15)) if G.get("boss_twin", False) else 0)
        hp_ratio = max(0.0, min(1.0, total_hp / max(1, total_max)))
        bar_w, bar_x, bar_y = int(W * 0.68), int(W * 0.16), int(H * 0.295)
        pygame.draw.rect(screen, DARK, (bar_x, bar_y, bar_w, 13), border_radius=6)
        pygame.draw.rect(screen, RED, (bar_x, bar_y, int(bar_w * hp_ratio), 13), border_radius=6)
        pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_w, 13), 2, border_radius=6)
        for st in G.get("boss_strikes", []):
            sx = int(st["x"])
            if st["warn"] > 0:
                pygame.draw.line(screen, YELLOW, (sx, int(H * 0.14)), (sx, int(H * 0.90)), 2)
            else:
                pygame.draw.line(screen, CYAN, (sx, int(H * 0.14)), (sx, int(H * 0.90)), 8)
                pygame.draw.line(screen, WHITE, (sx, int(H * 0.14)), (sx, int(H * 0.90)), 3)
        for fl in G.get("boss_flames", []):
            fx, fy = int(fl["x"]), int(fl["y"])
            if fl["track"] > 0:
                pygame.draw.circle(screen, RED, (fx, fy), 34, 3)
            else:
                pygame.draw.circle(screen, (255, 90, 20), (fx, fy), 46)
                pygame.draw.circle(screen, YELLOW, (fx, fy), 24)
        bm = G.get("boss_beam")
        if bm:
            bx_l, bw_l = int(bm["x"]), int(W * 0.15)
            if bm["warn"] > 0:
                pygame.draw.rect(screen, RED, (bx_l - bw_l // 2, int(H * 0.14), bw_l, int(H * 0.78)), 3)
            else:
                pygame.draw.rect(screen, (255, 80, 20), (bx_l - bw_l // 2, int(H * 0.14), bw_l, int(H * 0.78)))
                pygame.draw.rect(screen, YELLOW, (bx_l - bw_l // 4, int(H * 0.14), bw_l // 2, int(H * 0.78)))
        for sh in G.get("boss_shards", []):
            sx, sy = int(sh["x"]), int(sh["y"])
            if sh["phase"] == "orb":
                pygame.draw.circle(screen, (90, 220, 255), (sx, sy), 15)
                pygame.draw.circle(screen, WHITE, (sx, sy), 15, 2)
            else:
                pts = [(sx, sy - 10), (sx + 8, sy), (sx, sy + 10), (sx - 8, sy)]
                pygame.draw.polygon(screen, (160, 245, 255), pts)
        for sp_l in G.get("boss_spike_lines", []):
            lx = int(sp_l["x"])
            if sp_l["warn"] > 0:
                pygame.draw.line(screen, RED, (lx, int(H * 0.14)), (lx, int(H * 0.90)), 7)
            else:
                for sy_i in range(int(H * 0.20), int(H * 0.88), 54):
                    pts = [(lx, sy_i - 22), (lx + 18, sy_i + 18), (lx - 18, sy_i + 18)]
                    pygame.draw.polygon(screen, (130, 235, 255), pts)
                    pygame.draw.polygon(screen, WHITE, pts, 2)
        for mn in G.get("boss_mines", []):
            pygame.draw.circle(screen, (35, 30, 55), (int(mn["x"]), int(mn["y"])), 16)
            pygame.draw.circle(screen, YELLOW, (int(mn["x"]), int(mn["y"])), 16, 3)
            pygame.draw.circle(screen, CYAN, (int(mn["x"]), int(mn["y"])), 6)
        emp = G.get("boss_emp_wave")
        if emp:
            ey = int(emp["y"])
            if emp["warn"] > 0:
                pygame.draw.line(screen, CYAN, (int(W * 0.18), ey), (int(W * 0.82), ey), 3)
            else:
                pygame.draw.rect(screen, (30, 210, 255), (int(W * 0.18), ey - 18, int(W * 0.64), 36), border_radius=8)
                pygame.draw.line(screen, WHITE, (int(W * 0.18), ey), (int(W * 0.82), ey), 4)
        dec = G.get("boss_decoy")
        if dec:
            pygame.draw.circle(screen, CYAN, (int(dec["x"]), int(dec["y"])), 34, 4)
            pygame.draw.circle(screen, YELLOW, (int(dec["x"]), int(dec["y"])), 14)
        ring = G.get("boss_pulse_ring")
        if ring:
            pygame.draw.circle(screen, (255, 110, 30), (int(ring["x"]), int(ring["y"])), int(ring["radius"]), 5)
        for mw in G.get("boss_meteor_warnings", []):
            mx, my = int(mw["x"]), int(mw["y"])
            if mw["warn"] > 0:
                pygame.draw.circle(screen, RED, (mx, my), 46, 3)
            else:
                pygame.draw.circle(screen, (255, 85, 20), (mx, my), 54)
                pygame.draw.circle(screen, YELLOW, (mx, my), 26)
        for sw in G.get("boss_shockwaves", []):
            sy = int(sw["y"])
            if sw["warn"] > 0:
                pygame.draw.line(screen, GOLD, (int(W * 0.18), sy), (int(W * 0.82), sy), 3)
            else:
                pygame.draw.rect(screen, (255, 95, 25), (int(W * 0.18), sy - 16, int(W * 0.64), 32))
        cf = G.get("boss_chrono_field")
        if cf:
            pygame.draw.circle(screen, (130, 235, 255), (int(cf["x"]), int(cf["y"])), int(cf["radius"]), 3)
        for vr in G.get("boss_void_rifts", []):
            pygame.draw.circle(screen, (135, 30, 225), (int(vr["x"]), int(vr["y"])), int(vr["radius"]))
            pygame.draw.circle(screen, PINK, (int(vr["x"]), int(vr["y"])), int(vr["radius"]), 3)
        ts = G.get("boss_twin_sync")
        if ts:
            col_s = RED if ts["warn"] > 0 else CYAN
            pygame.draw.line(screen, col_s, (int(ts["x1"]), int(ts["y1"])), (int(ts["x2"]), int(ts["y2"])), 4 if ts["warn"] > 0 else 12)
        for proj in G.get("boss_projectiles", []):
            px, py = int(proj["x"]), int(proj["y"])
            if proj["reflected"]:
                pygame.draw.circle(screen, GREEN, (px, py), 15)
                pygame.draw.circle(screen, WHITE, (px, py), 15, 3)
            elif proj["kind"] == "green":
                pygame.draw.circle(screen, (20, 255, 110), (px, py), 18)
                pygame.draw.circle(screen, WHITE, (px, py), 18, 3)
                draw_text("PARRY", px, py - 24, 11, GREEN)
            else:
                pygame.draw.circle(screen, (255, 90, 20), (px, py), 14)
                pygame.draw.circle(screen, YELLOW, (px, py), 7)
    hud_rect = pygame.Rect(int(W * 0.04), int(H * 0.02), int(W * 0.71), int(H * 0.095))
    draw_panel(hud_rect, fill=(14, 10, 34), border=CYAN, width=2, radius=12)
    draw_text(
        f"PTS {G.get('points', 0)}  |  LIVES {G.get('lives', 0)}  |  LV {data.get('player_level', 1)}",
        hud_rect.centerx, hud_rect.y + hud_rect.height * 0.34, 13, WHITE
    )
    extra_hud = ""
    if G.get("mode") == "campaign":
        lvl = LEVELS[max(0, min(G.get("level", 0), len(LEVELS) - 1))]
        if lvl["target"] < 100_000_000:
            extra_hud = f"  |  TGT {lvl['target']}"
    draw_text(
        f"CR {format_currency(G.get('CREDITS', 0))}  |  N:{G.get('boost_count', 0)}  S:{G.get('shield_count', 0)}  M:{G.get('medkit_count', 0)}{extra_hud}",
        hud_rect.centerx, hud_rect.y + hud_rect.height * 0.72, 12, GOLD
    )
    if G.get("heal_channel", 0.0) > 0:
        dur = max(0.1, float(G.get("heal_duration", 1.6)))
        prog = max(0.0, min(1.0, 1.0 - (G["heal_channel"] / dur)))
        hb = pygame.Rect(int(W * 0.24), int(H * 0.62), int(W * 0.52), 14)
        pygame.draw.rect(screen, DARK, hb, border_radius=6)
        pygame.draw.rect(screen, GREEN, (hb.x, hb.y, int(hb.w * prog), hb.h), border_radius=6)
        pygame.draw.rect(screen, WHITE, hb, 2, border_radius=6)
        draw_text(f"HEALING {int(prog * 100)}%", W * 0.5, hb.y - 12, 12, GREEN)
    draw_joystick()
    add_button("MEDKIT", (W * 0.68, H * 0.69, W * 0.27, H * 0.07), PINK, 13)
    medkit_lbl = f"MED {ABILITY_COOLDOWNS['medkit']:.1f}s" if ABILITY_COOLDOWNS["medkit"] > 0 else f"MEDKIT ({G.get('medkit_count', 0)})"
    draw_text(medkit_lbl, W * 0.815, H * 0.725, 11, WHITE)
    add_button("NITRO", (W * 0.68, H * 0.78, W * 0.27, H * 0.075), CYAN, 15)
    if ABILITY_COOLDOWNS["nitro"] > 0:
        draw_text(f"NITRO {ABILITY_COOLDOWNS['nitro']:.1f}s", W * 0.815, H * 0.842, 10, GOLD)
    add_button("SHIELD", (W * 0.68, H * 0.87, W * 0.27, H * 0.075), GREEN, 15)
    if ABILITY_COOLDOWNS["shield"] > 0:
        draw_text(f"SHIELD {ABILITY_COOLDOWNS['shield']:.1f}s", W * 0.815, H * 0.932, 10, GOLD)
    draw_death_effect()
    add_button("PAUSE", (W * 0.78, H * 0.025, W * 0.18, H * 0.055), PINK, 14)
TUTORIAL_BARRY_LESSONS = [
    ("DRIVING", "Use the left stick to move. Dodge cars. Tap NITRO and SHIELD to use them."),
    ("BOSS FIGHT", "A boss comes every 5,000 pts. Hit GREEN balls to send them back!"),
    ("UPGRADES", "Go to GARAGE > UPGRADES to make your car better."),
    ("DAILY GIFTS", "Tap DAILY every day for free coins and gems."),
    ("SHOP", "Go to SHOP to buy items and open chests."),
    ("LOOKS & CODES", "Change your car in GARAGE, read the JOURNAL, and use PROMO codes."),
    ("VEHICLES", "Watch out for fast ambulances and biome hazards on the road!"),
]
barry_popup_active = False
barry_lesson_idx = 0
def open_tutorial_barry(idx=0):
    global barry_popup_active, barry_lesson_idx
    barry_lesson_idx = max(0, min(len(TUTORIAL_BARRY_LESSONS) - 1, int(idx)))
    barry_popup_active = True
_BARRY_OVERLAY_CACHE = {}
def draw_tutorial_barry_overlay():
    if not barry_popup_active:
        return
    k = (W, H, barry_lesson_idx)
    cached = _BARRY_OVERLAY_CACHE.get(k)
    if cached is not None:
        screen.blit(cached, (0, 0))
        return
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))
    card = pygame.Rect(int(W * 0.07), int(H * 0.22), int(W * 0.86), int(H * 0.56))
    draw_panel(card, fill=(16, 12, 42), border=GOLD, width=3, radius=18)
    bx, by = int(card.x + W * 0.085), int(card.y + H * 0.085)
    avatar_r = 26
    pygame.draw.circle(screen, (36, 40, 62), (bx, by), avatar_r)
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(bx - avatar_r, by - avatar_r, avatar_r * 2, avatar_r * 2))
    pygame.draw.circle(screen, (170, 182, 205), (bx, by + int(avatar_r * 1.18)), int(avatar_r * 0.82))
    pygame.draw.circle(screen, (215, 224, 240), (bx, by - int(avatar_r * 0.16)), int(avatar_r * 0.34))
    screen.set_clip(old_clip)
    pygame.draw.circle(screen, CYAN, (bx, by), avatar_r, 3)
    draw_text("TUTORIAL BARRY", W * 0.58, card.y + H * 0.065, 20, GOLD)
    title, desc = TUTORIAL_BARRY_LESSONS[barry_lesson_idx]
    draw_text(f"{barry_lesson_idx + 1}/{len(TUTORIAL_BARRY_LESSONS)} - {title}", W * 0.58, card.y + H * 0.115, 12, CYAN)
    words = desc.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if len(test) > 36:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    msg_box = pygame.Rect(int(card.x + W * 0.04), int(card.y + H * 0.175), int(card.w - W * 0.08), int(card.h * 0.52))
    draw_panel(msg_box, fill=(11, 9, 28), border=CYAN, width=2, radius=12)
    for i, line in enumerate(lines[:5]):
        draw_text(line, msg_box.centerx, msg_box.y + msg_box.h * (0.20 + i * 0.15), 14, WHITE)
    menu_button("PREV", (W * 0.11, card.bottom - H * 0.11, W * 0.24, H * 0.065), PURPLE, 14)
    next_label = "NEXT" if barry_lesson_idx < len(TUTORIAL_BARRY_LESSONS) - 1 else "DONE"
    menu_button(next_label, (W * 0.38, card.bottom - H * 0.11, W * 0.24, H * 0.065), GREEN, 14)
    menu_button("CLOSE", (W * 0.65, card.bottom - H * 0.11, W * 0.24, H * 0.065), RED, 14)
def draw_xp_bar(x, y, width, height):
    needed = xp_required(data["player_level"])
    progress = min(1.0, data["xp"] / needed)
    pygame.draw.rect(screen, DARK, (x, y, width, height), border_radius=6)
    pygame.draw.rect(screen, CYAN, (x, y, int(width * progress), height), border_radius=6)
    pygame.draw.rect(screen, WHITE, (x, y, width, height), 2, border_radius=6)
def draw_main_menu():
    begin_menu()
    draw_spiral_badge(W * 0.5, H * 0.065, radius=16, color=CYAN)
    draw_text("AM SHU LA MA Studios", W * 0.5, H * 0.105, 12, GOLD)
    draw_text("LINGER CAR", W * 0.5, H * 0.175, 37, CYAN)
    draw_text("NEON CITY", W * 0.5, H * 0.23, 25, PINK)
    draw_car(W * 0.5, H * 0.37, CYAN, 1.5)
    draw_text("BEST: " + str(data["best"]), W * 0.5, H * 0.47, 19, GOLD)
    menu_button("PLAY", (W * 0.14, H * 0.53, W * 0.46, H * 0.07), CYAN, 21)
    menu_button("JOURNAL", (W * 0.62, H * 0.53, W * 0.24, H * 0.07), GOLD, 13)
    menu_button("CAMPAIGN", (W * 0.14, H * 0.62, W * 0.72, H * 0.065), PURPLE, 18)
    menu_button("GARAGE", (W * 0.2, H * 0.705, W * 0.28, H * 0.065), PINK, 16)
    menu_button("SHOP", (W * 0.52, H * 0.705, W * 0.28, H * 0.065), GOLD, 16)
    menu_button("DAILY", (W * 0.2, H * 0.79, W * 0.28, H * 0.065), GREEN, 16)
    menu_button("PROMO", (W * 0.52, H * 0.79, W * 0.28, H * 0.065), CYAN, 16)
    menu_button("BARRY", (W * 0.14, H * 0.875, W * 0.35, H * 0.06), GOLD, 13)
    menu_button("SETTINGS", (W * 0.51, H * 0.875, W * 0.35, H * 0.06), GREY, 13)
    draw_xp_bar(W * 0.2, H * 0.96, W * 0.6, H * 0.018)
DAILY_REWARDS = [
    {"CREDITS": 10, "DIAMONDS": 0},
    {"CREDITS": 15, "DIAMONDS": 0},
    {"CREDITS": 20, "DIAMONDS": 0},
    {"CREDITS": 25, "DIAMONDS": 0},
    {"CREDITS": 30, "DIAMONDS": 1},
    {"CREDITS": 50, "DIAMONDS": 5},
    {"CREDITS": 100, "DIAMONDS": 10},
]
def claim_daily_reward():
    now = time.time()
    last_claim = float(data.get("last_daily_time", 0.0))
    if last_claim > 0 and now - last_claim < 86400:
        remaining = int(86400 - (now - last_claim))
        show_message(f"Come back in {remaining // 3600}h {(remaining % 3600) // 60}m!")
        return
    if last_claim > 0 and now - last_claim < 172800:
        data["daily_streak"] = data.get("daily_streak", 0) + 1
    else:
        data["daily_streak"] = 0
    reward = DAILY_REWARDS[data["daily_streak"] % 7]
    data["CREDITS"] += reward["CREDITS"]
    data["DIAMONDS"] += reward["DIAMONDS"]
    data["last_daily_time"] = now
    if save_data():
        if reward["DIAMONDS"] > 0:
            show_message(f"Daily reward: {reward['DIAMONDS']} DIAMONDS!")
        else:
            show_message(f"Daily reward: {reward['CREDITS']} CREDITS!")
    else:
        show_message("Save failed! Try again.")
def draw_daily():
    begin_menu()
    draw_header("DAILY REWARDS")
    now = time.time()
    last_claim = float(data.get("last_daily_time", 0.0))
    elapsed = now - last_claim
    next_day = (data.get("daily_streak", 0) + 1) % 7 if (last_claim > 0 and elapsed < 172800) else 0
    for i, reward in enumerate(DAILY_REWARDS):
        y = H * (0.25 + i * 0.075)
        color = CYAN if i == next_day else PURPLE
        reward_text = f"{reward['DIAMONDS']} DIAMONDS" if reward["DIAMONDS"] > 0 else f"{reward['CREDITS']} CREDITS"
        pygame.draw.rect(screen, color, (W * 0.16, y, W * 0.68, H * 0.055), 2, border_radius=8)
        draw_text(f"DAY {i + 1}  -  {reward_text}", W * 0.5, y + H * 0.027, 16, WHITE)
    if last_claim > 0 and elapsed < 86400:
        remaining = int(86400 - elapsed)
        button_text = f"WAIT {remaining // 3600}H {(remaining % 3600) // 60}M"
    else:
        button_text = "CLAIM REWARD"
    menu_button(button_text, (W * 0.2, H * 0.81, W * 0.6, H * 0.065), GREEN, 18)
    menu_button("BACK", (W * 0.2, H * 0.9, W * 0.6, H * 0.06), GREY, 17)
campaign_stage = None
def draw_campaign():
    begin_menu()
    if campaign_stage is None:
        draw_header("CAMPAIGN > STAGE SELECT")
        stage_colors = [CYAN, GOLD, PINK, GREEN, PURPLE]
        for s in range(5):
            y = int(H * (0.22 + s * 0.125))
            rect = pygame.Rect(int(W * 0.10), y, int(W * 0.80), int(H * 0.095))
            col = stage_colors[s % len(stage_colors)]
            start_idx = s * 10
            end_idx = min(len(LEVELS), start_idx + 10)
            done_cnt = sum(1 for k in range(start_idx, end_idx) if k in data["completed"])
            stage_biome_key = _STAGE_BIOMES[min(s, len(_STAGE_BIOMES) - 1)]
            stage_theme = MAP_THEMES.get(stage_biome_key, MAP_THEMES["neon"])
            stage_biome_name = stage_theme["name"].upper()
            pygame.draw.rect(screen, stage_theme.get("sky_mid", DARK), rect, border_radius=12)
            pygame.draw.rect(screen, stage_theme.get("curb_l", col), rect, 3, border_radius=12)
            draw_text(f"STAGE {s + 1} - {stage_biome_name}", W * 0.39, y + rect.height * 0.36, 16, WHITE)
            draw_text(f"LEVELS 1-10  |  {done_cnt}/{end_idx - start_idx} DONE", W * 0.39, y + rect.height * 0.72, 11, GOLD)
            draw_text("BOSS LV 10", W * 0.80, y + rect.height * 0.50, 12, RED if s == 4 else stage_theme.get("curb_r", col))
            UI_RECTS[f"STAGE_{s}"] = rect
        menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
        return
    s = max(0, min(4, int(campaign_stage)))
    stage_biome_key = _STAGE_BIOMES[min(s, len(_STAGE_BIOMES) - 1)]
    stage_biome_name = MAP_THEMES.get(stage_biome_key, MAP_THEMES["neon"])["name"].upper()
    draw_header(f"STAGE {s + 1}: {stage_biome_name}")
    start_idx = s * 10
    stage_levels = LEVELS[start_idx:start_idx + 10]
    top, bottom = int(H * 0.20), int(H * 0.87)
    item_height, spacing = int(H * 0.08), int(H * 0.105)
    max_scroll = max(0, len(stage_levels) * spacing - (bottom - top))
    scroll = max(0, min(get_menu_scroll("campaign"), max_scroll))
    MENU_SCROLL["campaign"] = scroll
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    for local_i, level in enumerate(stage_levels):
        global_i = start_idx + local_i
        y = int(top + local_i * spacing - scroll)
        if y + item_height < top or y > bottom:
            continue
        completed = global_i in data["completed"]
        is_boss_lvl = (local_i == 9)
        if completed:
            color, status = GREEN, "COMPLETED"
        elif global_i > 0 and (global_i - 1) not in data["completed"]:
            color, status = GREY, "LOCKED"
        else:
            color = RED if is_boss_lvl else PURPLE
            status = "BOSS" if is_boss_lvl else "PLAY"
        pygame.draw.rect(screen, color, (W * 0.1, y, W * 0.8, item_height), 2, border_radius=9)
        boss_tag = " [BOSS]" if is_boss_lvl else ""
        draw_text(f"LVL {local_i + 1}{boss_tag}: {level['name'].upper()}", W * 0.39, y + item_height * 0.33, 12, WHITE)
        tgt_txt = "BOSS FIGHT" if level["target"] >= 100_000_000 else f"{level['target']} PTS"
        draw_text(f"{tgt_txt}  |  +{level['reward']} CR", W * 0.36, y + item_height * 0.70, 12, GOLD)
        draw_text(status, W * 0.77, y + item_height * 0.50, 12, color)
        UI_RECTS["LEVEL_" + str(global_i)] = pygame.Rect(W * 0.1, y, W * 0.8, item_height)
    screen.set_clip(old_clip)
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_garage():
    global garage_preview_car
    begin_menu()
    draw_header("GARAGE")
    garage_preview_car = max(0, min(int(garage_preview_car), len(CARS) - 1))
    car = CARS[garage_preview_car]
    owned = data.setdefault("owned_cars", [0])
    is_owned = garage_preview_car in owned
    is_equipped = (data.get("car", 0) == garage_preview_car)
    draw_car(W * 0.5, H * 0.34, SKINS[data["skin"]]["color"], 1.7)
    draw_text(car["name"], W * 0.5, H * 0.445, 24, CYAN if is_owned else GOLD)
    draw_text(f"SPEED: {car['speed']}   |   HANDLING: {car['handling']}   |   LIVES: {car['lives']}", W * 0.5, H * 0.495, 14, WHITE)
    if is_equipped:
        action_label, action_color = "EQUIPPED", GREEN
    elif is_owned:
        action_label, action_color = "EQUIP", CYAN
    elif "gem_price" in car:
        action_label, action_color = f"BUY ({car['gem_price']} GEMS)", CYAN
    else:
        action_label, action_color = f"BUY ({car.get('price', 0)} CR)", GOLD
    r_act = pygame.Rect(int(W * 0.18), int(H * 0.545), int(W * 0.64), int(H * 0.068))
    menu_button(action_label, r_act, action_color, 17)
    UI_RECTS["GARAGE_ACTION"] = r_act
    menu_button("PREVIOUS CAR", (W * 0.08, H * 0.65, W * 0.4, H * 0.065), PURPLE, 14)
    menu_button("NEXT CAR", (W * 0.52, H * 0.65, W * 0.4, H * 0.065), PURPLE, 14)
    menu_button("LIMITED", (W * 0.08, H * 0.735, W * 0.27, H * 0.062), PINK, 13)
    menu_button("COLORS", (W * 0.365, H * 0.735, W * 0.27, H * 0.062), GOLD, 14)
    menu_button("TRAILS", (W * 0.65, H * 0.735, W * 0.27, H * 0.062), CYAN, 14)
    menu_button("UPGRADES", (W * 0.2, H * 0.84, W * 0.6, H * 0.06), GOLD, 17)
    menu_button("BACK", (W * 0.2, H * 0.92, W * 0.6, H * 0.055), GREY, 15)
color_scroll = 0
limited_scroll = 0
def draw_limited():
    global limited_scroll
    begin_menu()
    draw_header("LIMITED")
    top, bottom = int(H * 0.19), int(H * 0.87)
    item_height, spacing = int(H * 0.078), int(H * 0.095)
    total_rows = 2 + len(SPECIAL_SKINS) + len(SPECIAL_TRAILS)
    max_scroll = max(0, total_rows * spacing - (bottom - top))
    limited_scroll = max(0, min(limited_scroll, max_scroll))
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    UI_RECTS.clear()
    def _row_y(idx):
        return int(top + idx * spacing - limited_scroll)
    y0 = _row_y(0)
    if y0 + item_height >= top and y0 <= bottom:
        r0 = pygame.Rect(int(W * 0.10), y0, int(W * 0.80), item_height)
        eq0 = int(data.get("special_skin", -1)) == -1
        pygame.draw.rect(screen, DARK, r0, border_radius=8)
        pygame.draw.rect(screen, CYAN if eq0 else GREY, r0, 2, border_radius=8)
        draw_text(f"PATTERN: STANDARD  |  {'EQUIPPED' if eq0 else 'SELECT'}", W * 0.5, y0 + item_height // 2, 12, WHITE)
        UI_RECTS["SPECIAL_SKIN_-1"] = r0
    y1 = _row_y(1)
    if y1 + item_height >= top and y1 <= bottom:
        r1 = pygame.Rect(int(W * 0.10), y1, int(W * 0.80), item_height)
        eq1 = int(data.get("special_trail", -1)) == -1
        pygame.draw.rect(screen, DARK, r1, border_radius=8)
        pygame.draw.rect(screen, CYAN if eq1 else GREY, r1, 2, border_radius=8)
        draw_text(f"TRAIL: STANDARD  |  {'EQUIPPED' if eq1 else 'SELECT'}", W * 0.5, y1 + item_height // 2, 12, WHITE)
        UI_RECTS["SPECIAL_TRAIL_-1"] = r1
    owned_sp = data.setdefault("owned_special_skins", [])
    equipped_sp = int(data.get("special_skin", -1))
    for i, sp in enumerate(SPECIAL_SKINS):
        y = _row_y(2 + i)
        if y + item_height < top or y > bottom:
            continue
        unlocked = i in owned_sp
        rect = pygame.Rect(int(W * 0.10), y, int(W * 0.80), item_height)
        pygame.draw.rect(screen, DARK, rect, border_radius=8)
        pygame.draw.rect(screen, sp["color"] if unlocked else GREY, rect, 3, border_radius=8)
        sw = pygame.Rect(rect.x + 10, rect.y + 10, 34, rect.height - 20)
        pygame.draw.rect(screen, sp["color"], sw, border_radius=5)
        pygame.draw.rect(screen, sp["accent"], (sw.x + 12, sw.y + 4, 10, sw.height - 8), border_radius=2)
        status = "EQUIPPED" if equipped_sp == i else ("UNLOCKED" if unlocked else f"LV {(i + 1) * 10} EXCLUSIVE")
        draw_text(f"[PATTERN] {sp['name']}  |  {status}", W * 0.55, y + item_height // 2, 12, WHITE if unlocked else GREY)
        UI_RECTS["SPECIAL_SKIN_" + str(i)] = rect
    owned_tr = data.setdefault("owned_special_trails", [])
    equipped_tr = int(data.get("special_trail", -1))
    base_tr = 2 + len(SPECIAL_SKINS)
    for j, tr in enumerate(SPECIAL_TRAILS):
        y = _row_y(base_tr + j)
        if y + item_height < top or y > bottom:
            continue
        unlocked = j in owned_tr
        rect = pygame.Rect(int(W * 0.10), y, int(W * 0.80), item_height)
        pygame.draw.rect(screen, DARK, rect, border_radius=8)
        pygame.draw.rect(screen, tr["color"] if unlocked else GREY, rect, 3, border_radius=8)
        sw = pygame.Rect(rect.x + 10, rect.y + 10, 34, rect.height - 20)
        pygame.draw.circle(screen, tr["color"], (sw.x + 12, sw.centery), 8)
        pygame.draw.circle(screen, tr["accent"], (sw.x + 24, sw.centery), 6)
        status = "EQUIPPED" if equipped_tr == j else ("UNLOCKED" if unlocked else "LV-UP EXCLUSIVE")
        draw_text(f"[TRAIL] {tr['name']}  |  {status}", W * 0.55, y + item_height // 2, 12, WHITE if unlocked else GREY)
        UI_RECTS["SPECIAL_TRAIL_" + str(j)] = rect
    screen.set_clip(old_clip)
    pygame.draw.rect(screen, DARK, pygame.Rect(0, int(H * 0.895), W, int(H * 0.105)))
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_colors():
    global color_scroll
    begin_menu()
    draw_header("CAR COLORS")
    top, bottom = int(H * 0.19), int(H * 0.87)
    item_height, spacing = int(H * 0.075), int(H * 0.085)
    max_scroll = max(0, len(SKINS) * spacing - (bottom - top))
    color_scroll = max(0, min(color_scroll, max_scroll))
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    UI_RECTS.clear()
    for i, skin in enumerate(SKINS):
        y = int(top + i * spacing - color_scroll)
        if y + item_height < top or y > bottom:
            continue
        owned = i in data["owned_skins"]
        rect = pygame.Rect(int(W * 0.15), y, int(W * 0.7), item_height)
        pygame.draw.rect(screen, skin["color"], rect, border_radius=8)
        pygame.draw.rect(screen, WHITE, rect, 2, border_radius=8)
        status = "EQUIPPED" if data["skin"] == i else ("OWNED" if owned else f"{skin['price']} CREDITS")
        draw_text(f"{skin['name']}  |  {status}", W * 0.5, y + item_height // 2, 15, BLACK)
        UI_RECTS["SKIN_" + str(i)] = rect
    screen.set_clip(old_clip)
    pygame.draw.rect(screen, DARK, pygame.Rect(0, int(H * 0.895), W, int(H * 0.105)))
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_trails_menu():
    global trail_scroll
    begin_menu()
    draw_header("TRAILS")
    top, bottom = int(H * 0.19), int(H * 0.87)
    item_height, spacing = int(H * 0.065), int(H * 0.075)
    max_scroll = max(0, len(TRAILS) * spacing - (bottom - top))
    trail_scroll = max(0, min(trail_scroll, max_scroll))
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    UI_RECTS.clear()
    for i, trail in enumerate(TRAILS):
        y = int(top + i * spacing - trail_scroll)
        if y + item_height < top or y > bottom:
            continue
        owned = i in data["owned_trails"]
        color = trail["color"] if trail["color"] is not None else GREY
        rect = pygame.Rect(int(W * 0.15), y, int(W * 0.7), item_height)
        pygame.draw.rect(screen, DARK, rect, border_radius=8)
        pygame.draw.rect(screen, color, rect, 3, border_radius=8)
        status = "EQUIPPED" if data["trail"] == i else ("OWNED" if owned else f"{trail['price']} CREDITS")
        draw_text(f"{trail['name']}  |  {status}", W * 0.5, y + item_height // 2, 14, WHITE)
        UI_RECTS["TRAIL_" + str(i)] = rect
    screen.set_clip(old_clip)
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_upgrades():
    begin_menu()
    draw_header("UPGRADES (MAX LV 20)")
    draw_text("GEMS: " + format_currency(data["DIAMONDS"]), W * 0.5, H * 0.172, 13, CYAN)
    top, bottom = int(H * 0.20), int(H * 0.87)
    item_height, spacing = int(H * 0.092), int(H * 0.115)
    max_scroll = max(0, len(UPGRADE_NAMES) * spacing - (bottom - top))
    scroll = max(0, min(get_menu_scroll("upgrades"), max_scroll))
    MENU_SCROLL["upgrades"] = scroll
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    for i, (key, title, description, curr) in enumerate(UPGRADE_NAMES):
        y = int(top + i * spacing - scroll)
        if y + item_height < top or y > bottom:
            continue
        level = int(data["upgrades"].get(key, 0))
        is_max = level >= 20
        price = get_upgrade_price(key, level)
        border_col = GOLD if is_max else (CYAN if curr == "DIAMONDS" else PURPLE)
        pygame.draw.rect(screen, DARK, (W * 0.08, y, W * 0.84, item_height), border_radius=8)
        pygame.draw.rect(screen, border_col, (W * 0.08, y, W * 0.84, item_height), 2, border_radius=8)
        draw_text(f"{title.upper()}  [LV {level}/20]", W * 0.42, y + item_height * 0.30, 14, WHITE)
        draw_text(description, W * 0.42, y + item_height * 0.68, 11, GREY)
        cost_txt = "MAXED" if is_max else (f"{price:,} GEMS" if curr == "DIAMONDS" else f"{price:,} CR")
        cost_col = GOLD if is_max else (CYAN if curr == "DIAMONDS" else YELLOW)
        draw_text(cost_txt, W * 0.80, y + item_height * 0.50, 12, cost_col)
        UI_RECTS["UPGRADE_" + key] = pygame.Rect(W * 0.08, y, W * 0.84, item_height)
    screen.set_clip(old_clip)
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_shop():
    begin_menu()
    draw_header("SHOP")
    menu_button("BUY BOOSTER", (W * 0.14, H * 0.21, W * 0.72, H * 0.062), CYAN, 16)
    draw_text("120 CREDITS", W * 0.5, H * 0.288, 12, GOLD)
    menu_button("BUY SHIELD", (W * 0.14, H * 0.315, W * 0.72, H * 0.062), GREEN, 16)
    draw_text("180 CREDITS", W * 0.5, H * 0.393, 12, GOLD)
    menu_button("BUY MEDKIT", (W * 0.14, H * 0.42, W * 0.72, H * 0.062), PINK, 16)
    draw_text("260 CREDITS", W * 0.5, H * 0.498, 12, GOLD)
    menu_button("FREE DAILY CHEST", (W * 0.14, H * 0.53, W * 0.72, H * 0.066), PURPLE, 16)
    menu_button("PREMIUM CHEST", (W * 0.14, H * 0.625, W * 0.72, H * 0.066), CYAN, 16)
    draw_text("COST: 45 DIAMONDS", W * 0.5, H * 0.71, 13, GOLD)
    inv_box = pygame.Rect(int(W * 0.08), int(H * 0.76), int(W * 0.84), int(H * 0.075))
    draw_panel(inv_box, fill=(14, 10, 34), border=PURPLE, width=2, radius=10)
    draw_text("BOOSTERS: " + str(data["boosters"]), W * 0.22, inv_box.centery, 12, CYAN)
    draw_text("SHIELDS: " + str(data["shields"]), W * 0.50, inv_box.centery, 12, GREEN)
    draw_text("MEDKITS: " + str(data.get("medkits", 0)), W * 0.78, inv_box.centery, 12, PINK)
    menu_button("BACK", (W * 0.2, H * 0.88, W * 0.6, H * 0.06), GREY, 17)
def _settings_items():
    return [
        ("music", "MUSIC", "toggle", CYAN),
        ("sfx", "SOUND FX", "toggle", PURPLE),
        ("music_vol", "MUSIC VOL", "cycle_vol", CYAN),
        ("sfx_vol", "SFX VOL", "cycle_vol", PURPLE),
        ("screen_shake", "SCREEN SHAKE", "toggle", GOLD),
        ("ldm", "LOW DETAIL", "toggle", GREEN),
        ("trail_fx", "TRAILS", "toggle", PINK),
        ("show_fps", "SHOW FPS", "toggle", CYAN),
        ("compact_hud", "COMPACT HUD", "toggle", GOLD),
        ("auto_save", "AUTO SAVE", "toggle", GREEN),
    ]
def draw_settings():
    begin_menu()
    draw_header("SETTINGS")
    items = _settings_items()
    top, bottom = int(H * 0.19), int(H * 0.85)
    row_h, spacing = int(H * 0.078), int(H * 0.095)
    max_scroll = max(0, len(items) * spacing - (bottom - top))
    scroll = max(0, min(get_menu_scroll("settings"), max_scroll))
    MENU_SCROLL["settings"] = scroll
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    for i, (key, label, kind, col) in enumerate(items):
        y = int(top + i * spacing - scroll)
        if y + row_h < top or y > bottom:
            continue
        rect = pygame.Rect(int(W * 0.09), y, int(W * 0.82), row_h)
        pygame.draw.rect(screen, DARK, rect, border_radius=9)
        pygame.draw.rect(screen, col, rect, 2, border_radius=9)
        if kind == "toggle":
            val_txt = "ON" if data.get(key, True) else "OFF"
            val_col = GREEN if data.get(key, True) else GREY
        else:
            pct = int(round(float(data.get(key, 0.5)) * 100))
            val_txt, val_col = f"{pct}%", GOLD
        draw_text(label, W * 0.13, y + row_h // 2, 14, WHITE, center=False)
        draw_text(val_txt, W * 0.87, y + row_h // 2, 14, val_col, center=False)
        UI_RECTS["SET_" + key] = rect
    screen.set_clip(old_clip)
    menu_button("ACCOUNT INFO", (W * 0.08, H * 0.875, W * 0.41, H * 0.055), GOLD, 13)
    menu_button("RESET", (W * 0.51, H * 0.875, W * 0.41, H * 0.055), RED, 13)
    menu_button("BACK", (W * 0.2, H * 0.94, W * 0.6, H * 0.048), GREY, 14)
def draw_account_info():
    begin_menu()
    draw_header("ACCOUNT INFO")
    stats = data.get("stats", {})
    p_lv = int(data.get("player_level", 1))
    rows = [
        ("ACCOUNT ID", data.get("account_id", "USR-0000-000000"), CYAN),
        ("PLAYER LEVEL", f"{p_lv} / 1000  ({get_rank_title(p_lv)})", GOLD),
        ("COINS", f"{stats.get('total_coins_collected', 0):,}", YELLOW),
        ("GEMS", f"{stats.get('total_diamonds_collected', 0):,}", CYAN),
        ("UPGRADES", f"{stats.get('total_upgrades_done', 0):,}", GREEN),
        ("RUNS", f"{stats.get('total_runs', 0):,}", WHITE),
        ("DISTANCE", f"{stats.get('total_distance', 0):,} PTS", PINK),
        ("BEST SCORE", f"{data.get('best', 0):,}", GOLD),
        ("CODES USED", f"{stats.get('total_codes_redeemed', 0):,}", PURPLE),
    ]
    top, bottom = int(H * 0.21), int(H * 0.87)
    row_h, spacing = int(H * 0.068), int(H * 0.08)
    max_scroll = max(0, len(rows) * spacing - (bottom - top))
    scroll = max(0, min(get_menu_scroll("account"), max_scroll))
    MENU_SCROLL["account"] = scroll
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    for i, (label, val, col) in enumerate(rows):
        y = int(top + i * spacing - scroll)
        if y + row_h < top or y > bottom:
            continue
        rect = pygame.Rect(int(W * 0.08), y, int(W * 0.84), row_h)
        pygame.draw.rect(screen, DARK, rect, border_radius=8)
        pygame.draw.rect(screen, col, rect, 2, border_radius=8)
        draw_text(f"{label}:  {val}", W * 0.5, y + row_h // 2, 13, col, center=True)
    screen.set_clip(old_clip)
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
def draw_reset_confirmation():
    begin_menu()
    draw_header("RESET GAME")
    draw_text("ARE YOU SURE?", W * 0.5, H * 0.32, 25, RED)
    draw_text("ALL YOUR DATA WILL BE LOST!", W * 0.5, H * 0.43, 14, WHITE)
    menu_button("CANCEL", (W * 0.15, H * 0.57, W * 0.7, H * 0.08), GREY, 19)
    menu_button("RESET EVERYTHING", (W * 0.15, H * 0.70, W * 0.7, H * 0.08), RED, 17)
promo_text = ""
promo_message = "TAP THE BOX TO TYPE"
promo_input_active = False
promo_input_rect = pygame.Rect(int(W * 0.1), int(H * 0.43), int(W * 0.8), int(H * 0.085))
promo_submit_rect = pygame.Rect(int(W * 0.2), int(H * 0.57), int(W * 0.6), int(H * 0.075))
def draw_promo():
    begin_menu()
    draw_header("PROMO CODES")
    draw_text("TYPE CODE HERE", W * 0.5, H * 0.32, 17, WHITE)
    pygame.draw.rect(screen, (25, 20, 45), promo_input_rect, border_radius=8)
    pygame.draw.rect(screen, CYAN if promo_input_active else PURPLE, promo_input_rect, 3, border_radius=8)
    draw_text(promo_text if promo_text else "TAP HERE TO TYPE", W * 0.5, H * 0.472, 18, WHITE if promo_text else GREY)
    menu_button("USE CODE", promo_submit_rect, GREEN, 19)
    draw_text(promo_message, W * 0.5, H * 0.69, 15, GOLD)
    draw_text("Each code works once.", W * 0.5, H * 0.75, 13, GREY)
    menu_button("BACK", (W * 0.2, H * 0.87, W * 0.6, H * 0.06), GREY, 17)
def open_promo_keyboard():
    global promo_input_active
    promo_input_active = True
    try:
        pygame.key.start_text_input()
        if hasattr(pygame.key, "set_text_input_rect"):
            pygame.key.set_text_input_rect(promo_input_rect)
    except Exception:
        pass
def close_promo_keyboard():
    global promo_input_active
    promo_input_active = False
    try:
        pygame.key.stop_text_input()
    except Exception:
        pass
def submit_promo_code():
    global promo_text, promo_message
    code = promo_text.strip().upper()
    if not code:
        promo_message = "TYPE A CODE FIRST!"
    elif code == "JJQK":
        promo_message = "ADMIN ACCESS!"
        promo_text = ""
        close_promo_keyboard()
        change_scene("admin")
        return
    else:
        result = redeem_code(code)
        if result == "CODE REDEEMED!":
            promo_message = result
            promo_text = ""
            play_sound("coin")
        elif result == "ALREADY USED":
            promo_message = "ALREADY USED!"
        elif result == "INVALID CODE":
            promo_message = "WRONG CODE!"
        else:
            promo_message = result
    close_promo_keyboard()
journal_selected = None
JOURNAL_NOTES = {
    "biome_neon": "The main road in Linger Car. Easy lanes and normal cars.",
    "biome_electric": "High-voltage grid with periodic traffic surges and fast cruisers.",
    "biome_inferno": "A hot road. You go 12% faster. Watch out for big trucks.",
    "biome_glacier": "An icy road. Turning is slow and slippery.",
    "biome_void": "A dark road. Shields end 20% faster.",
    "obs_car": "Normal cars. Watch their blue roof before you pass.",
    "obs_truck": "Big wide trucks. Do not try to squeeze past without a shield.",
    "obs_block": "Road blocks. Move fast to dodge them.",
    "obs_magma_rig": "Fire trucks on the hot road. Use a shield if you might hit one.",
    "obs_cryo_drifter": "Ice cars that slide fast. Look ahead to dodge them.",
    "obs_void_stalker": "Fast void cars. Use your shield when there are lots of cars.",
    "obs_volt_interceptor": "Overcharged electric cruisers on the Volt Grid.",
    "obs_ambulance": "Fast ambulances with flashing lights. Give them room.",
}
def draw_journal():
    global journal_scroll
    begin_menu()
    unlocked = set(data.get("journal_unlocked", []))
    draw_header(f"JOURNAL ({len(unlocked)}/{len(JOURNAL_ENTRIES)})")
    top, bottom = int(H * 0.20), int(H * 0.87)
    item_h, spacing = int(H * 0.095), int(H * 0.112)
    keys = list(JOURNAL_ENTRIES.keys())
    max_scroll = max(0, len(keys) * spacing - (bottom - top))
    journal_scroll = max(0, min(journal_scroll, max_scroll))
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))
    for i, k in enumerate(keys):
        y = int(top + i * spacing - journal_scroll)
        if y + item_h < top or y > bottom:
            continue
        entry = JOURNAL_ENTRIES[k]
        is_open = k in unlocked
        rect = pygame.Rect(int(W * 0.07), y, int(W * 0.86), item_h)
        pygame.draw.rect(screen, DARK, rect, border_radius=9)
        pygame.draw.rect(screen, GOLD if is_open else GREY, rect, 2, border_radius=9)
        UI_RECTS["JRN_" + k] = rect
        rew = JOURNAL_ENTRY_REWARDS.get(k, {"CREDITS": 100, "DIAMONDS": 2})
        rew_txt = f"+{rew['CREDITS']}CR +{rew['DIAMONDS']}GEM"
        if is_open:
            draw_text(f"[{entry['cat']}] {entry['title']}  (CLAIMED)", W * 0.11, y + item_h * 0.32, 12, CYAN, center=False)
            draw_text(entry["desc"], W * 0.11, y + item_h * 0.70, 11, WHITE, center=False)
            draw_text(rew_txt, W * 0.90, y + item_h * 0.32, 10, GREEN, center=False)
        else:
            draw_text(f"[{entry['cat']}] ??? (LOCKED)", W * 0.11, y + item_h * 0.35, 12, GREY, center=False)
            draw_text("Find in game to unlock.", W * 0.11, y + item_h * 0.70, 11, GREY, center=False)
            draw_text(rew_txt, W * 0.90, y + item_h * 0.35, 10, GOLD, center=False)
    screen.set_clip(old_clip)
    menu_button("BACK", (W * 0.2, H * 0.91, W * 0.6, H * 0.06), GREY, 17)
    if journal_selected in JOURNAL_ENTRIES:
        entry = JOURNAL_ENTRIES[journal_selected]
        is_open = journal_selected in unlocked
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 195))
        screen.blit(overlay, (0, 0))
        card = pygame.Rect(int(W * 0.08), int(H * 0.24), int(W * 0.84), int(H * 0.54))
        draw_panel(card, fill=(18, 14, 44), border=GOLD if is_open else GREY, width=3, radius=18)
        draw_text(entry["cat"], W * 0.5, H * 0.29, 13, PINK)
        draw_text(entry["title"] if is_open else "LOCKED ENTRY", W * 0.5, H * 0.35, 22, CYAN if is_open else GREY)
        body = JOURNAL_NOTES.get(journal_selected, entry["desc"]) if is_open else "Play more to unlock this page."
        words, lines, cur = body.split(), [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if len(test) > 38:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        for idx, line in enumerate(lines[:6]):
            draw_text(line, W * 0.5, H * (0.43 + idx * 0.045), 14, WHITE if is_open else GREY)
        menu_button("CLOSE", (W * 0.25, H * 0.68, W * 0.5, H * 0.065), CYAN, 17)
def draw_admin():
    begin_menu()
    draw_header("ADMIN MENU")
    menu_button("+1M CREDITS", (W * 0.12, H * 0.20, W * 0.76, H * 0.065), GOLD, 17)
    menu_button("+10K DIAMONDS", (W * 0.12, H * 0.28, W * 0.76, H * 0.065), CYAN, 17)
    menu_button("+1K BOOSTERS", (W * 0.12, H * 0.36, W * 0.76, H * 0.065), PURPLE, 17)
    menu_button("+1K SHIELDS", (W * 0.12, H * 0.44, W * 0.76, H * 0.065), GREEN, 17)
    menu_button("BEAT ALL LEVELS", (W * 0.12, H * 0.52, W * 0.76, H * 0.065), PINK, 16)
    menu_button("UNLOCK EVERYTHING", (W * 0.12, H * 0.60, W * 0.76, H * 0.065), RED, 16)
    menu_button("LEVEL UP +10", (W * 0.12, H * 0.68, W * 0.76, H * 0.065), CYAN, 17)
    menu_button("BACK", (W * 0.2, H * 0.87, W * 0.6, H * 0.065), GREY, 18)
def draw_ban_or_warning_overlay():
    global HACK_WARNING_ACTIVE
    if is_player_banned():
        screen.fill((12, 4, 10))
        strikes = int(SAVE_META.get("hack_strikes", 2))
        panel = pygame.Rect(int(W * 0.08), int(H * 0.24), int(W * 0.84), int(H * 0.52))
        draw_panel(panel, fill=(28, 8, 18), border=RED, width=3, radius=18)
        draw_text("YOU ARE BANNED", W * 0.5, H * 0.34, 30, RED)
        if strikes >= 3:
            draw_text("PERMANENT BAN", W * 0.5, H * 0.43, 20, GOLD)
            draw_text("Cheating again.", W * 0.5, H * 0.51, 15, WHITE)
        else:
            draw_text("BANNED FOR 1 DAY", W * 0.5, H * 0.43, 17, GOLD)
            draw_text(format_countdown(get_ban_remaining_seconds()), W * 0.5, H * 0.53, 34, CYAN)
            draw_text("Wait for the timer to end.", W * 0.5, H * 0.63, 14, WHITE)
        return
    if HACK_WARNING_ACTIVE:
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 215))
        screen.blit(overlay, (0, 0))
        panel = pygame.Rect(int(W * 0.08), int(H * 0.25), int(W * 0.84), int(H * 0.50))
        draw_panel(panel, fill=(22, 10, 36), border=GOLD, width=3, radius=18)
        for i, line in enumerate(HACK_WARNING_LINES):
            draw_text(line, W * 0.5, H * (0.33 + i * 0.065), 19 if i == 0 else 14, RED if i == 0 else WHITE)
        menu_button("UNDERSTOOD", (W * 0.22, H * 0.64, W * 0.56, H * 0.07), GREEN, 17)
def draw_levelup_popup():
    info = pending_levelup_popup
    if not info:
        return
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 205))
    screen.blit(overlay, (0, 0))
    card = pygame.Rect(int(W * 0.08), int(H * 0.22), int(W * 0.84), int(H * 0.56))
    draw_panel(card, fill=(18, 12, 42), border=GOLD, width=3, radius=18)
    draw_text("LEVEL UP!", W * 0.5, card.y + H * 0.055, 28, GOLD)
    draw_text(f"LV {info['old_level']}  ->  LV {info['new_level']}", W * 0.5, card.y + H * 0.115, 22, CYAN)
    lines = [
        f"+{info['credits']} CREDITS",
        f"+{info['gems']} DIAMONDS",
        f"+{info['boosters']} BOOSTERS  |  +{info['shields']} SHIELDS",
        f"+{info['medkits']} MEDKITS",
    ]
    if info.get("special_skin"):
        lines.append(f"LIMITED SKIN: {info['special_skin']}")
    if info.get("special_trail"):
        lines.append(f"EXCLUSIVE TRAIL: {info['special_trail']}")
    for i, ln in enumerate(lines[:6]):
        col = PINK if ("SKIN" in ln or "TRAIL" in ln) else WHITE
        draw_text(ln, W * 0.5, card.y + H * (0.19 + i * 0.052), 14, col)
    menu_button("CLAIM & CONTINUE", (W * 0.18, card.bottom - H * 0.10, W * 0.64, H * 0.068), GREEN, 16)
def draw_pause():
    begin_menu()
    draw_text("PAUSED", W * 0.5, H * 0.25, 34, CYAN)
    menu_button("RESUME", (W * 0.2, H * 0.4, W * 0.6, H * 0.075), GREEN, 20)
    menu_button("RESTART", (W * 0.2, H * 0.51, W * 0.6, H * 0.075), PURPLE, 19)
    menu_button("MAIN MENU", (W * 0.2, H * 0.62, W * 0.6, H * 0.075), PINK, 19)
def draw_results():
    begin_menu()
    draw_text("RUN COMPLETE", W * 0.5, H * 0.2, 30, CYAN)
    draw_text("POINTS: " + str(G.get("points", 0)), W * 0.5, H * 0.34, 23, WHITE)
    draw_text("COINS: " + str(G.get("CREDITS", 0)), W * 0.5, H * 0.42, 19, GOLD)
    if G.get("bonus_diamonds", 0) > 0:
        draw_text("BONUS GEMS: +" + str(G.get("bonus_diamonds", 0)), W * 0.5, H * 0.46, 16, CYAN)
    draw_text("LEVEL: " + str(data["player_level"]), W * 0.5, H * 0.5, 18, CYAN)
    if G.get("mode") == "campaign":
        target = LEVELS[G["level"]]["target"]
        won = G.get("boss_won", False) or G.get("points", 0) >= target
        draw_text("YOU WIN!" if won else "TRY AGAIN!", W * 0.5, H * 0.59, 20, GREEN if won else RED)
    menu_button("PLAY AGAIN", (W * 0.2, H * 0.7, W * 0.6, H * 0.07), GREEN, 19)
    menu_button("MAIN MENU", (W * 0.2, H * 0.8, W * 0.6, H * 0.07), PURPLE, 19)
def draw_current_scene():
    if scene == "loading":
        draw_galaxy_loading()
        return
    scene_map = {
        "menu": draw_main_menu,
        "game": draw_game,
        "daily": draw_daily,
        "journal": draw_journal,
        "admin": draw_admin,
        "campaign": draw_campaign,
        "garage": draw_garage,
        "limited": draw_limited,
        "colors": draw_colors,
        "trails": draw_trails_menu,
        "upgrades": draw_upgrades,
        "shop": draw_shop,
        "settings": draw_settings,
        "account": draw_account_info,
        "promo": draw_promo,
        "reset_confirm": draw_reset_confirmation,
        "pause": draw_pause,
        "results": draw_results,
    }
    fn = scene_map.get(scene, draw_main_menu)
    fn()
    if chest_popup_active:
        show_chest_rewards()
    draw_tutorial_barry_overlay()
    if scene == "menu" and pending_levelup_popup is not None:
        draw_levelup_popup()
    draw_ban_or_warning_overlay()
def draw_toast():
    global toast_timer
    if toast_timer > 0:
        toast_timer -= 1
        rect = pygame.Rect(W * 0.1, H * 0.18, W * 0.8, H * 0.055)
        pygame.draw.rect(screen, DARK, rect, border_radius=8)
        pygame.draw.rect(screen, CYAN, rect, 2, border_radius=8)
        draw_text(toast_text, W * 0.5, H * 0.207, 15, WHITE)
def get_unowned_item(owned_key, item_list):
    owned = data.setdefault(owned_key, [0])
    available = [i for i in range(len(item_list)) if i not in owned]
    return random.choice(available) if available else None
def unlock_skin():
    index = get_unowned_item("owned_skins", SKINS)
    if index is None:
        return False
    data["owned_skins"].append(index)
    show_message("NEW SKIN UNLOCKED!")
    return True
def unlock_trail():
    index = get_unowned_item("owned_trails", TRAILS)
    if index is None:
        return False
    data["owned_trails"].append(index)
    show_message("NEW TRAIL UNLOCKED!")
    return True
def open_free_crate():
    global chest_rewards, chest_popup_active
    now = time.time()
    last = float(data.get("last_free_crate_time", 0.0))
    if now - last < 86400:
        remaining = int(86400 - (now - last))
        show_message(f"FREE CHEST IN {remaining // 3600}H {(remaining % 3600) // 60}M")
        return
    credits = random.randint(100, 200)
    boosters = random.randint(1, 3)
    shields = random.randint(1, 2)
    free_gems = random.randint(1, 3)
    data["CREDITS"] += credits
    data["DIAMONDS"] += free_gems
    data["boosters"] += boosters
    data["shields"] += shields
    chest_rewards = [f"+{credits} CREDITS", f"+{free_gems} DIAMONDS", f"+{boosters} BOOSTERS", f"+{shields} SHIELDS"]
    if random.random() < 0.0002 and unlock_skin():
        chest_rewards.append("RARE NEW SKIN!")
    if random.random() < 0.0002 and unlock_trail():
        chest_rewards.append("RARE NEW TRAIL!")
    data["last_free_crate_time"] = now
    data["crates_opened"] = data.get("crates_opened", 0) + 1
    save_data()
    chest_popup_active = True
def open_paid_crate():
    global chest_rewards, chest_popup_active
    if data.get("DIAMONDS", 0) < 45:
        show_message("NEED 45 GEMS!")
        return
    data["DIAMONDS"] -= 45
    credits = random.randint(251, 500)
    boosters = random.randint(2, 4)
    shields = random.randint(2, 4)
    data["CREDITS"] += credits
    data["boosters"] += boosters
    data["shields"] += shields
    chest_rewards = [f"+{credits} CREDITS", f"+{boosters} BOOSTERS", f"+{shields} SHIELDS"]
    if random.random() < 0.012:
        data["DIAMONDS"] += 5
        chest_rewards.append("+5 BONUS DIAMONDS!")
    if random.random() < 0.0015 and unlock_skin():
        chest_rewards.append("NEW SKIN!")
    if random.random() < 0.0015 and unlock_trail():
        chest_rewards.append("NEW TRAIL!")
    data["crates_opened"] = data.get("crates_opened", 0) + 1
    save_data()
    chest_popup_active = True
def spawn_diamond():
    if scene != "game":
        return
    G["pickups"].append({
        "x": random.choice([W * 0.32, W * 0.43, W * 0.57, W * 0.68]),
        "y": -30,
        "type": "diamond",
    })
def collect_diamond():
    data["DIAMONDS"] = min(MAX_CURRENCY, data.get("DIAMONDS", 0) + 1)
    data.setdefault("stats", {})["total_diamonds_collected"] = data.get("stats", {}).get("total_diamonds_collected", 0) + 1
    G["bonus_diamonds"] = G.get("bonus_diamonds", 0) + 1
    add_xp(10)
    save_data()
    show_message("+1 DIAMOND!")
    play_sound("gem")
def reset_all_data():
    global data, garage_preview_car
    data = fresh_data()
    garage_preview_car = 0
    for p in (SAVE_FILE, BACKUP_FILE):
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass
    save_data()
    show_message("DATA RESET!")
def change_scene(new_scene):
    global scene, last_scene_change_time
    last_scene_change_time = time.time()
    if new_scene != "promo":
        close_promo_keyboard()
    scene = new_scene
    if new_scene == "garage":
        play_sound("garage_enter", cooldown=0.2)
    elif new_scene == "shop":
        play_sound("shop_enter", cooldown=0.2)
    elif new_scene == "game":
        play_sound("biome_enter", cooldown=0.2)
    update_audio()
def handle_admin_action(label):
    if label == "+1M CREDITS":
        data["CREDITS"] = min(MAX_CURRENCY, data["CREDITS"] + 1_000_000)
        show_message("+1M CREDITS!")
    elif label == "+10K DIAMONDS":
        data["DIAMONDS"] = min(MAX_CURRENCY, data["DIAMONDS"] + 10_000)
        show_message("+10K DIAMONDS!")
    elif label == "+1K BOOSTERS":
        data["boosters"] += 1000
        show_message("+1K BOOSTERS!")
    elif label == "+1K SHIELDS":
        data["shields"] += 1000
        show_message("+1K SHIELDS!")
    elif label == "BEAT ALL LEVELS":
        data["completed"] = list(range(len(LEVELS)))
        show_message("ALL LEVELS COMPLETED!")
    elif label == "UNLOCK EVERYTHING":
        data["owned_skins"] = list(range(len(SKINS)))
        data["owned_cars"] = list(range(len(CARS)))
        data["owned_trails"] = list(range(len(TRAILS)))
        data["owned_special_skins"] = list(range(len(SPECIAL_SKINS)))
        data["owned_special_trails"] = list(range(len(SPECIAL_TRAILS)))
        data["journal_unlocked"] = list(JOURNAL_ENTRIES.keys())
        show_message("EVERYTHING UNLOCKED!")
    elif label == "LEVEL UP +10":
        old_lv = int(data.get("player_level", 1))
        new_lv = min(1000, old_lv + 10)
        data["player_level"] = new_lv
        data["xp"] = 0
        if new_lv > old_lv:
            _grant_levelup_rewards(old_lv, new_lv)
        show_message(f"LEVEL {new_lv}!")
    save_data()
def handle_menu_click(pos):
    global chest_popup_active, promo_text, promo_message, journal_selected, garage_preview_car, campaign_stage, pending_levelup_popup, barry_popup_active, barry_lesson_idx, HACK_WARNING_ACTIVE
    if time.time() - last_scene_change_time < 0.08:
        return
    if is_player_banned():
        return
    if HACK_WARNING_ACTIVE:
        if UI_RECTS.get("UNDERSTOOD", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            HACK_WARNING_ACTIVE = False
            play_sound("button")
        return
    if scene == "menu" and pending_levelup_popup is not None:
        if UI_RECTS.get("CLAIM & CONTINUE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            pending_levelup_popup = None
            play_sound("button")
        return
    if barry_popup_active:
        if UI_RECTS.get("PREV", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            barry_lesson_idx = max(0, barry_lesson_idx - 1)
            play_sound("button")
            return
        if UI_RECTS.get("NEXT", pygame.Rect(0, 0, 0, 0)).collidepoint(pos) or UI_RECTS.get("DONE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            if barry_lesson_idx < len(TUTORIAL_BARRY_LESSONS) - 1:
                barry_lesson_idx += 1
            else:
                barry_popup_active = False
            play_sound("button")
            return
        if UI_RECTS.get("CLOSE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            barry_popup_active = False
            play_sound("button")
            return
        return
    if chest_popup_active:
        if UI_RECTS.get("CONTINUE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            chest_popup_active = False
            play_sound("button")
        return
    if scene == "promo":
        if promo_input_rect.collidepoint(pos):
            open_promo_keyboard()
            promo_message = "TYPE CODE & TAP USE CODE"
            play_sound("button")
            return
        close_promo_keyboard()
        if promo_submit_rect.collidepoint(pos):
            submit_promo_code()
            return
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            promo_text = ""
            promo_message = "TAP THE BOX TO TYPE"
            change_scene("menu")
            play_sound("button")
        return
    if scene == "menu":
        actions = {
            "PLAY": lambda: start_game("endless"),
            "JOURNAL": lambda: change_scene("journal"),
            "CAMPAIGN": lambda: (globals().__setitem__("campaign_stage", None), change_scene("campaign")),
            "GARAGE": lambda: (globals().__setitem__("garage_preview_car", data.get("car", 0)), change_scene("garage")),
            "SHOP": lambda: change_scene("shop"),
            "DAILY": lambda: change_scene("daily"),
            "PROMO": lambda: (globals().__setitem__("promo_text", ""), globals().__setitem__("promo_message", "TAP THE BOX TO TYPE"), change_scene("promo")),
            "BARRY": lambda: open_tutorial_barry(0),
            "SETTINGS": lambda: change_scene("settings"),
        }
        for label, fn in actions.items():
            rect = UI_RECTS.get(label)
            if rect and rect.collidepoint(pos):
                fn()
                play_sound("button")
                return
        return
    if scene == "daily":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
            play_sound("button")
            return
        for label, rect in UI_RECTS.items():
            if label != "BACK" and rect.collidepoint(pos):
                claim_daily_reward()
                play_sound("button")
                return
        return
    if scene == "settings":
        if UI_RECTS.get("ACCOUNT INFO", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("account")
            play_sound("button")
            return
        if UI_RECTS.get("RESET", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("reset_confirm")
            play_sound("button")
            return
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            save_data()
            change_scene("menu")
            play_sound("button")
            return
        for key, _label, kind, _col in _settings_items():
            rect = UI_RECTS.get("SET_" + key)
            if rect and rect.collidepoint(pos):
                if kind == "toggle":
                    data[key] = not bool(data.get(key, True))
                    if key == "music" and not data["music"] and pygame.mixer.get_init():
                        pygame.mixer.music.stop()
                else:
                    cur = float(data.get(key, 0.5))
                    nxt = round((cur + 0.25) % 1.25, 2)
                    data[key] = nxt
                    if key == "music_vol" and pygame.mixer.get_init():
                        pygame.mixer.music.set_volume(nxt)
                if data.get("auto_save", True):
                    save_data()
                play_sound("button")
                return
        return
    if scene == "campaign":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            if campaign_stage is not None:
                campaign_stage = None
            else:
                change_scene("menu")
            play_sound("button")
            return
        if campaign_stage is None:
            for s in range(5):
                rect = UI_RECTS.get(f"STAGE_{s}")
                if rect and rect.collidepoint(pos):
                    campaign_stage = s
                    MENU_SCROLL["campaign"] = 0
                    play_sound("button")
                    return
            return
        for i in range(len(LEVELS)):
            rect = UI_RECTS.get("LEVEL_" + str(i))
            if rect and rect.collidepoint(pos):
                if i == 0 or (i - 1) in data["completed"]:
                    start_game("campaign", i)
                    play_sound("button")
                else:
                    show_message("COMPLETE PREVIOUS LEVEL!")
                return
        return
    if scene == "garage":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
            play_sound("button")
        elif UI_RECTS.get("PREVIOUS CAR", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            garage_preview_car = (garage_preview_car - 1) % len(CARS)
            play_sound("button")
        elif UI_RECTS.get("NEXT CAR", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            garage_preview_car = (garage_preview_car + 1) % len(CARS)
            play_sound("button")
        elif UI_RECTS.get("LIMITED", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("limited")
            play_sound("button")
        elif UI_RECTS.get("COLORS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("colors")
            play_sound("button")
        elif UI_RECTS.get("TRAILS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("trails")
            play_sound("button")
        elif UI_RECTS.get("UPGRADES", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("upgrades")
            play_sound("button")
        elif UI_RECTS.get("GARAGE_ACTION", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            car = CARS[garage_preview_car]
            owned = data.setdefault("owned_cars", [0])
            if garage_preview_car in owned:
                data["car"] = garage_preview_car
                save_data()
                show_message(f"EQUIPPED {car['name'].upper()}!")
            elif "gem_price" in car:
                if data["DIAMONDS"] >= car["gem_price"]:
                    data["DIAMONDS"] -= car["gem_price"]
                    owned.append(garage_preview_car)
                    data["car"] = garage_preview_car
                    save_data()
                    show_message(f"BOUGHT {car['name'].upper()}!")
                else:
                    show_message("NEED MORE GEMS!")
            else:
                price = car.get("price", 0)
                if data["CREDITS"] >= price:
                    data["CREDITS"] -= price
                    owned.append(garage_preview_car)
                    data["car"] = garage_preview_car
                    save_data()
                    show_message(f"BOUGHT {car['name'].upper()}!")
                else:
                    show_message("NEED MORE CREDITS!")
            play_sound("button")
        return
    if scene == "limited":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")
            play_sound("button")
            return
        for key, rect in UI_RECTS.items():
            if key.startswith("SPECIAL_SKIN_") and rect.collidepoint(pos):
                idx = int(key.split("_")[-1])
                if idx == -1 or idx in data.get("owned_special_skins", []):
                    data["special_skin"] = idx
                    save_data()
                    show_message("PATTERN EQUIPPED!")
                    play_sound("button")
                else:
                    show_message("LOCKED!")
                return
            if key.startswith("SPECIAL_TRAIL_") and rect.collidepoint(pos):
                idx = int(key.split("_")[-1])
                if idx == -1 or idx in data.get("owned_special_trails", []):
                    data["special_trail"] = idx
                    save_data()
                    show_message("TRAIL EQUIPPED!")
                    play_sound("button")
                else:
                    show_message("LOCKED!")
                return
        return
    if scene == "colors":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")
            play_sound("button")
            return
        for i in range(len(SKINS)):
            rect = UI_RECTS.get("SKIN_" + str(i))
            if rect and rect.collidepoint(pos):
                if i in data["owned_skins"]:
                    data["skin"] = i
                    save_data()
                    show_message("COLOR EQUIPPED!")
                elif data["CREDITS"] >= SKINS[i]["price"]:
                    data["CREDITS"] -= SKINS[i]["price"]
                    data["owned_skins"].append(i)
                    data["skin"] = i
                    save_data()
                    show_message("COLOR BOUGHT!")
                else:
                    show_message("NOT ENOUGH CREDITS!")
                play_sound("button")
                return
        return
    if scene == "trails":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")
            play_sound("button")
            return
        for i in range(len(TRAILS)):
            rect = UI_RECTS.get("TRAIL_" + str(i))
            if rect and rect.collidepoint(pos):
                if i in data["owned_trails"]:
                    data["trail"] = i
                    save_data()
                    show_message("TRAIL EQUIPPED!")
                elif data["CREDITS"] >= TRAILS[i]["price"]:
                    data["CREDITS"] -= TRAILS[i]["price"]
                    data["owned_trails"].append(i)
                    data["trail"] = i
                    save_data()
                    show_message("TRAIL BOUGHT!")
                else:
                    show_message("NOT ENOUGH CREDITS!")
                play_sound("button")
                return
        return
    if scene == "upgrades":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")
            play_sound("button")
            return
        for key, _, _, curr in UPGRADE_NAMES:
            rect = UI_RECTS.get("UPGRADE_" + key)
            if rect and rect.collidepoint(pos):
                level = int(data["upgrades"].get(key, 0))
                if level >= 20:
                    show_message("MAX LEVEL 20!")
                    return
                price = get_upgrade_price(key, level)
                if curr == "DIAMONDS":
                    if data["DIAMONDS"] >= price:
                        data["DIAMONDS"] -= price
                        data["upgrades"][key] = min(20, level + 1)
                        data.setdefault("stats", {})["total_upgrades_done"] = data.get("stats", {}).get("total_upgrades_done", 0) + 1
                        add_xp(15)
                        save_data()
                        show_message("UPGRADED!")
                    else:
                        show_message("NOT ENOUGH GEMS!")
                else:
                    if data["CREDITS"] >= price:
                        data["CREDITS"] -= price
                        data["upgrades"][key] = min(20, level + 1)
                        data.setdefault("stats", {})["total_upgrades_done"] = data.get("stats", {}).get("total_upgrades_done", 0) + 1
                        add_xp(10)
                        save_data()
                        show_message("UPGRADED!")
                    else:
                        show_message("NOT ENOUGH CREDITS!")
                play_sound("button")
                return
        return
    if scene == "shop":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
        elif UI_RECTS.get("BUY BOOSTER", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            if data["CREDITS"] >= 120:
                data["CREDITS"] -= 120
                data["boosters"] += 1
                save_data()
                show_message("BOUGHT BOOSTER!")
            else:
                show_message("NOT ENOUGH CREDITS!")
        elif UI_RECTS.get("BUY SHIELD", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            if data["CREDITS"] >= 180:
                data["CREDITS"] -= 180
                data["shields"] += 1
                save_data()
                show_message("BOUGHT SHIELD!")
            else:
                show_message("NOT ENOUGH CREDITS!")
        elif UI_RECTS.get("BUY MEDKIT", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            if data["CREDITS"] >= 260:
                data["CREDITS"] -= 260
                data["medkits"] = data.get("medkits", 0) + 1
                save_data()
                show_message("BOUGHT MEDKIT!")
            else:
                show_message("NOT ENOUGH CREDITS!")
        elif UI_RECTS.get("FREE DAILY CHEST", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            open_free_crate()
        elif UI_RECTS.get("PREMIUM CHEST", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            open_paid_crate()
        play_sound("button")
        return
    if scene == "settings":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
        elif UI_RECTS.get("ACCOUNT INFO", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            MENU_SCROLL["account"] = 0
            change_scene("account")
        elif UI_RECTS.get("RESET", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("reset_confirm")
        else:
            for key, _, kind, _ in _settings_items():
                rect = UI_RECTS.get("SET_" + key)
                if rect and rect.collidepoint(pos):
                    if kind == "toggle":
                        data[key] = not bool(data.get(key, True))
                    else:
                        steps = [0.0, 0.25, 0.5, 0.75, 1.0]
                        cur = float(data.get(key, 0.5))
                        nxt = min(steps, key=lambda v: abs(v - cur))
                        data[key] = steps[(steps.index(nxt) + 1) % len(steps)]
                    save_data()
                    update_audio()
                    break
        play_sound("button")
        return
    if scene == "account":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("settings")
            play_sound("button")
        return
    if scene == "reset_confirm":
        if UI_RECTS.get("CANCEL", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("settings")
        elif UI_RECTS.get("RESET EVERYTHING", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            reset_all_data()
            change_scene("menu")
        play_sound("button")
        return
    if scene == "journal":
        if journal_selected is not None:
            if UI_RECTS.get("CLOSE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
                journal_selected = None
                play_sound("button")
            return
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
            play_sound("button")
            return
        for k in JOURNAL_ENTRIES:
            rect = UI_RECTS.get("JRN_" + k)
            if rect and rect.collidepoint(pos):
                journal_selected = k
                play_sound("button")
                return
        return
    if scene == "admin":
        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
            play_sound("button")
            return
        for label, rect in UI_RECTS.items():
            if rect.collidepoint(pos):
                handle_admin_action(label)
                play_sound("button")
                return
        return
    if scene == "pause":
        if UI_RECTS.get("RESUME", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("game")
        elif UI_RECTS.get("RESTART", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            start_game(G["mode"], G["level"])
        elif UI_RECTS.get("MAIN MENU", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
        play_sound("button")
        return
    if scene == "results":
        if UI_RECTS.get("PLAY AGAIN", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            start_game(G["mode"], G["level"])
        elif UI_RECTS.get("MAIN MENU", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")
        play_sound("button")
        return
start_music()
running = True
last_scene_change_time = 0.0
SCROLL_SCENES = ("colors", "trails", "limited", "campaign", "daily", "upgrades", "account", "settings", "journal")
while running:
    dt = min(clock.tick(60) / 1000.0, 0.05)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_data()
            running = False
        elif event.type == pygame.KEYDOWN:
            if scene == "promo" and promo_input_active:
                if event.key == pygame.K_BACKSPACE:
                    promo_text = promo_text[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    submit_promo_code()
                elif event.unicode and event.unicode.isalnum():
                    promo_text = (promo_text + event.unicode.upper())[:20]
        elif event.type == pygame.TEXTINPUT:
            if scene == "promo" and promo_input_active:
                cleaned = "".join(ch for ch in event.text.upper() if ch.isalnum())
                if cleaned:
                    promo_text = (promo_text + cleaned)[:20]
        elif event.type == pygame.FINGERDOWN:
            pos = (event.x * W, event.y * H)
            if scene == "game":
                if math.hypot(pos[0] - joy_center[0], pos[1] - joy_center[1]) < joy_radius * 2.0:
                    joy_active = True
                    joy_finger = event.finger_id
                    update_joystick(pos)
                else:
                    hit = button_hit(pos)
                    if hit == "PAUSE":
                        change_scene("pause")
                    elif hit == "MEDKIT":
                        use_medkit()
                    elif hit == "NITRO":
                        use_boost()
                    elif hit == "SHIELD":
                        use_shield()
            elif scene in SCROLL_SCENES:
                menu_touch_y = pos[1]
                menu_start_y = pos[1]
                menu_swiping = True
                menu_dragged = False
            else:
                handle_menu_click(pos)
        elif event.type == pygame.FINGERMOTION:
            pos = (event.x * W, event.y * H)
            if scene == "game" and joy_active and event.finger_id == joy_finger:
                update_joystick(pos)
            elif scene in SCROLL_SCENES and menu_swiping:
                delta = menu_touch_y - pos[1]
                if abs(pos[1] - menu_start_y) > 12:
                    menu_dragged = True
                if scene == "colors":
                    color_scroll = max(0, min(color_scroll + delta, max(0, len(SKINS) * (H * 0.085) - (H * 0.68))))
                elif scene == "trails":
                    trail_scroll = max(0, min(trail_scroll + delta, max(0, len(TRAILS) * (H * 0.075) - (H * 0.68))))
                elif scene == "limited":
                    limited_scroll = max(0, min(limited_scroll + delta, max(0, (2 + len(SPECIAL_SKINS) + len(SPECIAL_TRAILS)) * (H * 0.095) - (H * 0.68))))
                elif scene == "journal":
                    journal_scroll = max(0, min(journal_scroll + delta, max(0, len(JOURNAL_ENTRIES) * (H * 0.112) - (H * 0.67))))
                else:
                    cfg = SCROLL_CONFIG.get(scene)
                    if cfg:
                        max_s = max(0, cfg["count_fn"]() * (H * cfg["spacing"]) - (H * cfg["view"]))
                        set_menu_scroll(scene, get_menu_scroll(scene) + delta, max_s)
                menu_touch_y = pos[1]
        elif event.type == pygame.FINGERUP:
            pos = (event.x * W, event.y * H)
            if scene == "game" and event.finger_id == joy_finger:
                reset_joystick()
            elif scene in SCROLL_SCENES:
                was_drag = menu_dragged
                menu_swiping = False
                menu_dragged = False
                if not was_drag:
                    handle_menu_click(pos)
    if scene == "loading" and time.time() - loading_start_time >= LOADING_DURATION:
        change_scene("menu")
    if scene == "game":
        update_game(dt)
    update_audio()
    draw_current_scene()
    draw_toast()
    if data.get("show_fps", False):
        draw_text(f"FPS: {int(clock.get_fps())}", W * 0.14, H * 0.03, 12, GREEN)
    pygame.display.flip()
pygame.quit()
