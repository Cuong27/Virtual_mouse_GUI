import sys

from vision_worker import VisionWorker
from logger import create_logger

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QMessageBox
)

logger = create_logger()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self._is_running = False
        self.setWindowTitle("Virtual Mouse")
        self.setMinimumSize(900, 620)
        self._build_ui()
        self._set_running(False)

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("VIRTUAL MOUSE")
        title.setStyleSheet("color: white;")
        title.setObjectName("title")
        subtitle = QLabel("Hand gesture control system")
        subtitle.setObjectName("subtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()
        self.status_badge = QLabel("● STOPPED")
        self.status_badge.setObjectName("status")
        header.addWidget(self.status_badge)
        root.addLayout(header)

        self.preview = QLabel("Camera preview\n\nPress START to begin")
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(640, 420)
        self.preview.setFrameShape(QFrame.Shape.StyledPanel)
        root.addWidget(self.preview, 1)

        info = QHBoxLayout()
        self.hand_label = self._metric_card("HAND", "Not detected")
        self.gesture_label = self._metric_card("GESTURE", "—")
        self.fps_label = self._metric_card("FPS", "0.0")
        self.latency_label = self._metric_card("LATENCY", "0 ms")
        for card in (self.hand_label, self.gesture_label,
                     self.fps_label, self.latency_label):
            info.addWidget(card, 1)
        root.addLayout(info)

        controls = QHBoxLayout()
        controls.addStretch()
        self.start_button = QPushButton("START")
        self.start_button.setObjectName("startButton")
        self.start_button.clicked.connect(self.start_camera)
        self.stop_button = QPushButton("STOP")
        self.stop_button.setObjectName("stopButton")
        self.stop_button.clicked.connect(self.stop_camera)
        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        root.addLayout(controls)

        self.setStyleSheet("""
            QWidget#central { background: #10151d; color: #e8edf5; }
            QLabel#title { font-size: 25px; font-weight: 800; letter-spacing: 2px; }
            QLabel#subtitle { color: #8b98aa; font-size: 12px; }
            QLabel#status { color: #f0ad4e; font-weight: 700; padding: 8px 12px;
                            background: #252b35; border-radius: 8px; }
            QLabel#preview { background: #080c12; color: #778397;
                             border: 1px solid #2b3544; border-radius: 12px;
                             font-size: 16px; }
            QFrame.metric { background: #1a222e; border: 1px solid #2b3544;
                            border-radius: 9px; padding: 8px; }
            QLabel.metricTitle { color: #8190a5; font-size: 10px;
                                 font-weight: 700; }
            QLabel.metricValue { color: #edf3fb; font-size: 15px;
                                 font-weight: 700; }
            QPushButton { min-width: 120px; padding: 11px 18px;
                          border-radius: 8px; font-weight: 700; }
            QPushButton#startButton { background: #247a55; color: white; }
            QPushButton#startButton:hover { background: #2d9568; }
            QPushButton#stopButton { background: #873b43; color: white; }
            QPushButton#stopButton:hover { background: #a64b55; }
            QPushButton:disabled { background: #303946; color: #758196; }
        """)

    @staticmethod
    def _metric_card(name, value):
        card = QFrame()
        card.setProperty("class", "metric")
        card.setStyleSheet(
            "QFrame { background:#1a222e; border:1px solid #2b3544;"
            "border-radius:9px; padding:8px; }"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        heading = QLabel(name)
        heading.setStyleSheet("color:#8190a5;font-size:10px;font-weight:700;")
        value_label = QLabel(value)
        value_label.setStyleSheet("color:#edf3fb;font-size:15px;font-weight:700;")
        layout.addWidget(heading)
        layout.addWidget(value_label)
        card.value_label = value_label
        return card

    def _set_running(self, running):
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.status_badge.setText("● RUNNING" if running else "● STOPPED")
        self.status_badge.setStyleSheet(
            "color:#55d69e;font-weight:700;padding:8px 12px;background:#1c342d;"
            "border-radius:8px;" if running else
            "color:#f0ad4e;font-weight:700;padding:8px 12px;background:#252b35;"
            "border-radius:8px;"
        )

    def _reset_display(self):
        self.preview.clear()
        self.preview.setText("Camera stopped\n\nPress START to begin")
        self.hand_label.value_label.setText("Not detected")
        self.gesture_label.value_label.setText("—")
        self.fps_label.value_label.setText("0.0")
        self.latency_label.value_label.setText("0 ms")

    def start_camera(self):
        if self.worker is not None and self.worker.isRunning():
            return
        logger.info("UI: Start camera requested")
        self._reset_display()
        self.preview.setText("Connecting to camera...")
        self._is_running = True
        self.worker = VisionWorker(self)
        self.worker.frame_ready.connect(self.update_frame)
        self.worker.metrics_ready.connect(self.update_metrics)
        self.worker.error_occurred.connect(self.show_error)
        self.worker.finished_message.connect(self.show_status)
        self.worker.finished.connect(self.on_worker_finished)
        self.worker.start()
        self._set_running(True)

    def stop_camera(self):
        logger.info("UI: Stop camera requested")
        self._is_running = False
        still_running = False
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            if not self.worker.wait(3000):
                still_running = True
                logger.warning(
                    "VisionWorker did not stop within 3000ms; waiting for background finish"
                )
        self._set_running(False)
        self._reset_display()
        if still_running:
            self.start_button.setEnabled(False)
            self.preview.setText("Stopping camera...\n\nPlease wait")

    def update_frame(self, image):
        if not self._is_running:
            return
        pixmap = QPixmap.fromImage(image)
        self.preview.setPixmap(
            pixmap.scaled(
                self.preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    def update_metrics(self, fps, latency, state, action, hand_detected):
        if not self._is_running:
            return
        self.hand_label.value_label.setText(
            "Tracked" if hand_detected else "Not detected"
        )
        self.gesture_label.value_label.setText(state)
        self.fps_label.value_label.setText(f"{fps:.1f}")
        self.latency_label.value_label.setText(f"{latency:.1f} ms")

    def show_error(self, message):
        logger.error("UI error dialog: %s", message)
        QMessageBox.critical(self, "Virtual Mouse error", message)

    def show_status(self, message):
        if message == "Emergency stop activated":
            logger.warning("UI warning dialog: %s", message)
            QMessageBox.warning(self, "Emergency stop", message)

    def on_worker_finished(self):
        self._is_running = False
        self._set_running(False)
        self._reset_display()
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None

    def closeEvent(self, event):
        logger.info("UI: Application closing")
        self._is_running = False
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            if not self.worker.wait(3000):
                logger.warning(
                    "VisionWorker did not stop within 3000ms on close; terminating thread"
                )
                self.worker.terminate()
                self.worker.wait(1000)
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
