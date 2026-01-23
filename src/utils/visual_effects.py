"""
Visual effects utility for retro arcade aesthetics
"""

# Third-party imports
import pygame

# Local application imports
from utils.constants import SCREEN_HEIGHT, SCREEN_WIDTH


class VisualEffects:
    """Handles visual post-processing effects like CRT scanlines"""

    def __init__(self):
        self._crt_surface = None
        self._scanline_interval = 4  # Draw line every N pixels
        self._vignette_surface = None

    def _create_crt_surface(self):
        """Create the scanline overlay surface"""
        surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        # Darken alternating lines
        for y in range(0, SCREEN_HEIGHT, self._scanline_interval):
            pygame.draw.line(surface, (0, 0, 0, 50), (0, y), (SCREEN_WIDTH, y), 2)
            
        return surface

    def _create_vignette_surface(self):
        """Create the vignette overlay surface"""
        surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        # Create a radial gradient manually since pygame doesn't support it natively
        # This is expensive so we cache it
        center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        max_dist = (center_x**2 + center_y**2) ** 0.5
        
        # Simplified vignette: just dark corners
        # We'll use a large radial texture instead of per-pixel
        # Or just simulate it with 4 corner gradients for performance
        
        # Let's use a simpler approach: a big transparent circle in the middle
        # and black edges
        
        # Create a black surface
        surface.fill((0, 0, 0, 80))
        
        # Cut out a hole in the middle (using blend modes)
        # Since we can't easily subtract alpha in pygame 2 without complex blit flags
        # We will approximate vignette with just border gradients
        
        return surface

    def draw_crt_effect(self, surface: pygame.Surface):
        """Draw CRT scanlines and vignette on the target surface"""
        if self._crt_surface is None:
            self._crt_surface = self._create_crt_surface()
            
        surface.blit(self._crt_surface, (0, 0))
        
        # Add subtle green tint for 'matrix' feel? Optional.
        # For now just scanlines is a good start.

