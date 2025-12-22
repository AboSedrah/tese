"""
Test script for detecting pointing gesture using MediaPipe Hands.
Tracks the index finger tip position for controlling the frog in Frog Feast.
"""

import time
from collections import deque
from typing import Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np


class FramePreprocessor:
    """Handles frame preprocessing for better hand detection in various lighting conditions"""

    def __init__(self):
        # CLAHE for adaptive histogram equalization
        self.clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        # Cache for gamma tables
        self.gamma_table_cache = {}

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Apply preprocessing to improve hand detection in dark/varied lighting"""
        processed = frame.copy()

        lab = cv2.cvtColor(processed, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)

        l_channel = self.clahe.apply(l_channel)

        enhanced_lab = cv2.merge([l_channel, a_channel, b_channel])
        processed = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

        processed = cv2.bilateralFilter(processed, 5, 50, 50)

        processed = self._apply_adaptive_gamma(processed)

        return processed

    def _apply_adaptive_gamma(self, image: np.ndarray) -> np.ndarray:
        """Apply gamma correction based on image brightness"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        mean_brightness = np.mean(gray)

        if mean_brightness < 80:
            gamma = 1.8
        elif mean_brightness < 100:
            gamma = 1.5
        elif mean_brightness > 170:
            gamma = 0.6
        elif mean_brightness > 150:
            gamma = 0.8
        else:
            gamma = 1.0

        gamma_key = round(gamma, 1)
        if gamma_key not in self.gamma_table_cache:
            inv_gamma = 1.0 / gamma
            self.gamma_table_cache[gamma_key] = np.array(
                [((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]
            ).astype("uint8")

        return cv2.LUT(image, self.gamma_table_cache[gamma_key])


class PointDetector:
    """Detects pointing gesture and tracks index finger position"""

    def __init__(self, frame_width: int = 640, frame_height: int = 480):
        self.frame_width = frame_width
        self.frame_height = frame_height

        self.preprocessor = FramePreprocessor()
        self.enable_preprocessing = True

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=0.3,
            min_tracking_confidence=0.3,
            max_num_hands=1,
            model_complexity=0
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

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

    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Optional[object]]:
        """Process frame for hand detection"""
        if self.enable_preprocessing:
            processed_frame = self.preprocessor.preprocess_frame(frame)
            display_frame = processed_frame.copy()
        else:
            processed_frame = frame
            display_frame = frame.copy()

        image = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = self.hands.process(image)
        image.flags.writeable = True

        return display_frame, processed_frame, results

    def _get_best_x_position(self, hand_landmarks, frame_height: int) -> Tuple[float, int, bool]:
        """Get the best X position from available landmarks with fallback."""
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_y = int(index_tip.y * frame_height)

        in_problem = index_y > self.problem_zone_y

        if not in_problem:
            return index_tip.x, index_y, False

        index_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_MCP]

        problem_depth = (index_y - self.problem_zone_y) / (frame_height - self.problem_zone_y)
        problem_depth = max(0.0, min(1.0, problem_depth))

        blended_x = index_tip.x * (1 - problem_depth * 0.7) + index_mcp.x * (problem_depth * 0.7)

        return blended_x, index_y, True

    def detect_point(
        self, hand_landmarks, frame_width: int, frame_height: int
    ) -> Tuple[bool, Optional[Tuple[int, int]], float]:
        """Detect pointing gesture and return index finger position."""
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

    def draw_debug_info(self, image: np.ndarray, hand_landmarks, results) -> np.ndarray:
        """Draw debug information on the image"""
        h, w, _ = image.shape

        problem_zone_top = int(h * 0.70)
        overlay = image.copy()
        cv2.rectangle(overlay, (0, problem_zone_top), (w, h), (0, 100, 255), -1)
        cv2.addWeighted(overlay, 0.2, image, 0.8, 0, image)
        cv2.line(image, (0, problem_zone_top), (w, problem_zone_top), (0, 100, 255), 2)
        cv2.putText(image, "PROBLEM ZONE", (10, problem_zone_top + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 255), 1)

        if results and results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                self.mp_drawing.draw_landmarks(
                    image,
                    hand_lms,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )

                index_tip = hand_lms.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                index_x = int(index_tip.x * w)
                index_y = int(index_tip.y * h)

                color = (0, 100, 255) if self.in_problem_zone else (0, 255, 0)

                cv2.circle(image, (index_x, index_y), 15, color, 3)
                cv2.circle(image, (index_x, index_y), 5, color, -1)
                cv2.line(image, (index_x - 25, index_y), (index_x + 25, index_y), color, 2)
                cv2.line(image, (index_x, index_y - 25), (index_x, index_y + 25), color, 2)

        bar_height = 40
        bar_y = h - bar_height - 20
        bar_x = 50
        bar_width = w - 100

        cv2.rectangle(image, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (50, 50, 50), -1)
        cv2.rectangle(image, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (100, 100, 100), 2)

        indicator_x = int(bar_x + self.smoothed_x * bar_width)
        cv2.rectangle(
            image,
            (indicator_x - 10, bar_y - 5),
            (indicator_x + 10, bar_y + bar_height + 5),
            (0, 255, 0) if self.hand_detected else (0, 0, 255),
            -1
        )

        cv2.putText(image, "FROG POSITION", (bar_x, bar_y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.putText(image, "LEFT", (bar_x, bar_y + bar_height + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
        cv2.putText(image, "RIGHT", (bar_x + bar_width - 50, bar_y + bar_height + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)

        debug_text = [
            f"Hand Detected: {'YES' if self.hand_detected else 'NO'}",
            f"Preprocessing: {'ON' if self.enable_preprocessing else 'OFF'}",
            f"Problem Zone: {'YES' if self.in_problem_zone else 'NO'}",
            f"Using Fallback: {'YES (MCP blend)' if self.using_fallback else 'NO'}",
            f"Smoothed X: {self.smoothed_x:.3f}",
            f"Velocity X: {self.velocity_x:.2f}",
        ]

        y_offset = 30
        for i, text in enumerate(debug_text):
            if "Preprocessing: ON" in text:
                color = (0, 255, 255)  # Cyan when preprocessing is on
            elif "Problem Zone: YES" in text or "Using Fallback: YES" in text:
                color = (0, 100, 255)
            elif self.hand_detected:
                color = (0, 255, 0)
            else:
                color = (0, 0, 255)
            cv2.putText(image, text, (10, y_offset + i * 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        instructions = [
            "Controls:",
            "q: Quit",
            "r: Reset smoothing",
            "p: Toggle preprocessing",
            "",
            "Point with your index finger!",
            "Move left/right to control frog."
        ]

        start_y = 30
        start_x = w - 320
        for i, instruction in enumerate(instructions):
            if instruction == "":
                continue
            if instruction == "Controls:":
                color = (0, 255, 255)
            else:
                color = (200, 200, 200)
            cv2.putText(image, instruction, (start_x, start_y + i * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        return image


def main():
    """Main function to run point detection test"""
    print("Point Detection Test for Frog Feast")
    print("===================================")
    print("This test tracks your index finger position for controlling the frog.")
    print("Point with your index finger and move left/right!")
    print()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera.")
        return

    frame_width = 640
    frame_height = 480
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, frame_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, frame_height)
    cap.set(cv2.CAP_PROP_FPS, 30)

    detector = PointDetector(frame_width, frame_height)

    fps_counter = 0
    fps_start_time = time.time()
    current_fps = 0

    print("Camera opened successfully.")
    print("Controls:")
    print("- 'q': Quit")
    print("- 'r': Reset smoothing")
    print("- 'p': Toggle preprocessing (for dark rooms)")
    print()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to read from camera")
            break

        frame = cv2.flip(frame, 1)

        h, w, _ = frame.shape

        display_frame, processed_frame, results = detector.process_frame(frame)

        hand_landmarks = None
        if results and results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]

        hand_detected, index_pos, normalized_x = detector.detect_point(
            hand_landmarks, w, h
        )

        display_frame = detector.draw_debug_info(display_frame, hand_landmarks, results)

        fps_counter += 1
        if time.time() - fps_start_time >= 1.0:
            current_fps = fps_counter / (time.time() - fps_start_time)
            fps_counter = 0
            fps_start_time = time.time()

        cv2.putText(
            display_frame,
            f"FPS: {current_fps:.1f}",
            (w - 100, h - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        cv2.imshow("Point Detection Test - Frog Feast", display_frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("r"):
            detector.smoothed_x = 0.5
            print("Smoothing reset to center")
        elif key == ord("p"):
            detector.enable_preprocessing = not detector.enable_preprocessing
            status = "ON" if detector.enable_preprocessing else "OFF"
            print(f"Preprocessing: {status}")

    cap.release()
    cv2.destroyAllWindows()
    print("Test completed.")


if __name__ == "__main__":
    main()
