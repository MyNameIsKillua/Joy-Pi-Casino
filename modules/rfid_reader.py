# modules/rfid_reader.py - RFID Reader (MFRC522) Steuerung

try:
    from mfrc522 import MFRC522
    import RPi.GPIO as GPIO
    HARDWARE_AVAILABLE = True
except (ImportError, RuntimeError):
    HARDWARE_AVAILABLE = False
    print("[RFID] WARNUNG: Hardware-Bibliotheken nicht verfuegbar (nur auf Pi benutzbar)")


class RFIDReader:
    """
    Wrapper fuer den MFRC522 RFID Reader auf dem Joy-Pi.
    """

    def __init__(self):
        if not HARDWARE_AVAILABLE:
            raise RuntimeError("RFID-Reader kann nur auf dem Raspberry Pi genutzt werden!")
        self.reader = MFRC522()

    def read_uid(self):
        """Versucht eine Karte zu lesen (non-blocking). UID als String oder None."""
        (status, tag_type) = self.reader.MFRC522_Request(self.reader.PICC_REQIDL)
        if status != self.reader.MI_OK:
            return None

        (status, uid) = self.reader.MFRC522_Anticoll()
        if status != self.reader.MI_OK:
            return None

        return "-".join(str(b) for b in uid)

    def is_card_present(self):
        """Prueft ob eine Karte vorhanden ist (non-blocking)."""
        return self.read_uid() is not None

    def wait_for_card(self, timeout=None):
        """Blockiert bis Karte aufgelegt wird."""
        import time
        start = time.time()
        while True:
            uid = self.read_uid()
            if uid is not None:
                return uid
            if timeout is not None and (time.time() - start) > timeout:
                return None
            time.sleep(0.1)

    def cleanup(self):
        if HARDWARE_AVAILABLE:
            GPIO.cleanup()
