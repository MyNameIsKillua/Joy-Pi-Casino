#!/usr/bin/env python3
# test_lcd.py - Test fuer das LCD Display Modul
#
# Testet alle LCD Funktionen nacheinander

import time
import sys

sys.path.insert(0, '.')
from modules.lcd_display import LCDDisplay


def main():
    print("[TEST] LCD Display Test startet...")
    
    # LCD initialisieren
    lcd = LCDDisplay(i2c_address=0x21, i2c_port=1, expander='PCF8574', charmap='A02')
    
    if not lcd.lcd:
        print("[TEST] LCD ist nicht verfuegbar, aber Tests ausgeben:")
    
    try:
        # Test 1: Einfacher Text
        print("\n[TEST 1] Einfacher Text")
        lcd.show_text("HELLO", "JOY-PI CASINO")
        time.sleep(2)
        
        # Test 2: Spieler-Info
        print("[TEST 2] Spieler-Info")
        lcd.show_player_info("MaxMustermann", 100.50, bet=5.0)
        time.sleep(2)
        
        # Test 3: Spin-Nachricht
        print("[TEST 3] Spin-Nachricht")
        for i in range(3):
            lcd.show_spin_message("SPINNING...", str(i+1))
            time.sleep(0.5)
        
        # Test 4: Win-Nachricht
        print("[TEST 4] Win-Nachricht")
        lcd.show_win_message(50.0)
        time.sleep(2)
        
        # Test 5: Lose-Nachricht
        print("[TEST 5] Lose-Nachricht")
        lcd.show_lose_message()
        time.sleep(2)
        
        # Test 6: Jackpot-Nachricht
        print("[TEST 6] Jackpot-Nachricht")
        lcd.show_jackpot_message(999.99)
        time.sleep(2)
        
        # Test 7: Game Menu
        print("[TEST 7] Game Menu")
        lcd.show_game_menu("SLOTS", "Waehle jetzt!")
        time.sleep(2)
        
        # Test 8: Scrolling Text
        print("[TEST 8] Scrolling Text")
        lcd.scroll_text("Willkommen im Casino! Viel Spass beim Spielen!", speed=0.1, duration=3)
        
        # Test 9: Loading Animation
        print("[TEST 9] Loading Animation")
        lcd.animate_loading(duration=2.0)
        
        # Test 10: Countdown
        print("[TEST 10] Countdown")
        lcd.animate_countdown(start=3)
        
        # Test 11: Blinking
        print("[TEST 11] Blinking")
        lcd.blink("BLINK!", "TEST", times=3, speed=0.3)
        
        # Abschliessend: Clear
        print("[TEST 12] Clear")
        lcd.clear()
        time.sleep(1)
        
        print("\n[TEST] Alle Tests abgeschlossen!")
        
    except KeyboardInterrupt:
        print("\n[TEST] Unterbrochen")
    finally:
        lcd.cleanup()


if __name__ == "__main__":
    main()
