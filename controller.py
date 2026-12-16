import ctypes
import os
import sys
import time

import cv2
import numpy as np
import pyautogui
from pynput import keyboard

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0

RESET = "\033[0m"
BOLD = "\033[1m"
RED = "\033[38;2;255;64;80m"
GREEN = "\033[38;2;64;230;120m"
PURPLE = "\033[38;2;176;92;255m"
BLUE = "\033[38;2;58;96;220m"

ANSI = False
SPIN = "|/-\\"
spin_index = 0


def enable_console():
    """Turn on colour and UTF-8 in Windows Command Prompt."""
    global ANSI

    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            if kernel32.SetConsoleMode(handle, mode.value | 0x0004):
                ANSI = True
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
    else:
        ANSI = True

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def paint(text, color):
    if not ANSI:
        return str(text)
    return f"{color}{text}{RESET}"


def say(*parts):
    print("".join(paint(text, color) for text, color in parts))


def spin():
    global spin_index
    glyph = SPIN[spin_index % len(SPIN)]
    spin_index += 1
    return glyph


def hide_cursor():
    if ANSI:
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()


def show_cursor():
    if ANSI:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def play_intro():
    hide_cursor()
    try:
        _draw_intro()
    finally:
        show_cursor()


def _draw_intro():
    os.system("cls" if os.name == "nt" else "clear")
    print()

    top = "        +--------------------------+"
    empty = "        |                          |"
    bottom = "        +--------------------------+"
    name = (
        paint("        |", BLUE)
        + paint("       ", BLUE)
        + paint("vvoofles", BOLD + PURPLE)
        + paint(" ", BLUE)
        + paint("1.0", BOLD + GREEN)
        + paint("       ", BLUE)
        + paint("|", BLUE)
    )

    print(paint(top, PURPLE))
    time.sleep(0.05)
    print(paint(empty, BLUE))
    time.sleep(0.05)
    print(name)
    time.sleep(0.08)
    print(paint(empty, BLUE))
    time.sleep(0.05)
    print(paint(bottom, RED))
    time.sleep(0.09)

    if ANSI:
        sys.stdout.write("\033[1A\r" + paint(bottom, PURPLE) + "\n")
        sys.stdout.flush()

    print()

POPUP_IMAGE = "verification.png"
YES_IMAGE = "yes_button.png"
OPEN_IMAGE = "open_pack.png"
REPACK_IMAGE = "repack.png"

POPUP_THRESHOLD = 0.85
YES_THRESHOLD = 0.85
OPEN_THRESHOLD = 0.85
REPACK_THRESHOLD = 0.85

SCAN_INTERVAL = 0.25
PACK_CLICK_INTERVAL = 1.0
MOUSE_MOVE_DURATION = 0

POPUP_GONE_CONFIRMATIONS = 3

# The popup is DETECTED at POPUP_THRESHOLD, but only counted as GONE below this
# lower value. Hovering over YES changes how the button looks, which can drop
# the match score a bit - this stops that from being mistaken for "popup closed"
# (which would send the script back to clicking Open Pack over your click).
POPUP_GONE_THRESHOLD = 0.6

# Prints extra info so you can see what the script is doing
DEBUG = True

# Global stop key - works even when another app is focused
STOP_KEY = keyboard.Key.f8
stop_requested = False


def on_key_press(key):
    global stop_requested

    if key == STOP_KEY:
        stop_requested = True
        return False  # stops the listener


listener = keyboard.Listener(on_press=on_key_press)


def app_dir():
    """Folder the exe (or this script) lives in, so images load from a desktop shortcut."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))

    return os.path.dirname(os.path.abspath(__file__))


def load_template(filename):
    image = cv2.imread(os.path.join(app_dir(), filename))

    if image is None:
        raise SystemExit(paint(f"  missing image   {filename}", RED))

    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def load_named(label, filename):
    image = load_template(filename)
    say(("  loaded    ", BLUE), (label, PURPLE))
    return image


enable_console()
play_intro()

popup = load_named("verification", POPUP_IMAGE)
yes_button = load_named("yes button", YES_IMAGE)
open_button = load_named("open pack", OPEN_IMAGE)
repack_button = load_named("repack", REPACK_IMAGE)

popup_h, popup_w = popup.shape
yes_h, yes_w = yes_button.shape
open_h, open_w = open_button.shape
repack_h, repack_w = repack_button.shape

print()
say(("  studio    ", BLUE), ("keep the game window in front", PURPLE))
say(("  stop      ", RED), ("mouse to the top-left corner", RED))
say(("  stop      ", RED), ("F8 from any window", RED))
say(("  stop      ", RED), ("CTRL+C while this window is focused", RED))
print()


def nudge_mouse():
    """
    Send a tiny REAL mouse movement (not just a cursor teleport).

    pyautogui.moveTo/moveRel only reposition the cursor, and some apps
    (Roblox included) ignore that until they get genuine mouse input.
    """
    if sys.platform == "win32":
        MOUSEEVENTF_MOVE = 0x0001
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, 3, 0, 0, 0)
        time.sleep(0.01)
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, -3, 0, 0, 0)
    else:
        pyautogui.moveRel(3, 0, duration=0)
        pyautogui.moveRel(-3, 0, duration=0)

    if DEBUG:
        say(("  input     ", BLUE), ("nudge sent", PURPLE))


def move_mouse(x, y):
    """Move the cursor, then ALWAYS follow with a real-input nudge."""
    pyautogui.moveTo(x, y, duration=MOUSE_MOVE_DURATION)
    nudge_mouse()


def capture_screen():
    screenshot = pyautogui.screenshot()

    return cv2.cvtColor(
        np.array(screenshot),
        cv2.COLOR_RGB2GRAY
    )


def find_template(screen, template):
    height, width = template.shape

    if height > screen.shape[0] or width > screen.shape[1]:
        return 0.0, None

    result = cv2.matchTemplate(
        screen,
        template,
        cv2.TM_CCOEFF_NORMED
    )

    _, confidence, _, location = cv2.minMaxLoc(result)

    if not np.isfinite(confidence):
        return 0.0, None

    return float(confidence), location


def handle_verification():
    print()
    say(("  +--------------------------+", RED))
    say(("  |", RED), ("   verification detected  ", BOLD + RED), ("|", RED))
    say(("  +--------------------------+", RED))
    print()

    mouse_positioned = False
    disappeared_count = 0

    while not stop_requested:
        screen = capture_screen()

        popup_confidence, popup_location = find_template(
            screen,
            popup
        )

        if DEBUG and mouse_positioned:
            say(
                (f"  {spin()} ", PURPLE),
                ("waiting   ", RED),
                ("your click    ", BLUE),
                (f"{popup_confidence:.3f}", GREEN),
            )

        # Check whether popup has disappeared
        if popup_confidence < POPUP_GONE_THRESHOLD:
            disappeared_count += 1

            if disappeared_count >= POPUP_GONE_CONFIRMATIONS:
                print()
                say(("  done      ", PURPLE), ("verification cleared", BLUE))
                say(("  return    ", BLUE), ("back to open pack", PURPLE))
                time.sleep(1)
                return

            time.sleep(SCAN_INTERVAL)
            continue

        disappeared_count = 0

        popup_x, popup_y = popup_location

        # Crop the detected popup
        roi = screen[
            popup_y:popup_y + popup_h,
            popup_x:popup_x + popup_w
        ]

        if yes_h > roi.shape[0] or yes_w > roi.shape[1]:
            say(("  error     ", RED), ("yes image is larger than the popup", RED))
            raise SystemExit

        yes_confidence, yes_location = find_template(
            roi,
            yes_button
        )

        if yes_confidence >= YES_THRESHOLD:
            if not mouse_positioned:
                yes_x, yes_y = yes_location

                centre_x = popup_x + yes_x + yes_w // 2
                centre_y = popup_y + yes_y + yes_h // 2

                say(
                    ("  yes       ", RED),
                    (f"{yes_confidence:.3f}", GREEN),
                )
                say(
                    ("  move      ", BLUE),
                    (f"{centre_x}, {centre_y}", GREEN),
                )

                start_time = time.perf_counter()

                # Moves, then sends real mouse input so the app registers
                # the hover without you having to move the mouse yourself
                move_mouse(centre_x, centre_y)

                movement_time = time.perf_counter() - start_time

                say(
                    ("  move      ", BLUE),
                    (f"{movement_time:.3f}s", GREEN),
                )
                say(("  hold      ", RED), ("waiting for your click", RED))

                mouse_positioned = True

        else:
            if not mouse_positioned:
                say(
                    (f"  {spin()} ", PURPLE),
                    ("yes       ", RED),
                    (f"{yes_confidence:.3f}", GREEN),
                )

        # Never click the verification button
        time.sleep(SCAN_INTERVAL)


pack_clicks = 0
repack_clicks = 0

try:
    say(("  live      ", PURPLE), ("vvoofles ", BOLD + PURPLE), ("1.0", BOLD + GREEN))
    say(("  run       ", BLUE), ("opening until ", PURPLE), ("F8", RED), (" or ", BLUE), ("CTRL+C", RED))
    print()
    listener.start()

    while not stop_requested:
        screen = capture_screen()

        # ALWAYS CHECK VERIFICATION FIRST
        popup_confidence, popup_location = find_template(
            screen,
            popup
        )

        if popup_confidence >= POPUP_THRESHOLD:
            handle_verification()

            # Restart loop after manual verification
            continue

        # Dismiss the repack glitch, then go back to opening packs
        repack_confidence, repack_location = find_template(
            screen,
            repack_button
        )

        if repack_confidence >= REPACK_THRESHOLD:
            repack_x, repack_y = repack_location

            centre_x = repack_x + repack_w // 2
            centre_y = repack_y + repack_h // 2

            say(
                ("  repack    ", PURPLE),
                (f"{repack_confidence:.3f}", GREEN),
            )
            say(
                ("  move      ", BLUE),
                (f"{centre_x}, {centre_y}", GREEN),
            )

            move_mouse(centre_x, centre_y)
            pyautogui.click()

            repack_clicks += 1

            say(("  clicked   ", PURPLE), ("repack", BLUE))
            print()

            time.sleep(PACK_CLICK_INTERVAL)
            continue

        # Look for Open Pack button
        open_confidence, open_location = find_template(
            screen,
            open_button
        )

        if open_confidence >= OPEN_THRESHOLD:
            open_x, open_y = open_location

            centre_x = open_x + open_w // 2
            centre_y = open_y + open_h // 2

            say(
                ("  pack      ", PURPLE),
                (str(pack_clicks + 1), GREEN),
            )
            say(
                ("  match     ", BLUE),
                (f"{open_confidence:.3f}", GREEN),
            )

            # Move to the Open Pack button (with nudge), then click it
            move_mouse(centre_x, centre_y)
            pyautogui.click()

            pack_clicks += 1

            say(("  opened    ", PURPLE), ("pack", BLUE))
            print()

            time.sleep(PACK_CLICK_INTERVAL)

        else:
            say(
                (f"  {spin()} ", PURPLE),
                ("waiting   ", BLUE),
                ("open pack    ", PURPLE),
                (f"{open_confidence:.3f}", GREEN),
            )
            time.sleep(SCAN_INTERVAL)

    print()
    say(("  stopped   ", RED), ("F8", BOLD + RED))

except KeyboardInterrupt:
    print()
    say(("  stopped   ", RED), ("CTRL+C", BOLD + RED))

except pyautogui.FailSafeException:
    print()
    say(("  stopped   ", RED), ("mouse in the top-left corner", BOLD + RED))

finally:
    listener.stop()
    show_cursor()

print()
say(("        +--------------------------+", PURPLE))
say(
    ("        |", BLUE),
    ("       ", BLUE),
    ("vvoofles ", BOLD + PURPLE),
    ("1.0", BOLD + GREEN),
    ("       ", BLUE),
    ("|", BLUE),
)
say(("        +--------------------------+", PURPLE))
print()
say(("  packs     ", BLUE), (str(pack_clicks), GREEN))
say(("  repacks   ", PURPLE), (str(repack_clicks), GREEN))
say(("  closed    ", BLUE), ("vvoofles ", PURPLE), ("1.0", GREEN))
print()