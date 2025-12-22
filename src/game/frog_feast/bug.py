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
    SPIDER = "spider"


class BugState(Enum):
    """Bug behavior states"""

    ENTERING = "entering"  # Flying into formation
    FORMATION = "formation"  # Hovering in formation
    DIVING = "diving"  # Dive-bombing the player
    WEB_ATTACK = "web_attack"  # Spider shooting web at player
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
        BugType.SPIDER: {
            "health": 5,
            "speed": 60,
            "points": 1000,
            "size": 40,
            "dive_chance": 0.002,
            "color": (40, 30, 30),
            "wing_color": (80, 70, 70),  # Used for leg color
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

        # Spider web attack properties
        self.web_active = False
        self.web_length = 0
        self.web_max_length = 250
        self.web_extend_speed = 180
        self.web_retract_speed = 120
        self.web_width_base = 15
        self.web_width_end = 100
        self.web_attack_y_trigger = 300
        self.web_retracting = False
        self.web_hit_player = False
        self.web_hold_timer = 0
        self.web_hold_duration = 0.8
        self.frog_y_position = screen_height - 80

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

        elif self.state == BugState.WEB_ATTACK:
            self._update_web_attack(dt)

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

        if self.bug_type == BugType.SPIDER:
            if self.y >= self.web_attack_y_trigger:
                self._start_web_attack()
                return
            return

        if self.y > self.screen_height + 50 or self.dive_timer > 3.0:
            self.state = BugState.RETURNING
            self.velocity_x = 0
            self.velocity_y = -self.speed

    def _update_returning(self, dt: float) -> None:
        """Update return to formation"""
        dx = self.formation_x - self.x
        dy = self.formation_y - self.y

        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 10:
            self.x = self.formation_x
            self.y = self.formation_y
            self.state = BugState.FORMATION
            return

        return_speed = self.speed * 0.4 if self.bug_type == BugType.SPIDER else self.speed

        self.x += (dx / dist) * return_speed * dt
        self.y += (dy / dist) * return_speed * dt

        if self.x < -50:
            self.x = self.screen_width + 50
        elif self.x > self.screen_width + 50:
            self.x = -50

        if self.y < -50:
            self.y = -50

    def _start_web_attack(self) -> None:
        """Start the spider's web attack"""
        self.state = BugState.WEB_ATTACK
        self.web_active = True
        self.web_length = 0
        self.web_retracting = False
        self.web_hit_player = False
        self.web_hold_timer = 0
        self.velocity_x = 0
        self.velocity_y = 0
        self.web_max_length = self.frog_y_position - self.y - self.size // 2

    def _update_web_attack(self, dt: float) -> None:
        """Update the spider's web attack"""
        if not self.web_retracting:
            if self.web_length >= self.web_max_length:
                self.web_hold_timer += dt
                if self.web_hold_timer >= self.web_hold_duration or self.web_hit_player:
                    self.web_retracting = True
            elif self.web_hit_player:
                self.web_retracting = True
            else:
                self.web_length += self.web_extend_speed * dt
        else:
            self.web_length -= self.web_retract_speed * dt

            if self.web_length <= 0:
                self.web_length = 0
                self.web_active = False
                self.state = BugState.RETURNING
                self.velocity_x = 0
                self.velocity_y = -self.speed * 0.5

    def get_web_hitbox(self) -> Optional[pygame.Rect]:
        """Get the hitbox for the spider's web attack"""
        if not self.web_active or self.web_retracting:
            return None

        web_tip_y = self.y + self.web_length
        progress = self.web_length / self.web_max_length
        web_width = self.web_width_base + (self.web_width_end - self.web_width_base) * progress

        hitbox_height = 30
        return pygame.Rect(self.x - web_width // 2, web_tip_y - hitbox_height, web_width, hitbox_height)

    def web_hits_player(self) -> None:
        """Called when web hits the player"""
        self.web_hit_player = True
        self.web_retracting = True

    def scale_health(self, multiplier: float) -> None:
        """Scale health by a multiplier (used for boss scaling)"""
        self.max_health = int(self.max_health * multiplier)
        self.health = self.max_health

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
        elif self.bug_type == BugType.SPIDER:
            self._draw_spider(screen, x, y)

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

    def _draw_spider(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw a spider boss hanging from a web thread"""
        size = self.size

        if self.web_active and self.web_length > 0:
            self._draw_web_attack(screen, x, y)

        # Web thread from top of screen
        web_color = (200, 200, 200)
        wave_offset = math.sin(self.animation_time * 2) * 3
        mid_y = y // 2
        pygame.draw.line(screen, web_color, (x + wave_offset * 0.5, 0), (x + wave_offset, mid_y), 2)
        pygame.draw.line(screen, web_color, (x + wave_offset, mid_y), (x, y - size // 2), 2)

        abdomen_width = size
        abdomen_height = int(size * 0.8)
        abdomen_top = y - abdomen_height // 4
        head_y = y - size // 3

        # Legs (drawn behind body)
        leg_color = self.wing_color
        leg_animation = math.sin(self.animation_time * 3) * 3
        leg_positions = [
            abdomen_top + abdomen_height * 0.15,
            abdomen_top + abdomen_height * 0.35,
            abdomen_top + abdomen_height * 0.55,
            abdomen_top + abdomen_height * 0.75,
        ]

        for side in [-1, 1]:
            for i, leg_y in enumerate(leg_positions):
                leg_origin_x = x + side * (abdomen_width // 2 - 2)
                leg_origin_y = leg_y
                base_angle = 60 - i * 30
                angle_rad = math.radians(base_angle)

                seg1_length = size * 0.5
                joint1_x = leg_origin_x + side * seg1_length * 0.8
                joint1_y = leg_origin_y - math.sin(angle_rad) * seg1_length * 0.5 + (i % 2) * leg_animation

                seg2_length = size * 0.55
                end_x = joint1_x + side * seg2_length * 0.4
                end_y = joint1_y + seg2_length * 0.8

                pygame.draw.line(screen, leg_color, (int(leg_origin_x), int(leg_origin_y)), (int(joint1_x), int(joint1_y)), 3)
                pygame.draw.line(screen, leg_color, (int(joint1_x), int(joint1_y)), (int(end_x), int(end_y)), 2)

        # Abdomen
        pygame.draw.ellipse(screen, self.color, (x - abdomen_width // 2, abdomen_top, abdomen_width, abdomen_height))
        pygame.draw.ellipse(screen, (180, 50, 50), (x - 4, y + 2, 8, 12))  # Red marking

        # Head
        pygame.draw.circle(screen, (50, 40, 40), (x, int(head_y)), size // 4)

        # Eyes
        eye_color = (150, 0, 0)
        for side in [-1, 1]:
            pygame.draw.circle(screen, eye_color, (x + side * 5, int(head_y) - 3), 4)
            pygame.draw.circle(screen, eye_color, (x + side * 10, int(head_y)), 2)
            pygame.draw.circle(screen, eye_color, (x + side * 3, int(head_y) - 8), 2)

        # Fangs
        for side in [-1, 1]:
            pygame.draw.line(screen, (30, 20, 20), (x + side * 4, int(head_y) + 6), (x + side * 6, int(head_y) + 14), 3)

        # Health bar
        if self.health < self.max_health:
            bar_width = size
            bar_height = 4
            bar_x = x - bar_width // 2
            bar_y = y - size // 2 - 20

            pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height))

            health_pct = self.health / self.max_health
            health_color = (255, 0, 0) if health_pct < 0.3 else (255, 255, 0) if health_pct < 0.6 else (0, 255, 0)
            pygame.draw.rect(screen, health_color, (bar_x, bar_y, int(bar_width * health_pct), bar_height))

    def _draw_web_attack(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw the spider's web attack cone"""
        if self.web_length <= 0:
            return

        progress = self.web_length / self.web_max_length
        web_tip_y = y + self.web_length
        web_width_at_tip = self.web_width_base + (self.web_width_end - self.web_width_base) * progress
        web_color = (200, 200, 200)

        # Vertical strands
        for i in range(9):
            strand_progress = i / 8
            start_x = x - self.web_width_base // 2 + self.web_width_base * strand_progress
            end_x = x - web_width_at_tip // 2 + web_width_at_tip * strand_progress
            pygame.draw.line(screen, web_color, (int(start_x), y + self.size // 2), (int(end_x), int(web_tip_y)), 1)

        # Horizontal cross threads
        for i in range(1, int(self.web_length / 20) + 1):
            line_y = y + self.size // 2 + i * 20
            if line_y > web_tip_y:
                break
            line_progress = (line_y - y - self.size // 2) / self.web_length
            line_width = self.web_width_base + (web_width_at_tip - self.web_width_base) * line_progress
            pygame.draw.line(
                screen, web_color, (int(x - line_width // 2), int(line_y)), (int(x + line_width // 2), int(line_y)), 1
            )

        # Droplets at bottom
        if not self.web_retracting:
            for i in range(5):
                droplet_x = x - web_width_at_tip // 2 + web_width_at_tip * i / 4
                droplet_y = web_tip_y + math.sin(self.animation_time * 3 + i) * 3
                pygame.draw.circle(screen, (180, 180, 220), (int(droplet_x), int(droplet_y)), 2)
