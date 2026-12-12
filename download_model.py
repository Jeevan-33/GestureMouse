
"""Download the official MediaPipe Hand Landmarker model."""

from pathlib import Path
from urllib.request import urlretrieve


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)

MODEL_PATH = Path("models/hand_landmarker.task")


def main():

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if (
        MODEL_PATH.exists()
        and MODEL_PATH.stat().st_size > 1_000_000
    ):
        print("MediaPipe model already exists.")
        return

    print("Downloading MediaPipe Hand Landmarker model...")

    urlretrieve(
        MODEL_URL,
        MODEL_PATH
    )

    print("Model downloaded successfully!")


if __name__ == "__main__":
    main()
