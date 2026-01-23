"""
Neon Racer: A vaporwave endless runner controlled by finger steering and eye blinks.
"""

# Standard library imports
import math
import random
import time
from typing import List, Optional, Tuple

# Third-party imports
import pygame
import cv2
import numpy as np

# Local application imports
from screens.base_screen import BaseScreen
from game.cv.blink_detection.blink_detector import BlinkDetector
from utils.visual_effects import VisualEffects
from utils.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    GAME_STATE_MENU,
    WHITE,
    BLACK,
    NEON_BLUE,
    NEON_PINK,
    NEON_GREEN,
    VAPORWAVE_CYAN,
    VAPORWAVE_PURPLE,
    UI_ACCENT
)
from utils.camera_manager import CameraManager


class NeonRacerScreen(BaseScreen):
    """
    Endless runner game mode.
    Controls:
    - Finger position (x-axis) -> Car steering
    - Eye blink -> Turbo boost (invincibility + speed)
    """

    def __init__(self, screen: pygame.Surface, camera_manager: CameraManager):
        super().__init__(screen, camera_manager)
        
        # Initialize blink detector
        self.blink_detector = BlinkDetector(calibration_time=1.0)
        self.visual_effects = VisualEffects()
        
        # Game State
        self.game_active = False
        self.game_over = False
        self.score = 0
        self.speed = 10.0
        self.base_speed = 10.0
        self.boost_active = False
        self.boost_timer = 0
        self.boost_duration = 2.0
        self.distance = 0.0
        
        # Player Car
        self.car_x = 0.0  # -1.0 to 1.0 (normalized lane position)
        self.car_width = 60
        self.car_height = 100
        self.car_color = VAPORWAVE_CYAN
        
        # Road params
        self.road_segments = []
        self.segment_length = 50
        self.road_width = SCREEN_WIDTH * 0.6
        self.horizon_y = SCREEN_HEIGHT * 0.4
        
        # Obstacles
        self.obstacles: List[dict] = []
        self.obstacle_spawn_timer = 0
        
        # Fonts
        self.font = pygame.font.Font(None, 48)
        self.title_font = pygame.font.Font(None, 72)
        
        # Blink feedback
        self.blink_feedback_timer = 0
        
        # Initialize road grid
        self._init_road()

    def _init_road(self):
        """Initialize road segments for scrolling grid effect"""
        self.road_segments = []
        # Create enough segments to fill view distance
        for z in range(50):
            self.road_segments.append({
                "z": z * self.segment_length,
                "color": VAPORWAVE_PURPLE if z % 2 == 0 else (60, 20, 80)
            })

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Handle input events"""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return GAME_STATE_MENU
            if event.key == pygame.K_r and self.game_over:
                self.reset_game()
                return None
            if event.key == pygame.K_SPACE and not self.game_active:
                self.game_active = True
                self.reset_game()

        # Allow menu return on click if game over
        if event.type == pygame.MOUSEBUTTONDOWN and self.game_over:
             return GAME_STATE_MENU
             
        return None

    def reset_game(self):
        """Reset game state"""
        self.game_over = False
        self.game_active = True
        self.score = 0
        self.distance = 0.0
        self.speed = self.base_speed
        self.obstacles.clear()
        self.car_x = 0.0
        self.boost_active = False
        self.boost_timer = 0
        self._init_road()

    def update(self, dt: float, current_time: int) -> Optional[str]:
        """Main update loop"""
        if not self.game_active or self.game_over:
            # Still process tracking for menu cursor/demo
            self._update_tracking()
            return None

        # 1. Update Tracking (Finger + Eye)
        self._update_tracking()
        
        # 2. Update Car Physics
        # Move car towards finger position smoothly
        if self.crosshair_pos:
            target_x_norm = (self.crosshair_pos[0] - SCREEN_WIDTH/2) / (self.road_width/2)
            # Clamp target
            target_x_norm = max(-1.2, min(1.2, target_x_norm))
            # Smooth interpolation
            self.car_x += (target_x_norm - self.car_x) * 5.0 * dt
        else:
            # Drift back to center if no tracking
            self.car_x += (0 - self.car_x) * 1.0 * dt

        # 3. Update Boost
        if self.boost_active:
            self.boost_timer -= dt
            self.speed = self.base_speed * 2.5
            self.distance += self.speed * dt * 2
            if self.boost_timer <= 0:
                self.boost_active = False
                self.speed = self.base_speed
        else:
            self.speed = min(30.0, self.base_speed + self.distance * 0.001) # Slowly increase speed
            self.distance += self.speed * dt
            
        self.score = int(self.distance)

        # 4. Update Road & Obstacles
        self._update_road(dt)
        self._update_obstacles(dt)
        
        # 5. Collision Detection (unless boosting)
        if not self.boost_active:
            if self._check_collision():
                self.game_over = True
                self.sound_manager.play("hit")

        # 6. Update blink feedback
        if self.blink_feedback_timer > 0:
            self.blink_feedback_timer -= dt

        return None

    def _update_tracking(self):
        """Update finger and eye tracking"""
        # Finger Tracking from BaseScreen
        self.process_finger_gun_tracking()
        
        # Eye Tracking
        ret, frame = self.camera_manager.read_frame()
        if ret and frame is not None:
            # We use the raw frame for blink detection
            blink_detected, blink_type = self.blink_detector.process_frame(frame)
            if blink_detected and self.game_active and not self.boost_active:
                self._activate_boost()

    def _activate_boost(self):
        """Trigger turbo boost"""
        self.boost_active = True
        self.boost_timer = self.boost_duration
        self.blink_feedback_timer = 1.0
        self.sound_manager.play("shoot") # Reuse shoot sound for boost

    def _update_road(self, dt: float):
        """Scroll road segments"""
        speed_z = self.speed * 50
        for segment in self.road_segments:
            segment["z"] -= speed_z * dt
            if segment["z"] < 0:
                segment["z"] += 50 * self.segment_length # Loop back to far distance

    def _update_obstacles(self, dt: float):
        """Spawn and move obstacles"""
        # Move existing
        speed_z = self.speed * 50
        for obs in self.obstacles:
            obs["z"] -= speed_z * dt
        
        # Remove passed
        self.obstacles = [o for o in self.obstacles if o["z"] > 0]
        
        # Spawn new
        self.obstacle_spawn_timer -= dt
        if self.obstacle_spawn_timer <= 0:
            # Spawn logic
            lane = random.choice([-0.8, -0.4, 0, 0.4, 0.8])
            self.obstacles.append({
                "x": lane,
                "z": 2000.0, # Start far away
                "type": random.choice(["block", "pillar"])
            })
            # Difficulty scales spawn rate
            spawn_delay = max(0.5, 2.0 - (self.speed / 50.0))
            self.obstacle_spawn_timer = spawn_delay

    def _check_collision(self) -> bool:
        """Simple distance-based collision"""
        # Car z is effectively 0 (camera plane) or slightly forward
        car_z_pos = 100.0 
        
        for obs in self.obstacles:
            # Check if obstacle is at same Z depth as car
            if abs(obs["z"] - car_z_pos) < 50:
                # Check X overlap
                # Car width in normalized coords is approx 0.3
                if abs(obs["x"] - self.car_x) < 0.3:
                    return True
        return False

    def draw(self):
        """Render frame"""
        self.screen.fill(BLACK)
        
        # 1. Draw Retro Sun (Background)
        self._draw_sun()
        
        # 2. Draw Grid/Road
        self._draw_road()
        
        # 3. Draw Obstacles
        self._draw_obstacles()
        
        # 4. Draw Player Car
        self._draw_car()
        
        # 5. UI Overlays
        self._draw_ui()
        
        # 6. Post-processing
        self.visual_effects.draw_crt_effect(self.screen)
        
        # 7. Camera Feed (Small Picture-in-Picture)
        self.draw_camera_with_tracking(
            SCREEN_WIDTH - 160 - 20, 
            20, 
            160, 
            120
        )

    def _project(self, x_norm, z) -> Tuple[int, int, float]:
        """Project 3D world coord to 2D screen coord. Returns (x, y, scale)"""
        # Simple perspective projection
        scale = 200.0 / (z + 0.1) 
        x_screen = int(SCREEN_WIDTH/2 + (x_norm * self.road_width/2) * scale)
        y_screen = int(self.horizon_y + 100 * scale) # 100 is camera height
        # Ensure y stays below horizon for floor
        y_screen = max(self.horizon_y, y_screen)
        return x_screen, y_screen, scale

    def _draw_sun(self):
        """Draw Vaporwave Sun"""
        center = (SCREEN_WIDTH // 2, int(self.horizon_y - 50))
        radius = 100
        
        # Draw gradients manually or just circles
        pygame.draw.circle(self.screen, (255, 100, 0), center, radius)
        pygame.draw.circle(self.screen, (255, 200, 0), center, radius - 20)
        
        # Draw slats (cutout lines)
        for i in range(5):
            y = center[1] + 20 + i * 15
            height = 5 + i
            rect = pygame.Rect(center[0] - radius, y, radius*2, height)
            pygame.draw.rect(self.screen, BLACK, rect)

    def _draw_road(self):
        """Draw Scrolling Grid"""
        # Draw floor
        pygame.draw.rect(self.screen, (20, 0, 40), (0, self.horizon_y, SCREEN_WIDTH, SCREEN_HEIGHT - self.horizon_y))
        
        # Draw vertical lines (perspective)
        for i in range(-5, 6): # -5 to 5 normalized lanes
            x_norm = i * 0.4
            # Project near and far points
            p1 = self._project(x_norm, 10)
            p2 = self._project(x_norm, 2000)
            
            color = NEON_PINK
            pygame.draw.line(self.screen, color, (p1[0], p1[1]), (p2[0], p2[1]), 2)
            
        # Draw horizontal scrolling lines
        sorted_segments = sorted(self.road_segments, key=lambda s: s["z"], reverse=True)
        for seg in sorted_segments:
            if seg["z"] < 10: continue
            
            p_left = self._project(-2.0, seg["z"])
            p_right = self._project(2.0, seg["z"])
            
            # Draw Horizontal line
            alpha = max(0, min(255, 255 - int(seg["z"] * 0.1))) # Fade with distance
            if alpha > 0:
                color = seg["color"]
                pygame.draw.line(self.screen, color, (p_left[0], p_left[1]), (p_right[0], p_right[1]), 2)

    def _draw_obstacles(self):
        """Draw obstacles with depth sorting"""
        # Sort by Z (far to near)
        sorted_obs = sorted(self.obstacles, key=lambda o: o["z"], reverse=True)
        
        for obs in sorted_obs:
            if obs["z"] < 10: continue
            
            x, y, scale = self._project(obs["x"], obs["z"])
            
            size = int(800 * scale)
            color = (255, 50, 50) # Red obstacles
            
            rect = pygame.Rect(x - size//2, y - size, size, size)
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, WHITE, rect, 2) # Outline

    def _draw_car(self):
        """Draw Player Car"""
        if self.game_over: return
        
        # Car is always fixed Z, but moves X
        car_screen_x = int(SCREEN_WIDTH/2 + (self.car_x * self.road_width/2) * 1.5) # 1.5 scale factor for near plane
        car_screen_y = SCREEN_HEIGHT - 100
        
        # Shake effect if boosting
        if self.boost_active:
             car_screen_x += random.randint(-5, 5)
        
        # Draw simple retro car shape
        # Body
        pygame.draw.rect(self.screen, self.car_color, (car_screen_x - 40, car_screen_y, 80, 40))
        # Top
        pygame.draw.rect(self.screen, (0, 0, 0), (car_screen_x - 30, car_screen_y - 20, 60, 20))
        # Lights
        pygame.draw.rect(self.screen, (255, 0, 0), (car_screen_x - 35, car_screen_y + 10, 10, 10))
        pygame.draw.rect(self.screen, (255, 0, 0), (car_screen_x + 25, car_screen_y + 10, 10, 10))

        # Boost flames
        if self.boost_active:
            pygame.draw.polygon(self.screen, (255, 255, 0), [
                (car_screen_x - 20, car_screen_y + 40),
                (car_screen_x, car_screen_y + 80 + random.randint(0, 20)),
                (car_screen_x + 20, car_screen_y + 40)
            ])

    def _draw_ui(self):
        """Draw HUD"""
        # Score
        score_text = self.font.render(f"DIST: {self.score}m", True, NEON_GREEN)
        self.screen.blit(score_text, (20, 20))
        
        # Speed
        speed_text = self.font.render(f"SPD: {int(self.speed)} km/h", True, NEON_BLUE)
        self.screen.blit(speed_text, (20, 70))
        
        # Blink Feedback
        if self.blink_feedback_timer > 0:
            boost_text = self.title_font.render("TURBO BOOST!", True, (255, 255, 0))
            text_rect = boost_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 100))
            self.screen.blit(boost_text, text_rect)
            
        # Start Screen / Game Over
        if not self.game_active:
            self._draw_overlay("NEON RACER", "Review camera instructions then SPACE to start")
            # Instructions
            inst_text = self.font.render("Finger: Steer  |  Blink: Boost", True, WHITE)
            inst_rect = inst_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 100))
            self.screen.blit(inst_text, inst_rect)
            
        elif self.game_over:
             self._draw_overlay("CRASHED!", "Press R to Retry")

    def _draw_overlay(self, title: str, subtitle: str):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        title_surf = self.title_font.render(title, True, NEON_PINK)
        title_rect = title_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        self.screen.blit(title_surf, title_rect)
        
        sub_surf = self.font.render(subtitle, True, WHITE)
        sub_rect = sub_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 20))
        self.screen.blit(sub_surf, sub_rect)
