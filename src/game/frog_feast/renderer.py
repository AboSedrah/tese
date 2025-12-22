"""
Renderer for Frog Feast.
Handles drawing the game background, effects, and visual elements.
"""

# Standard library imports
import math
import random
import time
from typing import Optional, Tuple

# Third-party imports
import pygame


class FrogFeastRenderer:
    """Handles all rendering for Frog Feast"""

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.screen_width = screen.get_width()
        self.screen_height = screen.get_height()

        # Background elements
        self.stars: list = []
        self.fireflies: list = []
        self._generate_stars()
        self._generate_fireflies()

        # Colors
        self.bg_color_top = (10, 15, 35)  # Dark blue night sky
        self.bg_color_bottom = (20, 40, 30)  # Dark green (pond area)
        self.water_color = (20, 60, 80)

        # Animation
        self.time = 0

    def _generate_stars(self) -> None:
        """Generate random star positions"""
        for _ in range(100):
            x = random.randint(0, self.screen_width)
            y = random.randint(0, self.screen_height // 2)
            size = random.randint(1, 3)
            brightness = random.randint(100, 255)
            twinkle_speed = random.uniform(1, 3)
            self.stars.append(
                {
                    "x": x,
                    "y": y,
                    "size": size,
                    "brightness": brightness,
                    "twinkle_speed": twinkle_speed,
                    "twinkle_offset": random.random() * math.pi * 2,
                }
            )

    def _generate_fireflies(self) -> None:
        """Generate firefly positions for ambient effect"""
        for _ in range(15):
            self.fireflies.append(
                {
                    "x": random.randint(0, self.screen_width),
                    "y": random.randint(self.screen_height // 2, self.screen_height - 100),
                    "vx": random.uniform(-20, 20),
                    "vy": random.uniform(-10, 10),
                    "glow_offset": random.random() * math.pi * 2,
                    "size": random.randint(2, 4),
                }
            )

    def update(self, dt: float) -> None:
        """Update animated elements"""
        self.time += dt

        # Update fireflies
        for ff in self.fireflies:
            ff["x"] += ff["vx"] * dt
            ff["y"] += ff["vy"] * dt

            # Bounce off edges
            if ff["x"] < 0 or ff["x"] > self.screen_width:
                ff["vx"] *= -1
            if ff["y"] < self.screen_height // 2 or ff["y"] > self.screen_height - 100:
                ff["vy"] *= -1

            # Random direction changes
            if random.random() < 0.02:
                ff["vx"] = random.uniform(-20, 20)
                ff["vy"] = random.uniform(-10, 10)

    def draw_background(self) -> None:
        """Draw the night sky and pond background"""
        for y in range(self.screen_height):
            progress = y / self.screen_height

            if progress < 0.6:
                t = progress / 0.6
                r = int(self.bg_color_top[0] * (1 - t) + 25 * t)
                g = int(self.bg_color_top[1] * (1 - t) + 35 * t)
                b = int(self.bg_color_top[2] * (1 - t) + 45 * t)
            else:
                t = (progress - 0.6) / 0.4
                r = int(25 * (1 - t) + self.bg_color_bottom[0] * t)
                g = int(35 * (1 - t) + self.bg_color_bottom[1] * t)
                b = int(45 * (1 - t) + self.bg_color_bottom[2] * t)

            pygame.draw.line(self.screen, (r, g, b), (0, y), (self.screen_width, y))

        self._draw_moon()
        self._draw_stars()
        self._draw_pond()
        self._draw_fireflies()
        self._draw_reeds()

    def _draw_moon(self) -> None:
        """Draw the moon"""
        moon_x = self.screen_width - 150
        moon_y = 100
        moon_radius = 40

        for i in range(3):
            glow_radius = moon_radius + i * 15
            alpha = 30 - i * 10
            glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (255, 255, 200, alpha), (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surface, (moon_x - glow_radius, moon_y - glow_radius))

        pygame.draw.circle(self.screen, (255, 255, 230), (moon_x, moon_y), moon_radius)
        pygame.draw.circle(self.screen, (230, 230, 210), (moon_x - 10, moon_y - 5), 8)
        pygame.draw.circle(self.screen, (230, 230, 210), (moon_x + 12, moon_y + 10), 5)
        pygame.draw.circle(self.screen, (230, 230, 210), (moon_x - 5, moon_y + 15), 4)

    def _draw_stars(self) -> None:
        """Draw twinkling stars"""
        for star in self.stars:
            twinkle = math.sin(self.time * star["twinkle_speed"] + star["twinkle_offset"])
            brightness = int(star["brightness"] * (0.5 + 0.5 * twinkle))
            color = (brightness, brightness, min(255, brightness + 20))
            pygame.draw.circle(self.screen, color, (star["x"], star["y"]), star["size"])

    def _draw_pond(self) -> None:
        """Draw pond water effect"""
        pond_top = self.screen_height - 120
        pond_height = 120

        for y in range(pond_top, self.screen_height):
            progress = (y - pond_top) / pond_height
            r = int(20 * (1 - progress * 0.5))
            g = int(60 * (1 - progress * 0.3))
            b = int(80 * (1 - progress * 0.2))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (self.screen_width, y))

        for i in range(5):
            shine_x = (self.time * 30 + i * 200) % (self.screen_width + 100) - 50
            shine_width = 50 + math.sin(self.time + i) * 20
            shine_surface = pygame.Surface((int(shine_width), 3), pygame.SRCALPHA)
            pygame.draw.ellipse(shine_surface, (100, 150, 180, 50), (0, 0, shine_width, 3))
            self.screen.blit(shine_surface, (int(shine_x), pond_top + 5 + i * 8))

    def _draw_fireflies(self) -> None:
        """Draw glowing fireflies"""
        for ff in self.fireflies:
            glow = (math.sin(self.time * 3 + ff["glow_offset"]) + 1) / 2
            if glow > 0.3:
                glow_size = int(ff["size"] * 3 * glow)
                glow_surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surface, (200, 255, 100, int(50 * glow)), (glow_size, glow_size), glow_size)
                self.screen.blit(glow_surface, (int(ff["x"]) - glow_size, int(ff["y"]) - glow_size))
                pygame.draw.circle(self.screen, (255, 255, 150), (int(ff["x"]), int(ff["y"])), ff["size"])

    def _draw_reeds(self) -> None:
        """Draw reeds on the sides"""
        reed_positions = [
            (30, self.screen_height - 80),
            (60, self.screen_height - 100),
            (self.screen_width - 40, self.screen_height - 90),
            (self.screen_width - 70, self.screen_height - 75),
        ]

        for base_x, base_y in reed_positions:
            sway = math.sin(self.time * 1.5 + base_x * 0.1) * 5
            stem_top = base_y - 60
            pygame.draw.line(self.screen, (40, 80, 40), (base_x, base_y), (base_x + sway, stem_top), 3)
            pygame.draw.ellipse(self.screen, (80, 50, 30), (base_x + sway - 5, stem_top - 20, 10, 25))

    def draw_wave_announcement(self, wave_number: int, health_restored: bool = False) -> None:
        """Draw wave number announcement"""
        font = pygame.font.Font(None, 72)
        text = f"WAVE {wave_number}"
        text_surface = font.render(text, True, (255, 255, 100))
        text_rect = text_surface.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 50))

        glow_surface = pygame.Surface((text_rect.width + 20, text_rect.height + 20), pygame.SRCALPHA)
        glow_text = font.render(text, True, (255, 200, 50))
        glow_surface.blit(glow_text, (10, 10))
        glow_surface.set_alpha(100)
        self.screen.blit(glow_surface, (text_rect.x - 10, text_rect.y - 10))
        self.screen.blit(text_surface, text_rect)

        if health_restored:
            font_small = pygame.font.Font(None, 36)
            restore_text = "LIVES RESTORED!"
            restore_surface = font_small.render(restore_text, True, (100, 255, 100))
            restore_rect = restore_surface.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 20))
            self.screen.blit(restore_surface, restore_rect)

    def draw_game_over(self, score: int, wave: int, bugs_caught: int, time_remaining: float = 5.0) -> None:
        """Draw game over screen"""
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(200)
        self.screen.blit(overlay, (0, 0))

        font_large = pygame.font.Font(None, 96)
        font_medium = pygame.font.Font(None, 48)
        font_small = pygame.font.Font(None, 36)

        title_text = "GAME OVER"
        for offset in range(3, 0, -1):
            glow_color = (100 + offset * 30, 20, 20)
            glow = font_large.render(title_text, True, glow_color)
            for dx in [-offset, 0, offset]:
                for dy in [-offset, 0, offset]:
                    glow_rect = glow.get_rect(center=(self.screen_width // 2 + dx, self.screen_height // 2 - 120 + dy))
                    self.screen.blit(glow, glow_rect)

        title = font_large.render(title_text, True, (255, 80, 80))
        title_rect = title.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 120))
        self.screen.blit(title, title_rect)

        box_width = 350
        box_height = 180
        box_x = self.screen_width // 2 - box_width // 2
        box_y = self.screen_height // 2 - 30

        box_surface = pygame.Surface((box_width, box_height), pygame.SRCALPHA)
        pygame.draw.rect(box_surface, (30, 30, 50, 220), (0, 0, box_width, box_height), border_radius=10)
        pygame.draw.rect(box_surface, (100, 100, 150), (0, 0, box_width, box_height), 3, border_radius=10)
        self.screen.blit(box_surface, (box_x, box_y))

        stats = [
            ("FINAL SCORE", f"{score:,}", (255, 255, 100)),
            ("WAVE REACHED", f"{wave}", (100, 255, 100)),
            ("BUGS CAUGHT", f"{bugs_caught}", (255, 150, 100)),
        ]

        y = box_y + 25
        for label, value, color in stats:
            label_text = font_small.render(label, True, (150, 150, 150))
            label_rect = label_text.get_rect(centerx=self.screen_width // 2, top=y)
            self.screen.blit(label_text, label_rect)

            value_text = font_medium.render(value, True, color)
            value_rect = value_text.get_rect(centerx=self.screen_width // 2, top=y + 22)
            self.screen.blit(value_text, value_rect)
            y += 55

        y = self.screen_height - 120
        countdown = max(1, math.ceil(time_remaining))
        restart_text = font_small.render(f"Restarting in {countdown}...", True, (100, 255, 100))
        restart_rect = restart_text.get_rect(center=(self.screen_width // 2, y))
        self.screen.blit(restart_text, restart_rect)

        menu_text = font_small.render("Press ESC for Main Menu", True, (255, 150, 100))
        menu_rect = menu_text.get_rect(center=(self.screen_width // 2, y + 35))
        self.screen.blit(menu_text, menu_rect)

    def draw_pause_screen(
        self,
        console_active: bool = False,
        console_input: str = "",
        console_message: str = "",
        console_message_time: float = 0,
    ) -> None:
        """Draw pause overlay with debug console"""
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(128)
        self.screen.blit(overlay, (0, 0))

        font_big = pygame.font.Font(None, 72)
        font = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 24)

        # Accent color for UI elements
        ui_accent = (100, 200, 255)

        text = font_big.render("PAUSED", True, (255, 255, 255))
        text_rect = text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 100))
        self.screen.blit(text, text_rect)

        # Controls list
        controls = [
            "P/SPACE - Resume",
            "R - Restart",
            "ESC - Menu",
            "/ - Console (when paused)",
            "D - Debug Mode",
        ]

        y_start = self.screen_height // 2 - 50
        for i, control in enumerate(controls):
            control_text = font.render(control, True, ui_accent)
            control_rect = control_text.get_rect(center=(self.screen_width // 2, y_start + i * 40))
            self.screen.blit(control_text, control_rect)

        # Draw debug console if active
        if console_active:
            self._draw_debug_console(console_input, console_message, console_message_time, font, font_small, ui_accent)

    def _draw_debug_console(
        self,
        console_input: str,
        console_message: str,
        console_message_time: float,
        font: pygame.font.Font,
        small_font: pygame.font.Font,
        ui_accent: tuple,
    ) -> None:
        """Draw debug console interface"""
        # Console background
        console_y = self.screen_height - 200
        console_bg = pygame.Surface((self.screen_width - 40, 150))
        console_bg.set_alpha(200)
        console_bg.fill((20, 20, 20))
        self.screen.blit(console_bg, (20, console_y))

        # Console border
        pygame.draw.rect(self.screen, ui_accent, (20, console_y, self.screen_width - 40, 150), 2)

        # Console title
        title_text = font.render("DEBUG CONSOLE", True, ui_accent)
        self.screen.blit(title_text, (30, console_y + 10))

        # Input line
        input_text = font.render(f"> {console_input}", True, (255, 255, 255))
        self.screen.blit(input_text, (30, console_y + 50))

        # Blinking cursor
        if int(time.time() * 2) % 2:
            cursor_x = 30 + font.size(f"> {console_input}")[0]
            pygame.draw.line(self.screen, (255, 255, 255), (cursor_x, console_y + 50), (cursor_x, console_y + 70), 2)

        # Console message with fade
        if console_message and time.time() - console_message_time < 3.0:
            fade_alpha = max(0, 255 - int((time.time() - console_message_time) * 85))
            message_surface = small_font.render(console_message, True, (0, 255, 0))
            message_surface.set_alpha(fade_alpha)
            self.screen.blit(message_surface, (30, console_y + 90))

        # Help text
        help_text = small_font.render("Commands: /wave #, /heal, /kill, /lives #, /score #", True, (128, 128, 128))
        self.screen.blit(help_text, (30, console_y + 120))

    def draw_combo(self, combo: int, x: int, y: int) -> None:
        """Draw combo indicator"""
        if combo <= 1:
            return

        font = pygame.font.Font(None, 36)
        text = f"COMBO x{combo}!"
        color = (255, 255, 100) if combo < 5 else (255, 150, 50) if combo < 10 else (255, 50, 50)
        text_surface = font.render(text, True, color)
        self.screen.blit(text_surface, (x - text_surface.get_width() // 2, y))
