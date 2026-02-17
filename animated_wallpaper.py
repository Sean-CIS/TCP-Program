#!/usr/bin/env python3
"""
Animated Wallpaper with Music Player
=====================================
A Python program that renders animated wallpaper scenes with background music.
Supports multiple animation types: ocean waves, starfield, particle systems,
aurora borealis, and gradient flows.

Controls:
  ESC / Q       - Quit
  SPACE         - Pause/resume music
  LEFT/RIGHT    - Previous/next scene
  UP/DOWN       - Volume up/down
  M             - Mute/unmute
  F             - Toggle fullscreen
  I             - Toggle info overlay
  1-5           - Jump to scene (1=Ocean, 2=Starfield, 3=Particles, 4=Aurora, 5=Gradient)
"""

import sys
import math
import random
import time
import json
import os
import colorsys

try:
    import pygame
    from pygame import gfxdraw
except ImportError:
    print("pygame is required. Install it with: pip install pygame")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "title": "Animated Wallpaper",
    "width": 1280,
    "height": 720,
    "fps": 60,
    "fullscreen": False,
    "music_folder": "music",
    "start_scene": 0,
    "volume": 0.5,
}


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def lerp(a, b, t):
    return a + (b - a) * t


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def hsv_to_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, clamp(s, 0, 1), clamp(v, 0, 1))
    return (int(r * 255), int(g * 255), int(b * 255))


# ---------------------------------------------------------------------------
# Scene base class
# ---------------------------------------------------------------------------

class Scene:
    """Base class for animated wallpaper scenes."""

    name = "Base"

    def __init__(self, width, height):
        self.width = width
        self.height = height

    def resize(self, width, height):
        self.width = width
        self.height = height

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


# ---------------------------------------------------------------------------
# Scene 1 – Ocean Waves
# ---------------------------------------------------------------------------

class OceanScene(Scene):
    name = "Ocean Waves"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.time = 0.0
        self.sky_top = (15, 15, 40)
        self.sky_bottom = (60, 30, 80)
        self.sun_color = (255, 180, 100)
        self.wave_layers = [
            {"speed": 0.8, "amp": 30, "freq": 0.010, "color": (20, 60, 120), "y_off": 0.55},
            {"speed": 1.0, "amp": 22, "freq": 0.014, "color": (25, 80, 150), "y_off": 0.60},
            {"speed": 1.4, "amp": 16, "freq": 0.020, "color": (30, 100, 170), "y_off": 0.65},
            {"speed": 1.8, "amp": 12, "freq": 0.028, "color": (35, 115, 185), "y_off": 0.70},
            {"speed": 2.2, "amp": 8,  "freq": 0.035, "color": (40, 130, 200), "y_off": 0.75},
        ]
        self.stars = [(random.randint(0, width), random.randint(0, int(height * 0.50)),
                       random.uniform(0.3, 1.0), random.uniform(0.5, 2.0))
                      for _ in range(120)]

    def resize(self, width, height):
        super().resize(width, height)
        self.stars = [(random.randint(0, width), random.randint(0, int(height * 0.50)),
                       random.uniform(0.3, 1.0), random.uniform(0.5, 2.0))
                      for _ in range(120)]

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        w, h = self.width, self.height

        # Sky gradient
        for y in range(int(h * 0.55)):
            t = y / (h * 0.55)
            r = int(lerp(self.sky_top[0], self.sky_bottom[0], t))
            g = int(lerp(self.sky_top[1], self.sky_bottom[1], t))
            b = int(lerp(self.sky_top[2], self.sky_bottom[2], t))
            pygame.draw.line(surface, (r, g, b), (0, y), (w, y))

        # Stars (twinkle)
        for sx, sy, brightness, speed in self.stars:
            flicker = 0.5 + 0.5 * math.sin(self.time * speed + sx)
            c = int(255 * brightness * flicker)
            surface.set_at((sx % w, sy), (c, c, c))

        # Moon / sun glow
        sun_x = int(w * 0.75)
        sun_y = int(h * 0.18)
        for radius in range(80, 0, -2):
            alpha = int(40 * (1 - radius / 80))
            color = (
                min(255, self.sun_color[0] + alpha),
                min(255, self.sun_color[1] + alpha // 2),
                min(255, self.sun_color[2]),
            )
            pygame.draw.circle(surface, color, (sun_x, sun_y), radius)
        pygame.draw.circle(surface, (255, 220, 160), (sun_x, sun_y), 22)

        # Moon reflection on water
        ref_y_start = int(h * 0.55)
        for ry in range(ref_y_start, h, 3):
            offset = math.sin(self.time * 2 + ry * 0.05) * 8
            alpha_t = 1.0 - (ry - ref_y_start) / (h - ref_y_start)
            c = int(80 * alpha_t)
            rx = sun_x + int(offset)
            pygame.draw.line(surface, (c + 30, c + 20, c),
                             (rx - 12, ry), (rx + 12, ry))

        # Wave layers
        for layer in self.wave_layers:
            base_y = int(h * layer["y_off"])
            points = [(0, h)]
            for x in range(0, w + 4, 4):
                y = base_y + layer["amp"] * math.sin(
                    layer["freq"] * x + self.time * layer["speed"]
                ) + layer["amp"] * 0.5 * math.sin(
                    layer["freq"] * 1.7 * x - self.time * layer["speed"] * 0.6
                )
                points.append((x, int(y)))
            points.append((w, h))
            pygame.draw.polygon(surface, layer["color"], points)


# ---------------------------------------------------------------------------
# Scene 2 – Starfield
# ---------------------------------------------------------------------------

class StarfieldScene(Scene):
    name = "Starfield"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.num_stars = 500
        self.stars = []
        self._spawn_stars()
        self.time = 0.0

    def _spawn_stars(self):
        self.stars = []
        cx, cy = self.width / 2, self.height / 2
        for _ in range(self.num_stars):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(0, max(self.width, self.height))
            speed = random.uniform(50, 400)
            hue = random.uniform(0.55, 0.72)
            self.stars.append({
                "x": cx + math.cos(angle) * dist,
                "y": cy + math.sin(angle) * dist,
                "angle": angle,
                "speed": speed,
                "hue": hue,
                "trail": [],
            })

    def resize(self, width, height):
        super().resize(width, height)
        self._spawn_stars()

    def update(self, dt):
        self.time += dt
        cx, cy = self.width / 2, self.height / 2
        for s in self.stars:
            s["trail"].append((s["x"], s["y"]))
            if len(s["trail"]) > 6:
                s["trail"].pop(0)
            s["x"] += math.cos(s["angle"]) * s["speed"] * dt
            s["y"] += math.sin(s["angle"]) * s["speed"] * dt
            # Wrap around
            if (s["x"] < -50 or s["x"] > self.width + 50 or
                    s["y"] < -50 or s["y"] > self.height + 50):
                angle = random.uniform(0, 2 * math.pi)
                s["x"] = cx + math.cos(angle) * 5
                s["y"] = cy + math.sin(angle) * 5
                s["angle"] = angle
                s["speed"] = random.uniform(50, 400)
                s["trail"] = []

    def draw(self, surface):
        surface.fill((5, 5, 15))
        # Subtle nebula glow
        cx, cy = self.width // 2, self.height // 2
        for r in range(200, 0, -4):
            alpha = int(8 * (1 - r / 200))
            color = (alpha, alpha // 2, alpha * 2)
            pygame.draw.circle(surface, color, (cx, cy), r)

        for s in self.stars:
            dist = math.hypot(s["x"] - cx, s["y"] - cy)
            brightness = clamp(dist / 300, 0.1, 1.0)
            color = hsv_to_rgb(s["hue"], 0.6, brightness)
            size = int(1 + brightness * 2)
            # Trail
            for i, (tx, ty) in enumerate(s["trail"]):
                t = (i + 1) / len(s["trail"]) if s["trail"] else 1
                tc = tuple(int(c * t * 0.4) for c in color)
                pygame.draw.circle(surface, tc, (int(tx), int(ty)), max(1, size - 1))
            pygame.draw.circle(surface, color, (int(s["x"]), int(s["y"])), size)


# ---------------------------------------------------------------------------
# Scene 3 – Particle System (Fireflies)
# ---------------------------------------------------------------------------

class ParticleScene(Scene):
    name = "Fireflies"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.time = 0.0
        self.particles = []
        for _ in range(90):
            self.particles.append(self._make_particle())

    def _make_particle(self):
        return {
            "x": random.uniform(0, self.width),
            "y": random.uniform(0, self.height),
            "vx": random.uniform(-20, 20),
            "vy": random.uniform(-20, 20),
            "hue": random.uniform(0.10, 0.22),
            "phase": random.uniform(0, math.pi * 2),
            "size": random.uniform(2, 5),
            "pulse_speed": random.uniform(1.5, 3.5),
        }

    def resize(self, width, height):
        super().resize(width, height)

    def update(self, dt):
        self.time += dt
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            # Gentle drift
            p["vx"] += random.uniform(-15, 15) * dt
            p["vy"] += random.uniform(-15, 15) * dt
            p["vx"] = clamp(p["vx"], -30, 30)
            p["vy"] = clamp(p["vy"], -30, 30)
            # Wrap
            if p["x"] < -10: p["x"] = self.width + 10
            if p["x"] > self.width + 10: p["x"] = -10
            if p["y"] < -10: p["y"] = self.height + 10
            if p["y"] > self.height + 10: p["y"] = -10

    def draw(self, surface):
        # Dark forest background
        surface.fill((8, 18, 10))

        # Ground silhouette
        h = self.height
        w = self.width
        for x in range(0, w, 2):
            tree_h = 50 + 30 * math.sin(x * 0.01) + 20 * math.sin(x * 0.037)
            pygame.draw.line(surface, (4, 12, 6),
                             (x, h), (x, h - int(tree_h)))

        # Tree silhouettes
        tree_positions = [int(w * f) for f in [0.1, 0.2, 0.35, 0.5, 0.65, 0.78, 0.9]]
        for tx in tree_positions:
            trunk_h = random.Random(tx).randint(120, 250)
            trunk_top = h - trunk_h
            # Trunk
            pygame.draw.line(surface, (6, 14, 8), (tx, h), (tx, trunk_top), 3)
            # Canopy
            for cy in range(trunk_top - 40, trunk_top + 60, 8):
                cw = int(30 * (1 - abs(cy - trunk_top) / 60))
                if cw > 0:
                    pygame.draw.line(surface, (5, 16, 8),
                                     (tx - cw, cy), (tx + cw, cy))

        # Firefly particles with glow
        for p in self.particles:
            pulse = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(self.time * p["pulse_speed"] + p["phase"]))
            color = hsv_to_rgb(p["hue"], 0.8, pulse)
            px, py = int(p["x"]), int(p["y"])
            # Glow
            for gr in range(int(p["size"] * 6), 0, -2):
                glow_alpha = pulse * 0.15 * (1 - gr / (p["size"] * 6))
                gc = tuple(int(c * glow_alpha) for c in (200, 255, 100))
                pygame.draw.circle(surface, gc, (px, py), gr)
            # Core
            pygame.draw.circle(surface, color, (px, py), int(p["size"] * pulse))


# ---------------------------------------------------------------------------
# Scene 4 – Aurora Borealis
# ---------------------------------------------------------------------------

class AuroraScene(Scene):
    name = "Aurora Borealis"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.time = 0.0
        self.bands = []
        for i in range(5):
            self.bands.append({
                "y_base": 0.15 + i * 0.07,
                "hue": 0.30 + i * 0.05,
                "amplitude": 25 + i * 8,
                "freq": 0.004 + i * 0.001,
                "speed": 0.3 + i * 0.15,
                "thickness": 40 - i * 4,
            })
        self.stars = [(random.randint(0, width), random.randint(0, int(height * 0.6)),
                       random.uniform(0.2, 1.0), random.uniform(0.3, 2.0))
                      for _ in range(200)]

    def resize(self, width, height):
        super().resize(width, height)
        self.stars = [(random.randint(0, width), random.randint(0, int(height * 0.6)),
                       random.uniform(0.2, 1.0), random.uniform(0.3, 2.0))
                      for _ in range(200)]

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        w, h = self.width, self.height
        surface.fill((5, 5, 20))

        # Stars
        for sx, sy, br, sp in self.stars:
            flicker = 0.5 + 0.5 * math.sin(self.time * sp + sx * 0.1)
            c = int(200 * br * flicker)
            if 0 <= sx < w and 0 <= sy < h:
                surface.set_at((sx, sy), (c, c, int(c * 0.9)))

        # Aurora bands
        for band in self.bands:
            base_y = int(h * band["y_base"])
            for x in range(0, w, 2):
                wave = band["amplitude"] * math.sin(
                    band["freq"] * x + self.time * band["speed"]
                ) + band["amplitude"] * 0.4 * math.sin(
                    band["freq"] * 2.3 * x - self.time * band["speed"] * 0.7
                )
                y_center = base_y + int(wave)
                thick = band["thickness"]
                for dy in range(-thick // 2, thick // 2):
                    y = y_center + dy
                    if 0 <= y < h:
                        dist = abs(dy) / (thick / 2)
                        intensity = (1 - dist ** 2) * 0.35
                        shimmer = 0.8 + 0.2 * math.sin(self.time * 3 + x * 0.02)
                        intensity *= shimmer
                        color = hsv_to_rgb(band["hue"] + 0.02 * math.sin(x * 0.005),
                                           0.7, intensity)
                        px = surface.get_at((x, y))
                        blended = (
                            min(255, px[0] + color[0]),
                            min(255, px[1] + color[1]),
                            min(255, px[2] + color[2]),
                        )
                        surface.set_at((x, y), blended)

        # Snow-covered mountains silhouette
        mountain_color = (15, 15, 30)
        snow_color = (60, 60, 80)
        points = [(0, h)]
        for x in range(0, w + 10, 10):
            mt = (100 * math.sin(x * 0.005) +
                  50 * math.sin(x * 0.013) +
                  30 * math.sin(x * 0.029))
            y = h - 80 - int(abs(mt))
            points.append((x, y))
        points.append((w, h))
        pygame.draw.polygon(surface, mountain_color, points)

        # Snow caps
        for i in range(1, len(points) - 1):
            px, py = points[i]
            if py < h - 140:
                pygame.draw.circle(surface, snow_color, (px, py), 6)


# ---------------------------------------------------------------------------
# Scene 5 – Flowing Gradient
# ---------------------------------------------------------------------------

class GradientScene(Scene):
    name = "Flowing Gradient"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.time = 0.0

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        w, h = self.width, self.height
        block = 4  # Render in blocks for performance
        for y in range(0, h, block):
            for x in range(0, w, block):
                nx = x / w
                ny = y / h
                hue = (0.5 * nx +
                       0.3 * ny +
                       0.1 * math.sin(self.time * 0.4 + nx * 3) +
                       0.1 * math.sin(self.time * 0.3 + ny * 2) +
                       self.time * 0.05) % 1.0
                sat = 0.6 + 0.3 * math.sin(self.time * 0.5 + nx * 2)
                val = 0.4 + 0.2 * math.sin(self.time * 0.7 + ny * 3)
                color = hsv_to_rgb(hue, sat, val)
                pygame.draw.rect(surface, color, (x, y, block, block))

        # Floating orbs
        for i in range(6):
            ox = w * (0.5 + 0.3 * math.sin(self.time * 0.2 * (i + 1) + i * 1.5))
            oy = h * (0.5 + 0.3 * math.cos(self.time * 0.15 * (i + 1) + i * 2.1))
            orb_hue = (self.time * 0.1 + i * 0.15) % 1.0
            for r in range(60, 0, -3):
                intensity = 0.3 * (1 - r / 60)
                c = hsv_to_rgb(orb_hue, 0.5, intensity)
                pygame.draw.circle(surface, c, (int(ox), int(oy)), r)


# ---------------------------------------------------------------------------
# Music Manager
# ---------------------------------------------------------------------------

class MusicManager:
    """Handles music playlist loading and playback."""

    def __init__(self, music_folder="music", volume=0.5):
        self.music_folder = music_folder
        self.volume = volume
        self.playlist = []
        self.current_index = 0
        self.paused = False
        self.muted = False
        self.available = False

        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
            self.available = True
        except pygame.error:
            print("Warning: Audio system could not be initialized.")
            return

        self._load_playlist()
        pygame.mixer.music.set_volume(self.volume)

    def _load_playlist(self):
        if not os.path.isdir(self.music_folder):
            print(f"Music folder '{self.music_folder}' not found. "
                  f"Create it and add .mp3/.ogg/.wav files.")
            return
        extensions = (".mp3", ".ogg", ".wav", ".flac")
        for f in sorted(os.listdir(self.music_folder)):
            if f.lower().endswith(extensions):
                self.playlist.append(os.path.join(self.music_folder, f))
        if self.playlist:
            print(f"Loaded {len(self.playlist)} track(s) from '{self.music_folder}/'")
        else:
            print(f"No audio files found in '{self.music_folder}/'")

    def play(self):
        if not self.available or not self.playlist:
            return
        try:
            pygame.mixer.music.load(self.playlist[self.current_index])
            pygame.mixer.music.play()
            self.paused = False
        except pygame.error as e:
            print(f"Could not play track: {e}")

    def toggle_pause(self):
        if not self.available:
            return
        if self.paused:
            pygame.mixer.music.unpause()
        else:
            pygame.mixer.music.pause()
        self.paused = not self.paused

    def next_track(self):
        if not self.available or not self.playlist:
            return
        self.current_index = (self.current_index + 1) % len(self.playlist)
        self.play()

    def prev_track(self):
        if not self.available or not self.playlist:
            return
        self.current_index = (self.current_index - 1) % len(self.playlist)
        self.play()

    def volume_up(self):
        self.volume = clamp(self.volume + 0.05, 0.0, 1.0)
        if self.available:
            pygame.mixer.music.set_volume(self.volume if not self.muted else 0)

    def volume_down(self):
        self.volume = clamp(self.volume - 0.05, 0.0, 1.0)
        if self.available:
            pygame.mixer.music.set_volume(self.volume if not self.muted else 0)

    def toggle_mute(self):
        self.muted = not self.muted
        if self.available:
            pygame.mixer.music.set_volume(0 if self.muted else self.volume)

    def check_track_end(self):
        if not self.available or not self.playlist:
            return
        if not pygame.mixer.music.get_busy() and not self.paused:
            self.next_track()

    def current_track_name(self):
        if not self.playlist:
            return "No tracks loaded"
        return os.path.basename(self.playlist[self.current_index])


# ---------------------------------------------------------------------------
# Text overlay renderer
# ---------------------------------------------------------------------------

class OverlayRenderer:
    """Draws the HUD / info overlay on screen."""

    def __init__(self):
        self.font = None
        self.small_font = None
        self.show_info = True
        self.fade_alpha = 255

    def init_fonts(self):
        self.font = pygame.font.SysFont("monospace", 20, bold=True)
        self.small_font = pygame.font.SysFont("monospace", 16)
        self.title_font = pygame.font.SysFont("monospace", 28, bold=True)

    def draw(self, surface, scene_name, music_mgr, fps, width, height):
        if not self.show_info:
            return

        padding = 15
        line_h = 24

        # Semi-transparent background box
        box_w = 380
        box_h = 170
        box_surf = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        box_surf.fill((0, 0, 0, 140))
        surface.blit(box_surf, (padding, padding))

        x = padding + 12
        y = padding + 10

        # Title
        title = self.title_font.render("Animated Wallpaper", True, (200, 200, 255))
        surface.blit(title, (x, y))
        y += 36

        # Scene
        scene_text = self.font.render(f"Scene: {scene_name}", True, (180, 255, 180))
        surface.blit(scene_text, (x, y))
        y += line_h

        # Music
        track = music_mgr.current_track_name()
        if len(track) > 32:
            track = track[:29] + "..."
        status = "PAUSED" if music_mgr.paused else ("MUTED" if music_mgr.muted else "Playing")
        music_text = self.small_font.render(f"Music: {track}", True, (180, 220, 255))
        surface.blit(music_text, (x, y))
        y += line_h

        status_text = self.small_font.render(
            f"Status: {status}  |  Vol: {int(music_mgr.volume * 100)}%",
            True, (180, 220, 255))
        surface.blit(status_text, (x, y))
        y += line_h

        # FPS
        fps_text = self.small_font.render(f"FPS: {fps:.0f}", True, (200, 200, 200))
        surface.blit(fps_text, (x, y))
        y += line_h

        # Controls hint
        hint = self.small_font.render("Press [I] to hide  |  [H] for help", True, (140, 140, 160))
        surface.blit(hint, (x, y))

    def draw_help(self, surface, width, height):
        lines = [
            "CONTROLS",
            "--------",
            "ESC / Q       Quit",
            "SPACE         Pause/Resume music",
            "LEFT/RIGHT    Previous/Next scene",
            "UP/DOWN       Volume up/down",
            "M             Mute/Unmute",
            "F             Toggle fullscreen",
            "I             Toggle info overlay",
            "H             Toggle this help",
            "1-5           Jump to scene",
        ]
        box_w = 360
        box_h = len(lines) * 24 + 30
        bx = (width - box_w) // 2
        by = (height - box_h) // 2

        box_surf = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        box_surf.fill((0, 0, 0, 200))
        surface.blit(box_surf, (bx, by))

        y = by + 15
        for line in lines:
            color = (220, 220, 255) if line == "CONTROLS" else (180, 180, 200)
            txt = self.small_font.render(line, True, color)
            surface.blit(txt, (bx + 20, y))
            y += 24


# ---------------------------------------------------------------------------
# Scene transition effect
# ---------------------------------------------------------------------------

class Transition:
    def __init__(self, duration=1.0):
        self.duration = duration
        self.timer = 0.0
        self.active = False

    def start(self):
        self.timer = 0.0
        self.active = True

    def update(self, dt):
        if self.active:
            self.timer += dt
            if self.timer >= self.duration:
                self.active = False

    def draw(self, surface, width, height):
        if not self.active:
            return
        t = self.timer / self.duration
        # Fade through black
        if t < 0.5:
            alpha = int(255 * (t / 0.5))
        else:
            alpha = int(255 * (1 - (t - 0.5) / 0.5))
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        surface.blit(overlay, (0, 0))


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

class WallpaperApp:
    def __init__(self, config_path=None):
        self.config = dict(DEFAULT_CONFIG)
        if config_path and os.path.isfile(config_path):
            with open(config_path, "r") as f:
                user_cfg = json.load(f)
                self.config.update(user_cfg)
            print(f"Loaded config from '{config_path}'")

        pygame.init()

        self.width = self.config["width"]
        self.height = self.config["height"]
        self.fullscreen = self.config["fullscreen"]
        self._create_display()

        pygame.display.set_caption(self.config["title"])

        self.clock = pygame.time.Clock()
        self.fps = self.config["fps"]
        self.running = True

        # Scenes
        self.scenes = [
            OceanScene(self.width, self.height),
            StarfieldScene(self.width, self.height),
            ParticleScene(self.width, self.height),
            AuroraScene(self.width, self.height),
            GradientScene(self.width, self.height),
        ]
        self.current_scene = clamp(self.config["start_scene"], 0, len(self.scenes) - 1)

        # Music
        self.music = MusicManager(self.config["music_folder"], self.config["volume"])
        self.music.play()

        # Overlay
        self.overlay = OverlayRenderer()
        self.overlay.init_fonts()
        self.show_help = False

        # Transition
        self.transition = Transition(duration=0.8)

    def _create_display(self):
        flags = pygame.RESIZABLE
        if self.fullscreen:
            flags = pygame.FULLSCREEN
            info = pygame.display.Info()
            self.width = info.current_w
            self.height = info.current_h
        self.screen = pygame.display.set_mode((self.width, self.height), flags)

    def _switch_scene(self, index):
        if 0 <= index < len(self.scenes) and index != self.current_scene:
            self.transition.start()
            self.current_scene = index

    def _toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._create_display()
        for scene in self.scenes:
            scene.resize(self.width, self.height)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                if not self.fullscreen:
                    self.width, self.height = event.w, event.h
                    self.screen = pygame.display.set_mode(
                        (self.width, self.height), pygame.RESIZABLE)
                    for scene in self.scenes:
                        scene.resize(self.width, self.height)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.music.toggle_pause()
                elif event.key == pygame.K_RIGHT:
                    self._switch_scene(
                        (self.current_scene + 1) % len(self.scenes))
                elif event.key == pygame.K_LEFT:
                    self._switch_scene(
                        (self.current_scene - 1) % len(self.scenes))
                elif event.key == pygame.K_UP:
                    self.music.volume_up()
                elif event.key == pygame.K_DOWN:
                    self.music.volume_down()
                elif event.key == pygame.K_m:
                    self.music.toggle_mute()
                elif event.key == pygame.K_f:
                    self._toggle_fullscreen()
                elif event.key == pygame.K_i:
                    self.overlay.show_info = not self.overlay.show_info
                elif event.key == pygame.K_h:
                    self.show_help = not self.show_help
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3,
                                   pygame.K_4, pygame.K_5):
                    idx = event.key - pygame.K_1
                    self._switch_scene(idx)

    def run(self):
        print("\nAnimated Wallpaper Engine started!")
        print("Press [H] for controls help.\n")

        while self.running:
            dt = self.clock.tick(self.fps) / 1000.0
            dt = min(dt, 0.05)  # Cap delta to avoid spiral

            self.handle_events()
            self.music.check_track_end()

            # Update
            scene = self.scenes[self.current_scene]
            scene.update(dt)
            self.transition.update(dt)

            # Draw
            scene.draw(self.screen)
            self.transition.draw(self.screen, self.width, self.height)
            self.overlay.draw(self.screen, scene.name, self.music,
                              self.clock.get_fps(), self.width, self.height)
            if self.show_help:
                self.overlay.draw_help(self.screen, self.width, self.height)

            pygame.display.flip()

        pygame.quit()
        print("Goodbye!")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    config_path = None
    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    elif os.path.isfile("project.json"):
        config_path = "project.json"

    app = WallpaperApp(config_path)
    app.run()


if __name__ == "__main__":
    main()
