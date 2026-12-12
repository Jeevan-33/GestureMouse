"""Computer mouse operations (PyAutoGUI wrapper).

All real mouse output goes through this class, so gesture code never talks
to PyAutoGUI directly. With ``dry_run=True`` nothing is sent to the OS,
which powers the safe ``--test`` mode.
"""

import time

import numpy as np
import pyautogui

from config import (
    CURSOR_DEADZONE_PIXELS,
    CURSOR_FRAME_MARGIN,
    MOUSE_SMOOTHING,
    PYAUTOGUI_PAUSE,
)

# If the cursor was not controlled for this long, restart smoothing from the
# real cursor position (the user may have moved the physical mouse).
_RESYNC_AFTER_SECONDS = 0.25


class MouseController:
    """Moves the cursor smoothly and performs clicks, drags and scrolls."""

    def __init__(self, smoothing=MOUSE_SMOOTHING, dry_run=False):
        self.dry_run = dry_run
        self.dragging = False

        # Emergency stop: slam the real mouse into the top-left corner.
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = PYAUTOGUI_PAUSE

        self.screen_width, self.screen_height = pyautogui.size()

        # Exponential smoothing factor: new = old + alpha * (target - old)
        self.alpha = 1.0 / max(1.0, float(smoothing))

        x, y = pyautogui.position()
        self._x = float(x)
        self._y = float(y)
        self._last_move_time = 0.0

    # ------------------------------------------------------------- cursor
    def _hand_to_screen(self, hand_x, hand_y):
        """Map a normalised hand position to clamped screen pixels."""
        low, high = CURSOR_FRAME_MARGIN, 1.0 - CURSOR_FRAME_MARGIN
        # Only the middle of the camera image is used, so the hand does not
        # have to leave the frame to reach the screen edges.
        screen_x = np.interp(hand_x, [low, high], [0, self.screen_width - 1])
        screen_y = np.interp(hand_y, [low, high], [0, self.screen_height - 1])
        # Stay 1px inside the screen: the top-left corner (0, 0) triggers the
        # PyAutoGUI failsafe, which should only happen on purpose.
        screen_x = float(np.clip(screen_x, 1, self.screen_width - 2))
        screen_y = float(np.clip(screen_y, 1, self.screen_height - 2))
        return screen_x, screen_y

    def move_cursor(self, hand_x, hand_y):
        """Move the cursor towards the hand position with smoothing."""
        now = time.monotonic()

        if now - self._last_move_time > _RESYNC_AFTER_SECONDS:
            if not self.dry_run:
                real_x, real_y = pyautogui.position()
                self._x, self._y = float(real_x), float(real_y)
        self._last_move_time = now

        target_x, target_y = self._hand_to_screen(hand_x, hand_y)
        new_x = self._x + self.alpha * (target_x - self._x)
        new_y = self._y + self.alpha * (target_y - self._y)

        # Ignore tiny changes: removes hand-tremor jitter.
        if (
            abs(new_x - self._x) < CURSOR_DEADZONE_PIXELS
            and abs(new_y - self._y) < CURSOR_DEADZONE_PIXELS
        ):
            return

        self._x, self._y = new_x, new_y
        if not self.dry_run:
            pyautogui.moveTo(int(new_x), int(new_y))

    # ------------------------------------------------------------- clicks
    def click_left(self):
        if not self.dry_run:
            pyautogui.click(button="left")

    def click_right(self):
        if not self.dry_run:
            pyautogui.click(button="right")

    def double_click(self):
        if not self.dry_run:
            pyautogui.doubleClick(button="left")

    # --------------------------------------------------------------- drag
    def start_drag(self):
        """Press and hold the left button."""
        if not self.dragging:
            if not self.dry_run:
                pyautogui.mouseDown(button="left")
            self.dragging = True

    def stop_drag(self):
        """Release the left button (the drop)."""
        if self.dragging:
            self._safe_mouse_up()
            self.dragging = False

    # ------------------------------------------------------------- scroll
    def scroll(self, amount):
        """Scroll the wheel: positive = up, negative = down."""
        if not self.dry_run:
            pyautogui.scroll(int(amount))

    # ------------------------------------------------------------- safety
    def _safe_mouse_up(self):
        """Release the left button, even if the failsafe corner is active."""
        if self.dry_run:
            return
        try:
            pyautogui.mouseUp(button="left")
        except pyautogui.FailSafeException:
            # The cursor sits in the failsafe corner. A stuck mouse button is
            # worse than a skipped check, so release once with it disabled.
            pyautogui.FAILSAFE = False
            try:
                pyautogui.mouseUp(button="left")
            finally:
                pyautogui.FAILSAFE = True

    def release_all(self):
        """Make sure no mouse button is left pressed."""
        self.dragging = False
        self._safe_mouse_up()
