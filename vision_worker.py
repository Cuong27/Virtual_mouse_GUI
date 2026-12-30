import time
import cv2
import pyautogui

from hand_tracking import HandTracker
from camera import Camera
from cursor_controller import CursorController
from gesture_recognition import GestureController
from logger import RuntimeMetrics
from ui import draw_hud
from config import SHOW_LANDMARKS, SHOW_HUD

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage


class VisionWorker(QThread):
    frame_ready = Signal(QImage)
    metrics_ready = Signal(float, float, str, str, bool)
    error_occurred = Signal(str)
    finished_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False

    def stop(self):
        self._running = False

    def run(self):
        self._running = True
        camera = Camera()
        tracker = None
        gestures = None
        logger = None

        pyautogui.PAUSE = 0
        pyautogui.FAILSAFE = True

        try:
            from logger import create_logger
            logger = create_logger()
            logger.info("Starting VisionWorker")
            camera.open()
            tracker = HandTracker()
            cursor = CursorController()
            gestures = GestureController()
            metrics = RuntimeMetrics()
            self.finished_message.emit("Camera started")
            logger.info("VisionWorker running")

            while self._running:
                loop_start = time.perf_counter()
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Không đọc được hình ảnh từ webcam.")

                height, width = frame.shape[:2]
                hand, points = tracker.process(frame)
                hand_detected = points is not None

                if hand_detected:
                    if SHOW_LANDMARKS:
                        tracker.draw(frame, hand)
                    cursor.update(points[8], width, height)
                    state, action = gestures.update(points)
                else:
                    state, action = gestures.update(None, hand_present=False)
                    cursor.reset()

                processing_time = time.perf_counter() - loop_start
                now = time.perf_counter()
                metrics.add(now, processing_time)

                if SHOW_HUD:
                    frame = draw_hud(frame)
                    
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                image = QImage(
                    rgb.data, w, h, ch * w, QImage.Format.Format_RGB888
                ).copy()
                self.frame_ready.emit(image)
                self.metrics_ready.emit(
                    metrics.fps(), metrics.latency_ms(),
                    state, action, hand_detected
                )

            self.finished_message.emit("Stopped")

        except pyautogui.FailSafeException:
            if logger is not None:
                logger.warning("Emergency stop activated (PyAutoGUI FailSafeException)")
            self.finished_message.emit("Emergency stop activated")
        except Exception as exc:
            if logger is not None:
                logger.exception("VisionWorker error: %s", exc)
            self.error_occurred.emit(str(exc))
        finally:
            if gestures is not None:
                try:
                    gestures.release_all()
                except Exception:
                    pass
            camera.release()
            if tracker is not None:
                tracker.close()
            cv2.destroyAllWindows()
            self._running = False
            if logger is not None:
                logger.info("VisionWorker stopped and resources released")



