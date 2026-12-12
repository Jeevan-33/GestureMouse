# GestureMouse – Advanced AI Virtual Mouse

Control your Windows mouse with hand gestures through a webcam. GestureMouse
tracks 21 hand landmarks with the **MediaPipe Hand Landmarker (Tasks API)**,
turns them into debounced gestures, and drives the mouse with **PyAutoGUI**.
Built with Python, OpenCV, MediaPipe, PyAutoGUI and NumPy.

## Features

- Cursor movement with the index fingertip (exponential smoothing, screen-edge clamping)
- Left-click, **double-click**, right-click
- **Scroll** with two fingers (adjustable sensitivity, jitter filtering)
- **Drag and drop** with a held thumb + ring pinch
- **Pause / resume** with open palm / fist
- Pinch distances normalised by palm size, finger detection that works when the hand is tilted
- Gesture debouncing, pinch hysteresis and conflict rules so gestures don't trigger each other
- Camera overlay: landmarks, gesture, action, FPS, ACTIVE/PAUSED badge, click/drag/scroll feedback
- `--test` mode that shows gestures without moving your mouse
- Safe cleanup: mouse button always released on exit, error, or lost hand; PyAutoGUI failsafe on

## Gesture controls

| Gesture | Action |
|---|---|
| Index finger only | Move cursor |
| Thumb + index pinch once | Left-click |
| Thumb + index pinch twice (quickly) | Double-click |
| Thumb + middle pinch | Right-click |
| Index + middle fingers up (others folded) | Scroll: move hand up = scroll up, down = scroll down |
| Thumb + ring pinch, held (pinky out) | Drag (button held, cursor follows index fingertip) |
| Release the ring pinch | Drop |
| Open palm (hold ~0.3 s) | Pause |
| Fist (hold ~0.3 s) | Resume |

Notes: a single click fires after the double-click window (`DOUBLE_CLICK_INTERVAL`)
so the app can tell one pinch from two; the cursor holds still during that
moment so the click lands where you pinched. Click, scroll and drag are all
ignored while paused.

## Installation (Windows, PowerShell)

```powershell
cd C:\Users\jeevan\Documents\GestureMouse
python -m venv venv                # skip if venv already exists
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or skip activation and call
`.\venv\Scripts\python.exe` directly.

### Download the MediaPipe model

```powershell
python download_model.py
```

This saves `models/hand_landmarker.task` (skipped if it already exists).

## Run

```powershell
python main.py            # real mouse control
python main.py --test     # gesture testing, mouse is NOT moved
```

Press **Q** in the camera window to quit (**H** hides/shows the help panel).

## Testing

Offline logic tests (no webcam needed):

```powershell
python -m unittest discover -s tests -v
```

Manual gesture tests (use `python main.py --test` first, then normal mode):

1. **Move** – raise only your index finger; the cursor follows the fingertip.
2. **Left-click** – pinch thumb + index once, release; one click fires about half a second later.
3. **Double-click** – pinch, release, pinch again within the interval; "DOUBLE CLICK" appears.
4. **Right-click** – pinch thumb + middle finger.
5. **Scroll** – raise index + middle, fold the other two, move the hand up/down slowly over a long page.
6. **Drag** – keep the pinky out, hold thumb + ring pinch ~0.2 s ("DRAG START"), move your hand, release to drop.
7. **Pause** – show an open palm until the badge turns red PAUSED; move and pinch – nothing happens.
8. **Resume** – make a fist until the badge turns green ACTIVE.
9. **Safety** – start a drag, then pull your hand out of view or press Q: the button is released.

## Configuration

Everything adjustable is in `config.py`: camera index/resolution, detection
confidence, cursor smoothing, pinch thresholds, click cooldown, double-click
interval, scroll sensitivity/amount/direction, and confirmation frames.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Could not open webcam" | Close Zoom/Teams/Camera app; try `CAMERA_INDEX = 1`; set `CAMERA_BACKEND_DSHOW = False` |
| "MediaPipe model not found" | Run `python download_model.py` from the project folder |
| Cursor too jumpy / too slow | Raise / lower `MOUSE_SMOOTHING` |
| Hard to reach screen edges | Increase `CURSOR_FRAME_MARGIN` |
| Clicks don't register | Raise `PINCH_THRESHOLD` (e.g. 0.35); make sure your hand is well lit |
| Accidental clicks | Lower `PINCH_THRESHOLD`; raise `CLICK_CONFIRM_FRAMES` |
| Double-click is a single click | Raise `DOUBLE_CLICK_INTERVAL` |
| Scrolls too fast / slow | Raise / lower `SCROLL_SENSITIVITY`, or change `SCROLL_AMOUNT` |
| Scroll direction feels backwards | Set `SCROLL_DIRECTION = -1` |
| Pauses by accident | Raise `PAUSE_CONFIRM_FRAMES` |
| Drag doesn't start | Keep the pinky extended; hold the pinch a bit longer or lower `DRAG_CONFIRM_FRAMES` |
| Low FPS | Better lighting, lower `CAMERA_WIDTH/HEIGHT` |
| Program stops when cursor hits top-left corner | That is the PyAutoGUI failsafe working as intended |

## Safety

- **Emergency stop:** throw the real mouse to the **top-left corner** – PyAutoGUI aborts and the app releases any held button.
- Press **Q** (camera window focused) or **Ctrl+C** in the terminal.
- Try `--test` mode first when tuning gestures.
- Make an open palm to pause before you walk away or use the real mouse.

## Project structure

```text
GestureMouse/
├── main.py                 entry point, command-line options
├── hand_tracking.py        webcam + MediaPipe Hand Landmarker loop
├── gesture_recognition.py  fingers, pinches, gesture labels, debouncing
├── gesture_controller.py   gesture -> mouse action state machines
├── mouse_controller.py     PyAutoGUI wrapper (smoothing, click, drag, scroll)
├── ui.py                   camera overlay drawing
├── config.py               all adjustable settings
├── utils.py                small helpers
├── download_model.py       downloads models/hand_landmarker.task
├── tests/test_gestures.py  offline unit tests (synthetic landmarks)
├── models/                 hand_landmarker.task
├── requirements.txt
└── README.md
```

## Known limitations

- Needs good, even lighting; one hand only.
- Thumb + ring pinch needs the pinky out so it isn't confused with a fist.
- Webcam behaviour depends on your camera and lighting; tune thresholds in `config.py`.
