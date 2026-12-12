"""Everything drawn on the camera window (landmarks, status, feedback)."""

import cv2

# BGR colours
WHITE = (255, 255, 255)
GREEN = (90, 220, 90)
RED = (60, 60, 230)
YELLOW = (0, 230, 255)
ORANGE = (0, 150, 255)
CYAN = (255, 220, 0)
PANEL = (30, 30, 30)

FONT = cv2.FONT_HERSHEY_SIMPLEX

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]

HELP_LINES = [
    "Index finger     : move cursor",
    "Thumb + index    : click (twice = double)",
    "Thumb + middle   : right-click",
    "Index + middle   : scroll (move hand up/down)",
    "Thumb + ring     : hold = drag, release = drop",
    "Open palm: PAUSE   Fist: RESUME",
    "H: hide help   Q: quit",
]


def put_text(frame, text, position, color=WHITE, scale=0.6, thickness=2):
    """Draw text with a dark outline so it is readable on any background."""
    cv2.putText(frame, text, position, FONT, scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
    cv2.putText(frame, text, position, FONT, scale, color, thickness, cv2.LINE_AA)


def _panel(frame, x1, y1, x2, y2, alpha=0.55):
    """Draw a translucent dark rectangle behind text."""
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)
    region = frame[y1:y2, x1:x2]
    dark = region.copy()
    dark[:] = PANEL
    cv2.addWeighted(dark, alpha, region, 1 - alpha, 0, region)


def draw_hand(frame, landmarks, color=GREEN):
    """Draw the 21 hand landmarks and their connections."""
    height, width = frame.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in landmarks]
    for start, end in HAND_CONNECTIONS:
        cv2.line(frame, points[start], points[end], color, 2, cv2.LINE_AA)
    for point in points:
        cv2.circle(frame, point, 4, ORANGE, -1, cv2.LINE_AA)
    return points


def draw_overlay(frame, controller, fps, hand_points=None, test_mode=False, show_help=True, now=None):
    """Draw status text, the ACTIVE/PAUSED badge and click/drag/scroll feedback."""
    height, width = frame.shape[:2]
    paused = controller.paused
    flash = controller.flash_text(now)
    arrow = controller.scroll_arrow(now)

    # --- coloured frame border for drag / pause
    if controller.dragging:
        cv2.rectangle(frame, (0, 0), (width - 1, height - 1), ORANGE, 6)
    elif paused:
        cv2.rectangle(frame, (0, 0), (width - 1, height - 1), RED, 4)

    # --- status panel (top-left)
    _panel(frame, 0, 0, 380, 92)
    put_text(frame, f"Gesture: {controller.gesture}", (10, 24))
    put_text(frame, f"Action : {controller.action}", (10, 52), YELLOW)
    put_text(frame, f"FPS: {fps:.0f}", (10, 80), GREEN)
    if test_mode:
        put_text(frame, "TEST MODE - mouse disabled", (110, 80), CYAN, 0.55)

    # --- ACTIVE / PAUSED badge (top-right)
    label = "PAUSED" if paused else "ACTIVE"
    colour = RED if paused else (50, 170, 50)
    (text_w, text_h), _ = cv2.getTextSize(label, FONT, 0.9, 3)
    x1, y1 = width - text_w - 30, 8
    cv2.rectangle(frame, (x1, y1), (width - 8, y1 + text_h + 18), colour, -1)
    cv2.putText(frame, label, (x1 + 11, y1 + text_h + 8), FONT, 0.9, WHITE, 3, cv2.LINE_AA)

    # --- marker on the fingertip that controls the cursor
    if hand_points and not paused:
        tip = hand_points[8]
        if controller.dragging:
            cv2.circle(frame, tip, 16, ORANGE, 3, cv2.LINE_AA)
        else:
            cv2.circle(frame, tip, 10, CYAN, 2, cv2.LINE_AA)

    # --- scroll arrow
    if arrow:
        cx = width - 40
        cy = height // 2
        tip_y = cy - 40 * arrow
        cv2.arrowedLine(frame, (cx, cy + 40 * arrow), (cx, tip_y), CYAN, 6, tipLength=0.5)
        put_text(frame, "SCROLL UP" if arrow > 0 else "SCROLL DOWN", (width - 150, cy + 80 * arrow + 8), CYAN, 0.55)

    # --- big centred message for click / drag / drop
    if flash:
        (text_w, text_h), _ = cv2.getTextSize(flash, FONT, 1.1, 3)
        cx = (width - text_w) // 2
        _panel(frame, cx - 12, height // 2 - text_h - 12, cx + text_w + 12, height // 2 + 14, 0.7)
        put_text(frame, flash, (cx, height // 2), YELLOW, 1.1, 3)

    # --- help (bottom-left)
    if show_help:
        top = height - 24 * len(HELP_LINES) - 10
        _panel(frame, 0, top, 400, height)
        for i, line in enumerate(HELP_LINES):
            put_text(frame, line, (8, top + 22 + 24 * i), WHITE, 0.5, 1)
