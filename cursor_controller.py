
import numpy as np
import pyautogui

from config import (
    FRAME_MARGIN,
    EMA_ALPHA_MIN,
    EMA_ALPHA_MAX,
    ADAPTIVE_SPEED_REFERENCE,
)


class CursorController:
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        self.position = np.array(
            [self.screen_width / 2, self.screen_height / 2], dtype=float
        )
        self.initialized = False

    def map_to_screen(self, point, frame_width, frame_height):
        x, y = point
        margin_x = min(FRAME_MARGIN, max(0, frame_width // 4))
        margin_y = min(FRAME_MARGIN, max(0, frame_height // 4))

        sx = np.interp(
            x, (margin_x, frame_width - margin_x),
            (0, self.screen_width - 1)
        )
        sy = np.interp(
            y, (margin_y, frame_height - margin_y),
            (0, self.screen_height - 1)
        )
        return np.array([
            np.clip(sx, 0, self.screen_width - 1),
            np.clip(sy, 0, self.screen_height - 1)
        ], dtype=float)

    def update(self, point, frame_width, frame_height):
        target = self.map_to_screen(point, frame_width, frame_height)

        if not self.initialized:
            self.position = target
            self.initialized = True
        else:
            speed = float(np.linalg.norm(target - self.position))
            ratio = min(speed / ADAPTIVE_SPEED_REFERENCE, 1.0)
            alpha = EMA_ALPHA_MIN + ratio * (EMA_ALPHA_MAX - EMA_ALPHA_MIN)
            self.position += alpha * (target - self.position)

        x, y = self.position
        pyautogui.moveTo(int(x), int(y), _pause=False)
        return int(x), int(y)

    def reset(self):
        self.initialized = False
