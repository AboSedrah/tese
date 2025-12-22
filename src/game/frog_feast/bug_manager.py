"""
Bug Manager for Frog Feast.
Handles spawning bugs in Galaga-style formations with increasing difficulty.
"""

# Standard library imports
import math
import random
from typing import List, Optional, Tuple

# Third-party imports
import pygame

from .bug import Bug, BugState, BugType


class BugManager:
    """Manages bug spawning, formations, and wave progression"""

    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height

        self.bugs: List[Bug] = []

        self.current_wave = 1
        self.wave_bugs_spawned = 0
        self.wave_bugs_total = 0
        self.wave_complete = False
        self.wave_transition_timer = 0
        self.wave_transition_duration = 2.0

        self.spawn_timer = 0
        self.spawn_interval = 0.15
        self.spawn_queue: List[Tuple[BugType, float, float]] = []

        self.formation_top = 80
        self.formation_rows = 4
        self.formation_cols = 10
        self.formation_spacing_x = 70
        self.formation_spacing_y = 50

        self.wave_offset = 0
        self.wave_direction = 1
        self.wave_speed = 30
        self.wave_amplitude = 50

        self.base_dive_multiplier = 1.0

        self.total_bugs_killed = 0
        self.current_combo = 0
        self.combo_timer = 0
        self.max_combo_time = 2.0

    def start_wave(self, wave_number: int) -> None:
        """Start a new wave of bugs"""
        self.current_wave = wave_number
        self.wave_bugs_spawned = 0
        self.wave_complete = False
        self.spawn_queue.clear()

        self._generate_wave_composition(wave_number)

        self.wave_bugs_total = len(self.spawn_queue)

        self.base_dive_multiplier = 1.0 + (wave_number - 1) * 0.08
        self.wave_speed = 30 + wave_number * 2

    def _generate_wave_composition(self, wave_number: int) -> None:
        """Generate the bug types and positions for a wave"""
        formation_center_x = self.screen_width // 2
        formation_start_x = formation_center_x - (self.formation_cols - 1) * self.formation_spacing_x // 2

        available_types = [BugType.FLY]
        if wave_number >= 2:
            available_types.append(BugType.MOSQUITO)
        if wave_number >= 3:
            available_types.append(BugType.BEETLE)
        if wave_number >= 4:
            available_types.append(BugType.WASP)

        add_boss = wave_number % 5 == 0 and wave_number > 0

        rows = min(self.formation_rows, 2 + wave_number // 2)
        cols = min(self.formation_cols, 6 + wave_number // 3)

        for row in range(rows):
            for col in range(cols):
                if random.random() < 0.1:
                    continue

                x = formation_start_x + col * self.formation_spacing_x
                y = self.formation_top + row * self.formation_spacing_y

                if row == 0:
                    weights = self._get_row_weights(available_types, "front")
                elif row == rows - 1:
                    weights = self._get_row_weights(available_types, "back")
                else:
                    weights = self._get_row_weights(available_types, "middle")

                bug_type = random.choices(available_types, weights=weights)[0]
                self.spawn_queue.append((bug_type, x, y))

        if add_boss:
            boss_x = formation_center_x
            boss_y = self.formation_top - 30
            self.spawn_queue.insert(0, (BugType.SPIDER, boss_x, boss_y))

        random.shuffle(self.spawn_queue)

    def _get_row_weights(self, available_types: List[BugType], row_type: str) -> List[float]:
        """Get spawn weights for bug types based on row position"""
        weights = []
        for bug_type in available_types:
            if row_type == "front":
                if bug_type == BugType.FLY:
                    weights.append(5.0)
                elif bug_type == BugType.MOSQUITO:
                    weights.append(2.0)
                else:
                    weights.append(0.5)
            elif row_type == "back":
                if bug_type == BugType.FLY:
                    weights.append(1.0)
                elif bug_type == BugType.MOSQUITO:
                    weights.append(2.0)
                elif bug_type == BugType.BEETLE:
                    weights.append(3.0)
                elif bug_type == BugType.WASP:
                    weights.append(2.0)
                else:
                    weights.append(1.0)
            else:  # middle
                weights.append(1.0)

        return weights

    def update(self, dt: float, player_x: float) -> int:
        """
        Update all bugs and spawning.

        Returns points earned this frame.
        """
        points = 0

        self.wave_offset += self.wave_direction * self.wave_speed * dt
        if abs(self.wave_offset) > self.wave_amplitude:
            self.wave_direction *= -1

        if self.spawn_queue:
            self.spawn_timer += dt
            if self.spawn_timer >= self.spawn_interval:
                self.spawn_timer = 0
                bug_type, x, y = self.spawn_queue.pop(0)
                self._spawn_bug(bug_type, x, y)

        alive_bugs = []
        for bug in self.bugs:
            bug.update(dt, player_x, self.wave_offset)

            if bug.alive:
                alive_bugs.append(bug)

        self.bugs = alive_bugs

        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.current_combo = 0

        if not self.wave_complete and not self.spawn_queue and len(self.bugs) == 0:
            self.wave_complete = True
            self.wave_transition_timer = self.wave_transition_duration

        if self.wave_complete:
            self.wave_transition_timer -= dt
            if self.wave_transition_timer <= 0:
                self.start_wave(self.current_wave + 1)

        return points

    def _spawn_bug(self, bug_type: BugType, formation_x: float, formation_y: float) -> None:
        """Spawn a single bug"""
        bug = Bug(bug_type, formation_x, formation_y, self.screen_width, self.screen_height)
        bug.dive_chance *= self.base_dive_multiplier

        # Scale spider boss health based on wave (1x at wave 5, 2x at wave 10, etc.)
        if bug_type == BugType.SPIDER:
            health_multiplier = self.current_wave // 5
            bug.scale_health(health_multiplier)

        self.bugs.append(bug)
        self.wave_bugs_spawned += 1

    def check_tongue_collision(self, tongue_hitbox: pygame.Rect) -> Optional[Tuple[Bug, int]]:
        """
        Check if tongue hits any bug.

        Returns (bug, points) if hit, None otherwise.
        """
        if tongue_hitbox is None:
            return None

        for bug in self.bugs:
            if not bug.alive or bug.state == BugState.CAUGHT:
                continue

            bug_hitbox = bug.get_hitbox()
            if tongue_hitbox.colliderect(bug_hitbox):
                killed = bug.take_damage(1)
                if killed:
                    bug.catch()
                    self.total_bugs_killed += 1
                    self.current_combo += 1
                    self.combo_timer = self.max_combo_time

                    combo_bonus = min(self.current_combo - 1, 10) * 10
                    points = bug.points + combo_bonus

                    return (bug, points)
                else:
                    self.combo_timer = self.max_combo_time
                    return (bug, 10)

        return None

    def check_player_collision(self, player_hitbox: pygame.Rect) -> bool:
        """Check if any diving bug or spider web hits the player"""
        for bug in self.bugs:
            if not bug.alive:
                continue

            if bug.state == BugState.DIVING:
                if player_hitbox.colliderect(bug.get_hitbox()):
                    bug.alive = False
                    bug.state = BugState.DEAD
                    return True

            if bug.bug_type == BugType.SPIDER and bug.state == BugState.WEB_ATTACK:
                web_hitbox = bug.get_web_hitbox()
                if web_hitbox and player_hitbox.colliderect(web_hitbox):
                    bug.web_hits_player()
                    return True

        return False

    def get_active_bug_count(self) -> int:
        """Get number of active bugs"""
        return len(self.bugs)

    def get_diving_bug_count(self) -> int:
        """Get number of bugs currently diving"""
        return sum(1 for bug in self.bugs if bug.state == BugState.DIVING)

    def draw(self, screen: pygame.Surface) -> None:
        """Draw all bugs"""
        for bug in self.bugs:
            bug.draw(screen)

    def reset(self) -> None:
        """Reset the bug manager"""
        self.bugs.clear()
        self.spawn_queue.clear()
        self.current_wave = 0
        self.wave_bugs_spawned = 0
        self.wave_complete = True
        self.wave_transition_timer = 0.5  # Brief pause before wave 1
        self.total_bugs_killed = 0
        self.current_combo = 0
        self.combo_timer = 0
        self.wave_offset = 0
        self.wave_direction = 1
        self.base_dive_multiplier = 1.0
