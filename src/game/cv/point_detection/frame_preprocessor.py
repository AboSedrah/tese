"""
Frame preprocessing for improved hand detection in various lighting conditions.
"""

# Third-party imports
import cv2
import numpy as np


class FramePreprocessor:
    """Handles frame preprocessing for better hand detection in dark/varied lighting"""

    def __init__(self):
        self.clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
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
            self.gamma_table_cache[gamma_key] = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype(
                "uint8"
            )

        return cv2.LUT(image, self.gamma_table_cache[gamma_key])
