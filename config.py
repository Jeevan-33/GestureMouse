"""Central configuration for GestureMouse.

Every tunable number lives here. Distances are measured as a fraction of
palm width, and image coordinates are normalised (0.0 - 1.0).
"""

# ---------------------------------------------------------------- Webcam
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_BACKEND_DSHOW = True        # DirectShow opens faster on Windows
MAX_FRAME_FAILURES = 30            # consecutive failed reads before giving up

# ------------------------------------------------------------- MediaPipe
MODEL_PATH = "models/hand_landmarker.task"
NUM_HANDS = 1
DETECTION_CONFIDENCE = 0.6
PRESENCE_CONFIDENCE = 0.6
TRACKING_CONFIDENCE = 0.6

# --------------------------------------------------------- Cursor movement
MOUSE_SMOOTHING = 5                # exponential smoothing: higher = smoother but laggier
CURSOR_FRAME_MARGIN = 0.15         # ignore this border of the camera image so screen edges are reachable
CURSOR_DEADZONE_PIXELS = 2         # ignore cursor changes smaller than this (removes jitter)
CURSOR_FREEZE_PINCH_RATIO = 0.55   # thumb-index closer than this: pinch is starting, freeze cursor
PYAUTOGUI_PAUSE = 0.0              # delay PyAutoGUI adds after each call

# ------------------------------------------------------- Finger detection
FINGER_EXTEND_RATIO = 1.10         # tip-to-wrist / pip-to-wrist ratio above which a finger is "up"
THUMB_EXTEND_RATIO = 1.05          # same idea for the thumb (measured against pinky base)

# ---------------------------------------------------------------- Pinches
PINCH_THRESHOLD = 0.30             # tip distance / palm width below this = pinch ON
PINCH_RELEASE_THRESHOLD = 0.45     # must open beyond this to turn pinch OFF (hysteresis)
PINCH_MIN_REACH = 0.85             # pinching fingertip must be held out (tip-to-wrist / knuckle-to-wrist)

# ------------------------------------------------------ Gesture debounce
GESTURE_CONFIRM_FRAMES = 3         # frames a gesture must persist before it counts
CLICK_CONFIRM_FRAMES = 2           # click pinches react a little faster
DRAG_CONFIRM_FRAMES = 5            # drag needs a deliberate hold (prevents accidental drags)
PAUSE_CONFIRM_FRAMES = 8           # open palm / fist frames needed to pause / resume
HAND_LOST_FRAMES = 5               # frames without a hand before drag is released

# ----------------------------------------------------------- Click timing
CLICK_COOLDOWN_SECONDS = 0.35      # minimum gap between separate clicks
DOUBLE_CLICK_INTERVAL = 0.50       # second pinch must start within this time of the first

# ----------------------------------------------------------------- Scroll
SCROLL_SENSITIVITY = 0.02          # hand travel (fraction of frame height) per scroll step
SCROLL_AMOUNT = 120                # wheel units per step (Windows: 120 = one notch)
SCROLL_SMOOTHING = 0.4             # 0-1, higher follows the hand faster
SCROLL_MAX_STEPS_PER_FRAME = 3     # caps speed so a fast flick cannot fly away
SCROLL_DIRECTION = 1               # 1 = hand up scrolls up; -1 reverses ("natural" scrolling)

# --------------------------------------------------------------------- UI
WINDOW_NAME = "GestureMouse - Press Q to quit"
FEEDBACK_SECONDS = 0.6             # how long click / drop messages stay on screen
