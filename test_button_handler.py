# test_button_handler.py - Testet den ButtonManager
#
# Zeigt Events live im Terminal:
#   SPIN     wenn du Spin-Button drueckst
#   AUTOSPIN wenn du Autospin-Button drueckst
#   BET+     wenn du Bet-Up drueckst (und wiederholt bei Halten)
#   BET-     wenn du Bet-Down drueckst (und wiederholt bei Halten)

import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.buttons import (
    ButtonManager,
    EVENT_SPIN, EVENT_AUTOSPIN, EVENT_BET_UP, EVENT_BET_DOWN,
)
import config


LABEL = {
    EVENT_SPIN:     "SPIN",
    EVENT_AUTOSPIN: "AUTOSPIN",
    EVENT_BET_UP:   "BET+",
    EVENT_BET_DOWN: "BET-",
}


def main():
    print("=" * 50)
    print("  BUTTON HANDLER TEST")
    print("=" * 50)
    print()
    print("Pins:")
    print("  SPIN     -> GPIO {}".format(config.BTN_SPIN))
    print("  AUTOSPIN -> GPIO {}".format(config.BTN_AUTOSPIN))
    print("  BET+     -> GPIO {}".format(config.BTN_BET_UP))
    print("  BET-     -> GPIO {}".format(config.BTN_BET_DOWN))
    print()
    print("Druecke die Buttons. BET+/BET- gehalten = Autorepeat.")
    print("STRG+C zum Beenden.")
    print("-" * 50)

    btns = ButtonManager(
        spin=config.BTN_SPIN,
        autospin=config.BTN_AUTOSPIN,
        bet_up=config.BTN_BET_UP,
        bet_down=config.BTN_BET_DOWN,
    )

    if not btns.enabled:
        print("FEHLER: RPi.GPIO nicht verfuegbar.")
        return

    counter = 0
    try:
        while True:
            events = btns.poll()
            for ev in events:
                counter += 1
                print("  [{:>3}] {}".format(counter, LABEL.get(ev, ev)))
            time.sleep(0.02)
    except KeyboardInterrupt:
        print()
        print("Test beendet.")
    finally:
        btns.cleanup()


if __name__ == "__main__":
    main()
