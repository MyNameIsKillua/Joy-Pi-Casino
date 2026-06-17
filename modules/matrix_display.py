# modules/matrix_display.py - 8x8 LED Matrix Display (MAX7219) Steuerung
#
# Zeigt Animationen fuer verschiedene Slot-Maschinen-Phasen.
# Animationen laufen in einem Hintergrund-Thread, damit der Haupt-Loop nicht blockiert.
#
# Benoetigt: sudo pip3 install luma.led_matrix

import random
import threading
import time

try:
    from luma.core.interface.serial import spi, noop
    from luma.core.render import canvas
    from luma.led_matrix.device import max7219
    from luma.core.legacy import text as legacy_text, show_message
    from luma.core.legacy.font import proportional, CP437_FONT, TINY_FONT
    MATRIX_AVAILABLE = True
except ImportError:
    MATRIX_AVAILABLE = False
    print("[MATRIX] WARNUNG: luma.led_matrix nicht installiert.")
    print("[MATRIX] Installieren mit: sudo pip3 install luma.led_matrix")


# ============ 8x8 Icon-Patterns ============
# Alle Icons sind in ihrer NATUERLICHEN Ausrichtung definiert (wie man sie
# auf Papier zeichnen wuerde, Zeile 0 = oben).
#
# Die Funktion _get_pixels(icon) rotiert das Icon automatisch um 1 Schritt
# (90 Grad CW) nach rechts, damit es bei MATRIX_ROTATION=2 korrekt erscheint.
#
# AUSNAHME: ICON_ARROW_LOGIN wird separat behandelt und zeigt nach
# rechts-unten (diagonal).

# Smiley (natuerliche Ausrichtung)
ICON_SMILEY = [
    "00111100",
    "01000010",
    "10100101",
    "10000001",
    "10100101",
    "10011001",
    "01000010",
    "00111100",
]

# Sad Face (natuerliche Ausrichtung)
ICON_SAD = [
    "00111100",
    "01000010",
    "10100101",
    "10000001",
    "10011001",
    "10100101",
    "01000010",
    "00111100",
]

# Dollar (natuerliche Ausrichtung)
ICON_DOLLAR = [
    "00011000",
    "00111110",
    "01011000",
    "00111100",
    "00011010",
    "01111100",
    "00011000",
    "00000000",
]

# Sieben (natuerliche Ausrichtung)
ICON_SEVEN = [
    "11111110",
    "00000110",
    "00001100",
    "00011000",
    "00110000",
    "00110000",
    "00110000",
    "00000000",
]

# Check / Haekchen (natuerliche Ausrichtung)
ICON_CHECK = [
    "00000000",
    "00000001",
    "00000011",
    "10000110",
    "11001100",
    "01111000",
    "00110000",
    "00000000",
]

# X (punktsymmetrisch - Rotation aendert nichts)
ICON_X = [
    "10000001",
    "01000010",
    "00100100",
    "00011000",
    "00011000",
    "00100100",
    "01000010",
    "10000001",
]

# Pfeil fuer Login - zeigt nach UNTEN
# (wird NICHT extra rotiert, ist direkt fertig)
ICON_ARROW_LOGIN = [
    "00011000",
    "00011000",
    "00011000",
    "00011000",
    "11111111",
    "01111110",
    "00111100",
    "00011000",
]

# Bonus/Geschenk Symbol (natuerliche Ausrichtung)
ICON_BONUS = [
    "00011000",
    "11111111",
    "10000001",
    "11111111",
    "10011001",
    "10011001",
    "10011001",
    "11111111",
]

# Totenkopf (natuerliche Ausrichtung)
ICON_SKULL = [
    "00111100",
    "01111110",
    "11011011",
    "11111111",
    "11111111",
    "01111110",
    "01011010",
    "00000000",
]

# Herz (natuerliche Ausrichtung)
ICON_HEART = [
    "00000000",
    "01100110",
    "11111111",
    "11111111",
    "01111110",
    "00111100",
    "00011000",
    "00000000",
]

# Chip (punktsymmetrisch - Rotation aendert nichts)
ICON_CHIP = [
    "00111100",
    "01111110",
    "11011011",
    "10111101",
    "10111101",
    "11011011",
    "01111110",
    "00111100",
]

# Kirsche (natuerliche Ausrichtung)
ICON_CHERRY = [
    "00000110",
    "00001100",
    "00011000",
    "00111100",
    "01111110",
    "11111111",
    "11111111",
    "01111110",
]

# Glocke (natuerliche Ausrichtung)
ICON_BELL = [
    "00011000",
    "00111100",
    "01111110",
    "01111110",
    "11111111",
    "11111111",
    "00000000",
    "00011000",
]

# Stern (natuerliche Ausrichtung)
ICON_STAR = [
    "00011000",
    "00011000",
    "11111111",
    "01111110",
    "00111100",
    "01111110",
    "01100110",
    "11000011",
]


def _pattern_to_pixels(pattern):
    """Wandelt die String-Pattern in (x,y)-Liste der gesetzten Pixel um."""
    pixels = []
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch == '1':
                pixels.append((x, y))
    return pixels


def _invert_pixels(pixels):
    """Gibt alle Pixel zurueck die NICHT in der Liste sind."""
    all_pixels = {(x, y) for x in range(8) for y in range(8)}
    return list(all_pixels - set(pixels))


def _rotate_pattern(pattern, steps):
    """
    Rotiert ein 8x8 Pattern um 90*steps Grad im Uhrzeigersinn.
    steps: 0, 1, 2, 3 (oder negativ).
    """
    steps = steps % 4
    result = [list(row) for row in pattern]
    for _ in range(steps):
        new = [['0'] * 8 for _ in range(8)]
        for r in range(8):
            for c in range(8):
                new[c][7 - r] = result[r][c]
        result = new
    return ["".join(row) for row in result]


def _get_pixels(pattern, rotate_steps=3):
    """
    Gibt die Pixel-Liste fuer ein Icon zurueck.
    Standardmaessig wird das Icon um 3 Schritte (180 Grad CW) rotiert,
    damit es bei MATRIX_ROTATION=2 korrekt nach unten zeigt.
    Fuer den Login-Pfeil rotate_steps=0 uebergeben (schon fertig nach links).
    """
    rotated = _rotate_pattern(pattern, rotate_steps)
    return _pattern_to_pixels(rotated)


# ============================================================
# MatrixDisplay
# ============================================================
class MatrixDisplay:
    """
    Verwaltet die 8x8 MAX7219 LED Matrix mit Hintergrund-Animationen.
    """

    def __init__(self, spi_port=0, spi_device=1, rotation=0, brightness=4):
        self.enabled = MATRIX_AVAILABLE
        self.device = None
        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

        if not self.enabled:
            return

        try:
            serial = spi(port=spi_port, device=spi_device, gpio=noop())
            self.device = max7219(serial, rotation=rotation)
            self.device.contrast(max(0, min(15, brightness)) * 16)  # 0..240
            self._clear_device()
            print("[MATRIX] OK - SPI{}.{}  rotation={}".format(
                spi_port, spi_device, rotation))
        except Exception as e:
            print("[MATRIX] Init-Fehler: {}".format(e))
            self.enabled = False
            self.device = None

    # ---------- Low-level draw ----------
    def _clear_device(self):
        if self.device:
            with canvas(self.device) as draw:
                draw.rectangle(self.device.bounding_box, outline="black", fill="black")

    def _draw_pixels(self, pixels):
        """Zeichnet nur die angegebenen Pixel (alles andere aus)."""
        if not self.device:
            return
        try:
            with canvas(self.device) as draw:
                for x, y in pixels:
                    draw.point((x, y), fill="white")
        except Exception:
            pass

    def _draw_pattern(self, pattern):
        self._draw_pixels(_pattern_to_pixels(pattern))

    # ---------- Thread-Management ----------
    def _start_animation(self, target_func, *args):
        """Stoppt laufende Animation und startet eine neue im Hintergrund."""
        if not self.enabled:
            return
        self._stop_animation()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(
            target=target_func,
            args=(self._stop_event,) + args,
            daemon=True,
        )
        self._thread.start()

    def _stop_animation(self):
        """Stoppt die aktuell laufende Animation (blockiert kurz)."""
        if self._thread and self._thread.is_alive():
            self._stop_event.set()
            self._thread.join(timeout=0.3)
        self._thread = None

    # ============================================================
    # Public API: High-level Animationen
    # ============================================================
    def clear(self):
        self._stop_animation()
        self._clear_device()

    def show_welcome(self):
        """Idle-Animation: Pfeil + Chip pulsiert, wartet auf Karte."""
        self._start_animation(self._anim_welcome)

    def show_card_accepted(self):
        """Kurzer Check-Mark Blitz."""
        self._start_animation(self._anim_card_accepted)

    def show_idle(self):
        """Langweiliges Herumstehen im Spiel: '7' blinkt dezent."""
        self._start_animation(self._anim_idle_seven)

    def animate_spin(self, duration=1.4):
        """Zufalls-Pattern waehrend des Spins."""
        self._start_animation(self._anim_spin, duration)

    def show_win(self, duration=2.0):
        """Smiley pulst."""
        self._start_animation(self._anim_win, duration)

    def show_jackpot(self, duration=3.0):
        """Invertierendes '$' Blinken (sehr auffaellig)."""
        self._start_animation(self._anim_jackpot, duration)

    def show_lose(self, duration=1.2):
        """Sad-Face."""
        self._start_animation(self._anim_lose, duration)

    def show_game_over(self):
        """Totenkopf."""
        self._start_animation(self._anim_game_over)

    def show_logout(self):
        """BYE Laufschrift."""
        self._start_animation(self._anim_logout)

    def show_bet_change(self, bet):
        """Zeigt kurz den Einsatz als Zahl."""
        self._start_animation(self._anim_bet_change, bet)

    def cleanup(self):
        self._stop_animation()
        self._clear_device()

    # ============================================================
    # Animation-Implementierungen (laufen im Thread)
    # ============================================================

    def _anim_welcome(self, stop):
        """Pulsierender Login-Pfeil (rechts-unten) + gelegentlich Chip."""
        # Login-Pfeil ist bereits fertig (rotate_steps=0), kein Drehen
        arrow_px = _get_pixels(ICON_ARROW_LOGIN, rotate_steps=0)
        chip_px  = _get_pixels(ICON_CHIP)
        while not stop.is_set():
            # Pfeil blinkt 2s
            for _ in range(6):
                if stop.is_set():
                    return
                self._draw_pixels(arrow_px)
                if stop.wait(0.3):
                    return
                self._draw_pixels([])
                if stop.wait(0.1):
                    return
            # Chip 1s zwischendurch
            self._draw_pixels(chip_px)
            if stop.wait(1.0):
                return

    def _anim_card_accepted(self, stop):
        """Check-Mark kurz zeigen."""
        check = _get_pixels(ICON_CHECK)
        for _ in range(3):
            if stop.is_set():
                return
            self._draw_pixels(check)
            if stop.wait(0.2):
                return
            self._draw_pixels([])
            if stop.wait(0.1):
                return
        self._draw_pixels(check)
        stop.wait(0.5)

    def _anim_idle_seven(self, stop):
        """'7' dezent alle paar Sekunden blinken."""
        seven = _get_pixels(ICON_SEVEN)
        while not stop.is_set():
            self._draw_pixels(seven)
            if stop.wait(2.5):
                return
            self._draw_pixels([])
            if stop.wait(0.3):
                return

    def _anim_spin(self, stop, duration):
        """Zufallsmuster waehrend des Spins."""
        end = time.monotonic() + duration
        while time.monotonic() < end and not stop.is_set():
            pixels = [(random.randint(0, 7), random.randint(0, 7))
                      for _ in range(20)]
            self._draw_pixels(pixels)
            if stop.wait(0.08):
                return
        # Abschluss: kurz alles an
        self._draw_pixels([(x, y) for x in range(8) for y in range(8)])
        stop.wait(0.1)
        self._draw_pixels([])

    def _anim_win(self, stop, duration):
        """Smiley und Herz wechseln sich ab."""
        smiley = _get_pixels(ICON_SMILEY)
        heart  = _get_pixels(ICON_HEART)
        end = time.monotonic() + duration
        toggle = True
        while time.monotonic() < end and not stop.is_set():
            self._draw_pixels(smiley if toggle else heart)
            toggle = not toggle
            if stop.wait(0.35):
                return

    def _anim_jackpot(self, stop, duration):
        """$ blinkt invertierend, sehr auffaellig."""
        dollar     = _get_pixels(ICON_DOLLAR)
        inv_dollar = _invert_pixels(dollar)
        all_on     = [(x, y) for x in range(8) for y in range(8)]
        end = time.monotonic() + duration
        i = 0
        while time.monotonic() < end and not stop.is_set():
            phase = i % 4
            if phase == 0:
                self._draw_pixels(dollar)
            elif phase == 1:
                self._draw_pixels(all_on)
            elif phase == 2:
                self._draw_pixels(inv_dollar)
            else:
                self._draw_pixels([])
            i += 1
            if stop.wait(0.15):
                return

    def _anim_lose(self, stop, duration):
        """Sad-Face."""
        sad = _get_pixels(ICON_SAD)
        self._draw_pixels(sad)
        stop.wait(duration)

    def _anim_game_over(self, stop):
        """Totenkopf blinkt."""
        skull = _get_pixels(ICON_SKULL)
        while not stop.is_set():
            self._draw_pixels(skull)
            if stop.wait(0.7):
                return
            self._draw_pixels([])
            if stop.wait(0.3):
                return

    def _anim_logout(self, stop):
        """'BYE' Laufschrift."""
        if not self.device:
            return
        try:
            # show_message rendert die Schrift und scrollt
            show_message(self.device, "BYE", fill="white",
                         font=proportional(CP437_FONT), scroll_delay=0.06)
        except Exception:
            pass

    def _anim_bet_change(self, stop, bet):
        """Einsatz kurz als Zahl zeigen."""
        if not self.device:
            return
        try:
            # Kleine Zahl anzeigen (max 2-3 Zeichen passen auf 8x8)
            with canvas(self.device) as draw:
                text_str = str(int(bet))
                # TINY_FONT ist 3x5, passt gut
                legacy_text(draw, (0, 1), text_str, fill="white",
                            font=proportional(TINY_FONT))
        except Exception:
            pass
        stop.wait(0.8)
