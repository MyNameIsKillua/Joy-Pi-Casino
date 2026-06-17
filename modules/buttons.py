# modules/buttons.py - Button-Handler fuer die Slot-Maschine
#
# Nutzt Polling + Software-Debounce (keine GPIO-Interrupts).
# Jeder Button liefert pro Druck genau EIN Event (Flanke HIGH -> LOW),
# auch wenn der User laenger drueckt.
#
# Zusaetzlich: Autorepeat fuer BET_UP/BET_DOWN wenn man haelt,
# damit man den Einsatz schnell hochkurbeln kann.

import time

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    print("[BTN] WARNUNG: RPi.GPIO nicht verfuegbar.")


# Event-Namen
EVENT_SPIN = 'spin'
EVENT_AUTOSPIN = 'autospin'
EVENT_BET_UP = 'bet_up'
EVENT_BET_DOWN = 'bet_down'


class ButtonManager:
    """
    Pollt die Buttons und liefert Events.

    Usage:
        btns = ButtonManager(spin=25, autospin=19, bet_up=26, bet_down=13)
        while True:
            for event in btns.poll():
                if event == EVENT_SPIN: ...
    """

    # Debounce: minimale Zeit zwischen zwei Events fuer denselben Button
    DEBOUNCE_SEC = 0.05

    # Autorepeat fuer BET: nach HOLD_DELAY anfangen, dann alle REPEAT_INTERVAL
    HOLD_DELAY = 0.6
    REPEAT_INTERVAL = 0.15

    # Welche Buttons duerfen autorepeaten (halten = wiederholen)?
    AUTOREPEAT_EVENTS = {EVENT_BET_UP, EVENT_BET_DOWN}

    def __init__(self, spin, autospin, bet_up, bet_down):
        self.pins = {
            EVENT_SPIN:     spin,
            EVENT_AUTOSPIN: autospin,
            EVENT_BET_UP:   bet_up,
            EVENT_BET_DOWN: bet_down,
        }
        # letzter bekannter Zustand (1 = nicht gedrueckt, 0 = gedrueckt)
        self._last_state = {e: 1 for e in self.pins}
        # Zeitpunkt der letzten Flanke pro Button (Debounce)
        self._last_change = {e: 0.0 for e in self.pins}
        # Zeitpunkt ab dem der Button gedrueckt gehalten wird
        self._press_started = {e: None for e in self.pins}
        # Zeitpunkt an dem das letzte Autorepeat-Event gefeuert wurde
        self._last_repeat = {e: 0.0 for e in self.pins}

        self.enabled = GPIO_AVAILABLE
        if not self.enabled:
            return

        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        for pin in self.pins.values():
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    def poll(self):
        """
        Prueft alle Buttons einmal. Gibt eine Liste von Events zurueck
        (leer falls nichts passiert). Sollte regelmaessig aufgerufen werden
        (z.B. alle 20-50ms).
        """
        events = []
        if not self.enabled:
            return events

        now = time.monotonic()

        for event, pin in self.pins.items():
            try:
                state = GPIO.input(pin)
            except Exception:
                continue

            last = self._last_state[event]

            # Flanke: HIGH -> LOW (Button gedrueckt)
            if last == 1 and state == 0:
                if now - self._last_change[event] >= self.DEBOUNCE_SEC:
                    events.append(event)
                    self._last_change[event] = now
                    self._press_started[event] = now
                    self._last_repeat[event] = now
                self._last_state[event] = 0

            # Flanke: LOW -> HIGH (losgelassen)
            elif last == 0 and state == 1:
                if now - self._last_change[event] >= self.DEBOUNCE_SEC:
                    self._last_change[event] = now
                self._last_state[event] = 1
                self._press_started[event] = None

            # Gedrueckt gehalten -> Autorepeat fuer BET
            elif last == 0 and state == 0:
                if event in self.AUTOREPEAT_EVENTS:
                    started = self._press_started[event]
                    if started is not None and (now - started) >= self.HOLD_DELAY:
                        if (now - self._last_repeat[event]) >= self.REPEAT_INTERVAL:
                            events.append(event)
                            self._last_repeat[event] = now

        return events

    def is_pressed(self, event):
        """True wenn der Button aktuell gedrueckt ist."""
        if not self.enabled:
            return False
        return self._last_state.get(event, 1) == 0

    def wait_for_any(self, timeout=None, poll_interval=0.03):
        """
        Blockiert bis IRGENDEIN Button gedrueckt wird. Gibt das Event zurueck,
        oder None bei Timeout.
        """
        if not self.enabled:
            return None
        start = time.monotonic()
        while True:
            events = self.poll()
            if events:
                return events[0]
            if timeout is not None and (time.monotonic() - start) >= timeout:
                return None
            time.sleep(poll_interval)

    def cleanup(self):
        if self.enabled:
            try:
                GPIO.cleanup()
            except Exception:
                pass
