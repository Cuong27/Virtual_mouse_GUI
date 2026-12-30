import cv2
from config import FRAME_MARGIN


def draw_hud(frame):

    height, width = frame.shape[:2]
    
    cv2.rectangle(
        frame,
        (FRAME_MARGIN, FRAME_MARGIN),
        (width - FRAME_MARGIN, height - FRAME_MARGIN),
        (255, 0, 255),
        2,
    )
    cv2.putText(
        frame,
        "Interaction Area",
        (FRAME_MARGIN + 5, FRAME_MARGIN - 10),
        cv2.FONT_HERSHEY_SIMPLEX, 0.5,
        (255, 0, 255), 
        1, 
        cv2.LINE_AA
    )
    return frame