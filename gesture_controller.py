"""Turns confirmed gestures into mouse actions.

One call to ``GestureController.update()`` per camera frame. This class owns
all the state machines (pause, click / double-click, drag, scroll) so they can
never fight each other. The camera and drawing code stay out of here.
"""

import time

from config import (
    CLICK_COOLDOWN_SECONDS,
    CURSOR_FREEZE_PINCH_RATIO,
    DOUBLE_CLICK_INTERVAL,
    FEEDBACK_SECONDS,
    HAND_LOST_FRAMES,
    SCROLL_AMOUNT,
    SCROLL_DIRECTION,
    SCROLL_MAX_STEPS_PER_FRAME,
    SCROLL_SENSITIVITY,
    SCROLL_SMOOTHING,
)
from gesture_recognition import (
    DRAG_PINCH,
    FIST,
    LEFT_PINCH,
    MOVE,
    NO_HAND,
    OPEN_PALM,
    RIGHT_PINCH,
    SCROLL,
    GestureRecognizer,
    GestureStabilizer,
    pinch_ratio,
)

INDEX_TIP = 8
MIDDLE_KNUCKLE = 9  # steady point used to measure vertical hand movement


class GestureController:
    """Reads hand landmarks each frame and drives the mouse."""

    def __init__(self, mouse):
        self.mouse = mouse
        self.recognizer = GestureRecognizer()
        self.stabilizer = GestureStabilizer()

        # What the UI shows
        self.gesture = NO_HAND            # confirmed gesture label
        self.action = "Show your hand"    # current mouse action text
        self.paused = False
        self.scroll_direction = 0         # +1 up, -1 down, 0 none (last step)
        self._scroll_shown_until = 0.0
        self._flash_text = ""
        self._flash_until = 0.0

        # Click state
        self._pending_click = None        # time of first pinch, waiting for a 2nd
        self._last_click_time = float("-inf")
        self._previous_gesture = NO_HAND

        # Scroll state
        self._scroll_y = None             # smoothed hand height
        self._scroll_anchor = None        # height at last scroll step

        self._lost_frames = 0

    # ------------------------------------------------------------ UI info
    @property
    def dragging(self):
        return self.mouse.dragging

    def flash_text(self, now=None):
        """Short-lived message (click, drop, ...) or '' when none is active."""
        now = time.monotonic() if now is None else now
        return self._flash_text if now < self._flash_until else ""

    def scroll_arrow(self, now=None):
        """+1 / -1 while a scroll was just sent, else 0."""
        now = time.monotonic() if now is None else now
        return self.scroll_direction if now < self._scroll_shown_until else 0

    def _flash(self, text, now):
        self._flash_text = text
        self._flash_until = now + FEEDBACK_SECONDS

    # -------------------------------------------------------- main update
    def update(self, hand, now=None):
        """Process one frame. ``hand`` is a landmark list or None."""
        now = time.monotonic() if now is None else now
        self._resolve_pending_click(now)

        if hand is None:
            self._handle_no_hand()
            return

        self._lost_frames = 0
        raw = self.recognizer.classify(hand)
        stable = self.stabilizer.update(raw)
        self.gesture = stable

        if self.paused:
            self._update_paused(stable)
        else:
            self._update_active(hand, stable, now)

        self._previous_gesture = stable

    # ------------------------------------------------------ pause / resume
    def _update_paused(self, stable):
        """While paused ONLY the resume gesture (fist) is acted on."""
        if stable == FIST:
            self.paused = False
            self._reset_scroll()
            self.action = "RESUMED"
        else:
            self.action = "PAUSED - make a fist to resume"

    def _pause(self):
        self.paused = True
        self.mouse.release_all()          # never stay paused with a button held
        self._pending_click = None
        self._reset_scroll()
        self.action = "PAUSED - make a fist to resume"

    # ---------------------------------------------------------- no hand
    def _handle_no_hand(self):
        self._lost_frames += 1
        self.action = "PAUSED - show your hand" if self.paused else "Show your hand"
        if self._lost_frames >= HAND_LOST_FRAMES:
            if self.mouse.dragging:
                self.mouse.stop_drag()
                self._flash("DROP (hand lost)", time.monotonic())
            self.gesture = NO_HAND
            self.stabilizer.reset(NO_HAND)
            self.recognizer.reset()
            self._previous_gesture = NO_HAND
            self._reset_scroll()

    # -------------------------------------------------------- active mode
    def _update_active(self, hand, stable, now):
        entered = stable != self._previous_gesture

        # Safety first: leaving the drag pinch always drops.
        if self.mouse.dragging and stable != DRAG_PINCH:
            self.mouse.stop_drag()
            self._flash("DROP", now)

        if stable == OPEN_PALM:
            self._pause()
            return

        if stable != SCROLL:
            self._reset_scroll()

        if stable == DRAG_PINCH:
            if entered:
                self._flush_pending_click(now)
                self.mouse.start_drag()
                self._flash("DRAG START", now)
            self.mouse.move_cursor(hand[INDEX_TIP].x, hand[INDEX_TIP].y)
            self.action = "DRAGGING"

        elif stable == RIGHT_PINCH:
            self.action = "RIGHT PINCH"
            if entered:
                self._flush_pending_click(now)
                if now - self._last_click_time >= CLICK_COOLDOWN_SECONDS:
                    self.mouse.click_right()
                    self._last_click_time = now
                    self._flash("RIGHT CLICK", now)

        elif stable == LEFT_PINCH:
            self.action = "LEFT PINCH"
            if entered:
                self._on_left_pinch(now)
            if self._pending_click is not None:
                self.action = "CLICK PENDING (pinch again = double)"

        elif stable == SCROLL:
            self._update_scroll(hand, now)

        elif stable == MOVE:
            self._update_move(hand)

        elif stable == FIST:
            self.action = "FIST (pause first with open palm)"
        else:
            self.action = stable

    # ----------------------------------------------------------- cursor
    def _update_move(self, hand):
        # Keep the cursor still while a click is pending (the click must land
        # where the user pinched) or while the fingers are closing in on a pinch.
        if self._pending_click is not None:
            self.action = "CLICK PENDING"
        elif pinch_ratio(hand, INDEX_TIP) > CURSOR_FREEZE_PINCH_RATIO:
            self.mouse.move_cursor(hand[INDEX_TIP].x, hand[INDEX_TIP].y)
            self.action = "MOVING CURSOR"
        else:
            self.action = "PINCH STARTING"

    # ----------------------------------------------------------- clicks
    def _on_left_pinch(self, now):
        """First pinch waits for a possible second; second pinch = double-click."""
        if (
            self._pending_click is not None
            and now - self._pending_click <= DOUBLE_CLICK_INTERVAL
        ):
            self._pending_click = None
            self.mouse.double_click()
            self._last_click_time = now
            self._flash("DOUBLE CLICK", now)
        elif now - self._last_click_time >= CLICK_COOLDOWN_SECONDS:
            self._pending_click = now

    def _resolve_pending_click(self, now):
        """Fire the single left-click once the double-click window expires."""
        if (
            self._pending_click is not None
            and now - self._pending_click > DOUBLE_CLICK_INTERVAL
        ):
            self._flush_pending_click(now)

    def _flush_pending_click(self, now):
        if self._pending_click is not None:
            self._pending_click = None
            self.mouse.click_left()
            self._last_click_time = now
            self._flash("LEFT CLICK", now)

    # ----------------------------------------------------------- scroll
    def _reset_scroll(self):
        self._scroll_y = None
        self._scroll_anchor = None

    def _update_scroll(self, hand, now):
        """Scroll one step for every SCROLL_SENSITIVITY of vertical movement."""
        y = hand[MIDDLE_KNUCKLE].y
        if self._scroll_y is None:
            self._scroll_y = self._scroll_anchor = y
        # Smoothing removes jitter; the step threshold ignores tiny movements.
        self._scroll_y += SCROLL_SMOOTHING * (y - self._scroll_y)

        moved = self._scroll_anchor - self._scroll_y   # positive = hand moved up
        steps = min(int(abs(moved) / SCROLL_SENSITIVITY), SCROLL_MAX_STEPS_PER_FRAME)
        self.action = "SCROLL MODE"

        if steps:
            direction = 1 if moved > 0 else -1
            self.mouse.scroll(direction * SCROLL_DIRECTION * steps * SCROLL_AMOUNT)
            self._scroll_anchor -= direction * steps * SCROLL_SENSITIVITY
            self.scroll_direction = direction * SCROLL_DIRECTION
            self._scroll_shown_until = now + FEEDBACK_SECONDS / 2
            self.action = "SCROLL UP" if self.scroll_direction > 0 else "SCROLL DOWN"
