"""Hand landmark analysis: fingers, pinches and gesture labels.

This is the ONLY place where landmarks are turned into gestures. The
controller (gesture_controller.py) decides what to *do* with a gesture.

MediaPipe landmark numbers used here:
    0 wrist | 4 thumb tip | 8 index tip | 12 middle tip
    16 ring tip | 20 pinky tip | 5 / 17 index / pinky knuckle
"""

import math

from config import (
    CLICK_CONFIRM_FRAMES,
    DRAG_CONFIRM_FRAMES,
    FINGER_EXTEND_RATIO,
    GESTURE_CONFIRM_FRAMES,
    PAUSE_CONFIRM_FRAMES,
    PINCH_MIN_REACH,
    PINCH_RELEASE_THRESHOLD,
    PINCH_THRESHOLD,
    THUMB_EXTEND_RATIO,
)

# Gesture labels
NO_HAND = "NO HAND"
MOVE = "INDEX FINGER"
LEFT_PINCH = "THUMB + INDEX PINCH"
RIGHT_PINCH = "THUMB + MIDDLE PINCH"
DRAG_PINCH = "THUMB + RING PINCH"
SCROLL = "TWO FINGERS"
OPEN_PALM = "OPEN PALM"
FIST = "FIST"
UNKNOWN = "UNKNOWN"

# Landmark ids of the four fingers: (tip, pip). Thumb is handled separately.
_FINGER_JOINTS = [(8, 6), (12, 10), (16, 14), (20, 18)]
_PINCH_TIPS = {LEFT_PINCH: 8, RIGHT_PINCH: 12, DRAG_PINCH: 16}


def _distance(a, b):
    """Distance between two landmarks (image-plane x, y)."""
    return math.hypot(a.x - b.x, a.y - b.y)


# ---------------------------------------------------------------- measures
def palm_size(hand):
    """Palm width (index knuckle to pinky knuckle), used to normalise distances.

    If the hand turns sideways the width shrinks, so the palm length
    (wrist to middle knuckle) is used as a lower bound to keep it stable.
    """
    width = _distance(hand[5], hand[17])
    length = _distance(hand[0], hand[9])
    return max(width, 0.8 * length, 1e-6)


def pinch_ratio(hand, finger_tip):
    """Thumb-tip to finger-tip distance divided by palm size."""
    return _distance(hand[4], hand[finger_tip]) / palm_size(hand)


def detect_fingers(hand):
    """Return [thumb, index, middle, ring, pinky]; 1 = raised, 0 = folded.

    Fingers are compared by distance to the wrist (not by screen "up"),
    so detection still works when the hand is tilted or rotated.
    """
    # Thumb: tip is farther from the pinky knuckle than the thumb's IP joint.
    thumb_up = (
        _distance(hand[4], hand[17])
        > _distance(hand[3], hand[17]) * THUMB_EXTEND_RATIO
    )
    fingers = [int(thumb_up)]
    for tip, pip in _FINGER_JOINTS:
        up = _distance(hand[tip], hand[0]) > _distance(hand[pip], hand[0]) * FINGER_EXTEND_RATIO
        fingers.append(int(up))
    return fingers


# ------------------------------------------------------------- recognition
class GestureRecognizer:
    """Turns one frame of landmarks into one *raw* gesture label.

    Priority (so gestures never conflict):
        pinches (closest finger wins) > scroll > move > palm > fist
    Pinches use hysteresis: they start below PINCH_THRESHOLD but only end
    above the larger PINCH_RELEASE_THRESHOLD, so a trembling hand cannot
    flicker a held pinch (important for dragging).
    """

    def __init__(self):
        self._last = NO_HAND

    def reset(self):
        self._last = NO_HAND

    def _pinched(self, hand, gesture):
        """True if this pinch is active, using the hysteresis threshold."""
        tip = _PINCH_TIPS[gesture]
        # A fingertip curled into the palm is just a tucked finger touching the
        # thumb (e.g. while pointing), not a deliberate pinch.
        if _distance(hand[tip], hand[0]) < _distance(hand[tip - 3], hand[0]) * PINCH_MIN_REACH:
            return False
        ratio = pinch_ratio(hand, tip)
        limit = PINCH_RELEASE_THRESHOLD if self._last == gesture else PINCH_THRESHOLD
        return ratio < limit

    def classify(self, hand):
        fingers = detect_fingers(hand)
        thumb, index, middle, ring, pinky = fingers
        holding = self._last

        raw = UNKNOWN

        # Which pinches are valid? A ring pinch needs the pinky out (or an
        # already-running drag): a fist or the two-finger scroll pose also
        # brings thumb and ring finger close together and must not drag.
        candidates = []
        if self._pinched(hand, DRAG_PINCH) and (pinky or holding == DRAG_PINCH):
            candidates.append(DRAG_PINCH)
        if self._pinched(hand, RIGHT_PINCH) and (
            index or ring or pinky or holding == RIGHT_PINCH
        ):
            candidates.append(RIGHT_PINCH)
        if self._pinched(hand, LEFT_PINCH):
            candidates.append(LEFT_PINCH)

        if candidates:
            # Neighbouring fingertips can both be near the thumb: the
            # closest one is the finger actually pinching.
            raw = min(candidates, key=lambda g: pinch_ratio(hand, _PINCH_TIPS[g]))
        elif index and middle and not ring and not pinky:
            raw = SCROLL
        elif index and not middle and not ring and not pinky:
            raw = MOVE
        elif all(fingers):
            raw = OPEN_PALM
        elif not (index or middle or ring or pinky):
            raw = FIST

        self._last = raw
        return raw


class GestureStabilizer:
    """Debounce: a new gesture must persist for several frames to count."""

    # Frames required before each gesture is accepted (from config.py).
    CONFIRM_FRAMES = {
        LEFT_PINCH: CLICK_CONFIRM_FRAMES,
        RIGHT_PINCH: CLICK_CONFIRM_FRAMES,
        DRAG_PINCH: DRAG_CONFIRM_FRAMES,
        OPEN_PALM: PAUSE_CONFIRM_FRAMES,
        FIST: PAUSE_CONFIRM_FRAMES,
    }

    def __init__(self):
        self.stable = NO_HAND
        self._candidate = None
        self._count = 0

    def reset(self, gesture=NO_HAND):
        self.stable = gesture
        self._candidate = None
        self._count = 0

    def update(self, raw):
        """Feed one raw label; return the confirmed (stable) gesture."""
        if raw == self.stable:
            self._candidate, self._count = None, 0
            return self.stable

        if raw == self._candidate:
            self._count += 1
        else:
            self._candidate, self._count = raw, 1

        if self._count >= self.CONFIRM_FRAMES.get(raw, GESTURE_CONFIRM_FRAMES):
            self.stable = raw
            self._candidate, self._count = None, 0
        return self.stable
