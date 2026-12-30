import cv2
import mediapipe as mp
from config import (
    MAX_NUM_HANDS,
    MIN_DETECTION_CONFIDENCE,
    MIN_TRACKING_CONFIDENCE,
    MODEL_COMPLEXITY,
)


class HandTracker:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.drawer = mp.solutions.drawing_utils
        self.detector = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=MAX_NUM_HANDS,
            model_complexity=MODEL_COMPLEXITY,
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        )

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = self.detector.process(rgb)
        rgb.flags.writeable = True

        if not result.multi_hand_landmarks:
            return None, None

        hand = result.multi_hand_landmarks[0]
        height, width = frame.shape[:2]
        points = {
            i: (int(lm.x * width), int(lm.y * height))
            for i, lm in enumerate(hand.landmark)
        }
        return hand, points

    def draw(self, frame, hand):
        if hand is not None:
            self.drawer.draw_landmarks(
                frame, hand, self.mp_hands.HAND_CONNECTIONS
            )

    def close(self):
        self.detector.close()
