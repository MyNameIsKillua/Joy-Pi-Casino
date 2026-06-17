# test_buttons.py - Findet heraus welcher Joy-Pi Button welchen GPIO-Pin nutzt.
#
# Usage:
#   python3 test_buttons.py
#   Dann jeden Button einzeln druecken - der Pin wird geprintet.
#   STRG+C zum Beenden.

import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import RPi.GPIO as GPIO


# Alle GPIO-Pins die auf dem Joy-Pi als Button / Joystick / Taster belegt
# sein KOENNTEN. Wir scannen sie alle und gucken welcher auf LOW geht.
# (Joy-Pi nutzt Pull-Ups -> gedrueckt = LOW)
CANDIDATE_PINS = [
    4, 5, 6, 12, 13, 16, 17, 19, 20, 21, 22, 23, 24, 25, 26, 27,
]

# Pins die wir NICHT anfassen (I2C, SPI, UART, Buzzer etc.)
BLOCKED = {
    2, 3,        # I2C (SDA/SCL)
    7, 8, 9, 10, 11,   # SPI (fuer RFID)
    14, 15,      # UART
    18,          # Buzzer (config.py)
}


def main():
    pins = [p for p in CANDIDATE_PINS if p not in BLOCKED]

    print("=" * 60)
    print("  JOY-PI BUTTON SCANNER")
    print("=" * 60)
    print()
    print("Druecke nacheinander JEDEN Button den du benutzen willst.")
    print("Der GPIO-Pin wird dir angezeigt sobald er reagiert.")
    print()
    print("Scan auf Pins: {}".format(pins))
    print()
    print("STRG+C zum Beenden.")
    print("-" * 60)
    print()

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    for pin in pins:
        try:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        except Exception as e:
            print("Pin {} konnte nicht initialisiert werden: {}".format(pin, e))

    last_state = {pin: 1 for pin in pins}

    try:
        while True:
            for pin in pins:
                try:
                    state = GPIO.input(pin)
                except Exception:
                    continue
                # Flanke von HIGH (1) auf LOW (0) = gedrueckt
                if state == 0 and last_state[pin] == 1:
                    print(">>> GPIO {:>2}  GEDRUECKT".format(pin))
                elif state == 1 and last_state[pin] == 0:
                    print("    GPIO {:>2}  losgelassen".format(pin))
                last_state[pin] = state
            time.sleep(0.02)
    except KeyboardInterrupt:
        print()
        print("Scanner beendet.")
    finally:
        GPIO.cleanup()


if __name__ == "__main__":
    main()
