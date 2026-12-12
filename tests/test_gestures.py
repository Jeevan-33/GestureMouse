"""Offline tests for gesture logic (no webcam, no real mouse needed).

Run from the project folder:
    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import gesture_recognition as gr  # noqa: E402
from config import DOUBLE_CLICK_INTERVAL, HAND_LOST_FRAMES  # noqa: E402
from gesture_controller import GestureController  # noqa: E402

FRAME_DT = 1 / 30

# Knuckle positions (x, y) of index, middle, ring, pinky; wrist at (0.5, 0.85).
KNUCKLES = [(0.42, 0.62), (0.48, 0.60), (0.54, 0.61), (0.60, 0.64)]
TIP_IDS = [8, 12, 16, 20]


def make_hand(index=0, middle=0, ring=0, pinky=0, thumb=0, pinch=None, y_shift=0.0):
    """Build 21 fake landmarks. 1 = finger raised. pinch = finger index 0-3
    whose tip the thumb tip should touch."""
    lm = [SimpleNamespace(x=0.5, y=0.85)] * 21
    lm = list(lm)
    lm[0] = SimpleNamespace(x=0.5, y=0.85)
    for finger, (up, (kx, ky)) in enumerate(zip([index, middle, ring, pinky], KNUCKLES)):
        base = 5 + 4 * finger
        lm[base] = SimpleNamespace(x=kx, y=ky)
        if up:
            offsets = [-0.10, -0.17, -0.23]
        else:
            offsets = [-0.07, -0.02, 0.06]
        for i, off in enumerate(offsets):
            lm[base + 1 + i] = SimpleNamespace(x=kx, y=ky + off)
    if thumb:
        pts = [(0.45, 0.82), (0.40, 0.78), (0.33, 0.72), (0.27, 0.67)]
    else:
        pts = [(0.46, 0.80), (0.46, 0.74), (0.46, 0.70), (0.50, 0.68)]
    for i, (x, y) in enumerate(pts):
        lm[1 + i] = SimpleNamespace(x=x, y=y)
    if pinch is not None:
        tip = lm[TIP_IDS[pinch]]
        lm[4] = SimpleNamespace(x=tip.x + 0.005, y=tip.y)
    for p in lm:
        p.y += y_shift
    return lm


class FakeMouse:
    def __init__(self):
        self.calls = []
        self.dragging = False

    def move_cursor(self, x, y):
        self.calls.append("move")

    def click_left(self):
        self.calls.append("left")

    def click_right(self):
        self.calls.append("right")

    def double_click(self):
        self.calls.append("double")

    def start_drag(self):
        self.dragging = True
        self.calls.append("down")

    def stop_drag(self):
        if self.dragging:
            self.dragging = False
            self.calls.append("up")

    def scroll(self, amount):
        self.calls.append(("scroll", amount))

    def release_all(self):
        self.stop_drag()

    def actions(self):
        return [c for c in self.calls if c != "move"]


POSES = {
    "move": dict(index=1),
    "scroll": dict(index=1, middle=1),
    "palm": dict(index=1, middle=1, ring=1, pinky=1, thumb=1),
    "fist": dict(),
    "left": dict(index=1, middle=1, ring=1, pinky=1, pinch=0),
    "right": dict(index=1, middle=1, ring=1, pinky=1, pinch=1),
    "drag": dict(index=1, middle=1, ring=1, pinky=1, pinch=2),
}


class RecognitionTests(unittest.TestCase):
    def test_finger_states(self):
        self.assertEqual(gr.detect_fingers(make_hand(**POSES["palm"])), [1, 1, 1, 1, 1])
        self.assertEqual(gr.detect_fingers(make_hand()), [0, 0, 0, 0, 0])
        self.assertEqual(gr.detect_fingers(make_hand(index=1)), [0, 1, 0, 0, 0])
        self.assertEqual(gr.detect_fingers(make_hand(index=1, middle=1)), [0, 1, 1, 0, 0])

    def test_raw_gestures(self):
        expected = {
            "move": gr.MOVE, "scroll": gr.SCROLL, "palm": gr.OPEN_PALM,
            "fist": gr.FIST, "left": gr.LEFT_PINCH, "right": gr.RIGHT_PINCH,
            "drag": gr.DRAG_PINCH,
        }
        for name, gesture in expected.items():
            recognizer = gr.GestureRecognizer()
            self.assertEqual(recognizer.classify(make_hand(**POSES[name])), gesture, name)

    def test_rotation_invariant(self):
        # Same pose shifted on screen still recognised
        recognizer = gr.GestureRecognizer()
        self.assertEqual(recognizer.classify(make_hand(index=1, y_shift=-0.2)), gr.MOVE)

    def test_fist_with_thumb_on_ring_is_not_drag(self):
        hand = make_hand()           # all fingers curled
        ring_tip = hand[16]
        hand[4] = SimpleNamespace(x=ring_tip.x, y=ring_tip.y)
        self.assertEqual(gr.GestureRecognizer().classify(hand), gr.FIST)

    def test_scroll_pose_with_thumb_on_ring_is_not_drag(self):
        hand = make_hand(index=1, middle=1)
        ring_tip = hand[16]
        hand[4] = SimpleNamespace(x=ring_tip.x, y=ring_tip.y)
        self.assertEqual(gr.GestureRecognizer().classify(hand), gr.SCROLL)

    def test_pinch_hysteresis(self):
        recognizer = gr.GestureRecognizer()
        hand = make_hand(**POSES["left"])
        self.assertEqual(recognizer.classify(hand), gr.LEFT_PINCH)
        # open slightly (between press and release thresholds): still pinched
        size = gr.palm_size(hand)
        hand[4] = SimpleNamespace(x=hand[8].x, y=hand[8].y + 0.38 * size)
        self.assertEqual(recognizer.classify(hand), gr.LEFT_PINCH)
        hand[4] = SimpleNamespace(x=hand[8].x, y=hand[8].y + 0.6 * size)
        self.assertNotEqual(recognizer.classify(hand), gr.LEFT_PINCH)

    def test_stabilizer_needs_consecutive_frames(self):
        s = gr.GestureStabilizer()
        for _ in range(gr.PAUSE_CONFIRM_FRAMES - 1):
            s.update(gr.OPEN_PALM)
        self.assertNotEqual(s.stable, gr.OPEN_PALM)
        s.update(gr.OPEN_PALM)
        self.assertEqual(s.stable, gr.OPEN_PALM)
        # one stray frame must not change anything
        s.update(gr.UNKNOWN)
        self.assertEqual(s.stable, gr.OPEN_PALM)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.mouse = FakeMouse()
        self.ctrl = GestureController(self.mouse)
        self.t = 100.0

    def feed(self, pose, frames, **kw):
        hand = None if pose is None else (pose if isinstance(pose, list) else make_hand(**POSES[pose], **kw))
        for _ in range(frames):
            self.ctrl.update(hand, self.t)
            self.t += FRAME_DT

    def wait(self, seconds):
        # hand moves away from pinch (e.g. relaxed), then time passes
        self.feed("move", int(seconds / FRAME_DT) + 1)

    def test_cursor_moves_with_index(self):
        self.feed("move", 10)
        self.assertIn("move", self.mouse.calls)

    def test_single_click_after_window(self):
        self.feed("left", 5)
        self.assertEqual(self.mouse.actions(), [])          # waiting for 2nd pinch
        self.wait(DOUBLE_CLICK_INTERVAL + 0.1)
        self.assertEqual(self.mouse.actions(), ["left"])

    def test_double_click(self):
        self.feed("left", 5)
        self.feed("move", 4)
        self.feed("left", 5)
        self.wait(1.0)
        self.assertEqual(self.mouse.actions(), ["double"])

    def test_held_pinch_is_one_click(self):
        self.feed("left", 60)
        self.wait(1.0)
        self.assertEqual(self.mouse.actions(), ["left"])

    def test_right_click_once(self):
        self.feed("right", 30)
        self.assertEqual(self.mouse.actions(), ["right"])

    def test_no_cursor_move_during_pending_click(self):
        self.feed("left", 5)
        self.mouse.calls.clear()
        self.feed("move", 3)
        self.assertNotIn("move", self.mouse.calls)

    def test_drag_and_drop(self):
        self.feed("move", 5)
        self.feed("drag", 3)
        self.assertEqual(self.mouse.actions(), [])          # not confirmed yet
        self.feed("drag", 10)
        self.assertEqual(self.mouse.actions(), ["down"])
        self.assertTrue(self.mouse.dragging)
        self.feed("move", 5)
        self.assertEqual(self.mouse.actions(), ["down", "up"])

    def test_drag_released_when_hand_disappears(self):
        self.feed("drag", 12)
        self.assertTrue(self.mouse.dragging)
        self.feed(None, HAND_LOST_FRAMES + 1)
        self.assertFalse(self.mouse.dragging)

    def test_pause_blocks_everything_and_fist_resumes(self):
        self.feed("palm", 10)
        self.assertTrue(self.ctrl.paused)
        self.mouse.calls.clear()
        for pose in ("move", "left", "right", "scroll", "drag"):
            self.feed(pose, 15)
        self.wait(1.0)
        self.assertEqual(self.mouse.calls, [])
        self.feed("fist", 10)
        self.assertFalse(self.ctrl.paused)
        self.feed("move", 5)
        self.assertIn("move", self.mouse.calls)

    def test_pause_releases_drag(self):
        self.feed("drag", 12)
        self.feed("palm", 12)
        self.assertFalse(self.mouse.dragging)
        self.assertTrue(self.ctrl.paused)

    def test_scroll_direction(self):
        self.feed("scroll", 5)
        for i in range(20):                      # hand moves UP the image
            self.ctrl.update(make_hand(**POSES["scroll"], y_shift=-0.01 * i), self.t)
            self.t += FRAME_DT
        ups = [c for c in self.mouse.calls if isinstance(c, tuple)]
        self.assertTrue(ups and all(c[1] > 0 for c in ups))

        self.mouse.calls.clear()
        self.ctrl._reset_scroll()
        for i in range(20):                      # hand moves DOWN
            self.ctrl.update(make_hand(**POSES["scroll"], y_shift=0.01 * i), self.t)
            self.t += FRAME_DT
        downs = [c for c in self.mouse.calls if isinstance(c, tuple)]
        self.assertTrue(downs and all(c[1] < 0 for c in downs))

    def test_scroll_ignores_jitter(self):
        self.feed("scroll", 5)
        for i in range(30):
            self.ctrl.update(make_hand(**POSES["scroll"], y_shift=0.002 * (i % 2)), self.t)
            self.t += FRAME_DT
        self.assertEqual([c for c in self.mouse.calls if isinstance(c, tuple)], [])


if __name__ == "__main__":
    unittest.main()
