# test_matrix.py - Testet die 8x8 LED Matrix
#
# Zeigt alle Animationen nacheinander.

import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.matrix_display import MatrixDisplay
import config


def main():
    print("=" * 50)
    print("  MATRIX TEST (8x8)")
    print("=" * 50)

    m = MatrixDisplay(
        spi_port=config.MATRIX_SPI_PORT,
        spi_device=config.MATRIX_SPI_DEVICE,
        rotation=config.MATRIX_ROTATION,
        brightness=config.MATRIX_BRIGHTNESS,
    )

    if not m.enabled:
        print("FEHLER: Matrix nicht verfuegbar.")
        print("Installieren: sudo pip3 install luma.led_matrix")
        return

    tests = [
        ("Welcome (Pfeil + Chip pulsiert)", 5.0, m.show_welcome),
        ("Karte akzeptiert (Checkmark)",    2.0, m.show_card_accepted),
        ("Idle (7 blinkt)",                 5.0, m.show_idle),
        ("SPIN-Animation",                  2.0, lambda: m.animate_spin(1.5)),
        ("WIN (Smiley + Herz)",             3.0, lambda: m.show_win(2.5)),
        ("JACKPOT (Dollar blinkt)",         4.0, lambda: m.show_jackpot(3.5)),
        ("LOSE (Sad-Face)",                 2.0, lambda: m.show_lose(1.5)),
        ("GAME OVER (Totenkopf)",           4.0, m.show_game_over),
        ("Bet-Change zeigen (Einsatz=50)",  1.5, lambda: m.show_bet_change(50)),
        ("LOGOUT (BYE Laufschrift)",        4.0, m.show_logout),
    ]

    try:
        for label, wait, func in tests:
            print(">> {}".format(label))
            func()
            time.sleep(wait)
        m.clear()
        print()
        print("=== Matrix-Test abgeschlossen ===")
    except KeyboardInterrupt:
        print()
        print("Abgebrochen.")
    finally:
        m.cleanup()


if __name__ == "__main__":
    main()
