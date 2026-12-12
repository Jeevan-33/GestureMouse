"""Webcam capture + MediaPipe Hand Landmarker loop.

This file only deals with the camera and the MediaPipe Tasks API. Gesture
logic lives in gesture_recognition.py / gesture_controller.py and drawing
lives in ui.py.
"""

import time
from pathlib import Path

import cv2
import mediapipe as mp
import pyautogui

from config import (
    CAMERA_BACKEND_DSHOW,
    CAMERA_HEIGHT,
    CAMERA_INDEX,
    CAMERA_WIDTH,
    DETECTION_CONFIDENCE,
    MAX_FRAME_FAILURES,
    MODEL_PATH,
    NUM_HANDS,
    PRESENCE_CONFIDENCE,
    TRACKING_CONFIDENCE,
    WINDOW_NAME,
)
from gesture_controller import GestureController
from mouse_controller import MouseController
from ui import draw_hand, draw_overlay


def create_landmarker():
    """Build the MediaPipe HandLandmarker (Tasks API, video mode)."""
    model_file = Path(MODEL_PATH)
    if not model_file.exists():
        raise FileNotFoundError(
            f"MediaPipe model not found: {model_file.resolve()}\n"
            "Download it with:  python download_model.py"
        )

    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_file)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=NUM_HANDS,
        min_hand_detection_confidence=DETECTION_CONFIDENCE,
        min_hand_presence_confidence=PRESENCE_CONFIDENCE,
        min_tracking_confidence=TRACKING_CONFIDENCE,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def open_camera():
    """Open the webcam or raise a helpful error."""
    backend = cv2.CAP_DSHOW if CAMERA_BACKEND_DSHOW else cv2.CAP_ANY
    camera = cv2.VideoCapture(CAMERA_INDEX, backend)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(
            f"Could not open webcam (CAMERA_INDEX = {CAMERA_INDEX}). "
            "Close other apps using the camera, or change CAMERA_INDEX in config.py."
        )
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    return camera


def run(test_mode=False):
    """Run GestureMouse until Q is pressed.

    test_mode=True shows gestures and the actions they WOULD trigger, but
    never touches the real mouse.
    """
    # Create resources one at a time so a failure never leaks the others.
    landmarker = create_landmarker()
    camera = None
    mouse = None
    try:
        camera = open_camera()
        mouse = MouseController(dry_run=test_mode)
        controller = GestureController(mouse)

        start_time = time.monotonic()
        last_timestamp_ms = -1
        previous_frame = time.monotonic()
        fps = 0.0
        show_help = True
        failures = 0

        while True:
            success, frame = camera.read()
            if not success:
                failures += 1
                if failures >= MAX_FRAME_FAILURES:
                    raise RuntimeError(
                        f"Webcam stopped returning frames ({failures} failed reads in a row)."
                    )
                if cv2.waitKey(10) & 0xFF == ord("q"):
                    break
                continue
            failures = 0

            frame = cv2.flip(frame, 1)  # mirror view feels natural
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            # VIDEO mode needs strictly increasing timestamps.
            timestamp_ms = max(int((time.monotonic() - start_time) * 1000), last_timestamp_ms + 1)
            last_timestamp_ms = timestamp_ms
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            hand = result.hand_landmarks[0] if result.hand_landmarks else None
            controller.update(hand)

            hand_points = draw_hand(frame, hand) if hand else None

            now = time.monotonic()
            instant_fps = 1.0 / max(now - previous_frame, 1e-6)
            fps = instant_fps if fps == 0.0 else 0.9 * fps + 0.1 * instant_fps  # smoothed
            previous_frame = now

            draw_overlay(frame, controller, fps, hand_points, test_mode, show_help)
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("h"):
                show_help = not show_help
    except pyautogui.FailSafeException:
        print("PyAutoGUI failsafe triggered (cursor reached the top-left corner). Stopping.")
    finally:
        # Always runs: never leave the mouse button held or the camera locked.
        if mouse is not None:
            mouse.release_all()
        if camera is not None:
            camera.release()
        landmarker.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    run()
