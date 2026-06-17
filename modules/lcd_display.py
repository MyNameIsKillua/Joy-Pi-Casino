# modules/lcd_display.py - 16x2 I2C LCD Display fuer die Casino-Maschine
#
# Zeigt Spielernamen, Guthaben, Einsatz und Nachrichten an.
# Unterstuetzt verschiedene Game-States mit schoenen Layouts.

import time
import threading

try:
    from RPLCD.i2c import CharLCD
    HAS_LCD = True
except ImportError:
    HAS_LCD = False


class LCDDisplay:
    """16x2 I2C LCD Display mit Scroll-Support und Multi-Threading."""
    
    def __init__(self, i2c_address=0x21, i2c_port=1, expander='PCF8574', charmap='A02'):
        """
        I2C-Adressen testen und LCD initialisieren.
        - i2c_address: I2C Adresse des LCD (typisch 0x21)
        - i2c_port: I2C Bus Port (typisch 1)
        - expander: I2C Expander Typ ('PCF8574' oder 'MCP23008')
        - charmap: Character Map ('A00' oder 'A02')
        """
        self.lcd = None
        self.lock = threading.Lock()
        self.running = True
        self._scroll_thread = None
        
        if not HAS_LCD:
            print("[LCD] WARNUNG: RPLCD nicht installiert - LCD deaktiviert")
            return
        
        try:
            self.lcd = CharLCD(
                i2c_expander=expander,
                address=i2c_address,
                port=i2c_port,
                cols=16,
                rows=2,
                charmap=charmap,
                backlight_enabled=True
            )
            self.lcd.backlight_enabled = True
            self.lcd.clear()
            print("[LCD] Initialisiert auf 0x{:02x}".format(i2c_address))
        except Exception as e:
            print("[LCD] FEHLER beim Init: {} - LCD deaktiviert".format(e))
            self.lcd = None
    
    def _safe_write(self, func):
        """Thread-sicheres Schreiben auf LCD."""
        if not self.lcd:
            return
        with self.lock:
            try:
                func()
            except Exception as e:
                print("[LCD] Fehler: {}".format(e))
    
    def clear(self):
        """Loescht das LCD."""
        def _clear():
            self.lcd.clear()
        self._safe_write(_clear)
    
    def show_text(self, line1, line2):
        """
        Zeigt 2 Zeilen Text (max 16 Zeichen pro Zeile).
        Verkuerzt automatisch wenn zu lang.
        """
        line1 = str(line1)[:16].ljust(16)
        line2 = str(line2)[:16].ljust(16)
        
        def _write():
            self.lcd.cursor_pos = (0, 0)
            self.lcd.write_string(line1)
            self.lcd.cursor_pos = (1, 0)
            self.lcd.write_string(line2)
        
        self._safe_write(_write)
    
    def show_player_info(self, name, balance, bet=None):
        """
        Zeigt Spieler-Info:
        Zeile 1: [NAME]
        Zeile 2: Guthaben + Einsatz
        """
        name = name[:8].ljust(8) if name else "----    "
        
        if bet is not None:
            line2 = "E:{} B:{}".format(str(balance)[:5], str(bet)[:3]).ljust(16)
        else:
            line2 = "Balance: {}".format(str(balance)[:5]).ljust(16)
        
        self.show_text(name, line2)
    
    def show_spin_message(self, message="SPINNING...", counter=""):
        """Zeigt eine Nachricht waehrend des Spins."""
        line1 = message[:16].ljust(16)
        line2 = counter[:16].ljust(16)
        self.show_text(line1, line2)
    
    def show_win_message(self, amount):
        """Zeigt WIN-Nachricht mit Gewinn-Betrag."""
        line1 = "WIN!".ljust(16)
        line2 = "Gewinn: {}".format(str(amount)[:6]).ljust(16)
        self.show_text(line1, line2)
    
    def show_lose_message(self):
        """Zeigt LOSE-Nachricht."""
        line1 = "VERLOREN!".ljust(16)
        line2 = "Versuchen Sie es erneut!".ljust(16)
        self.show_text("VERLOREN!", "Neuer Versuch?".ljust(16))
    
    def show_jackpot_message(self, amount):
        """Zeigt JACKPOT-Nachricht mit grossem Gewinn."""
        line1 = "JACKPOT!!!".ljust(16)
        line2 = "{}EUR".format(str(amount)[:6]).ljust(16)
        self.show_text(line1, line2)
    
    def show_game_menu(self, game_name, description):
        """Zeigt ein Spiel-Menue."""
        game = game_name[:16].ljust(16)
        desc = description[:16].ljust(16)
        self.show_text(game, desc)
    
    def show_status(self, status_text):
        """Zeigt eine Status-Nachricht auf 2 Zeilen (scrollt wenn zu lang)."""
        if len(status_text) <= 16:
            self.show_text(status_text, "")
        else:
            # Scrolling Text
            self.scroll_text(status_text, speed=0.3)
    
    def scroll_text(self, text, speed=0.3, duration=3.0):
        """
        Scrollt Text horizontal ueber beide Zeilen.
        - text: Text der gescrollt wird
        - speed: Verzoegerung zwischen Frames (Sekunden)
        - duration: Max Dauer des Scrolls (Sekunden)
        """
        if not self.lcd:
            return
        
        # Text vorbereiten: " " + text + " " fuer smoothes Scrolling
        text = " " + text + " "
        start_time = time.time()
        
        for i in range(len(text)):
            if not self.running or (time.time() - start_time) > duration:
                break
            
            # Zeige 16 Zeichen ab Position i
            window = (text[i:i+16]).ljust(16)
            
            def _write():
                self.lcd.cursor_pos = (0, 0)
                self.lcd.write_string(window)
            
            self._safe_write(_write)
            time.sleep(speed)
    
    def animate_countdown(self, start=5):
        """Zeigt einen Countdown (5...4...3...)."""
        for i in range(start, -1, -1):
            self.show_text("Countdown...", str(i).ljust(16))
            time.sleep(0.8)
    
    def animate_loading(self, duration=2.0):
        """Zeigt eine Loading-Animation mit Punkten."""
        end_time = time.time() + duration
        frames = [".   ", "..  ", "... ", "...."]
        frame_idx = 0
        
        while time.time() < end_time:
            self.show_text("Bitte warten", frames[frame_idx % len(frames)].ljust(16))
            frame_idx += 1
            time.sleep(0.3)
    
    def blink(self, line1, line2, times=3, speed=0.3):
        """Blinkt Text mehrmals."""
        for _ in range(times):
            self.show_text(line1, line2)
            time.sleep(speed)
            self.clear()
            time.sleep(speed)
    
    def cleanup(self):
        """Cleanup: LCD ausschalten und freigeben."""
        self.running = False
        if self._scroll_thread:
            self._scroll_thread.join(timeout=1.0)
        
        def _cleanup():
            if self.lcd:
                self.lcd.backlight_enabled = False
                self.lcd.clear()
                self.lcd.close()
        
        self._safe_write(_cleanup)
        print("[LCD] Aufgeraeumt")
