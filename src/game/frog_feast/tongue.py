"""
Tongue projectile for Frog Feast.
The frog's tongue that extends upward to catch bugs.
"""

# Standard library imports
from enum import Enum
from typing import Optional, Tuple

# Third-party imports
import pygame


class TongueState(Enum):
    """States for the tongue"""

    READY = "ready"
    EXTENDING = "extending"
    HIT = "hit"
    RETRACTING = "retracting"


class Tongue:
    """The frog's tongue that extends to catch bugs"""

    def __init__(self, screen_height: int):
        self.screen_height = screen_height

        # Position
        self.origin_x = 0
        self.origin_y = 0
        self.tip_y = 0

        self.state = TongueState.READY
        self.extend_speed = 1500
        self.retract_speed = 2000
        self.max_length = screen_height - 150

        self.hit_bug = None
        self.hit_y = 0
        self.hit_this_cycle = False

        self.cooldown = 0.5
        self.cooldown_timer = 0

        self.tongue_color = (255, 105, 180)
        self.tip_color = (255, 20, 147)
        self.tongue_width = 8
        self.tip_radius = 14

    def update(self, dt: float, origin_x: int, origin_y: int) -> bool:
        """
        Update tongue state.

        Returns True if the tongue just finished retracting (ready to fire again).
        """
        self.origin_x = origin_x
        self.origin_y = origin_y

        if self.state == TongueState.READY:
            self.cooldown_timer -= dt
            self.tip_y = origin_y
            return False

        elif self.state == TongueState.EXTENDING:
            self.tip_y -= self.extend_speed * dt
            if self.origin_y - self.tip_y >= self.max_length:
                self.tip_y = self.origin_y - self.max_length
                self.state = TongueState.RETRACTING

        elif self.state == TongueState.HIT:
            self.state = TongueState.RETRACTING

        elif self.state == TongueState.RETRACTING:
            self.tip_y += self.retract_speed * dt
            if self.tip_y >= self.origin_y:
                self.tip_y = self.origin_y
                self.state = TongueState.READY
                self.cooldown_timer = self.cooldown
                self.hit_bug = None
                self.hit_this_cycle = False
                return True

        return False

    def can_fire(self) -> bool:
        """Check if the tongue can be fired"""
        return self.state == TongueState.READY and self.cooldown_timer <= 0

    def fire(self) -> None:
        """Fire the tongue"""
        if self.can_fire():
            self.state = TongueState.EXTENDING
            self.tip_y = self.origin_y

    def register_hit(self, bug, hit_y: int) -> None:
        """Register a hit on a bug"""
        self.hit_bug = bug
        self.hit_y = hit_y
        self.tip_y = hit_y
        self.state = TongueState.HIT

    def is_active(self) -> bool:
        """Check if tongue is currently out"""
        return self.state in [TongueState.EXTENDING, TongueState.HIT, TongueState.RETRACTING]

    def get_tip_position(self) -> Tuple[int, int]:
        """Get the current position of the tongue tip"""
        return (int(self.origin_x), int(self.tip_y))

    def get_hitbox(self) -> Optional[pygame.Rect]:
        """Get hitbox for collision detection"""
        if self.state not in [TongueState.EXTENDING, TongueState.RETRACTING]:
            return None
        if self.hit_this_cycle:
            return None

        return pygame.Rect(
            self.origin_x - self.tip_radius, self.tip_y - self.tip_radius, self.tip_radius * 2, self.tip_radius * 2
        )

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the tongue"""
        if not self.is_active():
            return

        origin = (int(self.origin_x), int(self.origin_y))
        tip = (int(self.origin_x), int(self.tip_y))

        pygame.draw.line(screen, self.tongue_color, origin, tip, self.tongue_width)
        pygame.draw.circle(screen, self.tip_color, tip, self.tip_radius)
        pygame.draw.circle(screen, (255, 180, 200), (tip[0] - 3, tip[1] - 3), 4)
