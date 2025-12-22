"""
Bug enemies for Frog Feast.
Different bug types with varying behaviors and point values.
"""

# Standard library imports
import math
import random
from enum import Enum
from typing import Optional, Tuple

# Third-party imports
import pygame


class BugType(Enum):
    """Types of bugs with different behaviors"""

    FLY = "fly"
    MOSQUITO = "mosquito"
    BEETLE = "beetle"
    WASP = "wasp"
    MOTH = "moth"


class BugState(Enum):
    """Bug behavior states"""

    ENTERING = "entering"  # Flying into formation
    FORMATION = "formation"  # Hovering in formation
    DIVING = "diving"  # Dive-bombing the player
    RETURNING = "returning"  # Returning to formation after dive
    CAUGHT = "caught"  # Caught by tongue
    DEAD = "dead"


class Bug:
    """A bug enemy that the frog tries to catch"""

    # Bug stats by type (dive_chance is per-frame at 60fps, so 0.001 = ~6% per second)
    BUG_STATS = {
        BugType.FLY: {
            "health": 1,
            "speed": 100,
            "points": 100,
            "size": 20,
            "dive_chance": 0.001,
            "color": (50, 50, 50),
            "wing_color": (150, 150, 150, 128),
        },
        BugType.MOSQUITO: {
            "health": 1,
            "speed": 150,
            "points": 200,
            "size": 18,
            "dive_chance": 0.0012,
            "color": (80, 60, 40),
            "wing_color": (180, 180, 180, 128),
        },
        BugType.BEETLE: {
            "health": 2,
            "speed": 60,
            "points": 300,
            "size": 28,
            "dive_chance": 0.0006,
            "color": (100, 60, 20),
            "wing_color": (139, 90, 43),
        },
        BugType.WASP: {
            "health": 1,
            "speed": 180,
            "points": 400,
            "size": 22,
            "dive_chance": 0.0015,
            "color": (200, 180, 0),
            "wing_color": (255, 255, 200, 128),
        },
        BugType.MOTH: {
            "health": 3,
            "speed": 80,
            "points": 1000,
            "size": 45,
            "dive_chance": 0.0004,
            "color": (139, 119, 101),
            "wing_color": (210, 180, 140),
        },
    }

    def __init__(self, bug_type: BugType, formation_x: float, formation_y: float, screen_width: int, screen_height: int):
        self.bug_type = bug_type
        self.screen_width = screen_width
        self.screen_height = screen_height

        stats = self.BUG_STATS[bug_type]
        self.max_health = stats["health"]
        self.health = self.max_health
        self.speed = stats["speed"]
        self.points = stats["points"]
        self.size = stats["size"]
        self.dive_chance = stats["dive_chance"]
        self.color = stats["color"]
        self.wing_color = stats["wing_color"]

        self.x = formation_x
        self.y = -50
        self.formation_x = formation_x
        self.formation_y = formation_y

        self.state = BugState.ENTERING
        self.alive = True

        self.velocity_x = 0
        self.velocity_y = 0
        self.dive_target_x = screen_width // 2
        self.dive_timer = 0

        self.animation_time = random.random() * math.pi * 2
        self.wing_angle = 0
        self.wobble_offset = random.random() * 10

        # Entry path (curved entry like Galaga)
        self.entry_progress = 0
        self.entry_path_type = random.choice(["left_curve", "right_curve", "straight"])

    def update(self, dt: float, player_x: float, wave_offset: float = 0) -> None:
        """Update bug state and position"""
        if not self.alive or self.state == BugState.DEAD:
            return

        self.animation_time += dt * 10
        self.wing_angle = math.sin(self.animation_time) * 0.5

        if self.state == BugState.ENTERING:
            self._update_entering(dt)

        elif self.state == BugState.FORMATION:
            self._update_formation(dt, wave_offset)

            if random.random() < self.dive_chance:
                self._start_dive(player_x)

        elif self.state == BugState.DIVING:
            self._update_diving(dt, player_x)

        elif self.state == BugState.RETURNING:
            self._update_returning(dt)

        elif self.state == BugState.CAUGHT:
            pass  # Handled by tongue

    def _update_entering(self, dt: float) -> None:
        """Update entry animation (curved path into formation)"""
        self.entry_progress += dt * 2

        if self.entry_progress >= 1.0:
            self.x = self.formation_x
            self.y = self.formation_y
            self.state = BugState.FORMATION
            return

        t = self.entry_progress

        if self.entry_path_type == "left_curve":
            # Curve in from the left
            self.x = self.formation_x - (1 - t) * 200 * math.sin(t * math.pi)
            self.y = -50 + (self.formation_y + 50) * t
        elif self.entry_path_type == "right_curve":
            # Curve in from the right
            self.x = self.formation_x + (1 - t) * 200 * math.sin(t * math.pi)
            self.y = -50 + (self.formation_y + 50) * t
        else:
            # Straight down
            self.x = self.formation_x
            self.y = -50 + (self.formation_y + 50) * t

    def _update_formation(self, dt: float, wave_offset: float) -> None:
        """Update position while in formation (slight hovering)"""
        hover = math.sin(self.animation_time * 0.5 + self.wobble_offset) * 5
        self.x = self.formation_x + wave_offset
        self.y = self.formation_y + hover

    def _start_dive(self, player_x: float) -> None:
        """Start a dive attack towards the player"""
        self.state = BugState.DIVING
        self.dive_target_x = player_x
        self.dive_timer = 0

        # Calculate dive direction
        dx = self.dive_target_x - self.x
        angle = math.atan2(self.screen_height - self.y, dx)

        self.velocity_x = math.cos(angle) * self.speed * 2
        self.velocity_y = math.sin(angle) * self.speed * 2

    def _update_diving(self, dt: float, player_x: float) -> None:
        """Update dive attack"""
        self.dive_timer += dt

        # Wasps track the player during dive
        if self.bug_type == BugType.WASP:
            dx = player_x - self.x
            self.velocity_x += dx * 0.5 * dt

        self.x += self.velocity_x * dt
        self.y += self.velocity_y * dt

        # Add some waviness (mosquitos are more erratic)
        if self.bug_type == BugType.MOSQUITO:
            self.x += math.sin(self.dive_timer * 10) * 50 * dt

        # Start returning if past bottom of screen or been diving too long
        if self.y > self.screen_height + 50 or self.dive_timer > 3.0:
            self.state = BugState.RETURNING
            self.velocity_x = 0
            self.velocity_y = -self.speed

    def _update_returning(self, dt: float) -> None:
        """Update return to formation"""
        # Move towards formation position
        dx = self.formation_x - self.x
        dy = self.formation_y - self.y

        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 10:
            self.x = self.formation_x
            self.y = self.formation_y
            self.state = BugState.FORMATION
            return

        # Normalize and move
        self.x += (dx / dist) * self.speed * dt
        self.y += (dy / dist) * self.speed * dt

        # Wrap around screen edges
        if self.x < -50:
            self.x = self.screen_width + 50
        elif self.x > self.screen_width + 50:
            self.x = -50

        if self.y < -50:
            self.y = -50

    def take_damage(self, damage: int = 1) -> bool:
        """Take damage, returns True if killed"""
        self.health -= damage
        if self.health <= 0:
            self.alive = False
            self.state = BugState.DEAD
            return True
        return False

    def catch(self) -> None:
        """Called when caught by the tongue"""
        self.state = BugState.CAUGHT
        self.alive = False

    def get_hitbox(self) -> pygame.Rect:
        """Get hitbox for collision detection"""
        padding = 8
        hitbox_size = self.size + padding
        return pygame.Rect(self.x - hitbox_size // 2, self.y - hitbox_size // 2, hitbox_size, hitbox_size)

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the bug"""
        if not self.alive and self.state != BugState.CAUGHT:
            return

        x, y = int(self.x), int(self.y)

        if self.bug_type == BugType.FLY:
            self._draw_fly(screen, x, y)
        elif self.bug_type == BugType.MOSQUITO:
            self._draw_mosquito(screen, x, y)
        elif self.bug_type == BugType.BEETLE:
            self._draw_beetle(screen, x, y)
        elif self.bug_type == BugType.WASP:
            self._draw_wasp(screen, x, y)
        elif self.bug_type == BugType.MOTH:
            self._draw_moth(screen, x, y)

    def _draw_fly(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a fly"""
        size = self.size

        # Wings
        wing_spread = abs(math.sin(self.animation_time)) * 15 + 5
        for side in [-1, 1]:
            wing_x = x + side * wing_spread
            wing_surface = pygame.Surface((size, size // 2), pygame.SRCALPHA)
            pygame.draw.ellipse(wing_surface, self.wing_color, (0, 0, size, size // 2))
            screen.blit(wing_surface, (wing_x - size // 2, y - size // 4))

        # Body
        pygame.draw.ellipse(screen, self.color, (x - size // 3, y - size // 2, size * 2 // 3, size))

        # Head
        pygame.draw.circle(screen, self.color, (x, y - size // 2), size // 4)

        # Eyes (red compound eyes)
        for side in [-1, 1]:
            pygame.draw.circle(screen, (255, 0, 0), (x + side * 4, y - size // 2 - 2), 4)

    def _draw_mosquito(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a mosquito"""
        size = self.size

        # Wings
        wing_spread = abs(math.sin(self.animation_time * 1.5)) * 12 + 3
        for side in [-1, 1]:
            wing_x = x + side * wing_spread
            wing_surface = pygame.Surface((size, size // 3), pygame.SRCALPHA)
            pygame.draw.ellipse(wing_surface, self.wing_color, (0, 0, size, size // 3))
            screen.blit(wing_surface, (wing_x - size // 2, y - size // 6))

        # Thin body
        pygame.draw.ellipse(screen, self.color, (x - 3, y - size // 2, 6, size))

        # Proboscis (long nose)
        pygame.draw.line(screen, self.color, (x, y - size // 2), (x, y - size // 2 - 12), 2)

        # Legs
        for i in range(3):
            leg_y = y - size // 4 + i * 5
            for side in [-1, 1]:
                pygame.draw.line(screen, self.color, (x, leg_y), (x + side * 10, leg_y + 8), 1)

    def _draw_beetle(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a beetle"""
        size = self.size

        # Shell (hard wings)
        shell_rect = pygame.Rect(x - size // 2, y - size // 2, size, size)
        pygame.draw.ellipse(screen, self.color, shell_rect)

        # Shell line (separation of wings)
        pygame.draw.line(screen, (60, 30, 10), (x, y - size // 2 + 5), (x, y + size // 2 - 5), 2)

        # Shell shine
        shine_rect = pygame.Rect(x - size // 4, y - size // 3, size // 3, size // 4)
        pygame.draw.ellipse(screen, (180, 140, 100), shine_rect)

        # Head
        head_size = size // 3
        pygame.draw.circle(screen, (60, 40, 20), (x, y - size // 2 - head_size // 2), head_size // 2)

        # Antennae
        for side in [-1, 1]:
            start = (x + side * 3, y - size // 2 - head_size // 2)
            end = (x + side * 10, y - size // 2 - head_size)
            pygame.draw.line(screen, (60, 40, 20), start, end, 2)

        # Health indicator for beetles (shows damage)
        if self.health < self.max_health:
            # Crack in shell
            pygame.draw.line(screen, (30, 20, 10), (x - 5, y - 5), (x + 5, y + 5), 2)

    def _draw_wasp(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a wasp"""
        size = self.size

        # Wings
        wing_spread = abs(math.sin(self.animation_time * 1.2)) * 15 + 5
        for side in [-1, 1]:
            wing_x = x + side * wing_spread
            wing_surface = pygame.Surface((size, size // 2), pygame.SRCALPHA)
            pygame.draw.ellipse(wing_surface, self.wing_color, (0, 0, size, size // 2))
            screen.blit(wing_surface, (wing_x - size // 2, y - size // 4))

        # Body segments (yellow and black stripes)
        body_y = y - size // 3
        for i in range(3):
            segment_color = self.color if i % 2 == 0 else (0, 0, 0)
            pygame.draw.ellipse(screen, segment_color, (x - 5, body_y + i * 8, 10, 10))

        # Head
        pygame.draw.circle(screen, self.color, (x, body_y - 5), 6)

        # Eyes
        for side in [-1, 1]:
            pygame.draw.circle(screen, (0, 0, 0), (x + side * 3, body_y - 6), 2)

        # Stinger
        pygame.draw.polygon(
            screen,
            (0, 0, 0),
            [
                (x, y + size // 2),
                (x - 3, y + size // 2 - 5),
                (x + 3, y + size // 2 - 5),
            ],
        )

    def _draw_moth(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a large moth (boss)"""
        size = self.size

        # Large wings with patterns
        wing_angle = math.sin(self.animation_time * 0.8) * 0.3
        for side in [-1, 1]:
            wing_width = size
            wing_height = size * 0.8

            # Wing shape
            wing_surface = pygame.Surface((wing_width, int(wing_height)), pygame.SRCALPHA)
            pygame.draw.ellipse(wing_surface, self.wing_color, (0, 0, wing_width, wing_height))

            # Eye spot pattern on wings
            eye_x = wing_width // 2
            eye_y = wing_height // 2
            pygame.draw.circle(wing_surface, (50, 30, 20), (eye_x, int(eye_y)), 10)
            pygame.draw.circle(wing_surface, (255, 255, 200), (eye_x, int(eye_y)), 6)
            pygame.draw.circle(wing_surface, (0, 0, 0), (eye_x, int(eye_y)), 3)

            # Position wing
            wing_x = x + side * (wing_width // 2 + 5)
            rotated = pygame.transform.rotate(wing_surface, side * wing_angle * 30)
            screen.blit(rotated, (wing_x - rotated.get_width() // 2, y - rotated.get_height() // 2))

        # Fuzzy body
        body_color = (120, 100, 80)
        pygame.draw.ellipse(screen, body_color, (x - 8, y - size // 3, 16, size * 2 // 3))

        # Fluffy thorax
        pygame.draw.circle(screen, (140, 120, 100), (x, y - size // 4), 10)

        # Feathery antennae
        for side in [-1, 1]:
            for i in range(5):
                angle = math.radians(-60 + i * 15) * side
                length = 15 + i * 2
                end_x = x + side * 5 + math.cos(angle) * length * side
                end_y = y - size // 3 - math.sin(abs(angle)) * length
                pygame.draw.line(screen, body_color, (x + side * 5, y - size // 3), (end_x, end_y), 2)

        # Eyes
        for side in [-1, 1]:
            pygame.draw.circle(screen, (0, 0, 0), (x + side * 5, y - size // 4 - 3), 3)

        # Health bar for boss
        if self.health < self.max_health:
            bar_width = size
            bar_height = 4
            bar_x = x - bar_width // 2
            bar_y = y - size // 2 - 15

            # Background
            pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height))

            # Health
            health_pct = self.health / self.max_health
            health_color = (255, 0, 0) if health_pct < 0.3 else (255, 255, 0) if health_pct < 0.6 else (0, 255, 0)
            pygame.draw.rect(screen, health_color, (bar_x, bar_y, int(bar_width * health_pct), bar_height))
