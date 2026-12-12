"""GestureMouse - Advanced AI Virtual Mouse.

Usage:
    python main.py          normal mode (controls your real mouse)
    python main.py --test   test mode (shows gestures, mouse is NOT moved)
"""

import argparse
import sys
import traceback

from hand_tracking import run


def print_controls():
    print("=" * 55)
    print("          GestureMouse - AI Virtual Mouse")
    print("=" * 55)
    print("\nGESTURE CONTROLS")
    print("Index finger only          : Move cursor")
    print("Thumb + index pinch once   : Left click")
    print("Thumb + index pinch twice  : Double click")
    print("Thumb + middle pinch       : Right click")
    print("Index + middle fingers     : Scroll (move hand up/down)")
    print("Thumb + ring pinch (hold)  : Drag and drop")
    print("Open palm                  : Pause")
    print("Fist                       : Resume")
    print("Q                          : Quit")
    print("\nSafety: move the real mouse to the top-left corner to emergency-stop.")


def main():
    parser = argparse.ArgumentParser(description="GestureMouse - AI virtual mouse")
    parser.add_argument(
        "--test",
        action="store_true",
        help="gesture-testing mode: show detected gestures without controlling the mouse",
    )
    args = parser.parse_args()

    print_controls()
    print("\nStarting GestureMouse" + (" in TEST mode (mouse disabled)..." if args.test else "..."))

    try:
        run(test_mode=args.test)
    except KeyboardInterrupt:
        print("\nStopped by user (Ctrl+C).")
    except (FileNotFoundError, RuntimeError) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        return 1
    except Exception:
        print("\nUnexpected error:", file=sys.stderr)
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
