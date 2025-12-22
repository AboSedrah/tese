"""
Frog player character for Bug Blitz.
Sits at the bottom of the screen and shoots its tongue upward to catch bugs.
"""

import math
from typing import Optional, Tuple

import pygame


class Frog:
    """The player-controlled frog that catches bugs with its tongue"""

    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height

        # Position (centered at bottom)
        self.x = screen_width // 2
        self.y = screen_height - 80
        self.target_x = self.x

        # Size
        self.body_width = 80
        self.body_height = 60

        # Movement
        self.move_speed = 800

        # Animation state
        self.animation_time = 0
        self.eye_blink_timer = 0
        self.is_blinking = False
        self.mouth_open = False
        self.mouth_open_timer = 0

        # Colors
        self.body_color = (34, 139, 34)  # Forest green
        self.belly_color = (144, 238, 144)  # Light green
        self.eye_color = (255, 255, 255)
        self.pupil_color = (0, 0, 0)
        self.mouth_color = (139, 69, 19)  # Brown/pink inside
        self.lily_pad_color = (0, 100, 0)  # Dark green

    def update(self, dt: float, normalized_x: float) -> None:
        """Update frog position and animations"""
        margin = 60
        self.target_x = margin + normalized_x * (self.screen_width - 2 * margin)

        diff = self.target_x - self.x
        if abs(diff) > 1:
            move_amount = min(abs(diff), self.move_speed * dt)
            self.x += move_amount if diff > 0 else -move_amount

        self.x = max(margin, min(self.screen_width - margin, self.x))
        self.animation_time += dt
        self.eye_blink_timer += dt
        if not self.is_blinking and self.eye_blink_timer > 3.0:
            if pygame.time.get_ticks() % 100 < 5:
                self.is_blinking = True
                self.eye_blink_timer = 0
        if self.is_blinking and self.eye_blink_timer > 0.15:
            self.is_blinking = False
            self.eye_blink_timer = 0

    def set_mouth_open(self, is_open: bool) -> None:
        """Set the frog's mouth state based on tongue"""
        self.mouth_open = is_open

    def get_tongue_origin(self) -> Tuple[int, int]:
        """Get the position where the tongue starts (at the mouth)"""
        head_y = self.y - self.body_height // 2 - 5
        mouth_y = head_y + 15
        return (int(self.x), int(mouth_y))

    def get_hitbox(self) -> pygame.Rect:
        """Get hitbox for collision detection"""
        return pygame.Rect(
            self.x - self.body_width // 2,
            self.y - self.body_height // 2,
            self.body_width,
            self.body_height
        )

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the frog"""
        x, y = int(self.x), int(self.y)
        breath_offset = math.sin(self.animation_time * 2) * 2

        self._draw_lily_pad(screen, x, y + 25)

        body_rect = pygame.Rect(
            x - self.body_width // 2,
            y - self.body_height // 2 + breath_offset,
            self.body_width,
            self.body_height
        )
        pygame.draw.ellipse(screen, self.body_color, body_rect)

        belly_width = self.body_width - 20
        belly_height = self.body_height - 15
        belly_rect = pygame.Rect(
            x - belly_width // 2,
            y - belly_height // 2 + 5 + breath_offset,
            belly_width,
            belly_height
        )
        pygame.draw.ellipse(screen, self.belly_color, belly_rect)

        head_y = y - self.body_height // 2 - 5 + breath_offset
        pygame.draw.circle(screen, self.body_color, (x, int(head_y)), 25)

        self._draw_eyes(screen, x, head_y)
        self._draw_mouth(screen, x, head_y + 15)
        self._draw_legs(screen, x, y + breath_offset)

    def _draw_lily_pad(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Draw the lily pad"""
        pad_width = self.body_width + 40
        pad_height = 20

        points = []
        for angle in range(0, 360, 15):
            rad = math.radians(angle)
            wave = math.sin(angle * 0.1) * 3
            px = x + (pad_width // 2 + wave) * math.cos(rad)
            py = y + (pad_height // 2 + wave * 0.3) * math.sin(rad)
            points.append((px, py))

        pygame.draw.polygon(screen, self.lily_pad_color, points)

        for i in range(-2, 3):
            if i == 0:
                continue
            angle = i * 25
            rad = math.radians(angle - 90)
            end_x = x + pad_width // 2 * 0.7 * math.cos(rad)
            end_y = y + pad_height * 0.7 * math.sin(rad)
            pygame.draw.line(screen, (0, 80, 0), (x, y - 5), (int(end_x), int(end_y)), 1)

    def _draw_eyes(self, screen: pygame.Surface, x: int, head_y: float) -> None:
        """Draw the frog's eyes"""
        eye_spacing = 18
        eye_y = head_y - 5

        for eye_x_offset in [-eye_spacing, eye_spacing]:
            eye_x = x + eye_x_offset
            pygame.draw.circle(screen, self.eye_color, (int(eye_x), int(eye_y)), 12)
            pygame.draw.circle(screen, self.body_color, (int(eye_x), int(eye_y)), 12, 2)

            if self.is_blinking:
                pygame.draw.line(
                    screen, self.pupil_color,
                    (int(eye_x - 8), int(eye_y)),
                    (int(eye_x + 8), int(eye_y)),
                    3
                )
            else:
                pygame.draw.circle(screen, self.pupil_color, (int(eye_x), int(eye_y)), 6)
                pygame.draw.circle(screen, (255, 255, 255), (int(eye_x - 2), int(eye_y - 2)), 2)

    def _draw_mouth(self, screen: pygame.Surface, x: int, mouth_y: float) -> None:
        """Draw the frog's mouth"""
        if self.mouth_open:
            pygame.draw.circle(screen, self.mouth_color, (x, int(mouth_y)), 10)
            pygame.draw.circle(screen, (100, 50, 50), (x, int(mouth_y)), 10, 2)
        else:
            mouth_rect = pygame.Rect(x - 15, int(mouth_y) - 5, 30, 15)
            pygame.draw.arc(screen, self.pupil_color, mouth_rect, math.pi, 2 * math.pi, 2)

    def _draw_legs(self, screen: pygame.Surface, x: int, y: float) -> None:
        """Draw the frog's legs"""
        leg_color = self.body_color

        for side in [-1, 1]:
            leg_start_x = x + side * (self.body_width // 2 - 10)
            leg_start_y = y + 10
            leg_mid_x = leg_start_x + side * 20
            leg_mid_y = leg_start_y + 15
            foot_x = leg_mid_x + side * 10
            foot_y = leg_mid_y + 5

            pygame.draw.line(screen, leg_color, (leg_start_x, leg_start_y), (leg_mid_x, leg_mid_y), 8)
            pygame.draw.line(screen, leg_color, (leg_mid_x, leg_mid_y), (foot_x, foot_y), 6)

            for toe in range(-1, 2):
                toe_end_x = foot_x + side * 8
                toe_end_y = foot_y + toe * 5
                pygame.draw.line(screen, leg_color, (foot_x, foot_y), (toe_end_x, toe_end_y), 3)
