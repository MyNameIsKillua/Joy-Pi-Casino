# test_lcd_debug.py - Diagnose-Script fuer das LCD
#
# Zeigt dauerhaft schwarze Kaestchen bzw. Text an,
# damit du in Ruhe am Kontrast-Poti drehen kannst.

import time
import sys

try:
    from RPLCD.i2c import CharLCD
except ImportError:
    print("FEHLER: RPLCD nicht installiert. Mit 'sudo pip3 install RPLCD' installieren.")
    sys.exit(1)

ADDRESS = 0x21


def try_config(expander, charmap_name):
    print()
    print("=" * 50)
    print("Teste: expander={}, charmap={}".format(expander, charmap_name))
    print("=" * 50)
    try:
        lcd = CharLCD(
            i2c_expander=expander,
            address=ADDRESS,
            port=1,
            cols=16,
            rows=2,
            charmap=charmap_name,
            backlight_enabled=True
        )
        lcd.backlight_enabled = True
        lcd.clear()

        # Erst komplett schwarze Bloecke (alle Pixel an) zum Kontrast einstellen
        print("-> ZEIGE: schwarze Bloecke (5 Sek) -> Kontrast-Poti drehen!")
        lcd.cursor_pos = (0, 0)
        lcd.write_string("\xFF" * 16)
        lcd.cursor_pos = (1, 0)
        lcd.write_string("\xFF" * 16)
        time.sleep(5)

        # Dann Text
        print("-> ZEIGE: Text 'HELLO JOY-PI' (5 Sek)")
        lcd.clear()
        lcd.write_string("HELLO JOY-PI")
        lcd.cursor_pos = (1, 0)
        lcd.write_string("1234567890ABCDEF")
        time.sleep(5)

        # Cursor und Blink zum sehen dass das LCD lebt
        print("-> ZEIGE: Cursor + Blink an Position 0,0 (5 Sek)")
        lcd.clear()
        lcd.cursor_mode = 'blink'
        time.sleep(5)
        lcd.cursor_mode = 'hide'

        lcd.clear()
        lcd.close()
        return True
    except Exception as e:
        print("FEHLER mit dieser Konfiguration: {}".format(e))
        return False


def main():
    print("LCD DIAGNOSE-TOOL")
    print("================")
    print()
    print("Es werden mehrere Konfigurationen nacheinander getestet.")
    print("Beobachte das LCD und drehe waehrend der 'schwarze Bloecke'-Phase")
    print("das Kontrast-Poti auf dem LCD1602-Driver langsam in BEIDE Richtungen")
    print("(evtl. mehrere ganze Umdrehungen noetig!)")
    print()
    input("Druecke ENTER zum Starten...")

    # Verschiedene Kombinationen durchprobieren
    configs = [
        ('PCF8574', 'A02'),
        ('PCF8574', 'A00'),
    ]

    for expander, charmap in configs:
        try_config(expander, charmap)

    print()
    print("=== Diagnose abgeschlossen ===")
    print("Welche Konfiguration hat Text angezeigt?")


if __name__ == "__main__":
    main()
