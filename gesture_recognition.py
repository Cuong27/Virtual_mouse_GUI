
import logging
import math
import time
import pyautogui

from config import (
    PINCH_ENTER,
    PINCH_EXIT,
    GESTURE_CONFIRM_FRAMES,
    GESTURE_RELEASE_FRAMES,
    RIGHT_CLICK_COOLDOWN,
    SCROLL_INTERVAL,
    SCROLL_AMOUNT,
    DOUBLE_CLICK_INTERVAL,
)


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class GestureController:

    def __init__(self):
        self.state = "IDLE"
        self.candidate = None
        self.candidate_frames = 0
        self.release_frames = 0
        self.dragging = False
        self.last_right_click = 0.0
        self.last_scroll = 0.0
        self.pending_left_click = None
        self.last_action = "READY"

    @staticmethod
    def normalized_distance(points, a, b):
        # Chuan hoa theo kich thuoc tay
        hand_scale = max(distance(points[0], points[9]), 1.0)
        return distance(points[a], points[b]) / hand_scale

    @staticmethod
    def fingers_extended(points):
        # Kiem tra tay duoi hoac gap
        wrist = points[0]
        return [
            distance(wrist, points[tip]) > distance(wrist, points[tip - 2])
            for tip in (8, 12, 16, 20)
        ]

    # Kiem tra debounce cua cu chi dang xet 
    def _stable_candidate(self, candidate):
        if candidate == self.candidate:
            self.candidate_frames += 1
        else:
            self.candidate = candidate
            self.candidate_frames = 1
        return self.candidate_frames >= GESTURE_CONFIRM_FRAMES

    def _flush_pending_click(self, now):
        # Xu ly click trai va double click
        second_click_in_progress = (
            self.candidate == "LEFT_CLICK" and self.candidate_frames > 0
        )
        if self.pending_left_click is not None and not second_click_in_progress:
            if now - self.pending_left_click >= DOUBLE_CLICK_INTERVAL:
                pyautogui.click(_pause=False)
                self.pending_left_click = None
                self.last_action = "LEFT CLICK"
                logging.getLogger("VirtualMouse").info("Action: LEFT CLICK")

    def update(self, points, hand_present=True):
        now = time.monotonic()
        self._flush_pending_click(now)

        if not hand_present or points is None:
            self.candidate = None
            self.candidate_frames = 0
            self.release_frames = 0
            if self.dragging:
                pyautogui.mouseUp(_pause=False)
                self.dragging = False
            self.state = "IDLE"
            self.last_action = "HAND NOT DETECTED"
            return self.state, self.last_action

        d_index = self.normalized_distance(points, 4, 8)
        d_middle = self.normalized_distance(points, 4, 12)
        d_ring = self.normalized_distance(points, 4, 16)
        extended = self.fingers_extended(points)

        # Hysteresis: enter and exit thresholds differ to prevent chatter.
        threshold = PINCH_EXIT if self.state in {
            "LEFT_CLICK", "RIGHT_CLICK", "DRAGGING"
        } else PINCH_ENTER

        if d_ring < threshold:
            raw = "DRAGGING"
        elif d_middle < threshold:
            raw = "RIGHT_CLICK"
        elif d_index < threshold:
            raw = "LEFT_CLICK"
        elif not any(extended):     
            thumb_y, wrist_y = points[4][1], points[0][1]
            if thumb_y < wrist_y - 35:
                raw = "SCROLL_UP"
            elif thumb_y > wrist_y + 35:
                raw = "SCROLL_DOWN"
            else:
                raw = "IDLE"
        else:
            raw = "MOVING"

        stable = self._stable_candidate(raw)
        # Debounce releasing an active pinch/drag gesture using GESTURE_RELEASE_FRAMES.
        active_gestures = {"LEFT_CLICK", "RIGHT_CLICK", "DRAGGING"}
        if self.state in active_gestures:
            if raw == self.state:
                self.release_frames = 0
            else:
                self.release_frames += 1
                if self.release_frames < GESTURE_RELEASE_FRAMES:
                    return self.state, self.last_action
                self.release_frames = 0
                if self.dragging:
                    pyautogui.mouseUp(_pause=False)
                    self.dragging = False
                    logging.getLogger("VirtualMouse").info("Action: DRAG END")
                if not stable:
                    self.state = "IDLE"
                    self.last_action = "RELEASED"
                    return self.state, self.last_action
        else:
            self.release_frames = 0

        if not stable:
            return self.state, self.last_action

        logger = logging.getLogger("VirtualMouse")

        # Drag is a hold action, not a repeated click.
        if raw == "DRAGGING":
            if not self.dragging:
                # Cancel a pending single click when a drag begins.
                self.pending_left_click = None
                pyautogui.mouseDown(_pause=False)
                self.dragging = True
                logger.info("Action: DRAG START")
            self.state = "DRAGGING"
            self.last_action = "DRAGGING"
            return self.state, self.last_action

        if self.dragging:
            pyautogui.mouseUp(_pause=False)
            self.dragging = False
            logger.info("Action: DRAG END")

        if raw == "LEFT_CLICK" and self.state != "LEFT_CLICK":
            if self.pending_left_click is not None:
                if now - self.pending_left_click <= DOUBLE_CLICK_INTERVAL:
                    pyautogui.doubleClick(interval=0.08, _pause=False)
                    self.pending_left_click = None
                    self.last_action = "DOUBLE CLICK"
                    logger.info("Action: DOUBLE CLICK")
                else:
                    self.pending_left_click = now
                    self.last_action = "LEFT CLICK PENDING"
            else:
                # Delay single click briefly so a second pinch can form a double click.
                self.pending_left_click = now
                self.last_action = "LEFT CLICK PENDING"

        elif raw == "RIGHT_CLICK" and self.state != "RIGHT_CLICK":
            if now - self.last_right_click >= RIGHT_CLICK_COOLDOWN:
                pyautogui.rightClick(_pause=False)
                self.last_right_click = now
                self.last_action = "RIGHT CLICK"
                logger.info("Action: RIGHT CLICK")

        elif raw == "SCROLL_UP":
            if now - self.last_scroll >= SCROLL_INTERVAL:
                pyautogui.scroll(SCROLL_AMOUNT, _pause=False)
                self.last_scroll = now
                self.last_action = "SCROLL UP"

        elif raw == "SCROLL_DOWN":
            if now - self.last_scroll >= SCROLL_INTERVAL:
                pyautogui.scroll(-SCROLL_AMOUNT, _pause=False)
                self.last_scroll = now
                self.last_action = "SCROLL DOWN"

        elif raw == "MOVING":
            self.last_action = "MOVING"

        self.state = raw
        return self.state, self.last_action

    def release_all(self):
        if self.dragging:
            pyautogui.mouseUp(_pause=False)
            self.dragging = False
            logging.getLogger("VirtualMouse").info("Action: DRAG END (release_all)")
        self.state = "IDLE"
        self.candidate = None
        self.candidate_frames = 0
        self.release_frames = 0
