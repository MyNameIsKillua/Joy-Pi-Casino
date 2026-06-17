# config.py - Zentrale Konfiguration fuer die Slot-Maschine

# ==========================================
# GPIO PINS (BCM Nummerierung)
# ==========================================
# ACHTUNG: Bitte aus Joy-Pi Handbuch verifizieren!

# Gruene Buttons (verifiziert per test_buttons.py)
BTN_SPIN = 25            # 1 Spin ausloesen
BTN_AUTOSPIN = 19        # Autospin toggle
BTN_BET_UP = 26          # Einsatz erhoehen
BTN_BET_DOWN = 13        # Einsatz verringern

# Buzzer
BUZZER_PIN = 18

# 8x8 LED-Matrix (MAX7219 ueber SPI)
# Auf Joy-Pi: SPI0, Chip-Select CE1 = GPIO 7 (der RFID nutzt CE0)
MATRIX_SPI_PORT = 0
MATRIX_SPI_DEVICE = 1     # CE1
MATRIX_ROTATION = 2       # 0..3 falls die Orientierung nicht stimmt
MATRIX_BRIGHTNESS = 4     # 0..15 (4 ist angenehm)

# RGB LEDs (Format: (R_pin, G_pin, B_pin))
RGB_LEDS = [
    # anpassen wenn du die Anzahl + Pins kennst
]
RGB_COMMON_ANODE = True

# ==========================================
# I2C ADRESSEN
# ==========================================
# 16x2 LCD Display ueber I2C
LCD_ADDRESS = 0x21
LCD_PORT = 1
LCD_EXPANDER = 'PCF8574'    # 'PCF8574' oder 'MCP23008'
LCD_CHARMAP = 'A02'         # 'A00' oder 'A02'
LCD_COLS = 16
LCD_ROWS = 2
LCD_ENABLED = True          # Set False um LCD zu deaktivieren

# ==========================================
# SPIEL-EINSTELLUNGEN - 5x3 SLOT MACHINE
# ==========================================
START_BALANCE = 1000

BET_LEVELS = [0.10, 0.25, 0.50, 1, 2, 5, 10, 20, 50, 100, 200, 500]
DEFAULT_BET = 10

# 5x3 Grid: 5 Walzen, 3 Reihen
NUM_REELS = 5
NUM_ROWS = 3
NUM_PAYLINES = 9  # Anzahl aktiver Gewinnlinien

# Symbole mit relativer Wahrscheinlichkeit
# Hoeher = haeufiger, Niedriger = seltener (wertvoller)
SYMBOLS = {
    'CHERRY': 32,     # Haeufig, niedriger Wert
    'BELL':   26,     # Mittel
    'STAR':   20,     # Haeufiger nun
    'SEVEN':  10,     # Selten, Jackpot-Symbol!
    'WILD':   7,      # Wild: ersetzt alle ausser BONUS
    'BONUS':  5,      # Scatter: 3+ gibt Freispiele
}

# Buchstaben-Darstellung fuer LCD
SYMBOL_LCD = {
    'CHERRY': 'C',
    'BELL':   'B',
    'STAR':   '*',
    'SEVEN':  '7',
    'WILD':   'W',
    'BONUS':  '+',
}

# Payout-Tabelle: {symbol: {konsekutive_anzahl: multiplikator}}
# Gewinne werden von LINKS nach RECHTS auf Paylines geprueft
# Mindestens 3 gleiche Symbole hintereinander fuer Gewinn
PAYOUTS = {
    'CHERRY': {3: 1.5,   4: 3.5,   5: 10.0},    # Niedriger Wert
    'BELL':   {3: 3.0,   4: 7.0,   5: 20.0},    # Mittel
    'STAR':   {3: 5.0,   4: 12.0,  5: 40.0},    # Gut
    'SEVEN':  {3: 10.0,  4: 35.0,  5: 150.0},   # Jackpot!
    'WILD':   {3: 10.0,  4: 35.0,  5: 200.0},   # Mega-Jackpot
}

# ==========================================
# BONUS-FEATURES
# ==========================================

# Multiplikator-Stufen (Streak-basiert)
# Bei aufeinanderfolgendem Gewinn steigt der Multiplikator
MULTIPLIER_LEVELS = [1.0, 1.3, 1.7, 2.2, 2.8]

# Freispiele durch BONUS/Scatter-Symbol (irgendwo im 5x3 Grid)
FREE_SPINS_TABLE = {
    3: 8,     # 3x BONUS = 8 Freispiele
    4: 12,    # 4x BONUS = 12 Freispiele
    5: 18,    # 5x BONUS = 18 Freispiele
}

# Super-Multiplikator-Runde
SUPER_MULTI_MIN_SPINS = 25    # Fruehestens nach 25 Spins
SUPER_MULTI_MAX_SPINS = 40    # Spaetestens nach 40 Spins
SUPER_MULTI_DURATION = 4      # Wie viele Spins die Runde dauert
SUPER_MULTI_FACTOR = 2.0      # Multiplikator wird verdoppelt

# ==========================================
# PFADE
# ==========================================
DB_PATH = 'db/wallets.db'
SOUND_PATH = 'sounds/'
