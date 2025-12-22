"""
Point tracker for detecting index finger position.
Used to control horizontal movement in Bug Blitz.
"""

import time
from collections import deque
from typing import Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

from .frame_preprocessor import FramePreprocessor


class PointTracker:
    """Tracks index finger position for controlling the frog in Bug Blitz"""

    def __init__(self, frame_width: int = 640, frame_height: int = 480):
        self.frame_width = frame_width
        self.frame_height = frame_height

        # Frame preprocessing for dark rooms
        self.preprocessor = FramePreprocessor()
        self.enable_preprocessing = True

        # MediaPipe setup - low confidence for better tracking
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=0.3,
            min_tracking_confidence=0.3,
            max_num_hands=1,
            model_complexity=0
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        # Problem zone: bottom 30% of frame
        self.problem_zone_y = frame_height * 0.70

        self.index_tip_pos: Optional[Tuple[int, int]] = None
        self.normalized_x: float = 0.5
        self.hand_detected: bool = False
        self.in_problem_zone: bool = False
        self.using_fallback: bool = False

        self.smoothing_factor = 0.4
        self.smoothed_x: float = 0.5

        self.position_history: deque = deque(maxlen=10)
        self.last_detection_time: float = 0
        self.prediction_timeout: float = 0.25
        self.problem_zone_prediction_timeout: float = 0.4

        self.velocity_x: float = 0.0
        self.last_raw_x: float = 0.5

        self.was_in_problem_zone: bool = False
        self.problem_zone_exit_time: float = 0

        self.preprocessing_ms: float = 0
        self.detection_ms: float = 0

    def process_frame(self, frame: np.ndarray, show_preprocessing: bool = False) -> Tuple[np.ndarray, np.ndarray, Optional[object]]:
        """
        Process frame for hand detection.

        Args:
            frame: Input camera frame
            show_preprocessing: If True, display frame shows preprocessing effect (for debug)

        Returns:
            (display_frame, processed_frame, results)
        """
        start_time = time.time()

        # Always use original frame for display unless debug mode
        display_frame = frame.copy()

        if self.enable_preprocessing:
            processed_frame = self.preprocessor.preprocess_frame(frame)
            if show_preprocessing:
                display_frame = processed_frame.copy()
        else:
            processed_frame = frame

        self.preprocessing_ms = (time.time() - start_time) * 1000

        detection_start = time.time()
        image = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = self.hands.process(image)
        image.flags.writeable = True
        self.detection_ms = (time.time() - detection_start) * 1000

        return display_frame, processed_frame, results

    def _get_best_x_position(self, hand_landmarks, frame_height: int) -> Tuple[float, int, bool]:
        """Get the best X position from available landmarks with fallback."""
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_y = int(index_tip.y * frame_height)

        in_problem = index_y > self.problem_zone_y

        if not in_problem:
            return index_tip.x, index_y, False

        # In problem zone: blend between fingertip and MCP for stability
        index_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_MCP]

        problem_depth = (index_y - self.problem_zone_y) / (frame_height - self.problem_zone_y)
        problem_depth = max(0.0, min(1.0, problem_depth))

        blended_x = index_tip.x * (1 - problem_depth * 0.7) + index_mcp.x * (problem_depth * 0.7)

        return blended_x, index_y, True

    def detect_point(
        self, hand_landmarks, frame_width: int, frame_height: int
    ) -> Tuple[bool, Optional[Tuple[int, int]], float]:
        """
        Detect pointing gesture and return index finger position.

        Returns:
            (hand_detected, index_tip_coords, normalized_x)
        """
        current_time = time.time()

        if hand_landmarks is None:
            self.hand_detected = False
            self.index_tip_pos = None

            if self.was_in_problem_zone or self.in_problem_zone:
                timeout = self.problem_zone_prediction_timeout
            else:
                timeout = self.prediction_timeout

            time_since_detection = current_time - self.last_detection_time
            if time_since_detection < timeout and len(self.position_history) >= 2:
                predicted_x = self.smoothed_x + self.velocity_x * time_since_detection
                predicted_x = max(0.0, min(1.0, predicted_x))
                self.smoothed_x = predicted_x
                return False, None, self.smoothed_x

            return False, None, self.smoothed_x

        raw_x, index_y, self.using_fallback = self._get_best_x_position(
            hand_landmarks, frame_height
        )

        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_x = int(index_tip.x * frame_width)
        self.index_tip_pos = (index_x, index_y)

        self.in_problem_zone = index_y > self.problem_zone_y

        if self.in_problem_zone:
            self.was_in_problem_zone = True
            self.problem_zone_exit_time = current_time
        elif current_time - self.problem_zone_exit_time > 0.5:
            self.was_in_problem_zone = False

        self.normalized_x = raw_x

        if self.last_detection_time > 0:
            dt = current_time - self.last_detection_time
            if dt > 0 and dt < 0.15:
                new_velocity = (raw_x - self.last_raw_x) / dt
                self.velocity_x = self.velocity_x * 0.5 + new_velocity * 0.5

        self.last_raw_x = raw_x
        self.last_detection_time = current_time

        self.position_history.append((current_time, raw_x))

        speed = abs(self.velocity_x)
        if speed > 3.0:
            effective_smoothing = 0.7
        elif speed > 1.5:
            effective_smoothing = 0.6
        elif self.in_problem_zone:
            effective_smoothing = 0.55
        else:
            effective_smoothing = self.smoothing_factor

        self.smoothed_x = (
            effective_smoothing * self.normalized_x +
            (1 - effective_smoothing) * self.smoothed_x
        )

        self.hand_detected = True
        return True, self.index_tip_pos, self.smoothed_x

    def draw_hand_landmarks(self, image: np.ndarray, hand_landmarks, draw_crosshair: bool = True) -> np.ndarray:
        """Draw hand landmarks on the image with crosshair on index finger."""
        if hand_landmarks is None:
            return image

        h, w = image.shape[:2]

        self.mp_drawing.draw_landmarks(
            image,
            hand_landmarks,
            self.mp_hands.HAND_CONNECTIONS,
            self.mp_drawing_styles.get_default_hand_landmarks_style(),
            self.mp_drawing_styles.get_default_hand_connections_style()
        )

        if draw_crosshair:
            index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            index_x = int(index_tip.x * w)
            index_y = int(index_tip.y * h)

            color = (0, 255, 0)
            cv2.circle(image, (index_x, index_y), 15, color, 2)
            cv2.circle(image, (index_x, index_y), 4, color, -1)
            cv2.line(image, (index_x - 22, index_y), (index_x + 22, index_y), color, 2)
            cv2.line(image, (index_x, index_y - 22), (index_x, index_y + 22), color, 2)

        return image

    def draw_debug_overlay(self, image: np.ndarray, hand_landmarks, show_stats: bool = True) -> np.ndarray:
        """Draw debug information on the image."""
        h, w, _ = image.shape

        problem_zone_top = int(h * 0.70)
        overlay = image.copy()
        cv2.rectangle(overlay, (0, problem_zone_top), (w, h), (0, 100, 255), -1)
        cv2.addWeighted(overlay, 0.2, image, 0.8, 0, image)
        cv2.line(image, (0, problem_zone_top), (w, problem_zone_top), (0, 100, 255), 2)
        cv2.putText(image, "PROBLEM ZONE", (10, problem_zone_top + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 255), 1)

        if hand_landmarks:
            self.draw_hand_landmarks(image, hand_landmarks)

            index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            index_x = int(index_tip.x * w)
            index_y = int(index_tip.y * h)

            color = (0, 100, 255) if self.in_problem_zone else (0, 255, 0)

            cv2.circle(image, (index_x, index_y), 15, color, 3)
            cv2.circle(image, (index_x, index_y), 5, color, -1)
            cv2.line(image, (index_x - 25, index_y), (index_x + 25, index_y), color, 2)
            cv2.line(image, (index_x, index_y - 25), (index_x, index_y + 25), color, 2)

        if show_stats:
            debug_text = [
                f"Hand Detected: {'YES' if self.hand_detected else 'NO'}",
                f"Preprocessing: {'ON' if self.enable_preprocessing else 'OFF'}",
                f"Problem Zone: {'YES' if self.in_problem_zone else 'NO'}",
                f"Fallback: {'YES' if self.using_fallback else 'NO'}",
                f"Smoothed X: {self.smoothed_x:.3f}",
                f"Preprocess: {self.preprocessing_ms:.1f}ms",
                f"Detection: {self.detection_ms:.1f}ms",
            ]

            y_offset = 30
            for i, text in enumerate(debug_text):
                if "Preprocessing: ON" in text:
                    color = (0, 255, 255)
                elif "Problem Zone: YES" in text or "Fallback: YES" in text:
                    color = (0, 100, 255)
                elif self.hand_detected:
                    color = (0, 255, 0)
                else:
                    color = (0, 0, 255)
                cv2.putText(image, text, (10, y_offset + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        return image

    def get_stats(self) -> dict:
        """Get performance stats for debug display."""
        return {
            "preprocessing_ms": self.preprocessing_ms,
            "detection_ms": self.detection_ms,
            "hand_detected": self.hand_detected,
            "in_problem_zone": self.in_problem_zone,
            "using_fallback": self.using_fallback,
            "smoothed_x": self.smoothed_x,
        }
