"""
UI Manager for Bug Blitz.
Handles score display, lives, and other HUD elements.
"""

import pygame


class BugBlitzUI:
    """Manages HUD and UI elements for Bug Blitz"""

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.screen_width = screen.get_width()
        self.screen_height = screen.get_height()

        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)

        # Colors
        self.text_color = (255, 255, 255)
        self.score_color = (255, 255, 100)
        self.wave_color = (100, 255, 100)
        self.life_color = (255, 100, 100)

    def draw_hud(self, score: int, lives: int, wave: int, bugs_remaining: int,
                 combo: int = 0, tongue_ready: bool = True) -> None:
        """Draw the main HUD"""
        self._draw_score(score, 20, 20)
        self._draw_wave(wave, self.screen_width // 2, 20)
        self._draw_lives(lives, 20, 85)
        self._draw_bugs_remaining(bugs_remaining, self.screen_width // 2, 55)
        self._draw_tongue_indicator(tongue_ready, self.screen_width // 2, self.screen_height - 50)
        self._draw_controls()
        if combo > 1:
            self._draw_combo(combo)

    def _draw_controls(self) -> None:
        """Draw control instructions at the bottom of the screen"""
        controls_text = self.font_small.render(
            "Point to move frog | ESC: Menu | P: Pause | D: Debug",
            True, (150, 150, 150)
        )
        controls_rect = controls_text.get_rect(centerx=self.screen_width // 2, bottom=self.screen_height - 8)
        self.screen.blit(controls_text, controls_rect)

    def _draw_score(self, score: int, x: int, y: int) -> None:
        """Draw the score"""
        label = self.font_small.render("SCORE", True, (150, 150, 150))
        self.screen.blit(label, (x, y))

        score_text = self.font_large.render(f"{score:,}", True, self.score_color)
        self.screen.blit(score_text, (x, y + 20))

    def _draw_wave(self, wave: int, x: int, y: int) -> None:
        """Draw the wave number"""
        text = self.font_medium.render(f"WAVE {wave}", True, self.wave_color)
        text_rect = text.get_rect(centerx=x, top=y)
        self.screen.blit(text, text_rect)

    def _draw_lives(self, lives: int, x: int, y: int) -> None:
        """Draw lives as hearts"""
        label = self.font_small.render("LIVES", True, (150, 150, 150))
        self.screen.blit(label, (x, y))

        heart_spacing = 28
        for i in range(3):
            heart_x = x + i * heart_spacing + 14
            heart_y = y + 32
            color = (255, 80, 80) if i < lives else (80, 80, 80)

            pygame.draw.circle(self.screen, color, (heart_x - 6, heart_y - 4), 8)
            pygame.draw.circle(self.screen, color, (heart_x + 6, heart_y - 4), 8)
            pygame.draw.polygon(self.screen, color, [
                (heart_x - 13, heart_y - 2),
                (heart_x + 13, heart_y - 2),
                (heart_x, heart_y + 12)
            ])

    def _draw_bugs_remaining(self, bugs_remaining: int, x: int, y: int) -> None:
        """Draw the number of bugs remaining in this wave"""
        text = self.font_small.render(f"Bugs: {bugs_remaining}", True, (200, 200, 200))
        text_rect = text.get_rect(centerx=x, top=y)
        self.screen.blit(text, text_rect)

    def _draw_tongue_indicator(self, tongue_ready: bool, x: int, y: int) -> None:
        """Draw tongue cooldown indicator"""
        if not tongue_ready:
            return

        color = (100, 255, 100)
        text = "TONGUE READY"
        indicator = self.font_small.render(text, True, color)
        indicator_rect = indicator.get_rect(centerx=x, centery=y)
        self.screen.blit(indicator, indicator_rect)

    def _draw_combo(self, combo: int) -> None:
        """Draw combo counter"""
        if combo < 3:
            color = (255, 255, 100)
            size = 36
        elif combo < 5:
            color = (255, 200, 50)
            size = 42
        elif combo < 10:
            color = (255, 100, 50)
            size = 48
        else:
            color = (255, 50, 50)
            size = 54

        font = pygame.font.Font(None, size)
        text = font.render(f"{combo}x COMBO!", True, color)
        text_rect = text.get_rect(centerx=self.screen_width // 2, top=80)

        glow = pygame.font.Font(None, size).render(f"{combo}x COMBO!", True, (255, 255, 255))
        glow.set_alpha(50)
        self.screen.blit(glow, (text_rect.x - 2, text_rect.y - 2))
        self.screen.blit(glow, (text_rect.x + 2, text_rect.y + 2))
        self.screen.blit(text, text_rect)

    def draw_points_popup(self, points: int, x: int, y: int, age: float) -> bool:
        """Draw floating points popup. Returns False when complete."""
        if age > 1.0:
            return False

        alpha = int(255 * (1 - age))
        offset_y = int(age * 50)

        font = pygame.font.Font(None, 32)
        text = font.render(f"+{points}", True, (255, 255, 100))
        text.set_alpha(alpha)
        text_rect = text.get_rect(centerx=x, centery=y - offset_y)
        self.screen.blit(text, text_rect)

        return True
