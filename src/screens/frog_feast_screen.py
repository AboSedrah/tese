"""
Frog Feast game screen.
A Galaga-style game where a frog catches bugs with its tongue.
"""

# Standard library imports
import random
import time
from typing import List, Optional, Tuple

# Third-party imports
import cv2
import pygame

# Local application imports
from game.cv.point_detection import PointTracker
from game.frog_feast.bug_manager import BugManager
from game.frog_feast.frog import Frog
from game.frog_feast.renderer import FrogFeastRenderer
from game.frog_feast.tongue import Tongue, TongueState
from game.frog_feast.ui_manager import FrogFeastUI
from screens.base_screen import BaseScreen
from utils.camera_manager import CameraManager
from utils.constants import CAMERA_HEIGHT, CAMERA_WIDTH, CAMERA_X, CAMERA_Y, GAME_STATE_MENU, SCREEN_HEIGHT, SCREEN_WIDTH
from utils.sound_manager import get_sound_manager


class PointsPopup:
    """Floating points popup"""

    def __init__(self, x: int, y: int, points: int):
        self.x = x
        self.y = y
        self.points = points
        self.start_time = time.time()

    def get_age(self) -> float:
        return time.time() - self.start_time


class FrogFeastScreen(BaseScreen):
    """Frog Feast gameplay screen"""

    def __init__(self, screen: pygame.Surface, camera_manager: CameraManager):
        super().__init__(screen, camera_manager)

        # Game components
        self.frog = Frog(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.tongue = Tongue(SCREEN_HEIGHT)
        self.bug_manager = BugManager(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.renderer = FrogFeastRenderer(screen)
        self.ui_manager = FrogFeastUI(screen)

        # Point tracking (uses our custom point detection instead of finger gun)
        self.point_tracker = PointTracker(640, 480)
        self.normalized_x = 0.5

        # Game state
        self.score = 0
        self.lives = 3
        self.game_over = False
        self.game_over_timer = 0
        self.game_over_delay = 5.0
        self.paused = False

        # Wave state
        self.show_wave_announcement = False
        self.wave_announcement_timer = 0
        self.wave_announcement_duration = 2.5
        self.health_restored_this_wave = False  # Track if health was restored
        self.announced_wave_number = 0  # The wave number to display in announcement

        # Visual effects
        self.points_popups: List[PointsPopup] = []
        self.screen_shake_time = 0
        self.screen_shake_intensity = 0

        # Debug mode
        self.debug_mode = False

        # Debug console
        self.console_active = False
        self.console_input = ""
        self.console_message = ""
        self.console_message_time = 0

        # Performance tracking
        self.fps_counter = 0
        self.fps_timer = 0
        self.current_fps = 0

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Handle pygame events"""
        if event.type == pygame.KEYDOWN:
            # Handle console input when active
            if self.console_active:
                if event.key == pygame.K_RETURN:
                    self._execute_console_command()
                    self.console_input = ""
                elif event.key == pygame.K_ESCAPE:
                    self.console_active = False
                    self.console_input = ""
                elif event.key == pygame.K_BACKSPACE:
                    self.console_input = self.console_input[:-1]
                else:
                    if event.unicode and len(self.console_input) < 30:
                        self.console_input += event.unicode
                return None

            # Normal key handling
            if event.key == pygame.K_ESCAPE:
                return GAME_STATE_MENU
            elif event.key == pygame.K_p or event.key == pygame.K_SPACE:
                if not self.game_over:
                    self.paused = not self.paused
            elif event.key == pygame.K_r:
                if self.game_over:
                    self.reset_game()
            elif event.key == pygame.K_d:
                self.debug_mode = not self.debug_mode
            elif event.key == pygame.K_SLASH and self.paused:
                self.console_active = True
                self.console_input = "/"

        return None

    def _execute_console_command(self) -> None:
        """Execute debug console command"""
        command = self.console_input.strip().lower()

        if command.startswith("/wave "):
            try:
                wave_num = int(command.split()[1])
                if wave_num > 0:
                    self._jump_to_wave(wave_num)
                    self.console_message = f"Jumped to Wave {wave_num}"
                else:
                    self.console_message = "Wave number must be positive"
            except Exception:
                self.console_message = "Invalid wave number"

        elif command == "/heal":
            self.lives = 3
            self.console_message = "Lives restored to 3"

        elif command == "/kill":
            killed = len(self.bug_manager.bugs)
            self.bug_manager.bugs.clear()
            self.bug_manager.spawn_queue.clear()
            self.console_message = f"Killed {killed} bugs"

        elif command.startswith("/lives "):
            try:
                lives_num = int(command.split()[1])
                self.lives = max(1, lives_num)
                self.console_message = f"Lives set to {self.lives}"
            except Exception:
                self.console_message = "Invalid lives number"

        elif command.startswith("/score "):
            try:
                score_val = int(command.split()[1])
                self.score = max(0, score_val)
                self.console_message = f"Score set to {self.score}"
            except Exception:
                self.console_message = "Invalid score value"

        else:
            self.console_message = "Commands: /wave #, /heal, /kill, /lives #, /score #"

        self.console_message_time = time.time()

    def _jump_to_wave(self, wave_num: int) -> None:
        """Jump directly to a specific wave"""
        self.bug_manager.bugs.clear()
        self.bug_manager.spawn_queue.clear()
        self.bug_manager.current_wave = wave_num - 1
        self.bug_manager.wave_complete = True
        self.bug_manager.wave_transition_timer = 0.1
        self.game_over = False
        self.show_wave_announcement = False

    def update(self, dt: float, current_time: int) -> Optional[str]:
        """Update game state"""
        self._process_point_tracking()

        if self.paused:
            self.screen_shake_time = 0
            return None

        if self.game_over:
            self.screen_shake_time = 0
            self.game_over_timer += dt
            if self.game_over_timer >= self.game_over_delay:
                self.reset_game()
            return None

        self.frog.update(dt, self.normalized_x)

        tongue_origin = self.frog.get_tongue_origin()
        self.tongue.update(dt, tongue_origin[0], tongue_origin[1])

        if self.tongue.can_fire():
            self.tongue.fire()
            self.sound_manager.play("shoot")

        self.frog.set_mouth_open(self.tongue.is_active())

        tongue_hitbox = self.tongue.get_hitbox()
        if tongue_hitbox:
            hit_result = self.bug_manager.check_tongue_collision(tongue_hitbox)
            if hit_result:
                bug, points = hit_result
                self.score += points
                self.tongue.hit_this_cycle = True

                if self.tongue.state == TongueState.EXTENDING:
                    self.tongue.register_hit(bug, int(bug.y))

                self.points_popups.append(PointsPopup(int(bug.x), int(bug.y), points))
                self.sound_manager.play("hit")

        frog_hitbox = self.frog.get_hitbox()
        if self.bug_manager.check_player_collision(frog_hitbox):
            self.lives -= 1
            self._trigger_screen_shake(0.3, 10)
            self.sound_manager.play("hit")

            if self.lives <= 0:
                self.game_over = True

        self.bug_manager.update(dt, self.frog.x)
        self.renderer.update(dt)

        if self.bug_manager.wave_complete and not self.show_wave_announcement:
            completed_wave = self.bug_manager.current_wave
            self.announced_wave_number = completed_wave + 1  # Show next wave number

            # Check if we should restore health (every 5 waves completed)
            if completed_wave > 0 and completed_wave % 5 == 0:
                self.lives = 3
                self.health_restored_this_wave = True
            else:
                self.health_restored_this_wave = False

            self.show_wave_announcement = True
            self.wave_announcement_timer = self.wave_announcement_duration

        if self.show_wave_announcement:
            self.wave_announcement_timer -= dt
            if self.wave_announcement_timer <= 0:
                self.show_wave_announcement = False
                self.health_restored_this_wave = False

        # Update points popups
        self.points_popups = [p for p in self.points_popups if p.get_age() < 1.0]

        # Update screen shake
        if self.screen_shake_time > 0:
            self.screen_shake_time -= dt

        # Update FPS counter
        self.fps_counter += 1
        self.fps_timer += dt
        if self.fps_timer >= 1.0:
            self.current_fps = int(self.fps_counter / self.fps_timer)
            self.fps_counter = 0
            self.fps_timer = 0

        return None

    def _process_point_tracking(self) -> None:
        """Process camera frame for point detection"""
        ret, frame = self.camera_manager.read_frame()
        if not ret or frame is None:
            return

        # Frame is already flipped by camera_manager.read_frame()
        h, w = frame.shape[:2]

        display_frame, processed_frame, results = self.point_tracker.process_frame(frame, show_preprocessing=self.debug_mode)

        hand_landmarks = None
        if results and results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]

        hand_detected, index_pos, normalized_x = self.point_tracker.detect_point(hand_landmarks, w, h)

        if hand_detected:
            self.normalized_x = normalized_x

        self._last_frame = display_frame
        self._last_hand_landmarks = hand_landmarks

    def _trigger_screen_shake(self, duration: float, intensity: int) -> None:
        """Trigger screen shake effect"""
        self.screen_shake_time = duration
        self.screen_shake_intensity = intensity

    def reset_game(self) -> None:
        """Reset the game to initial state"""
        self.score = 0
        self.lives = 3
        self.game_over = False
        self.game_over_timer = 0
        self.paused = False
        self.points_popups.clear()
        self.screen_shake_time = 0

        # Reset components
        self.frog = Frog(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.tongue = Tongue(SCREEN_HEIGHT)
        self.bug_manager.reset()

        # Start wave 1
        self.bug_manager.start_wave(1)
        self.announced_wave_number = 1
        self.health_restored_this_wave = False
        self.show_wave_announcement = True
        self.wave_announcement_timer = self.wave_announcement_duration

    def draw(self) -> None:
        """Draw the game screen"""
        # Calculate screen shake offset
        shake_x, shake_y = 0, 0
        if self.screen_shake_time > 0:
            shake_x = random.randint(-self.screen_shake_intensity, self.screen_shake_intensity)
            shake_y = random.randint(-self.screen_shake_intensity, self.screen_shake_intensity)

        # Create drawing surface if shaking
        if shake_x != 0 or shake_y != 0:
            draw_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        else:
            draw_surface = self.screen

        # Draw background
        self.renderer.draw_background()

        # Draw bugs
        self.bug_manager.draw(draw_surface)

        # Draw frog first, then tongue on top (so tongue comes from mouth)
        self.frog.draw(draw_surface)
        self.tongue.draw(draw_surface)

        if self.debug_mode:
            self._draw_hitboxes(draw_surface)

        # Draw points popups
        for popup in self.points_popups:
            self.ui_manager.draw_points_popup(popup.points, popup.x, popup.y, popup.get_age())

        # Draw HUD
        self.ui_manager.draw_hud(
            score=self.score,
            lives=self.lives,
            wave=self.bug_manager.current_wave,
            bugs_remaining=self.bug_manager.get_active_bug_count(),
            combo=self.bug_manager.current_combo,
            tongue_ready=self.tongue.can_fire(),
        )

        # Draw wave announcement
        if self.show_wave_announcement:
            self.renderer.draw_wave_announcement(self.announced_wave_number, self.health_restored_this_wave)

        # Draw pause screen
        if self.paused:
            self.renderer.draw_pause_screen(
                self.console_active,
                self.console_input,
                self.console_message,
                self.console_message_time,
            )

        # Draw game over
        if self.game_over:
            time_remaining = max(0, self.game_over_delay - self.game_over_timer)
            self.renderer.draw_game_over(
                self.score, self.bug_manager.current_wave, self.bug_manager.total_bugs_killed, time_remaining
            )

        # Apply screen shake
        if shake_x != 0 or shake_y != 0:
            self.screen.fill((0, 0, 0))
            self.screen.blit(draw_surface, (shake_x, shake_y))

        # Draw camera feed with hand tracking
        self._draw_camera_feed()

        # Draw debug overlay if enabled
        if self.debug_mode:
            self._draw_debug_info()

    def _draw_camera_feed(self) -> None:
        """Draw the camera feed with hand tracking overlay"""
        if not hasattr(self, "_last_frame") or self._last_frame is None:
            return

        frame = self._last_frame

        # Draw hand landmarks if detected
        if hasattr(self, "_last_hand_landmarks") and self._last_hand_landmarks:
            frame = self.point_tracker.draw_hand_landmarks(frame, self._last_hand_landmarks)

        # Convert to pygame surface
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_surface = pygame.surfarray.make_surface(frame_rgb.swapaxes(0, 1))

        # Scale to camera display size
        frame_surface = pygame.transform.scale(frame_surface, (CAMERA_WIDTH, CAMERA_HEIGHT))

        # Draw border
        border_rect = pygame.Rect(CAMERA_X - 2, CAMERA_Y - 2, CAMERA_WIDTH + 4, CAMERA_HEIGHT + 4)
        pygame.draw.rect(self.screen, (100, 100, 100), border_rect, 2)

        # Draw camera feed
        self.screen.blit(frame_surface, (CAMERA_X, CAMERA_Y))

    def _draw_hitboxes(self, surface: pygame.Surface) -> None:
        """Draw hitboxes for debugging"""
        pink = (255, 105, 180)
        cyan = (0, 255, 255)

        for bug in self.bug_manager.bugs:
            if bug.alive:
                hitbox = bug.get_hitbox()
                pygame.draw.rect(surface, pink, hitbox, 2)

                web_hitbox = bug.get_web_hitbox()
                if web_hitbox:
                    pygame.draw.rect(surface, cyan, web_hitbox, 2)

        tongue_hitbox = self.tongue.get_hitbox()
        if tongue_hitbox:
            pygame.draw.rect(surface, pink, tongue_hitbox, 2)

        frog_hitbox = self.frog.get_hitbox()
        pygame.draw.rect(surface, pink, frog_hitbox, 2)

    def _draw_debug_info(self) -> None:
        """Draw debug information"""
        font = pygame.font.Font(None, 24)
        y = CAMERA_Y + CAMERA_HEIGHT + 20

        stats = self.point_tracker.get_stats()
        debug_lines = [
            f"FPS: {self.current_fps}",
            f"Hand: {'YES' if stats['hand_detected'] else 'NO'}",
            f"Preprocess: {stats['preprocessing_ms']:.1f}ms",
            f"Detection: {stats['detection_ms']:.1f}ms",
            f"Bugs: {self.bug_manager.get_active_bug_count()}",
            f"Diving: {self.bug_manager.get_diving_bug_count()}",
        ]

        for line in debug_lines:
            text = font.render(line, True, (200, 200, 200))
            self.screen.blit(text, (CAMERA_X, y))
            y += 20
