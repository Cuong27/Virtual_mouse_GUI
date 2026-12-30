
import logging
import cv2
from config import CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS

logger = logging.getLogger("VirtualMouse")


class Camera:
    def __init__(self, index=CAMERA_INDEX):
        self.index = index
        self.cap = None

    def open(self):
     
        self.cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            logger.warning(
                "CAP_DSHOW failed for camera index %s; falling back to default backend",
                self.index,
            )
            self.cap = cv2.VideoCapture(self.index)

        if not self.cap.isOpened():
            logger.error("Cannot open webcam index %s", self.index)
            raise RuntimeError(f"Cannot open webcam index {self.index}")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
        logger.info(
            "Camera opened (index=%s, %sx%s@%sfps)",
            self.index, CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS,
        )
        return self

    def read(self):
        if self.cap is None or not self.cap.isOpened():
            return False, None
        ok, frame = self.cap.read()
        if not ok:
            return False, None
        frame = cv2.flip(frame, 1)  # mirror view
        return True, frame

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
