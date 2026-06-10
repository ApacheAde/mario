#!/usr/bin/env python3
"""
mario.py - Game Boy style Mario endless runner
Greyscale 4-shade LCD (original Game Boy DMG feel)
Full physical Game Boy device frame with authentic button layout.
8-bit synthesized sounds. Keyboard + clickable on-screen buttons.

Run: python mario.py
Requires: pygame (pip install pygame)
"""

import pygame
import sys
import random
import math
import array
import time

# ----------------------------- CONSTANTS -----------------------------
# Window / device sizing
WIN_W = 620
WIN_H = 820
FPS = 60

# Internal Game Boy LCD resolution (authentic)
LCD_W = 160
LCD_H = 144
LCD_SCALE = 3
LCD_DISPLAY_W = LCD_W * LCD_SCALE   # 480
LCD_DISPLAY_H = LCD_H * LCD_SCALE   # 432

# Game Boy body layout (device is colored, LCD game area is greyscale)
BODY_W = 560
BODY_H = 740
BODY_X = (WIN_W - BODY_W) // 2
BODY_Y = 30

# Screen (LCD) position inside body
SCREEN_BEZEL = 18
SCREEN_X = BODY_X + 40
SCREEN_Y = BODY_Y + 48
SCREEN_W = LCD_DISPLAY_W + SCREEN_BEZEL * 2
SCREEN_H = LCD_DISPLAY_H + SCREEN_BEZEL * 2 + 6

# Button layout (classic Game Boy positions)
DPAD_CENTER_X = BODY_X + 115
DPAD_CENTER_Y = BODY_Y + 530
DPAD_SIZE = 28
DPAD_THICK = 12

AB_X = BODY_X + BODY_W - 140
AB_Y = BODY_Y + 510
A_B_SIZE = 38
B_OFFSET = 52

START_SELECT_Y = BODY_Y + 620
START_X = BODY_X + BODY_W // 2 - 55
SELECT_X = BODY_X + BODY_W // 2 + 5
SS_W = 42
SS_H = 14

# Greyscale LCD palette (Game Boy style - 4 shades, not full color)
GB_WHITE  = (224, 224, 216)
GB_LIGHT  = (168, 168, 160)
GB_DARK   = (88,  88,  80)
GB_BLACK  = (40,  40,  36)

# Device plastic colors (the "Game Boy" itself)
GB_BODY       = (178, 178, 172)
GB_BODY_DARK  = (128, 128, 122)
GB_BODY_LIGHT = (205, 205, 198)
GB_BEZEL      = (95,  95,  90)
GB_BUTTON     = (55,  55,  52)
GB_BUTTON_LIT = (95,  95,  90)
GB_ACCENT     = (70,  70,  66)

# Game constants  -- tuned for fun / accessible play (presentation unchanged)
GRAVITY = 0.38
JUMP_VEL = -10.8
RUN_ACCEL = 0.45
RUN_MAX = 3.55
FRICTION = 0.82

# World / generation
CAMERA_OFFSET_X = 58   # more screen ahead = easier to see and time jumps
SPAWN_MARGIN = 240
GROUND_Y_BASE = 118

# ----------------------------- SOUND SYNTH (pure 8-bit, no files) -----------------------------
pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.mixer.init()

def _make_wave(frequency, duration_ms, volume=0.65, wave='square'):
    """Generate a retro 8-bit style waveform in memory."""
    sample_rate = 22050
    n_samples = int(sample_rate * duration_ms / 1000)
    if n_samples <= 0:
        n_samples = 1
    buf = array.array('h')  # signed 16-bit
    period = sample_rate / max(20.0, frequency)
    for i in range(n_samples):
        t = i / sample_rate
        phase = (i % period) / period
        if wave == 'square':
            val = 1.0 if phase < 0.5 else -1.0
        elif wave == 'saw':
            val = 2.0 * phase - 1.0
        else:  # noise-ish (for hit)
            val = random.uniform(-1.0, 1.0)
        sample = int(32767 * volume * val * (1.0 - (i / n_samples) * 0.3))  # slight decay
        buf.append(sample)
    return pygame.mixer.Sound(buffer=buf.tobytes())

# Pre-generate classic chiptune-ish sounds
SND_JUMP   = _make_wave(720, 95, 0.7, 'square')
SND_COIN   = _make_wave(1180, 55, 0.55, 'square')
SND_STOMP  = _make_wave(240, 70, 0.6, 'saw')
SND_BUMP   = _make_wave(180, 85, 0.5, 'square')
SND_DIE    = _make_wave(320, 520, 0.75, 'saw')
SND_START  = _make_wave(880, 60, 0.4, 'square')
SND_SELECT = _make_wave(440, 35, 0.35, 'square')

def play_sound(snd):
    try:
        snd.play()
    except Exception:
        pass

# ----------------------------- SPRITE DRAWING (greyscale only on LCD) -----------------------------
def draw_pixel_rect(surf, color, x, y, w, h):
    """Clipped rect draw on tiny LCD surface."""
    if x + w < 0 or x >= LCD_W or y + h < 0 or y >= LCD_H:
        return
    pygame.draw.rect(surf, color, (max(0, x), max(0, y), w, h))

def draw_mario(surf, x, y, frame, facing_right, big=False):
    """Classic 8-bit Mario in 4 greyscale shades. Small 16x16 / tall 16x24."""
    # Colors chosen for contrast on greyscale LCD
    HAT   = GB_BLACK
    SKIN  = GB_LIGHT
    OVER  = GB_DARK
    SHOE  = GB_BLACK
    WHITE = GB_WHITE

    w = 16
    h = 24 if big else 16
    flip = not facing_right

    def r(cx, cy, cw, ch, col):
        px = x + (w - 1 - cx - cw + 1 if flip else cx)
        draw_pixel_rect(surf, col, px, y + cy, cw, ch)

    # Mario (simplified but recognizable 8/16-bit)
    if not big:
        # Small Mario
        # Hat
        r(2, 0, 12, 4, HAT)
        r(1, 4, 14, 2, HAT)
        # Face
        r(3, 6, 10, 6, SKIN)
        r(2, 7, 1, 4, HAT)
        r(13, 7, 1, 4, HAT)
        # Eyes
        r(5, 7, 2, 2, GB_BLACK)
        r(10, 7, 2, 2, GB_BLACK)
        # Moustache
        r(5, 10, 6, 2, GB_BLACK)
        # Body / overalls
        r(3, 12, 10, 3, OVER)
        # Arms
        r(1, 12, 2, 3, HAT)
        r(13, 12, 2, 3, HAT)
        # Legs
        r(4, 15, 3, 1, SHOE)
        r(9, 15, 3, 1, SHOE)
    else:
        # Big Mario (taller)
        r(2, 0, 12, 3, HAT)          # hat
        r(1, 3, 14, 2, HAT)
        r(3, 5, 10, 5, SKIN)         # head
        r(2, 6, 1, 3, HAT)
        r(13, 6, 1, 3, HAT)
        r(5, 6, 2, 2, GB_BLACK)      # eyes
        r(9, 6, 2, 2, GB_BLACK)
        r(4, 9, 8, 2, GB_BLACK)      # stache
        r(3, 11, 10, 4, OVER)        # torso
        r(1, 11, 2, 4, HAT)          # left arm
        r(13, 11, 2, 4, HAT)         # right arm
        r(3, 15, 4, 5, OVER)         # left leg
        r(9, 15, 4, 5, OVER)         # right leg
        r(3, 20, 4, 2, SHOE)
        r(9, 20, 4, 2, SHOE)
        r(5, 15, 2, 2, SKIN)         # button highlight
        r(9, 15, 2, 2, SKIN)

def draw_goomba(surf, x, y, anim):
    """Simple goomba enemy."""
    # Body
    draw_pixel_rect(surf, GB_DARK, x+1, y+2, 14, 9)
    draw_pixel_rect(surf, GB_BLACK, x+2, y+3, 12, 6)
    # Head / eyes area
    draw_pixel_rect(surf, GB_BLACK, x+3, y+1, 10, 3)
    # Eyes (white pixels)
    draw_pixel_rect(surf, GB_WHITE, x+4, y+3, 3, 3)
    draw_pixel_rect(surf, GB_WHITE, x+9, y+3, 3, 3)
    # Pupils
    draw_pixel_rect(surf, GB_BLACK, x+5 + (anim % 2), y+4, 1, 1)
    draw_pixel_rect(surf, GB_BLACK, x+10 + (anim % 2), y+4, 1, 1)
    # Feet
    draw_pixel_rect(surf, GB_BLACK, x+2, y+11, 5, 2)
    draw_pixel_rect(surf, GB_BLACK, x+9, y+11, 5, 2)

def draw_coin(surf, x, y, frame):
    """Coin sparkle."""
    c = GB_LIGHT if (frame // 6) % 2 == 0 else GB_WHITE
    draw_pixel_rect(surf, c, x+3, y+0, 2, 8)
    draw_pixel_rect(surf, c, x+1, y+2, 6, 4)
    draw_pixel_rect(surf, GB_DARK, x+3, y+2, 2, 4)  # inner

def draw_pipe(surf, x, y, height):
    """Classic pipe. height in game pixels."""
    # Body
    draw_pixel_rect(surf, GB_DARK, x, y, 24, height)
    draw_pixel_rect(surf, GB_BLACK, x+2, y, 20, height)
    # Rim
    draw_pixel_rect(surf, GB_BLACK, x-1, y-3, 26, 4)
    draw_pixel_rect(surf, GB_DARK, x, y-2, 24, 3)

def draw_block(surf, x, y, w=16):
    """Question / brick block feel."""
    draw_pixel_rect(surf, GB_DARK, x, y, w, 16)
    draw_pixel_rect(surf, GB_LIGHT, x+1, y+1, w-2, 14)
    draw_pixel_rect(surf, GB_BLACK, x+2, y+2, w-4, 12)

def draw_ground(surf, x, y, width):
    """Ground tile."""
    draw_pixel_rect(surf, GB_DARK, x, y, width, 16)
    draw_pixel_rect(surf, GB_BLACK, x, y, width, 4)
    # highlights
    for i in range(0, width, 8):
        draw_pixel_rect(surf, GB_LIGHT, x + i, y + 4, 4, 2)

def draw_digit(surf, x, y, digit, color=GB_BLACK):
    """Tiny 3x5 pixel digits for authentic look."""
    patterns = {
        0: [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
        1: [(1,0),(0,1),(1,1),(1,2),(1,3),(0,4),(1,4),(2,4)],
        2: [(0,0),(1,0),(2,0),(2,1),(1,2),(0,3),(0,4),(1,4),(2,4)],
        3: [(0,0),(1,0),(2,0),(2,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
        4: [(0,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(2,3),(2,4)],
        5: [(0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
        6: [(0,0),(1,0),(0,1),(0,2),(1,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
        7: [(0,0),(1,0),(2,0),(2,1),(2,2),(1,3),(1,4)],
        8: [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
        9: [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
    }
    for dx, dy in patterns.get(digit, []):
        draw_pixel_rect(surf, color, x + dx, y + dy, 1, 1)

def draw_number(surf, x, y, num, color=GB_BLACK):
    s = str(int(max(0, num)))
    for i, ch in enumerate(s):
        draw_digit(surf, x + i * 4, y, int(ch), color)

# ----------------------------- GAME LOGIC -----------------------------
class Platform:
    def __init__(self, x, y, w):
        self.x = x
        self.y = y
        self.w = w

class Enemy:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = -0.55   # slower = more time to react / stomp
        self.alive = True
        self.anim = 0

class Coin:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.mario_x = 40.0
        self.mario_y = 96.0    # start with feet just above the ground (correct for big=True tall sprite)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing_right = True
        self.frame = 0
        self.run_frame = 0
        self.big = True   # start "big" for much more forgiving hitbox + stomp range (visuals unchanged)

        self.cam_x = 0.0
        self.score = 0
        self.coins = 0
        self.distance = 0

        self.platforms = []
        self.enemies = []
        self.coins_list = []

        self.dead = False
        self.dead_timer = 0
        self.won = False

        # Seed initial world
        self._generate_initial_world()

    def _generate_initial_world(self):
        # Extremely beginner-friendly: almost all flat ground at the start.
        # One very obvious pipe + coins, first real gap or step appears much later.
        self.platforms.append(Platform(-80, GROUND_Y_BASE, 380))   # huge flat runway
        # One super obvious early pipe with coin reward and generous landing zone
        self.platforms.append(Platform(310, GROUND_Y_BASE, 22))   # the pipe itself (narrow)
        self.platforms.append(Platform(335, GROUND_Y_BASE, 70))   # big flat landing after the pipe
        self.coins_list.append(Coin(295, GROUND_Y_BASE - 28))
        self.coins_list.append(Coin(350, GROUND_Y_BASE - 26))
        # Lots more safe flat ground so the player can just run and enjoy
        self.platforms.append(Platform(420, GROUND_Y_BASE, 120))

        # First enemy and first tiny challenge come quite late
        self.enemies.append(Enemy(580, GROUND_Y_BASE - 12))
        self.last_gen_x = 560

    def _generate_ahead(self, target_x):
        while self.last_gen_x < target_x + SPAWN_MARGIN:
            # Difficulty ramps very slowly so early game is chill and fun
            progress = max(0.0, min(1.0, (self.last_gen_x - 180) / 720.0))

            # Smaller gaps + wider platforms early; gets harder very gradually
            min_gap = 14 + int(10 * progress)
            max_gap = 22 + int(36 * progress)
            gap = random.randint(min_gap, max_gap)

            # Wider platforms at the beginning
            min_plat = 46 - int(6 * progress)
            max_plat = 68 + int(32 * progress)
            plat_w = random.randint(max(32, min_plat), max_plat)

            height_var = 0
            # Floating platforms / small steps appear more as you progress
            if random.random() < (0.18 + 0.22 * progress):
                height_var = random.choice([0, -16, -16, -22])

            new_x = self.last_gen_x + gap
            new_y = GROUND_Y_BASE + height_var

            self.platforms.append(Platform(new_x, new_y, plat_w))

            # Pipes (jump-over obstacles) are rare early, more common later
            pipe_chance = 0.16 + 0.36 * progress
            if height_var == 0 and random.random() < pipe_chance:
                pipe_x = new_x + random.randint(8, max(10, plat_w - 26))
                self.platforms.append(Platform(pipe_x, new_y - 20, 24))

            # Enemies ramp up slowly and are slower (see Enemy class)
            enemy_chance = 0.10 + 0.36 * progress
            if random.random() < enemy_chance:
                ex = new_x + random.randint(8, max(10, plat_w - 14))
                # avoid spawning enemies right at the edge of gaps
                if plat_w > 22:
                    self.enemies.append(Enemy(ex, new_y - 12))

            # Coins are generous and helpful
            if random.random() < 0.78:
                cx = new_x + random.randint(5, max(7, plat_w - 9))
                cy = new_y - random.randint(16, 34)
                self.coins_list.append(Coin(cx, cy))
                if progress > 0.3 and random.random() < 0.22:
                    self.coins_list.append(Coin(cx + 9, cy - 6))

            # Occasionally insert a nice long safe platform
            if random.random() < 0.09:
                self.platforms.append(Platform(new_x + plat_w + 4, new_y, random.randint(38, 58)))

            self.last_gen_x = new_x + plat_w

    def update(self, left, right, jump_pressed, jump_just_pressed):
        if self.dead:
            self.dead_timer += 1
            if self.dead_timer > 70 and jump_just_pressed:
                self.reset()
            return

        # Horizontal movement
        target_vx = 0
        if left:
            target_vx -= RUN_MAX
        if right:
            target_vx += RUN_MAX

        if target_vx != 0:
            self.vx += (target_vx - self.vx) * 0.52   # snappier, more responsive controls
            self.facing_right = target_vx > 0
        else:
            self.vx *= FRICTION

        # Clamp
        self.vx = max(-RUN_MAX * 1.05, min(RUN_MAX * 1.05, self.vx))

        # Jump (variable height) - easier to get good height
        if jump_just_pressed and self.on_ground:
            self.vy = JUMP_VEL
            self.on_ground = False
            play_sound(SND_JUMP)
        if not jump_pressed and self.vy < -2.6:
            self.vy *= 0.58   # short hop still works well

        # Apply physics - floatier for more time to aim landings
        self.vy += GRAVITY
        if self.vy > 7.8:
            self.vy = 7.8

        old_x = self.mario_x
        self.mario_x += self.vx
        self.mario_y += self.vy

        # World generation (ahead distance slightly increased in constants)
        self._generate_ahead(self.mario_x + 230)

        # Collision with platforms -- much more forgiving landing (prevents falling through on initial drop or fast falls)
        self.on_ground = False
        mario_rect = pygame.Rect(int(self.mario_x), int(self.mario_y), 15, 16 if not self.big else 22)
        old_right = old_x + 15
        old_left = old_x

        for p in self.platforms:
            # Use a taller detection rect for platforms so fast falls don't tunnel through
            plat_rect = pygame.Rect(int(p.x), int(p.y) - 4, int(p.w), 18)
            if mario_rect.colliderect(plat_rect):
                prev_bottom = mario_rect.bottom - self.vy
                # Coming from above -- very generous + crossed-the-surface check
                if self.vy >= 0 and prev_bottom <= p.y + 7 and mario_rect.bottom >= p.y - 2:
                    self.mario_y = p.y - (22 if self.big else 16)
                    self.vy = 0
                    self.on_ground = True
                # Proper side bump: only when we actually crossed the vertical edge of the platform **this frame**
                # + y overlap so floors don't act as walls. This completely prevents the long starting platform
                # (or any platform to our left) from teleporting Mario left when running right.
                y_center = mario_rect.centery
                is_wall_height = abs(y_center - (p.y + 5)) < 17
                if self.vx > 0 and old_right <= p.x and mario_rect.right > p.x and is_wall_height:
                    self.mario_x = p.x - 15
                    self.vx = 0
                    play_sound(SND_BUMP)
                elif self.vx < 0 and old_left >= p.x + p.w and mario_rect.left < p.x + p.w and is_wall_height:
                    self.mario_x = p.x + p.w + 1
                    self.vx = 0
                    play_sound(SND_BUMP)

        # Enemy collisions -- much easier to stomp
        for e in self.enemies:
            if not e.alive:
                continue
            e.x += e.vx
            e.anim += 1

            er = pygame.Rect(int(e.x), int(e.y), 14, 12)
            if mario_rect.colliderect(er):
                # Stomp?  (lower threshold + bigger margin = way more forgiving)
                if self.vy > 0.15 and mario_rect.bottom < e.y + 10:
                    e.alive = False
                    self.vy = -6.8
                    self.score += 150
                    play_sound(SND_STOMP)
                else:
                    # Hurt
                    self._die()

        # Coin collection
        for c in self.coins_list:
            if c.collected:
                continue
            cr = pygame.Rect(int(c.x), int(c.y), 8, 8)
            if mario_rect.colliderect(cr):
                c.collected = True
                self.coins += 1
                self.score += 80
                play_sound(SND_COIN)

        # Fall death -- tiny bit more mercy room
        if self.mario_y > 178:
            self._die()

        # Scroll camera (higher CAMERA_OFFSET_X in constants = more lookahead)
        target_cam = self.mario_x - CAMERA_OFFSET_X
        self.cam_x += (target_cam - self.cam_x) * 0.13

        # Progress scoring
        self.distance = max(self.distance, int(self.mario_x))
        self.score = max(self.score, self.distance * 2 + self.coins * 80)

        # Cleanup
        # Keep platforms if any part is still on or near screen (important for long ground segments)
        self.platforms = [p for p in self.platforms if p.x + p.w > self.cam_x - 35]
        self.enemies = [e for e in self.enemies if e.alive and e.x > self.cam_x - 30]
        self.coins_list = [c for c in self.coins_list if not c.collected and c.x > self.cam_x - 20]

        # Animation
        self.frame += 1
        if abs(self.vx) > 0.4:
            self.run_frame += 1
        else:
            self.run_frame = 0

    def _die(self):
        if not self.dead:
            self.dead = True
            self.dead_timer = 0
            self.vy = -6.0
            play_sound(SND_DIE)

    def get_mario_frame(self):
        if not self.on_ground:
            return 0
        if abs(self.vx) < 0.4:
            return 0
        return (self.run_frame // 5) % 3

# ----------------------------- DEVICE / LCD DRAWING -----------------------------
def draw_gameboy_body(screen):
    """Draw the full classic Game Boy chassis + buttons."""
    # Main body
    pygame.draw.rect(screen, GB_BODY, (BODY_X, BODY_Y, BODY_W, BODY_H), border_radius=18)
    # Bevel highlight
    pygame.draw.rect(screen, GB_BODY_LIGHT, (BODY_X + 3, BODY_Y + 3, BODY_W - 6, 26), border_radius=12)
    pygame.draw.rect(screen, GB_BODY_DARK, (BODY_X + 4, BODY_Y + BODY_H - 30, BODY_W - 8, 26), border_radius=10)

    # Screen bezel (recessed)
    pygame.draw.rect(screen, GB_BEZEL, (SCREEN_X - 6, SCREEN_Y - 6, SCREEN_W + 12, SCREEN_H + 10), border_radius=6)
    pygame.draw.rect(screen, GB_BODY_DARK, (SCREEN_X - 2, SCREEN_Y - 2, SCREEN_W + 4, SCREEN_H + 4))

    # Inner screen border (classic dark)
    pygame.draw.rect(screen, (45, 45, 42), (SCREEN_X, SCREEN_Y, SCREEN_W, SCREEN_H), border_radius=3)

    # LCD screen background area
    pygame.draw.rect(screen, (20, 20, 18), (SCREEN_X + SCREEN_BEZEL, SCREEN_Y + SCREEN_BEZEL,
                                             LCD_DISPLAY_W, LCD_DISPLAY_H))

    # "NINTENDO" branding (top)
    font_small = pygame.font.SysFont("arial", 11, bold=True)
    nintendo = font_small.render("NINTENDO", True, GB_ACCENT)
    screen.blit(nintendo, (BODY_X + BODY_W // 2 - nintendo.get_width() // 2, BODY_Y + 14))

    # Power LED
    pygame.draw.circle(screen, (180, 40, 40), (BODY_X + 58, BODY_Y + 22), 5)
    pygame.draw.circle(screen, (220, 90, 80), (BODY_X + 58, BODY_Y + 21), 2)

    # GAME BOY logo (below screen)
    font_gb = pygame.font.SysFont("arial", 16, bold=True)
    gb_text = font_gb.render("GAME BOY", True, GB_BODY_DARK)
    screen.blit(gb_text, (BODY_X + BODY_W // 2 - gb_text.get_width() // 2, SCREEN_Y + SCREEN_H + 6))

    # Speaker grille (bottom right)
    sp_x = BODY_X + BODY_W - 92
    sp_y = BODY_Y + BODY_H - 92
    for i in range(5):
        for j in range(4):
            pygame.draw.circle(screen, GB_ACCENT, (sp_x + i * 7 + 3, sp_y + j * 7 + 3), 2)

    # D-Pad
    cx, cy = DPAD_CENTER_X, DPAD_CENTER_Y
    # Cross background
    pygame.draw.rect(screen, GB_BUTTON, (cx - DPAD_SIZE, cy - DPAD_THICK//2, DPAD_SIZE*2, DPAD_THICK), border_radius=3)
    pygame.draw.rect(screen, GB_BUTTON, (cx - DPAD_THICK//2, cy - DPAD_SIZE, DPAD_THICK, DPAD_SIZE*2), border_radius=3)
    # Center
    pygame.draw.rect(screen, GB_BUTTON, (cx - DPAD_THICK//2 - 1, cy - DPAD_THICK//2 - 1, DPAD_THICK + 2, DPAD_THICK + 2))

    # A / B buttons
    pygame.draw.ellipse(screen, GB_BUTTON, (AB_X + B_OFFSET - 4, AB_Y, A_B_SIZE, A_B_SIZE))
    pygame.draw.ellipse(screen, GB_BUTTON, (AB_X, AB_Y + 18, A_B_SIZE, A_B_SIZE))
    # Slight gloss
    pygame.draw.ellipse(screen, GB_BUTTON_LIT, (AB_X + B_OFFSET + 4, AB_Y + 5, 12, 10))
    pygame.draw.ellipse(screen, GB_BUTTON_LIT, (AB_X + 4, AB_Y + 23, 12, 10))

    # Labels on buttons
    font_btn = pygame.font.SysFont("arial", 13, bold=True)
    a_label = font_btn.render("A", True, (210, 210, 205))
    b_label = font_btn.render("B", True, (210, 210, 205))
    screen.blit(b_label, (AB_X + 13, AB_Y + 29))
    screen.blit(a_label, (AB_X + B_OFFSET + 13, AB_Y + 11))

    # Select / Start
    pygame.draw.rect(screen, GB_BUTTON, (SELECT_X, START_SELECT_Y, SS_W, SS_H), border_radius=3)
    pygame.draw.rect(screen, GB_BUTTON, (START_X, START_SELECT_Y, SS_W, SS_H), border_radius=3)
    font_ss = pygame.font.SysFont("arial", 8, bold=True)
    screen.blit(font_ss.render("SELECT", True, GB_BODY_LIGHT), (SELECT_X + 3, START_SELECT_Y + 3))
    screen.blit(font_ss.render("START", True, GB_BODY_LIGHT), (START_X + 5, START_SELECT_Y + 3))

    # Return hitboxes for input
    dpad_rects = {
        'left':  pygame.Rect(cx - DPAD_SIZE - 4, cy - 8, DPAD_SIZE + 2, 16),
        'right': pygame.Rect(cx + 2, cy - 8, DPAD_SIZE + 2, 16),
        'up':    pygame.Rect(cx - 8, cy - DPAD_SIZE - 4, 16, DPAD_SIZE + 2),
        'down':  pygame.Rect(cx - 8, cy + 2, 16, DPAD_SIZE + 2),
    }
    a_rect = pygame.Rect(AB_X + B_OFFSET - 2, AB_Y - 2, A_B_SIZE + 4, A_B_SIZE + 4)
    b_rect = pygame.Rect(AB_X - 2, AB_Y + 16, A_B_SIZE + 4, A_B_SIZE + 4)
    start_rect = pygame.Rect(START_X - 2, START_SELECT_Y - 2, SS_W + 4, SS_H + 4)
    select_rect = pygame.Rect(SELECT_X - 2, START_SELECT_Y - 2, SS_W + 4, SS_H + 4)

    return dpad_rects, a_rect, b_rect, start_rect, select_rect

def draw_lcd_content(game_surface, game, cam_x):
    """Render the actual Mario game into the 160x144 greyscale surface."""
    game_surface.fill(GB_WHITE)

    # Very faint horizon / sky detail
    pygame.draw.rect(game_surface, GB_LIGHT, (0, 0, LCD_W, 42))

    # Draw platforms / ground / pipes
    for p in game.platforms:
        sx = int(p.x - cam_x)
        if sx + p.w < -4 or sx > LCD_W + 4:
            continue
        # Pipe detection (narrow tall platforms)
        if p.w <= 26 and p.y < GROUND_Y_BASE - 10:
            draw_pipe(game_surface, sx - 1, p.y, GROUND_Y_BASE - p.y + 2)
        else:
            draw_ground(game_surface, sx, p.y, int(p.w))

    # Enemies
    for e in game.enemies:
        if e.alive:
            sx = int(e.x - cam_x)
            draw_goomba(game_surface, sx, e.y, e.anim)

    # Coins
    for c in game.coins_list:
        if not c.collected:
            sx = int(c.x - cam_x)
            draw_coin(game_surface, sx, c.y, game.frame)

    # Mario
    mx = int(game.mario_x - cam_x)
    my = int(game.mario_y)
    frm = game.get_mario_frame()
    draw_mario(game_surface, mx, my, frm, game.facing_right, big=game.big)

    # HUD (top of LCD)
    draw_number(game_surface, 4, 3, game.score // 10, GB_BLACK)
    # Coin icon + count
    draw_pixel_rect(game_surface, GB_DARK, 118, 2, 7, 7)
    draw_pixel_rect(game_surface, GB_LIGHT, 119, 3, 5, 5)
    draw_number(game_surface, 128, 3, game.coins, GB_BLACK)

    # "WORLD" label area
    draw_digit(game_surface, 82, 3, 1)
    draw_digit(game_surface, 87, 3, 1)

    # Game over / title overlays inside LCD
    if game.dead:
        # GAME OVER box
        pygame.draw.rect(game_surface, GB_BLACK, (26, 52, 108, 38))
        pygame.draw.rect(game_surface, GB_WHITE, (28, 54, 104, 34))
        # Simple 5x7 style pixel letters for GAME OVER
        def _letter(surf, x, y, ch):
            c = GB_BLACK
            if ch == 'G':
                draw_pixel_rect(surf, c, x, y, 1, 7); draw_pixel_rect(surf, c, x+1, y, 4, 1)
                draw_pixel_rect(surf, c, x+1, y+3, 3, 1); draw_pixel_rect(surf, c, x+4, y+1, 1, 2)
                draw_pixel_rect(surf, c, x+4, y+5, 1, 2); draw_pixel_rect(surf, c, x+1, y+6, 4, 1)
            elif ch == 'A':
                draw_pixel_rect(surf, c, x, y+1, 1, 6); draw_pixel_rect(surf, c, x+4, y+1, 1, 6)
                draw_pixel_rect(surf, c, x+1, y, 3, 1); draw_pixel_rect(surf, c, x+1, y+3, 3, 1)
            elif ch == 'M':
                draw_pixel_rect(surf, c, x, y, 1, 7); draw_pixel_rect(surf, c, x+4, y, 1, 7)
                draw_pixel_rect(surf, c, x+1, y+1, 1, 1); draw_pixel_rect(surf, c, x+2, y+2, 1, 1); draw_pixel_rect(surf, c, x+3, y+1, 1, 1)
            elif ch == 'E':
                draw_pixel_rect(surf, c, x, y, 1, 7); draw_pixel_rect(surf, c, x+1, y, 4, 1)
                draw_pixel_rect(surf, c, x+1, y+3, 3, 1); draw_pixel_rect(surf, c, x+1, y+6, 4, 1)
            elif ch == 'O':
                draw_pixel_rect(surf, c, x, y+1, 1, 5); draw_pixel_rect(surf, c, x+4, y+1, 1, 5)
                draw_pixel_rect(surf, c, x+1, y, 3, 1); draw_pixel_rect(surf, c, x+1, y+6, 3, 1)
            elif ch == 'V':
                draw_pixel_rect(surf, c, x, y, 1, 4); draw_pixel_rect(surf, c, x+4, y, 1, 4)
                draw_pixel_rect(surf, c, x+1, y+4, 1, 1); draw_pixel_rect(surf, c, x+2, y+5, 1, 1); draw_pixel_rect(surf, c, x+3, y+4, 1, 1)
            elif ch == 'R':
                draw_pixel_rect(surf, c, x, y, 1, 7); draw_pixel_rect(surf, c, x+1, y, 3, 1)
                draw_pixel_rect(surf, c, x+1, y+3, 3, 1); draw_pixel_rect(surf, c, x+4, y+1, 1, 2)
                draw_pixel_rect(surf, c, x+3, y+4, 1, 1); draw_pixel_rect(surf, c, x+4, y+5, 1, 2)
            elif ch == ' ':
                pass
        msg_x = 36
        for ch in "GAME OVER":
            _letter(game_surface, msg_x, 59, ch)
            msg_x += 8 if ch != ' ' else 4
        pygame.draw.rect(game_surface, GB_BLACK, (40, 76, 80, 1))
    else:
        # Tiny "MARIO RUN" header
        pygame.draw.rect(game_surface, GB_BLACK, (4, 12, 1, 5))
        # We rely on the score being visible; the device bezel sells the GB look

# ----------------------------- MAIN -----------------------------
def main():
    pygame.init()
    pygame.display.set_caption("Game Boy - Mario")
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    clock = pygame.time.Clock()

    # LCD render target (the actual game pixels)
    lcd_surface = pygame.Surface((LCD_W, LCD_H))

    game = Game()

    # Input state
    keys_left = keys_right = keys_jump = False
    jump_was_pressed = False

    # Mouse button simulation
    dpad_rects = {}
    a_rect = b_rect = start_rect = select_rect = None

    running = True
    show_title = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    keys_left = True
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    keys_right = True
                if event.key in (pygame.K_SPACE, pygame.K_z, pygame.K_UP, pygame.K_w):
                    keys_jump = True
                if event.key == pygame.K_x or event.key == pygame.K_LSHIFT:
                    pass  # reserved for B action (future)
                if event.key in (pygame.K_RETURN, pygame.K_s):
                    if game.dead or show_title:
                        game.reset()
                        show_title = False
                        play_sound(SND_START)
                    else:
                        play_sound(SND_SELECT)

            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    keys_left = False
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    keys_right = False
                if event.key in (pygame.K_SPACE, pygame.K_z, pygame.K_UP, pygame.K_w):
                    keys_jump = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                # D-pad
                if 'left' in dpad_rects and dpad_rects['left'].collidepoint(mx, my):
                    keys_left = True
                if 'right' in dpad_rects and dpad_rects['right'].collidepoint(mx, my):
                    keys_right = True
                if 'up' in dpad_rects and dpad_rects['up'].collidepoint(mx, my):
                    keys_jump = True
                # A/B
                if a_rect and a_rect.collidepoint(mx, my):
                    keys_jump = True
                if b_rect and b_rect.collidepoint(mx, my):
                    pass  # B
                # Start / Select
                if start_rect and start_rect.collidepoint(mx, my):
                    if game.dead or show_title:
                        game.reset()
                        show_title = False
                        play_sound(SND_START)
                    else:
                        play_sound(SND_SELECT)
                if select_rect and select_rect.collidepoint(mx, my):
                    play_sound(SND_SELECT)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                mx, my = event.pos
                if 'left' in dpad_rects and dpad_rects['left'].collidepoint(mx, my):
                    keys_left = False
                if 'right' in dpad_rects and dpad_rects['right'].collidepoint(mx, my):
                    keys_right = False
                if 'up' in dpad_rects and dpad_rects['up'].collidepoint(mx, my):
                    keys_jump = False
                if a_rect and a_rect.collidepoint(mx, my):
                    keys_jump = False

        # Title screen handling
        if show_title:
            if keys_jump or keys_left or keys_right:
                show_title = False
                game.reset()
                play_sound(SND_START)

        # Update
        jump_just = keys_jump and not jump_was_pressed
        game.update(keys_left, keys_right, keys_jump, jump_just)
        jump_was_pressed = keys_jump

        # Draw everything
        screen.fill((52, 52, 48))  # dark table behind the GB

        # Draw physical Game Boy + get button rects
        dpad_rects, a_rect, b_rect, start_rect, select_rect = draw_gameboy_body(screen)

        # Draw the game into the LCD
        draw_lcd_content(lcd_surface, game, game.cam_x)

        # Scale and blit the LCD content into the device screen area
        scaled_lcd = pygame.transform.scale(lcd_surface, (LCD_DISPLAY_W, LCD_DISPLAY_H))
        screen.blit(scaled_lcd, (SCREEN_X + SCREEN_BEZEL, SCREEN_Y + SCREEN_BEZEL))

        # Subtle LCD scanline / bezel effect (optional retro)
        for yy in range(0, LCD_DISPLAY_H, 3):
            pygame.draw.line(screen, (0, 0, 0),
                             (SCREEN_X + SCREEN_BEZEL, SCREEN_Y + SCREEN_BEZEL + yy),
                             (SCREEN_X + SCREEN_BEZEL + LCD_DISPLAY_W - 1, SCREEN_Y + SCREEN_BEZEL + yy), 1)

        # Title overlay on whole window (only before start)
        if show_title:
            title_font = pygame.font.SysFont("arial", 22, bold=True)
            t1 = title_font.render("MARIO", True, (235, 235, 225))
            t2 = title_font.render("GAME BOY", True, (210, 210, 200))
            screen.blit(t1, (WIN_W // 2 - t1.get_width() // 2, 280))
            screen.blit(t2, (WIN_W // 2 - t2.get_width() // 2, 308))
            inst = pygame.font.SysFont("arial", 12).render("PRESS START  or  CLICK A / SPACE", True, GB_BODY_LIGHT)
            screen.blit(inst, (WIN_W // 2 - inst.get_width() // 2, 350))

        # Instructions footer (outside the Game Boy frame — presentation untouched)
        tiny = pygame.font.SysFont("arial", 9)
        footer = tiny.render("D-Pad: Arrows or A/D    Jump: Space/Z/Up or Click A button    Start: Enter or Click START", True, (140, 140, 135))
        screen.blit(footer, (WIN_W // 2 - footer.get_width() // 2, WIN_H - 22))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
