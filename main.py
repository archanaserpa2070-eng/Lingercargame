# ============================================================
# LINGER CAR: NEON CITY
# COMPLETE REBUILT VERSION
# Pydroid 3 / Pygame / Portrait Mobile
# ============================================================

import pygame
import random
import json
import os
import math
import time
import tempfile
import shutil
import struct

pygame.init()
pygame.font.init()

# Skin scrolling
skin_scroll = 0
skin_touch_y = 0
skin_swiping = False
skin_dragged = False
skin_start_y = 0

# -------------------- DISPLAY --------------------

try:
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
except Exception:
    screen = pygame.display.set_mode((480, 800))

W, H = screen.get_size()
pygame.display.set_caption("Linger Car: Neon City")
clock = pygame.time.Clock()

# -------------------- COLORS --------------------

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

# -------------------- SAVE SYSTEM --------------------

SAVE_FILE = "linger_car_save.json"
BACKUP_FILE = "linger_car_save_backup.json"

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
        "coin_bonus": 0
    },

    "boosters": 2,
    "shields": 2,

    "completed": [],
    "best": 0,
    "last_free_crate_time": 0.0,
    "crates_opened": 0,

    "music": True,
    "sfx": True,

    "daily_day": 0,
    "daily_claimed": "",

# Daily reward timer
    "daily_streak": 0,
    "last_daily_time": 0.0,

    "xp": 0,
    "player_level": 1,

    "used_codes": []
}

def fresh_data():
    return json.loads(json.dumps(DEFAULT_DATA))


def repair_data(saved):
    data = fresh_data()

    if not isinstance(saved, dict):
        return data

    for key in DEFAULT_DATA:
        if key in saved:
            data[key] = saved[key]

    for key in ("CREDITS", "DIAMONDS", "boosters", "shields", "best",
                "xp", "player_level", "daily_day", "daily_streak"):
        try:
            data[key] = max(0, int(data[key]))
        except Exception:
            data[key] = DEFAULT_DATA[key]

    data["player_level"] = max(1, data["player_level"])

    for key in ("skin", "car", "trail"):
        try:
            data[key] = max(0, int(data[key]))
        except Exception:
            data[key] = 0

    for key in ("owned_skins", "owned_cars",
                "owned_trails", "completed", "used_codes"):
        if not isinstance(data[key], list):
            data[key] = DEFAULT_DATA[key].copy()

    if not isinstance(data["upgrades"], dict):
        data["upgrades"] = DEFAULT_DATA["upgrades"].copy()

    for key in DEFAULT_DATA["upgrades"]:
        try:
            data["upgrades"][key] = max(
                0, min(5, int(data["upgrades"].get(key, 0)))
            )
        except Exception:
            data["upgrades"][key] = 0

    for key in ("music", "sfx"):
        data[key] = bool(data[key])
    try:
        data["last_daily_time"] = max(
            0.0, float(data["last_daily_time"])
        )
    except (ValueError, TypeError):
        data["last_daily_time"] = 0.0
    return data


def load_data():
    for path in (SAVE_FILE, BACKUP_FILE):
        if os.path.exists(path):
            try:
                with open(path, "r") as file:
                    saved = json.load(file)
                return repair_data(saved)
            except Exception:
                continue

    return fresh_data()


data = load_data()


def save_data():
    """Save game progress safely."""
    try:
        folder = os.path.dirname(os.path.abspath(SAVE_FILE))
        os.makedirs(folder, exist_ok=True)

        temp_path = os.path.join(folder, "linger_car_temp.json")

        with open(temp_path, "w") as file:
            json.dump(data, file, indent=2)
            file.flush()
            os.fsync(file.fileno())

        # Verify saved data
        with open(temp_path, "r") as file:
            json.load(file)

        # Keep the previous save as backup
        if os.path.exists(SAVE_FILE):
            shutil.copy2(SAVE_FILE, BACKUP_FILE)

        # Replace main save
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)

        os.rename(temp_path, SAVE_FILE)

        return True

    except Exception as error:
        print("SAVE ERROR:", repr(error))
        return False


# -------------------- GAME CONTENT --------------------


SKINS = [
    {"name": "Yellow", "color": YELLOW, "price": 0},
    {"name": "Red", "color": RED, "price": 10},
    {"name": "Blue", "color": BLUE, "price": 20},
    {"name": "Green", "color": GREEN, "price": 25},
    {"name": "Pink", "color": PINK, "price": 35},
    {"name": "White", "color": WHITE, "price": 50},

    # 7 NEW SKINS
    {"name": "Orange", "color": (255, 130, 25), "price": 65},
    {"name": "Purple", "color": (160, 70, 255), "price": 80},
    {"name": "Cyan", "color": (0, 230, 255), "price": 100},
    {"name": "Black", "color": (35, 35, 45), "price": 125},
    {"name": "Gold", "color": (255, 200, 30), "price": 150},
    {"name": "Silver", "color": (190, 200, 215), "price": 175},
    {"name": "Crimson", "color": (190, 20, 55), "price": 200},
]


CARS = [
    {
        "name": "Hatchback",
        "speed": 1.0,
        "lives": 3,
        "handling": 1.0,
        "price": 0
    },
    {
        "name": "Sports Car",
        "speed": 1.25,
        "lives": 3,
        "handling": 0.85,
        "price": 250
    },
    {
        "name": "Muscle Car",
        "speed": 1.15,
        "lives": 4,
        "handling": 0.7,
        "price": 400
    },
    {
        "name": "Supercar",
        "speed": 1.5,
        "lives": 2,
        "handling": 1.0,
        "price": 700
    },
    {
        "name": "Off-roader",
        "speed": 0.9,
        "lives": 5,
        "handling": 0.8,
        "price": 550
    },
        {
        "name": "Neon Phantom",
        "speed": 1.9,
        "lives": 4,
        "handling": 1.5,
        "price": 0,
        "gem_price": 300
    },
    {
        "name": "Audi",
        "speed": 2.0,
        "lives": 3,
        "handling": 1.7,
        "price": 999,
    },
{
        "name": "Godner",
        "speed": 5.0,
        "lives": 5,
        "handling": 10.0,
        "price": 999999,
        "gem_price": 9999
    }
]


TRAILS = [
    {"name": "None", "color": None, "price": 0},
    {"name": "Neon Pink", "color": PINK, "price": 100},
    {"name": "Electric Blue", "color": CYAN, "price": 150},
    {"name": "Lime", "color": GREEN, "price": 200},

    # 4 NEW TRAILS
    {"name": "Fire", "color": (255, 100, 20), "price": 250},
    {"name": "Purple Plasma", "color": (170, 50, 255), "price": 300},
    {"name": "Ice", "color": (150, 240, 255), "price": 350},
    {"name": "Golden Glow", "color": (255, 210, 40), "price": 400},
]


LEVELS = [
    {"name": "Warm-up", "target": 75, "reward": 30},
    {"name": "City Rush", "target": 125, "reward": 60},
    {"name": "Night Highway", "target": 200, "reward": 100},
    {"name": "Danger Zone", "target": 300, "reward": 150},
    {"name": "Final Drive", "target": 450, "reward": 250},
    {"name": "jsks", "target": 800, "reward": 985},
    
    {"name": "lala", "target": 1000, "reward": 1250},
]

UPGRADE_NAMES = [
    ("engine", "Engine", "Improves driving speed"),
    ("handling", "Handling", "Improves steering"),
    ("armor", "Armor", "Reduces collision damage"),
    ("extra_life", "Extra Life", "Adds a starting life"),
    ("coin_bonus", "Coin Bonus", "Earn extra CREDITS"),
]

# -------------------- PROMO CODES --------------------

# These are original codes for this game.
# Each code can only be redeemed once per save.

PROMO_CODES = {
    # Original codes
    "NEONSTART": {"CREDITS": 100},
    "CITYRIDE": {"boosters": 3},
    "NIGHTDRIVE": {"CREDITS": 250},
    "LINGERDIAMONDS": {"DIAMONDS": 10},
    "FULLTANK": {"boosters": 5, "shields": 5},
    "CALCVLATOR": {"CREDITS": 67},
    "DONTTELLCHATGPT": {"CREDITS": 1000, "DIAMONDS": 190},
    "STUPIDGAME": {"CREDITS": 1},

    # New codes
    "PHANTOM300": {"DIAMONDS": 30},
    "NEONBOOST": {"boosters": 5},
    "HIGHWAYKING": {"CREDITS": 500},
    "GEMRUSH": {"DIAMONDS": 50},
    "ULTIMATEDRIVE": {"CREDITS": 750, "boosters": 3},
    "NIGHTRIDER": {"DIAMONDS": 25, "shields": 3},
    "LEGENDARY": {"CREDITS": 1000, "DIAMONDS": 50}
}


def redeem_code(code):
    code = code.strip().upper()

    if not code:
        return "ENTER A CODE"

    if code in data["used_codes"]:
        return "CODE ALREADY USED"

    if code not in PROMO_CODES:
        return "INVALID CODE"

    reward = PROMO_CODES[code]

    for key, amount in reward.items():
        data[key] += amount

    data["used_codes"].append(code)
    save_data()

    return "CODE REDEEMED!"


# -------------------- FONTS --------------------

def get_font(size, bold=True):
    return pygame.font.SysFont("arial", max(12, int(size)), bold)


FONT_CACHE = {}

def draw_text(txt, x, y, size=24, color=WHITE, center=True):
    size = int(size)

    if size not in FONT_CACHE:
        FONT_CACHE[size] = get_font(size)

    font = FONT_CACHE[size]
    image = font.render(str(txt), True, color)
    rect = image.get_rect()

    if center:
        rect.center = (int(x), int(y))
    else:
        rect.topleft = (int(x), int(y))

    screen.blit(image, rect)


# -------------------- SOUND AND MUSIC --------------------

AUDIO_READY = False
sounds = {}
music_channel = None



def create_tone(frequency, duration, volume=0.25, end_frequency=None):
    try:
        sample_rate = 22050
        count = int(sample_rate * duration)
        samples = bytearray()

        for i in range(count):
            t = i / sample_rate
            progress = i / max(1, count)
            fade = min(1, i / 300, (count - i) / 600)

            target = end_frequency if end_frequency else frequency
            current = frequency + (target - frequency) * progress

            wave = math.sin(2 * math.pi * current * t)
            value = int(32767 * volume * fade * wave)
            samples.extend(struct.pack("<h", value))

        return pygame.mixer.Sound(buffer=bytes(samples))

    except Exception as error:
        print("SOUND ERROR:", error)
        return None


def setup_audio():
    global AUDIO_READY, sounds, music_channel

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(
                frequency=22050,
                size=-16,
                channels=1,
                buffer=512
            )

        sounds["coin"] = create_tone(880, 0.12, 0.22, 1320)
        sounds["hit"] = create_tone(100, 0.22, 0.30, 55)
        sounds["boost"] = create_tone(180, 0.45, 0.22, 900)
        sounds["button"] = create_tone(700, 0.055, 0.12)
        sounds["level"] = create_tone(500, 0.40, 0.22, 1100)

        AUDIO_READY = True
        music_channel = pygame.mixer.Channel(0)

    except Exception as error:
        print("AUDIO DISABLED:", error)
        AUDIO_READY = False


def play_sound(name):
    if not AUDIO_READY or not data.get("sfx", True):
        return

    sound = sounds.get(name)

    if sound:
        try:
            sound.play()
        except Exception as error:
            print("SOUND ERROR:", error)


music_track = None
def start_music():
    global music_track

    if not AUDIO_READY:
        return

    if not data.get("music", True):
        if music_channel:
            music_channel.stop()
        return

    try:
        if music_channel and music_channel.get_busy():
            return

        if music_track is None:
            sample_rate = 22050
            bpm = 110
            beat = 60 / bpm
            samples = bytearray()

            sections = [
                [220, 261, 330, 392],
                [196, 247, 294, 370],
                [174, 220, 261, 349],
                [196, 247, 330, 392],
                [220, 277, 349, 440],
                [196, 247, 330, 392],
            ]

            for section_index, chord in enumerate(sections):
                for beat_index in range(4):
                    count = int(sample_rate * beat)

                    for i in range(count):
                        t = i / sample_rate
                        progress = i / count

                        fade = min(
                            1,
                            progress * 12,
                            (1 - progress) * 12
                        )

                        bass = math.sin(
                            2 * math.pi * (chord[0] / 2) * t
                        )

                        pad = sum(
                            math.sin(2 * math.pi * note * t)
                            for note in chord
                        ) / 4

                        pulse = math.sin(2 * math.pi * 2 * t)

                        melody_note = chord[
                            (beat_index + section_index) % 4
                        ]

                        melody = math.sin(
                            2 * math.pi * melody_note * t
                        )

                        wave = (
                            bass * 0.30
                            + pad * 0.35
                            + melody * 0.15
                            + pulse * 0.08
                        )

                        value = int(6500 * fade * wave)
                        samples.extend(struct.pack("<h", value))

            music_track = pygame.mixer.Sound(
                buffer=bytes(samples)
            )

        music_channel.play(music_track, loops=-1)

    except Exception as error:
        print("MUSIC ERROR:", error)


def update_audio():
    if not AUDIO_READY:
        return

    if not data.get("music", True):
        if music_channel:
            music_channel.stop()
    else:
        start_music()


setup_audio()

# -------------------- EXPERIENCE SYSTEM --------------------

def xp_required(level):
    return 100 + (level - 1) * 50



def add_xp(amount):
    if amount <= 0:
        return

    # Level 100 is the maximum
    if data["player_level"] >= 100:
        data["player_level"] = 100
        data["xp"] = 0
        save_data()
        return

    data["xp"] += int(amount)
    leveled_up = False

    while (
        data["player_level"] < 100
        and data["xp"] >= xp_required(data["player_level"])
    ):
        data["xp"] -= xp_required(data["player_level"])
        data["player_level"] += 1
        leveled_up = True

    # Stop XP progression at level 100
    if data["player_level"] >= 100:
        data["player_level"] = 100
        data["xp"] = 0

    if leveled_up:
        show_message("LEVEL UP!")
        play_sound("level")

    save_data()


def draw_xp_bar(x, y, width, height):
    needed = xp_required(data["player_level"])
    progress = min(1.0, data["xp"] / needed)

    pygame.draw.rect(
        screen, DARK,
        (x, y, width, height),
        border_radius=6
    )

    pygame.draw.rect(
        screen, CYAN,
        (x, y, int(width * progress), height),
        border_radius=6
    )

    pygame.draw.rect(
        screen, WHITE,
        (x, y, width, height),
        2,
        border_radius=6
    )


# -------------------- BUTTON SYSTEM --------------------

buttons = []


def add_button(name, rect, color=PURPLE, size=22):
    rect = pygame.Rect(rect)
    buttons.append((name, rect))

    pygame.draw.rect(
        screen, DARK, rect,
        border_radius=12
    )

    pygame.draw.rect(
        screen, color, rect, 3,
        border_radius=12
    )

    draw_text(
        name,
        rect.centerx,
        rect.centery,
        size,
        WHITE
    )


def add_back_button():
    add_button(
        "BACK",
        (W * 0.05, H * 0.025, W * 0.25, H * 0.065),
        PINK,
        18
    )


def button_hit(pos):
    for name, rect in reversed(buttons):
        if rect.collidepoint(pos):
            return name

    return None


# -------------------- MESSAGE SYSTEM --------------------

message = ""
message_timer = 0
chest_rewards = []
chest_reward_timer = 0
chest_popup_active = False

def show_chest_rewards():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(
        W * 0.10,
        H * 0.20,
        W * 0.80,
        H * 0.60
    )

    pygame.draw.rect(
        screen, (25, 15, 55), panel,
        border_radius=20
    )

    pygame.draw.rect(
        screen, CYAN, panel,
        3, border_radius=20
    )

    draw_text(
        "CHEST REWARDS!",
        W * 0.5, H * 0.28,
        25, CYAN
    )

    for i, reward in enumerate(chest_rewards):
        draw_text(
            reward,
            W * 0.5,
            H * (0.40 + i * 0.065),
            16, WHITE
        )

    menu_button(
        "CONTINUE",
        (W * 0.2, H * 0.70, W * 0.6, H * 0.07),
        PURPLE, 18
    )
def show_chest_rewards():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(
        W * 0.10,
        H * 0.20,
        W * 0.80,
        H * 0.60
    )

    pygame.draw.rect(
        screen, (25, 15, 55), panel,
        border_radius=20
    )

    pygame.draw.rect(
        screen, CYAN, panel,
        3, border_radius=20
    )

    draw_text(
        "YOU FOUND!",
        W * 0.5, H * 0.28,
        25, CYAN
    )

    for i, reward in enumerate(chest_rewards):
        draw_text(
            reward,
            W * 0.5,
            H * (0.40 + i * 0.065),
            16, WHITE
        )

    menu_button(
        "CONTINUE",
        (W * 0.2, H * 0.70, W * 0.6, H * 0.07),
        PURPLE, 18
    )
def show_message(msg):
    global message, message_timer

    message = str(msg)
    message_timer = 2.5
    
    # ============================================================
# PART 2: CITY, CAR DRAWING, TRAILS AND GAME ENGINE
# ============================================================

# -------------------- BACKGROUND --------------------

buildings = []

for i in range(15):
    buildings.append({
        "x": random.randint(0, W),
        "width": random.randint(35, 90),
        "height": random.randint(100, 280),
        "color": random.choice([PURPLE, BLUE, PINK])
    })

road_scroll = 0



def draw_background():
    global road_scroll

    screen.fill(BLACK)

    for side in (0, 1):
        for b in buildings:
            x = b["x"]

            if side == 1:
                x = W - x - b["width"]

            rect = pygame.Rect(
                x, H * 0.12,
                b["width"], b["height"]
            )

            pygame.draw.rect(screen, DARK, rect)
            pygame.draw.rect(screen, b["color"], rect, 2)

            for wy in range(
                int(H * 0.15),
                min(int(H * 0.15 + b["height"] - 15), H),
                35
            ):
                for wx in range(
                    int(x + 8),
                    int(x + b["width"] - 8),
                    22
                ):
                    pygame.draw.rect(
                        screen,
                        GOLD,
                        (wx, wy, 6, 9)
                    )

    road_left = W * 0.18
    road_right = W * 0.82

    pygame.draw.rect(
        screen,
        (25, 20, 45),
        (road_left, 0, road_right - road_left, H)
    )

    pygame.draw.line(
        screen, PINK,
        (road_left, 0), (road_left, H), 4
    )

    pygame.draw.line(
        screen, CYAN,
        (road_right, 0), (road_right, H), 4
    )

    road_scroll = (road_scroll + 5) % 70

    for y in range(-70, H + 70, 70):
        yy = y + road_scroll

        pygame.draw.rect(
            screen,
            GREY,
            (W * 0.495, yy, W * 0.01, 35)
        )



# -------------------- CAR DRAWING --------------------

def draw_car(x, y, color, scale=1.0):
    width = int(W * 0.095 * scale)
    height = int(H * 0.075 * scale)

    rect = pygame.Rect(
        int(x - width / 2),
        int(y - height / 2),
        width,
        height
    )

    pygame.draw.rect(
        screen,
        BLACK,
        rect.inflate(8, 8),
        border_radius=10
    )

    pygame.draw.rect(
        screen,
        color,
        rect,
        border_radius=9
    )

    pygame.draw.rect(
        screen,
        CYAN,
        (
            rect.x + width * 0.2,
            rect.y + height * 0.2,
            width * 0.6,
            height * 0.25
        ),
        border_radius=5
    )

    pygame.draw.rect(
        screen,
        WHITE,
        (
            rect.x + width * 0.18,
            rect.y + height * 0.72,
            width * 0.2,
            height * 0.1
        )
    )

    pygame.draw.rect(
        screen,
        WHITE,
        (
            rect.x + width * 0.62,
            rect.y + height * 0.72,
            width * 0.2,
            height * 0.1
        )
    )

    return rect


def draw_obstacle(obstacle):
    x = int(obstacle["x"])
    y = int(obstacle["y"])
    kind = obstacle["size"]

    if kind == "car":
        width = int(W * 0.09)
        height = int(H * 0.07)
        color = RED

    elif kind == "truck":
        width = int(W * 0.13)
        height = int(H * 0.105)
        color = GOLD

    else:
        width = int(W * 0.085)
        height = int(H * 0.075)
        color = PINK

    rect = pygame.Rect(
        x - width // 2,
        y - height // 2,
        width,
        height
    )

    pygame.draw.rect(
        screen, BLACK,
        rect.inflate(8, 8),
        border_radius=8
    )

    pygame.draw.rect(
        screen, color,
        rect,
        border_radius=8
    )

    if kind == "car":
        pygame.draw.rect(
            screen, CYAN,
            (
                rect.x + width * 0.2,
                rect.y + height * 0.2,
                width * 0.6,
                height * 0.25
            ),
            border_radius=4
        )

    elif kind == "truck":
        pygame.draw.rect(
            screen, WHITE,
            (
                rect.x + width * 0.12,
                rect.y + height * 0.15,
                width * 0.76,
                height * 0.3
            ),
            border_radius=3
        )

        pygame.draw.line(
            screen, BLACK,
            (rect.centerx, rect.y),
            (rect.centerx, rect.bottom),
            3
        )

    else:
        pygame.draw.line(
            screen, WHITE,
            rect.topleft,
            rect.bottomright,
            3
        )

        pygame.draw.line(
            screen, WHITE,
            rect.topright,
            rect.bottomleft,
            3
        )

    return rect


# -------------------- TRAIL SYSTEM --------------------

trail_particles = []


def create_trail_particle():
    if data["trail"] <= 0:
        return

    color = TRAILS[data["trail"]]["color"]

    if color is None:
        return

    trail_particles.append({
        "x": G["x"] + random.randint(-8, 8),
        "y": G["y"] + H * 0.035,
        "radius": random.randint(3, 7),
        "life": 0.45,
        "max_life": 0.45,
        "color": color
    })


def update_trails(dt):
    for particle in trail_particles[:]:
        particle["y"] += 100 * dt
        particle["life"] -= dt

        if particle["life"] <= 0:
            trail_particles.remove(particle)


def draw_trails():
    for particle in trail_particles:
        ratio = particle["life"] / particle["max_life"]

        radius = max(
            1,
            int(particle["radius"] * ratio)
        )

        pygame.draw.circle(
            screen,
            particle["color"],
            (int(particle["x"]), int(particle["y"])),
            radius
        )


# -------------------- GAME STATE --------------------

scene = "menu"
previous_scene = "menu"

G = {}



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

        "lives": min(5, lives),

        "x": W * 0.5,
        "y": H * 0.73,
        "steer_x": 0.0,
        "steer_y": 0.0,

        "speed": 1.0,

        "obstacles": [],
        "pickups": [],

        "spawn_timer": 0,
        "pickup_timer": 0,

        "boost_time": 0,
        "shield_time": 0,
        "invincible": 0,

        "boost_count": data["boosters"],
        "shield_count": data["shields"],

        "distance": 0,
        "finished": False,

        "xp_awarded": 0
    }

    trail_particles = []
    reset_joystick()

    scene = "game"



# -------------------- JOYSTICK --------------------

joy_active = False
joy_finger = None

joy_center = (W * 0.16, H * 0.84)
joy_knob = list(joy_center)

joy_radius = min(W, H) * 0.09

joy_dx = 0
joy_dy = 0


def reset_joystick():
    global joy_active, joy_finger
    global joy_knob, joy_dx, joy_dy

    joy_active = False
    joy_finger = None

    joy_knob = list(joy_center)

    joy_dx = 0
    joy_dy = 0


def update_joystick(pos):
    global joy_knob, joy_dx, joy_dy

    dx = pos[0] - joy_center[0]
    dy = pos[1] - joy_center[1]

    distance = math.hypot(dx, dy)

    if distance > joy_radius:
        dx = dx / distance * joy_radius
        dy = dy / distance * joy_radius

    joy_knob = [
        joy_center[0] + dx,
        joy_center[1] + dy
    ]

    joy_dx = dx / joy_radius
    joy_dy = dy / joy_radius


def draw_joystick():
    pygame.draw.circle(
        screen,
        (45, 35, 75),
        (int(joy_center[0]), int(joy_center[1])),
        int(joy_radius)
    )

    pygame.draw.circle(
        screen,
        CYAN,
        (int(joy_center[0]), int(joy_center[1])),
        int(joy_radius),
        3
    )

    pygame.draw.circle(
        screen,
        PURPLE,
        (int(joy_knob[0]), int(joy_knob[1])),
        int(joy_radius * 0.38)
    )

    pygame.draw.circle(
        screen,
        PINK,
        (int(joy_knob[0]), int(joy_knob[1])),
        int(joy_radius * 0.38),
        3
    )


# -------------------- GAME ACTIONS --------------------


def use_boost():
    if scene != "game":
        return

    if G.get("boost_count", 0) <= 0:
        show_message("NO NITRO LEFT!")
        return

    G["boost_count"] -= 1
    G["boost_time"] = 3.0

    play_sound("boost")
    show_message("NITRO ACTIVATED!")

    if G["boost_count"] > 0 and G["boost_time"] <= 0:
        G["boost_count"] -= 1
        G["boost_time"] = 5

        play_sound("boost")


def use_shield():
    if scene != "game":
        return

    if G["shield_count"] > 0 and G["shield_time"] <= 0:
        G["shield_count"] -= 1
        G["shield_time"] = 4.0

        play_sound("button")


def collect_coin():
    bonus = 1 + data["upgrades"]["coin_bonus"]

    G["CREDITS"] += bonus

    add_xp(5)
    play_sound("coin")


# -------------------- FINISH GAME --------------------

def finish_game():
    global scene

    if G.get("finished", False):
        return

    G["finished"] = True

    data["CREDITS"] += G["CREDITS"]

    data["boosters"] = G["boost_count"]
    data["shields"] = G["shield_count"]

    if G["points"] > data["best"]:
        data["best"] = G["points"]

    if G["mode"] == "campaign":
        level = G["level"]

        if G["points"] >= LEVELS[level]["target"]:
            if level not in data["completed"]:
                data["completed"].append(level)

                data["CREDITS"] += LEVELS[level]["reward"]
                add_xp(50)

    save_data()

    scene = "results"


# -------------------- GAME UPDATE --------------------

def update_game(dt):
    if scene != "game":
        return

    car = CARS[data["car"]]
    upgrades = data["upgrades"]

    speed = car["speed"] * (
        1 + upgrades["engine"] * 0.08
    )

    if G["boost_time"] > 0:
        G["boost_time"] = max(0, G["boost_time"] - dt)
        speed *= 1.35

    if G["shield_time"] > 0:
        G["shield_time"] = max(0, G["shield_time"] - dt)

    if G["invincible"] > 0:
        G["invincible"] = max(0, G["invincible"] - dt)

    G["speed"] = speed

       # Handling controls steering responsiveness
    handling = car["handling"] * (
        1 + upgrades["handling"] * 0.35
    )

    response = 4.0 * handling

    G["steer_x"] += (
        joy_dx - G["steer_x"]
    ) * min(1, response * dt)

    G["steer_y"] += (
        joy_dy - G["steer_y"]
    ) * min(1, response * dt)

    # Engine controls player movement speed
    G["x"] += G["steer_x"] * W * 0.35 * speed * dt
    G["y"] += G["steer_y"] * H * 0.25 * speed * dt

    G["x"] = max(W * 0.23, min(W * 0.77, G["x"]))
    G["y"] = max(H * 0.20, min(H * 0.78, G["y"]))

    # Campaign and endless point rate
    G["distance"] += dt * 2 * speed
    G["points"] = int(G["distance"])

    # Award XP once per new point
    if G["points"] > G["xp_awarded"]:
        difference = G["points"] - G["xp_awarded"]
        G["xp_awarded"] = G["points"]
        add_xp(difference)

    create_trail_particle()
    update_trails(dt)

    G["spawn_timer"] += dt
    G["pickup_timer"] += dt

    # Diamond spawning: every 30 seconds, 20% chance
    if G["mode"] == "endless":
        G["diamond_timer"] = G.get("diamond_timer", 0) + dt

        if G["diamond_timer"] >= 30:
            G["diamond_timer"] -= 30

            if random.random() < 0.20:
                spawn_diamond()

    # Difficulty
    difficulty = 1 + G["points"] / 300

    if G["mode"] == "campaign":
        difficulty += G["level"] * 0.2

    # Spawn obstacles
    if G["spawn_timer"] > max(0.35, 1.1 / difficulty):
        G["spawn_timer"] = 0

        lane = random.choice([
            W * 0.31,
            W * 0.43,
            W * 0.57,
            W * 0.69
        ])

        G["obstacles"].append({
            "x": lane,
            "y": -H * 0.1,
            "size": random.choice([
                "car",
                "truck",
                "block"
            ]),
            "speed": random.uniform(250, 370) * difficulty
        })

    # Spawn normal pickups
    if G["pickup_timer"] > 3:
        G["pickup_timer"] = 0

        if random.random() < 0.65:
            G["pickups"].append({
                "x": random.choice([
                    W * 0.32,
                    W * 0.43,
                    W * 0.57,
                    W * 0.68
                ]),
                "y": -30,
                "type": random.choice([
                    "coin",
                    "heart",
                    "boost"
                ])
            })

    player_rect = pygame.Rect(
        G["x"] - W * 0.045,
        G["y"] - H * 0.035,
        W * 0.09,
        H * 0.07
    )

    # Obstacles
    for obstacle in G["obstacles"][:]:
        obstacle["y"] += obstacle["speed"] * dt

        enemy_rect = pygame.Rect(
            obstacle["x"] - W * 0.045,
            obstacle["y"] - H * 0.035,
            W * 0.09,
            H * 0.07
        )

        if player_rect.colliderect(enemy_rect):
            G["obstacles"].remove(obstacle)

            if G["shield_time"] > 0:
                continue

            if G["invincible"] <= 0:
                armor = upgrades["armor"]

                damage_chance = max(
                    0.2,
                    1 - armor * 0.15
                )

                if random.random() < damage_chance:
                    G["lives"] -= 1

                G["invincible"] = 1.2
                play_sound("hit")

                if G["lives"] <= 0:
                    finish_game()
                    return

        elif obstacle["y"] > H + 50:
            G["obstacles"].remove(obstacle)
            collect_coin()

    # Pickups
    for pickup in G["pickups"][:]:
        pickup["y"] += 250 * dt

        pickup_rect = pygame.Rect(
            pickup["x"] - 18,
            pickup["y"] - 18,
            36,
            36
        )

        if player_rect.colliderect(pickup_rect):
            if pickup["type"] == "coin":
                collect_coin()

            elif pickup["type"] == "heart":
                G["lives"] = min(5, G["lives"] + 1)
                add_xp(1)

            elif pickup["type"] == "boost":
                G["boost_count"] += 1
                add_xp(2)

            elif pickup["type"] == "diamond":
                collect_diamond()

            G["pickups"].remove(pickup)

        elif pickup["y"] > H + 40:
            G["pickups"].remove(pickup)

    # Campaign target
    if G["mode"] == "campaign":
        target = LEVELS[G["level"]]["target"]

        if G["points"] >= target:
            finish_game()


# -------------------- GAME DRAW --------------------

def draw_game():
    draw_background()

    draw_trails()

    # Obstacles
    for obstacle in G["obstacles"]:
        draw_obstacle(obstacle)


    # Pickups
    for pickup in G["pickups"]:
        color = GOLD

        if pickup["type"] == "heart":
            color = RED
        elif pickup["type"] == "boost":
            color = CYAN
        elif pickup["type"] == "diamond":
            color = CYAN

        pygame.draw.circle(
            screen,
            color,
            (int(pickup["x"]), int(pickup["y"])),
            15
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (int(pickup["x"]), int(pickup["y"])),
            15,
            2
        )

        if pickup["type"] == "diamond":
            x = int(pickup["x"])
            y = int(pickup["y"])

            pygame.draw.polygon(
                screen,
                CYAN,
                [
                    (x, y - 17),
                    (x + 12, y),
                    (x, y + 17),
                    (x - 12, y)
                ]
            )

    # Player car
    skin_index = max(
        0,
        min(int(data["skin"]), len(SKINS) - 1)
    )

    skin_color = SKINS[skin_index]["color"]

    if G["invincible"] <= 0 or int(pygame.time.get_ticks() / 100) % 2 == 0:
        draw_car(
            G["x"],
            G["y"],
            skin_color
        )

    if G["shield_time"] > 0:
        pygame.draw.circle(
            screen,
            CYAN,
            (int(G["x"]), int(G["y"])),
            int(W * 0.07),
            3
        )

    # HUD
    draw_text(
        "POINTS: " + str(G["points"]),
        W * 0.5, H * 0.035,
        22, WHITE
    )

    draw_text(
        "LIVES: " + str(G["lives"]),
        W * 0.18, H * 0.09,
        17, RED
    )

    draw_text(
        "BOOST: " + str(G["boost_count"]),
        W * 0.5, H * 0.09,
        17, CYAN
    )

    draw_text(
        "SHIELD: " + str(G["shield_count"]),
        W * 0.82, H * 0.09,
        17, GREEN
    )

    # XP display
    draw_text(
        "LV " + str(data["player_level"]),
        W * 0.13, H * 0.15,
        15, GOLD
    )

    draw_xp_bar(
        W * 0.28,
        H * 0.135,
        W * 0.62,
        H * 0.018
    )

    # Coin counter
    coin_x = W * 0.28
    currency_y = H * 0.175

    pygame.draw.circle(
        screen,
        GOLD,
        (int(coin_x), int(currency_y)),
        10
    )

    draw_text(
        str(data["CREDITS"]),
        coin_x + 25,
        currency_y,
        17,
        GOLD,
        center=False
    )

    # Gem counter
    gem_x = W * 0.58

    gem_points = [
        (int(gem_x), int(currency_y - 11)),
        (int(gem_x + 11), int(currency_y + 8)),
        (int(gem_x - 11), int(currency_y + 8))
    ]

    pygame.draw.polygon(
        screen,
        CYAN,
        gem_points
    )

    draw_text(
        str(data["DIAMONDS"]),
        gem_x + 20,
        currency_y,
        17,
        CYAN,
        center=False
    )

    if G["boost_time"] > 0:
        draw_text(
            "NITRO %.1f" % G["boost_time"],
            W * 0.5, H * 0.19,
            17, CYAN
        )

    if G["shield_time"] > 0:
        draw_text(
            "SHIELD %.1f" % G["shield_time"],
            W * 0.5, H * 0.22,
            17, GREEN
        )

    draw_joystick()

    add_button(
        "NITRO",
        (W * 0.68, H * 0.78, W * 0.27, H * 0.075),
        CYAN, 17
    )

    add_button(
        "SHIELD",
        (W * 0.68, H * 0.87, W * 0.27, H * 0.075),
        GREEN, 17
    )

    add_button(
        "PAUSE",
        (W * 0.78, H * 0.025, W * 0.18, H * 0.055),
        PINK, 14
    )
    
# ============================================================
# PART 3: MENUS, GARAGE, DAILY REWARDS AND PROMO SCREEN
# ============================================================

# -------------------- MENU BUTTON SYSTEM --------------------

UI_RECTS = {}

def menu_button(label, rect, color=PURPLE, size=18):
    r = pygame.Rect(
        int(rect[0]), int(rect[1]),
        int(rect[2]), int(rect[3])
    )

    UI_RECTS[label] = r
    add_button(label, rect, color, size)


def begin_menu():
    UI_RECTS.clear()
    draw_background()


def draw_header(title):
    draw_text(
        title,
        W * 0.5, H * 0.09,
        29, CYAN
    )

    draw_text(
        "LEVEL " + str(data["player_level"]) +
        "   |   CREDITS " + str(data["CREDITS"]),
        W * 0.5, H * 0.145,
        15, GOLD
    )


# -------------------- MAIN MENU --------------------

def draw_main_menu():
    begin_menu()

    draw_text(
        "LINGER CAR",
        W * 0.5, H * 0.17,
        37, CYAN
    )

    draw_text(
        "NEON CITY",
        W * 0.5, H * 0.23,
        25, PINK
    )

    draw_car(
        W * 0.5,
        H * 0.37,
        CYAN,
        1.5
    )

    draw_text(
        "BEST: " + str(data["best"]),
        W * 0.5, H * 0.47,
        19, GOLD
    )

    menu_button(
        "PLAY",
        (W * 0.2, H * 0.53, W * 0.6, H * 0.07),
        CYAN, 22
    )

    menu_button(
        "CAMPAIGN",
        (W * 0.2, H * 0.62, W * 0.6, H * 0.065),
        PURPLE, 18
    )

    menu_button(
        "GARAGE",
        (W * 0.2, H * 0.705, W * 0.28, H * 0.065),
        PINK, 16
    )

    menu_button(
        "SHOP",
        (W * 0.52, H * 0.705, W * 0.28, H * 0.065),
        GOLD, 16
    )

    menu_button(
        "DAILY",
        (W * 0.2, H * 0.79, W * 0.28, H * 0.065),
        GREEN, 16
    )

    menu_button(
        "PROMO",
        (W * 0.52, H * 0.79, W * 0.28, H * 0.065),
        CYAN, 16
    )

    menu_button(
        "SETTINGS",
        (W * 0.2, H * 0.875, W * 0.6, H * 0.06),
        GREY, 16
    )

    draw_xp_bar(
        W * 0.2,
        H * 0.96,
        W * 0.6,
        H * 0.018
    )


# -------------------- DAILY REWARDS --------------------

DAILY_REWARDS = [
    {"CREDITS": 10, "DIAMONDS": 0},
    {"CREDITS": 15, "DIAMONDS": 0},
    {"CREDITS": 20, "DIAMONDS": 0},
    {"CREDITS": 25, "DIAMONDS": 0},
    {"CREDITS": 30, "DIAMONDS": 1},
    {"CREDITS": 50, "DIAMONDS": 5},
    {"CREDITS": 100, "DIAMONDS": 10}
]



def claim_daily_reward():
    data.setdefault("last_daily_time", 0)
    data.setdefault("daily_streak", 0)

    now = time.time()
    last_claim = float(data["last_daily_time"])

    # Check the 24-hour cooldown
    if last_claim > 0 and now - last_claim < 86400:
        remaining = int(86400 - (now - last_claim))
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60

        show_message(
            "Come back in " + str(hours) +
            "h " + str(minutes) + "m!"
        )
        return

    # Advance the reward day
    if last_claim > 0 and now - last_claim < 172800:
        data["daily_streak"] += 1
    else:
        data["daily_streak"] = 0

    day = data["daily_streak"] % 7
    reward = DAILY_REWARDS[day]

    data["CREDITS"] += reward["CREDITS"]
    data["DIAMONDS"] += reward["DIAMONDS"]

    data["last_daily_time"] = now

    if save_data():
        if reward["DIAMONDS"] > 0:
            show_message("Daily reward: 10 DIAMONDS!")
        else:
            show_message(
                "Daily reward: " +
                str(reward["CREDITS"]) + " CREDITS!"
            )
    else:
        show_message("Save failed! Try again.")




def draw_daily():
    begin_menu()
    draw_header("DAILY REWARDS")

    data.setdefault("last_daily_time", 0)
    data.setdefault("daily_streak", 0)

    now = time.time()
    last_claim = float(data["last_daily_time"])
    elapsed = now - last_claim

    # Determine the next reward day
    if last_claim > 0 and elapsed < 172800:
        next_day = (data["daily_streak"] + 1) % 7
    else:
        next_day = 0

    for i, reward in enumerate(DAILY_REWARDS):
        y = H * (0.25 + i * 0.075)

        color = CYAN if i == next_day else PURPLE

        if reward["DIAMONDS"] > 0:
            reward_text = str(reward["DIAMONDS"]) + " DIAMONDS"
        else:
            reward_text = str(reward["CREDITS"]) + " CREDITS"

        pygame.draw.rect(
            screen,
            color,
            (
                W * 0.16,
                y,
                W * 0.68,
                H * 0.055
            ),
            2,
            border_radius=8
        )

        draw_text(
            "DAY " + str(i + 1) + "  -  " + reward_text,
            W * 0.5,
            y + H * 0.027,
            16,
            WHITE
        )

    if last_claim > 0 and elapsed < 86400:
        remaining = int(86400 - elapsed)
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        button_text = f"WAIT {hours}H {minutes}M"
    else:
        button_text = "CLAIM REWARD"

    menu_button(
        button_text,
        (W * 0.2, H * 0.81, W * 0.6, H * 0.065),
        GREEN, 18
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.9, W * 0.6, H * 0.06),
        GREY, 17
    )



# -------------------- CAMPAIGN --------------------

def draw_campaign():
    begin_menu()
    draw_header("CAMPAIGN")

    for i, level in enumerate(LEVELS):
        y = H * (0.23 + i * 0.105)

        completed = i in data["completed"]

        if completed:
            color = GREEN
            status = "COMPLETED"
        else:
            color = PURPLE
            status = "PLAY"

        if i > 0 and (i - 1) not in data["completed"]:
            color = GREY
            status = "LOCKED"

        pygame.draw.rect(
            screen,
            color,
            (
                W * 0.1,
                y,
                W * 0.8,
                H * 0.08
            ),
            2,
            border_radius=9
        )

        draw_text(
            "LEVEL " + str(i + 1),
            W * 0.28,
            y + H * 0.025,
            17,
            WHITE
        )

        draw_text(
            str(level["target"]) + " POINTS",
            W * 0.28,
            y + H * 0.055,
            13,
            GOLD
        )

        draw_text(
            status,
            W * 0.7,
            y + H * 0.04,
            14,
            color
        )

        UI_RECTS["LEVEL_" + str(i)] = pygame.Rect(
            W * 0.1,
            y,
            W * 0.8,
            H * 0.08
        )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.91, W * 0.6, H * 0.06),
        GREY, 17
    )


# -------------------- GARAGE --------------------

def draw_garage():
    begin_menu()
    draw_header("GARAGE")

    car = CARS[data["car"]]

    draw_car(
        W * 0.5,
        H * 0.37,
        SKINS[data["skin"]]["color"],
        1.8
    )

    draw_text(
        car["name"],
        W * 0.5,
        H * 0.48,
        24,
        CYAN
    )

    draw_text(
        "SPEED: " + str(car["speed"]),
        W * 0.5,
        H * 0.54,
        16,
        WHITE
    )

    draw_text(
        "HANDLING: " + str(car["handling"]),
        W * 0.5,
        H * 0.58,
        16,
        WHITE
    )

    draw_text(
        "LIVES: " + str(car["lives"]),
        W * 0.5,
        H * 0.62,
        16,
        RED
    )

    menu_button(
        "PREVIOUS CAR",
        (W * 0.08, H * 0.68, W * 0.4, H * 0.065),
        PURPLE, 14
    )

    menu_button(
        "NEXT CAR",
        (W * 0.52, H * 0.68, W * 0.4, H * 0.065),
        PURPLE, 14
    )

    menu_button(
        "SKINS",
        (W * 0.08, H * 0.77, W * 0.4, H * 0.065),
        PINK, 17
    )

    menu_button(
        "TRAILS",
        (W * 0.52, H * 0.77, W * 0.4, H * 0.065),
        CYAN, 17
    )

    menu_button(
        "UPGRADES",
        (W * 0.2, H * 0.86, W * 0.6, H * 0.06),
        GOLD, 17
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.93, W * 0.6, H * 0.05),
        GREY, 15
    )


# -------------------- SKINS --------------------


def draw_skins():
    global skin_scroll

    begin_menu()
    draw_header("CAR SKINS")

    # Scrolling area
    top = int(H * 0.19)
    bottom = int(H * 0.87)
    item_height = int(H * 0.075)
    spacing = int(H * 0.085)
    skin_touch_y = 0
    skin_swiping = False

    max_scroll = max(
        0,
        len(SKINS) * spacing - (bottom - top)
    )

    skin_scroll = max(0, min(skin_scroll, max_scroll))

    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, top, W, bottom - top))

    UI_RECTS.clear()

    for i, skin in enumerate(SKINS):
        y = int(top + i * spacing - skin_scroll)

        owned = i in data["owned_skins"]
        color = skin["color"]

        rect = pygame.Rect(
            int(W * 0.15),
            y,
            int(W * 0.7),
            item_height
        )

        pygame.draw.rect(
            screen, color, rect,
            border_radius=8
        )

        pygame.draw.rect(
            screen, WHITE, rect,
            2, border_radius=8
        )

        if data["skin"] == i:
            status = "EQUIPPED"
        elif owned:
            status = "OWNED"
        else:
            status = str(skin["price"]) + " CREDITS"

        draw_text(
            skin["name"] + "  |  " + status,
            W * 0.5,
            y + item_height // 2,
            15,
            BLACK
        )

        UI_RECTS["SKIN_" + str(i)] = rect

    screen.set_clip(old_clip)

    menu_button(
        "BACK",
        (W * 0.2, H * 0.91, W * 0.6, H * 0.06),
        GREY, 17
    )



# -------------------- TRAILS MENU --------------------

def draw_trails_menu():
    begin_menu()
    draw_header("TRAIL COLLECTION")

    for i, trail in enumerate(TRAILS):
        y = H * (0.24 + i * 0.085)

        owned = i in data["owned_trails"]

        color = trail["color"]

        if color is None:
            color = GREY

        pygame.draw.rect(
            screen,
            color,
            (
                W * 0.15,
                y,
                W * 0.7,
                H * 0.065
            ),
            3,
            border_radius=8
        )

        if data["trail"] == i:
            status = "EQUIPPED"
        elif owned:
            status = "OWNED"
        else:
            status = str(trail["price"]) + " CREDITS"

        draw_text(
            trail["name"] + "  |  " + status,
            W * 0.5,
            y + H * 0.032,
            15,
            WHITE
        )

        UI_RECTS["TRAIL_" + str(i)] = pygame.Rect(
            W * 0.15,
            y,
            W * 0.7,
            H * 0.065
        )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.91, W * 0.6, H * 0.06),
        GREY, 17
    )


# -------------------- UPGRADES --------------------


def draw_upgrades():
    begin_menu()
    draw_header("UPGRADES")

    for i, upgrade in enumerate(UPGRADE_NAMES):
        key, title, description = upgrade

        y = H * (0.24 + i * 0.105)

        level = data["upgrades"].get(key, 0)
        price = 100 * (level + 1)

        pygame.draw.rect(
            screen,
            PURPLE,
            (
                W * 0.1,
                y,
                W * 0.8,
                H * 0.08
            ),
            2,
            border_radius=8
        )

        draw_text(
            title.upper(),
            W * 0.35,
            y + H * 0.025,
            16,
            WHITE
        )

        draw_text(
            "LEVEL " + str(level),
            W * 0.35,
            y + H * 0.055,
            13,
            CYAN
        )

        draw_text(
            str(price) + " CREDITS",
            W * 0.7,
            y + H * 0.04,
            14,
            GOLD
        )

        UI_RECTS["UPGRADE_" + key] = pygame.Rect(
            W * 0.1,
            y,
            W * 0.8,
            H * 0.08
        )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.91, W * 0.6, H * 0.06),
        GREY, 17
    )



# -------------------- SHOP --------------------

def draw_shop():
    begin_menu()
    draw_header("NEON SHOP")

    # Booster
    menu_button(
        "BUY BOOSTER",
        (W * 0.15, H * 0.24, W * 0.7, H * 0.07),
        CYAN, 17
    )

    draw_text(
        "50 CREDITS",
        W * 0.5, H * 0.32,
        14, GOLD
    )

    # Shield
    menu_button(
        "BUY SHIELD",
        (W * 0.15, H * 0.36, W * 0.7, H * 0.07),
        GREEN, 17
    )

    draw_text(
        "75 CREDITS",
        W * 0.5, H * 0.44,
        14, GOLD
    )

    # Free daily chest
    menu_button(
        "FREE DAILY CHEST",
        (W * 0.15, H * 0.51, W * 0.7, H * 0.075),
        PURPLE, 17
    )

    # Premium chest
    menu_button(
        "PREMIUM CHEST",
        (W * 0.15, H * 0.63, W * 0.7, H * 0.075),
        CYAN, 17
    )

    draw_text(
        "COST: 20 DIAMONDS",
        W * 0.5, H * 0.72,
        14, GOLD
    )

    # Inventory
    draw_text(
        "BOOSTERS: " + str(data["boosters"]),
        W * 0.28, H * 0.80,
        14, CYAN
    )

    draw_text(
        "SHIELDS: " + str(data["shields"]),
        W * 0.72, H * 0.80,
        14, GREEN
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.88, W * 0.6, H * 0.06),
        GREY, 17
    )


# -------------------- SETTINGS --------------------


def draw_settings():
    begin_menu()
    draw_header("SETTINGS")

    music_text = (
        "MUSIC: ON"
        if data.get("music", True)
        else "MUSIC: OFF"
    )

    sound_text = (
        "SOUND: ON"
        if data.get("sfx", True)
        else "SOUND: OFF"
    )

    menu_button(
        music_text,
        (W * 0.15, H * 0.28, W * 0.7, H * 0.08),
        CYAN, 19
    )

    menu_button(
        sound_text,
        (W * 0.15, H * 0.40, W * 0.7, H * 0.08),
        PURPLE, 19
    )

    menu_button(
        "RESET",
        (W * 0.15, H * 0.55, W * 0.7, H * 0.08),
        RED, 19
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.78, W * 0.6, H * 0.07),
        GREY, 18
    )

    # Version label
    draw_text(
        "VERSION 1.0",
        W * 0.90,
        H * 0.96,
        12,
        GREY
    )
def draw_reset_confirmation():
    begin_menu()
    draw_header("RESET GAME")

    draw_text(
        "ARE YOU SURE?",
        W * 0.5, H * 0.32,
        25, RED
    )

    draw_text(
        "ALL SAVED PROGRESS WILL BE DELETED!",
        W * 0.5, H * 0.43,
        14, WHITE
    )

    menu_button(
        "CANCEL",
        (W * 0.15, H * 0.57, W * 0.7, H * 0.08),
        GREY, 19
    )

    menu_button(
        "RESET EVERYTHING",
        (W * 0.15, H * 0.70, W * 0.7, H * 0.08),
        RED, 17
    )


# -------------------- PROMO CODE SCREEN --------------------

promo_text = ""
promo_message = "TAP THE BOX TO ENTER A CODE"
promo_input_active = False

promo_input_rect = pygame.Rect(
    int(W * 0.1),
    int(H * 0.43),
    int(W * 0.8),
    int(H * 0.085)
)

promo_submit_rect = pygame.Rect(
    int(W * 0.2),
    int(H * 0.57),
    int(W * 0.6),
    int(H * 0.075)
)


def draw_promo():
    begin_menu()
    draw_header("PROMO CODES")

    draw_text(
        "ENTER YOUR CODE BELOW",
        W * 0.5, H * 0.32,
        17, WHITE
    )

    pygame.draw.rect(
        screen,
        (25, 20, 45),
        promo_input_rect,
        border_radius=8
    )

    border_color = CYAN if promo_input_active else PURPLE

    pygame.draw.rect(
        screen,
        border_color,
        promo_input_rect,
        3,
        border_radius=8
    )

    shown_text = promo_text

    if not shown_text:
        shown_text = "TAP HERE TO TYPE"

    draw_text(
        shown_text,
        W * 0.5,
        H * 0.472,
        18,
        WHITE if promo_text else GREY
    )

    menu_button(
        "REDEEM CODE",
        promo_submit_rect,
        GREEN, 19
    )

    draw_text(
        promo_message,
        W * 0.5,
        H * 0.69,
        15, GOLD
    )

    draw_text(
        "Codes can only be used once.",
        W * 0.5,
        H * 0.75,
        13, GREY
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.87, W * 0.6, H * 0.06),
        GREY, 17
    )



def submit_promo_code():
    global promo_text, promo_message
    global promo_input_active

    code = promo_text.strip().upper()

    if not code:
        promo_message = "ENTER A CODE FIRST!"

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

        elif result == "CODE ALREADY USED":
            promo_message = "ALREADY CLAIMED!"

        elif result == "INVALID CODE":
            promo_message = "INVALID PROMO CODE!"

        else:
            promo_message = result

    promo_input_active = False

    try:
        pygame.key.stop_text_input()
    except Exception:
        pass



# -------------------- PAUSE SCREEN --------------------

def draw_pause():
    begin_menu()

    draw_text(
        "PAUSED",
        W * 0.5, H * 0.25,
        34, CYAN
    )

    menu_button(
        "RESUME",
        (W * 0.2, H * 0.4, W * 0.6, H * 0.075),
        GREEN, 20
    )

    menu_button(
        "RESTART",
        (W * 0.2, H * 0.51, W * 0.6, H * 0.075),
        PURPLE, 19
    )

    menu_button(
        "MAIN MENU",
        (W * 0.2, H * 0.62, W * 0.6, H * 0.075),
        PINK, 19
    )


# -------------------- RESULTS SCREEN --------------------

def draw_results():
    begin_menu()

    draw_text(
        "RUN COMPLETE",
        W * 0.5, H * 0.2,
        30, CYAN
    )

    draw_text(
        "POINTS: " + str(G.get("points", 0)),
        W * 0.5, H * 0.34,
        23, WHITE
    )

    draw_text(
        "CREDITS EARNED: " + str(G.get("CREDITS", 0)),
        W * 0.5, H * 0.42,
        19, GOLD
    )

    draw_text(
        "PLAYER LEVEL: " + str(data["player_level"]),
        W * 0.5, H * 0.5,
        18, CYAN
    )

    if G.get("mode") == "campaign":
        target = LEVELS[G["level"]]["target"]

        if G.get("points", 0) >= target:
            result_text = "YOU WIN!"
            result_color = GREEN
        else:
            result_text = "BETTER LUCK NEXT TIME!"
            result_color = RED

        draw_text(
            result_text,
            W * 0.5, H * 0.59,
            20, result_color
        )

    menu_button(
        "PLAY AGAIN",
        (W * 0.2, H * 0.7, W * 0.6, H * 0.07),
        GREEN, 19
    )

    menu_button(
        "MAIN MENU",
        (W * 0.2, H * 0.8, W * 0.6, H * 0.07),
        PURPLE, 19
    )

# ============================================================
# PART 4: INPUT, BUTTONS, AND MAIN GAME LOOP
# ============================================================

# -------------------- INPUT HELPERS --------------------

running = True
clock = pygame.time.Clock()

promo_input_active = False


def point_inside(rect, pos):
    return rect.collidepoint(int(pos[0]), int(pos[1]))


def open_promo_keyboard():
    global promo_input_active

    promo_input_active = True

    try:
        pygame.key.start_text_input()

        if hasattr(pygame.key, "set_text_input_rect"):
            pygame.key.set_text_input_rect(
                promo_input_rect
            )

    except Exception:
        pass


def close_promo_keyboard():
    global promo_input_active

    promo_input_active = False

    try:
        pygame.key.stop_text_input()
    except Exception:
        pass


def change_scene(new_scene):
    global scene

    if scene == "promo":
        close_promo_keyboard()

    scene = new_scene


# -------------------- CAR SELECTION --------------------


def select_car(direction):
    cars_count = len(CARS)

    if cars_count <= 0:
        return

    current = int(data.get("car", 0))
    target = (current + direction) % cars_count

    owned = data.setdefault("owned_cars", [0])

    # Already owned
    if target in owned:
        data["car"] = target
        save_data()
        play_sound("button")
        return

    # Choose the correct currency
    currency = "DIAMONDS" if "gem_price" in CARS[target] else "CREDITS"

    price = CARS[target].get(
        "gem_price",
        CARS[target].get("price", 999999)
    )

    # Check balance
    if data.get(currency, 0) >= price:
        data[currency] -= price
        owned.append(target)
        data["car"] = target

        save_data()
        show_message("NEW CAR PURCHASED!")
        play_sound("coin")

    else:
        if currency == "DIAMONDS":
            show_message("NOT ENOUGH DIAMONDS!")
        else:
            show_message("NOT ENOUGH CREDITS!")



# -------------------- SKIN PURCHASES --------------------


def select_skin(index):
    if index < 0 or index >= len(SKINS):
        return

    owned = data.setdefault("owned_skins", [0])

    if index in owned:
        data["skin"] = index
        save_data()
        play_sound("button")
        return

    price = SKINS[index].get("price", 999999)

    if data.get("CREDITS", 0) >= price:
        data["CREDITS"] -= price
        owned.append(index)
        data["skin"] = index

        save_data()
        show_message("SKIN UNLOCKED!")
        play_sound("coin")
    else:
        show_message("NOT ENOUGH CREDITS!")


# -------------------- TRAIL PURCHASES --------------------

def select_trail(index):
    if index < 0 or index >= len(TRAILS):
        return

    owned = data.setdefault("owned_trails", [0])

    if index in owned:
        data["trail"] = index
        save_data()
        play_sound("button")
        return

    price = TRAILS[index].get("price", 999999)

    if data["CREDITS"] >= price:
        data["CREDITS"] -= price
        owned.append(index)
        data["trail"] = index

        save_data()
        show_message("TRAIL UNLOCKED!")
        play_sound("coin")
    else:
        show_message("NOT ENOUGH CREDITS!")


# -------------------- UPGRADES --------------------

def purchase_upgrade(key):
    if key not in data["upgrades"]:
        return

    level = data["upgrades"][key]

    if level >= 10:
        show_message("UPGRADE MAXED!")
        return

    price = 100 * (level + 1)

    if data["CREDITS"] < price:
        show_message("NOT ENOUGH CREDITS!")
        return

    data["CREDITS"] -= price
    data["upgrades"][key] += 1

    save_data()

    show_message("UPGRADE PURCHASED!")
    play_sound("coin")


# -------------------- SHOP PURCHASES --------------------

def purchase_shop_item(item):
    prices = {
        "boosters": 50,
        "shields": 75
    }

    if item not in prices:
        return

    price = prices[item]

    if data["CREDITS"] < price:
        show_message("NOT ENOUGH CREDITS!")
        return

    data["CREDITS"] -= price
    data[item] += 1

    save_data()

    show_message("PURCHASE SUCCESSFUL!")
    play_sound("coin")


# -------------------- MENU CLICK HANDLER --------------------

def handle_menu_click(pos):
    global scene, promo_text, promo_message, chest_popup_active

    # Handle chest reward popup first
    if chest_popup_active:
        if UI_RECTS.get("CONTINUE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            chest_popup_active = False
        return

    if scene == "menu":

        if UI_RECTS.get("PLAY", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            start_game("endless")

        elif UI_RECTS.get("CAMPAIGN", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("campaign")

        elif UI_RECTS.get("GARAGE", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")

        elif UI_RECTS.get("SHOP", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("shop")

        elif UI_RECTS.get("DAILY", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("daily")

        elif UI_RECTS.get("PROMO", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            promo_text = ""
            promo_message = "TAP THE BOX TO ENTER A CODE"
            change_scene("promo")

        elif UI_RECTS.get("SETTINGS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("settings")

    elif scene == "daily":

        if UI_RECTS.get("CLAIM REWARD", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            claim_daily_reward()

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "admin":

        if UI_RECTS.get("+1000 CREDITS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            data["CREDITS"] += 1000
            save_data()
            show_message("+1000 CREDITS!")

        elif UI_RECTS.get("+100 DIAMONDS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            data["DIAMONDS"] += 100
            save_data()
            show_message("+100 DIAMONDS!")

        elif UI_RECTS.get("+5 BOOSTERS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            data["boosters"] += 5
            save_data()
            show_message("+5 BOOSTERS!")

        elif UI_RECTS.get("+5 SHIELDS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            data["shields"] += 5
            save_data()
            show_message("+5 SHIELDS!")

        elif UI_RECTS.get("UNLOCK EVERYTHING", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            data["owned_cars"] = list(range(len(CARS)))
            data["owned_skins"] = list(range(len(SKINS)))
            data["owned_trails"] = list(range(len(TRAILS)))
            save_data()
            show_message("EVERYTHING UNLOCKED!")

        elif UI_RECTS.get("LEVEL UP +10", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            old_level = data["player_level"]
            data["player_level"] = min(100, old_level + 10)
            data["xp"] = 0
            save_data()
            show_message("PLAYER LEVEL: " + str(data["player_level"]))

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")


    elif scene == "campaign":

        for i in range(len(LEVELS)):
            key = "LEVEL_" + str(i)

            if UI_RECTS.get(key, pygame.Rect(0, 0, 0, 0)).collidepoint(pos):

                if i == 0 or (i - 1) in data["completed"]:
                    start_game("campaign", i)
                else:
                    show_message("COMPLETE THE PREVIOUS LEVEL!")

                return

        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "garage":

        if UI_RECTS.get("PREVIOUS CAR", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            select_car(-1)

        elif UI_RECTS.get("NEXT CAR", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            select_car(1)

        elif UI_RECTS.get("SKINS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("skins")

        elif UI_RECTS.get("TRAILS", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("trails")

        elif UI_RECTS.get("UPGRADES", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("upgrades")

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "skins":

        for i in range(len(SKINS)):
            key = "SKIN_" + str(i)

            if UI_RECTS.get(key, pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
                select_skin(i)
                return

        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")

    elif scene == "trails":

        for i in range(len(TRAILS)):
            key = "TRAIL_" + str(i)

            if UI_RECTS.get(key, pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
                select_trail(i)
                return

        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")

    elif scene == "upgrades":

        for upgrade in UPGRADE_NAMES:
            key = upgrade[0]
            button_key = "UPGRADE_" + key

            rect = UI_RECTS.get(button_key)

            if rect and rect.collidepoint(pos):
                purchase_upgrade(key)
                return
            button_key = "UPGRADE_" + key

            if UI_RECTS.get(button_key, pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
                purchase_upgrade(key)
                return

        if UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("garage")

    elif scene == "shop":

        if UI_RECTS.get("BUY BOOSTER", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            purchase_shop_item("boosters")

        elif UI_RECTS.get("BUY SHIELD", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            purchase_shop_item("shields")

        elif UI_RECTS.get("FREE DAILY CHEST", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            open_free_crate()

        elif UI_RECTS.get("PREMIUM CHEST", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            open_paid_crate()

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "settings":

        if UI_RECTS.get("MUSIC: ON", pygame.Rect(0, 0, 0, 0)).collidepoint(pos) or \
           UI_RECTS.get("MUSIC: OFF", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):

            data["music"] = not data.get("music", True)

            if not data["music"] and music_channel:
                music_channel.stop()

            save_data()

        elif UI_RECTS.get("SOUND: ON", pygame.Rect(0, 0, 0, 0)).collidepoint(pos) or \
             UI_RECTS.get("SOUND: OFF", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):

            data["sfx"] = not data.get("sfx", True)

            if not data["sfx"] and AUDIO_READY:
                pygame.mixer.stop()

            save_data()

        elif UI_RECTS.get("RESET", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("reset_confirm")

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "reset_confirm":

        if UI_RECTS.get("CANCEL", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("settings")

        elif UI_RECTS.get("RESET EVERYTHING", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            reset_all_data()
            change_scene("menu")

    elif scene == "promo":

        if promo_input_rect.collidepoint(pos):
            open_promo_keyboard()

        elif promo_submit_rect.collidepoint(pos):
            submit_promo_code()

        elif UI_RECTS.get("BACK", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            close_promo_keyboard()
            change_scene("menu")

    elif scene == "pause":

        if UI_RECTS.get("RESUME", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("game")

        elif UI_RECTS.get("RESTART", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            start_game(
                G.get("mode", "endless"),
                G.get("level", 0)
            )

        elif UI_RECTS.get("MAIN MENU", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")

    elif scene == "results":

        if UI_RECTS.get("PLAY AGAIN", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            start_game(
                G.get("mode", "endless"),
                G.get("level", 0)
            )

        elif UI_RECTS.get("MAIN MENU", pygame.Rect(0, 0, 0, 0)).collidepoint(pos):
            change_scene("menu")


# -------------------- GAME TOUCH CONTROLS --------------------

def handle_game_click(pos):
    if scene != "game":
        return

    nitro_rect = pygame.Rect(
        W * 0.68,
        H * 0.78,
        W * 0.27,
        H * 0.075
    )

    shield_rect = pygame.Rect(
        W * 0.68,
        H * 0.87,
        W * 0.27,
        H * 0.075
    )

    pause_rect = pygame.Rect(
        W * 0.78,
        H * 0.025,
        W * 0.18,
        H * 0.055
    )

    if nitro_rect.collidepoint(pos):
        use_boost()

    elif shield_rect.collidepoint(pos):
        use_shield()

    elif pause_rect.collidepoint(pos):
        change_scene("pause")


# -------------------- KEYBOARD INPUT --------------------

def handle_text_input(event):
    global promo_text

    if scene != "promo" or not promo_input_active:
        return

    if event.type == pygame.TEXTINPUT:
        if len(promo_text) < 24:
            promo_text += event.text.upper()


def handle_keydown(event):
    global promo_text

    if scene == "promo" and promo_input_active:

        if event.key == pygame.K_BACKSPACE:
            promo_text = promo_text[:-1]

        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            submit_promo_code()

        elif event.key == pygame.K_ESCAPE:
            close_promo_keyboard()

        return

    if event.key == pygame.K_ESCAPE:

        if scene == "game":
            change_scene("pause")

        elif scene == "pause":
            change_scene("game")

        elif scene != "menu":
            change_scene("menu")


# -------------------- TOUCH JOYSTICK EVENTS --------------------



def handle_finger_motion(event):
    global skin_touch_y, skin_scroll
    global skin_swiping, skin_dragged
    global skin_touch_y, skin_scroll
    global skin_swiping, skin_dragged, skin_start_y

    pos = (
        event.x * W,
        event.y * H
    )

    if scene == "skins" and skin_swiping:
        if abs(pos[1] - skin_start_y) > 12:
            skin_dragged = True

        if skin_dragged:
            difference = skin_touch_y - pos[1]
            skin_scroll += difference
            skin_touch_y = pos[1]

            max_scroll = max(
                0,
                len(SKINS) * H * 0.085 - H * 0.68
            )

            skin_scroll = max(
                0,
                min(skin_scroll, max_scroll)
            )
        return

    if scene != "game":
        return

    if joy_active and event.finger_id == joy_finger:
        update_joystick(pos)


def handle_finger_down(event):
    global joy_active, joy_finger
    global skin_touch_y, skin_swiping
    global skin_dragged, skin_start_y

    pos = (
        event.x * W,
        event.y * H
    )

    if scene == "skins":
        skin_touch_y = pos[1]
        skin_start_y = pos[1]
        skin_dragged = False
        skin_swiping = True
        return

    if scene == "game":

        if pos[0] < W * 0.45 and pos[1] > H * 0.55:
            joy_active = True
            joy_finger = event.finger_id
            update_joystick(pos)

        else:
            handle_game_click(pos)

    else:
        handle_menu_click(pos)


def handle_finger_up(event):
    global skin_swiping, skin_dragged

    if scene == "skins" and skin_swiping:
        if not skin_dragged:
            pos = (
                event.x * W,
                event.y * H
            )
            handle_menu_click(pos)

        skin_swiping = False
        skin_dragged = False
        return

    if event.finger_id == joy_finger:
        reset_joystick()



# -------------------- MOUSE EVENTS --------------------

def handle_mouse_down(event):
    pos = event.pos

    if scene == "game":
        handle_game_click(pos)

    else:
        handle_menu_click(pos)


# -------------------- SCENE DRAWING --------------------

def draw_admin():
    begin_menu()
    draw_header("DEVELOPER PANEL")

    menu_button(
        "+1000 CREDITS",
        (W * 0.15, H * 0.22, W * 0.7, H * 0.075),
        GOLD, 18
    )

    menu_button(
        "+100 DIAMONDS",
        (W * 0.15, H * 0.33, W * 0.7, H * 0.075),
        CYAN, 18
    )

    menu_button(
        "+5 BOOSTERS",
        (W * 0.15, H * 0.44, W * 0.7, H * 0.075),
        PURPLE, 18
    )

    menu_button(
        "+5 SHIELDS",
        (W * 0.15, H * 0.55, W * 0.7, H * 0.075),
        GREEN, 18
    )

    menu_button(
        "UNLOCK EVERYTHING",
        (W * 0.15, H * 0.66, W * 0.7, H * 0.075),
        RED, 16
    )

    menu_button(
        "BACK",
        (W * 0.2, H * 0.85, W * 0.6, H * 0.07),
        GREY, 18
    )
    
    menu_button(
    "LEVEL UP +10",
    (W * 0.15, H * 0.77, W * 0.7, H * 0.075),
    CYAN, 18
    )

def draw_current_scene():
    if scene == "menu":
        draw_main_menu()

    elif scene == "game":
        draw_game()

    elif scene == "daily":
        draw_daily()

    elif scene == "admin":
        draw_admin()

    elif scene == "campaign":
        draw_campaign()

    elif scene == "garage":
        draw_garage()

    elif scene == "skins":
        draw_skins()

    elif scene == "trails":
        draw_trails_menu()

    elif scene == "upgrades":
        draw_upgrades()

    elif scene == "shop":
        draw_shop()

    elif scene == "settings":
        draw_settings()

    elif scene == "promo":
        draw_promo()

    elif scene == "reset_confirm":
        draw_reset_confirmation()

    elif scene == "pause":
        draw_pause()

    elif scene == "results":
        draw_results()

    # Chest reward popup
    if chest_popup_active:
        show_chest_rewards()



# -------------------- MESSAGE DISPLAY --------------------

toast_text = ""
toast_timer = 0


def draw_toast():
    global toast_timer

    if toast_timer > 0:
        toast_timer -= 1

        rect = pygame.Rect(
            W * 0.1,
            H * 0.18,
            W * 0.8,
            H * 0.055
        )

        pygame.draw.rect(
            screen,
            DARK,
            rect,
            border_radius=8
        )

        pygame.draw.rect(
            screen,
            CYAN,
            rect,
            2,
            border_radius=8
        )

        draw_text(
            toast_text,
            W * 0.5,
            H * 0.207,
            15,
            WHITE
        )


# ============================================================
# PART 5 - ECONOMY, CRATES AND DIAMONDS
# ============================================================

def get_unowned_item(owned_key, item_list):
    owned = data.setdefault(owned_key, [0])

    available = [
        i for i in range(len(item_list))
        if i not in owned
    ]

    if not available:
        return None

    return random.choice(available)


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
    last = float(data.get("last_free_crate_time", 0))

    if now - last < 86400:
        remaining = int(86400 - (now - last))
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        show_message("FREE CHEST IN " + str(hours) + "H " + str(minutes) + "M")
        return

    CREDITS = random.randint(100, 200)
    boosters = random.randint(1, 3)
    shields = random.randint(1, 2)

    data["CREDITS"] += CREDITS
    data["boosters"] += boosters
    data["shields"] += shields

    chest_rewards = [
        "+" + str(CREDITS) + " CREDITS",
        "+" + str(boosters) + " BOOSTERS",
        "+" + str(shields) + " SHIELDS"
    ]

    if random.random() < 0.0002:
        if unlock_skin():
            chest_rewards.append("RARE NEW SKIN!")

    if random.random() < 0.0002:
        if unlock_trail():
            chest_rewards.append("RARE NEW TRAIL!")

    data["last_free_crate_time"] = now
    data["crates_opened"] = data.get("crates_opened", 0) + 1

    save_data()

    chest_popup_active = True


def open_paid_crate():
    global chest_rewards, chest_popup_active

    if data.get("DIAMONDS", 0) < 20:
        show_message("YOU NEED 20 DIAMONDS!")
        return

    data["DIAMONDS"] -= 20

    CREDITS = random.randint(251, 500)
    boosters = random.randint(2, 4)
    shields = random.randint(2, 4)

    data["CREDITS"] += CREDITS
    data["boosters"] += boosters
    data["shields"] += shields

    chest_rewards = [
        "+" + str(CREDITS) + " CREDITS",
        "+" + str(boosters) + " BOOSTERS",
        "+" + str(shields) + " SHIELDS"
    ]

    if random.random() < 0.012:
        data["DIAMONDS"] += 5
        chest_rewards.append("+5 BONUS DIAMONDS!")

    skin_won = False

    if random.random() < 0.50:
        skin_won = unlock_skin()

    if skin_won:
        chest_rewards.append("NEW SKIN UNLOCKED!")
    else:
        if random.random() < 0.50:
            if unlock_trail():
                chest_rewards.append("NEW TRAIL UNLOCKED!")

    data["crates_opened"] = data.get("crates_opened", 0) + 1

    save_data()

    chest_popup_active = True



# ------------------------------------------------------------
# DIAMOND COLLECTIBLE
# ------------------------------------------------------------

def spawn_diamond():
    G["pickups"].append({
        "x": random.choice([
            W * 0.32,
            W * 0.43,
            W * 0.57,
            W * 0.68
        ]),
        "y": -30,
        "type": "diamond"
    })


def collect_diamond():
    data["DIAMONDS"] += 1
    add_xp(2)
    save_data()
    show_message("+1 GEM!")

# ============================================================
# PART 6 - RESET ENGINE
# ============================================================

def reset_all_data():
    global data

    data = json.loads(json.dumps(DEFAULT_DATA))

    save_data()

    show_message("ALL DATA RESET!")


# ============================================================
# PART 7 - CHEST REWARD SYSTEM
# ============================================================

def get_unowned_item(owned_key, item_list):
    owned = data.setdefault(owned_key, [0])

    available = [
        i for i in range(len(item_list))
        if i not in owned
    ]

    if not available:
        return None

    return random.choice(available)


def unlock_skin():
    index = get_unowned_item("owned_skins", SKINS)

    if index is None:
        return False

    data["owned_skins"].append(index)
    return True


def unlock_trail():
    index = get_unowned_item("owned_trails", TRAILS)

    if index is None:
        return False

    data["owned_trails"].append(index)
    return True


# -------------------- MAIN LOOP --------------------

if data.get("music_enabled", True):
    try:
        start_music()
    except Exception:
        pass


while running:

    dt = min(clock.tick(60) / 1000.0, 0.05)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.TEXTINPUT:
            handle_text_input(event)

        elif event.type == pygame.KEYDOWN:
            handle_keydown(event)

        elif event.type == pygame.FINGERDOWN:
            handle_finger_down(event)

        elif event.type == pygame.FINGERMOTION:
            handle_finger_motion(event)

        elif event.type == pygame.FINGERUP:
            handle_finger_up(event)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if not getattr(event, "touch", False):
                handle_mouse_down(event)

    # Update gameplay
    if scene == "game":
        update_game(dt)

    # Update audio
    try:
        update_audio()
    except Exception:
        pass

    # Draw everything
    draw_current_scene()

    draw_toast()

    pygame.display.flip()

# ============================================================
# PART 6 - SETTINGS OVERHAUL
# SECTION 6.1 - RESET ENGINE
# ============================================================

def reset_all_data():
    global data

    # Restore a completely fresh copy of default data
    data = json.loads(json.dumps(DEFAULT_DATA))

    # Save the reset immediately
    save_data()

    show_message("ALL DATA RESET!")
