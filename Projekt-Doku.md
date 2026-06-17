# 🎰 Joy-Pi Casino — Project Documentation / Projektdokumentation

> 🌐 This document is **bilingual**. Scroll down for the **🇩🇪 deutsche Version**, or jump straight to it: [Deutsch](#-deutsch).
>
> 🇩🇪 **Language note:** The application itself — all menus, game text and on-screen
> output — runs entirely in **German**. This documentation is bilingual only to make
> the project easy to read internationally.

---

## 🇬🇧 English

A casino terminal built on a **Raspberry Pi 3 Model B** with the **Joy-Pi** education
kit. Players log in with an **RFID card**, their balance is stored in a local
**SQLite** wallet, and they can play five games using physical buttons, an LED
matrix and sound.

### Contents

- [1. Project report](#1-project-report)
  - [Motivation & goal](#motivation--goal)
  - [Concept & planning](#concept--planning)
  - [Implementation](#implementation)
  - [Challenges & solutions](#challenges--solutions)
  - [Status & limitations](#status--limitations)
  - [Possible future work](#possible-future-work)
- [2. Technical reference](#2-technical-reference)
  - [Hardware](#hardware)
  - [GPIO & bus configuration](#gpio--bus-configuration)
  - [Software & dependencies](#software--dependencies)
  - [Installation & running](#installation--running)
  - [Project structure](#project-structure)
  - [Architecture](#architecture)
  - [The games](#the-games)
  - [Wallet & database](#wallet--database)
  - [Configuration reference](#configuration-reference)
  - [Test & diagnostic scripts](#test--diagnostic-scripts)

---

## 1. Project report

### Motivation & goal

Joy-Pi Casino started as a hands-on way to learn **real hardware programming on the
Raspberry Pi**. The Joy-Pi kit bundles a lot of components — an RFID reader, buttons,
an 8×8 LED matrix, an LCD, a buzzer — and the goal was to bring as many of them
together into **one coherent, interactive product** instead of testing each in
isolation.

A casino terminal turned out to be the perfect theme:

- the **RFID card** becomes a personal player card and wallet,
- the **buttons** drive the games,
- the **LED matrix and sound** give feedback, and
- the **balance persists** between sessions in a database.

On top of the hardware side, it meant designing real game logic — paylines, payout
tables, return-to-player tuning, dealer rules — which made it a project about both
**electronics integration** and **software design**.

> 💡 *This is the author's motivation in a nutshell — feel free to replace it with your
> own words and the original story behind the project.*

### Concept & planning

The core idea: a self-contained "arcade box" where you tap a chip and play.

- **Login model:** the RFID UID is used as the wallet key. First tap → a new wallet
  with a starting balance; known card → the saved balance is loaded.
- **Hardware platform:** the Joy-Pi kit was chosen because it already integrates all
  needed peripherals (RFID, buttons, LED matrix, LCD, buzzer) on one board.
- **Games:** start with a feature-rich slot machine, then add classic table/luck
  games (blackjack, coinflip, higher/lower, dice) to show variety.
- **Separation of concerns:** keep game *rules* independent from *display* so the
  logic can be tested without hardware.

### Implementation

The application is structured into clearly separated layers:

- **Game engines** (`*_engine.py`) — rules, randomness, evaluation and payouts. No
  hardware, no I/O, so they can be developed and tested on a normal PC.
- **Displays** (`*_display.py`) — terminal rendering for each game.
- **Hardware modules** — each device wrapped in its own module (`buttons.py`,
  `rfid_reader.py`, `matrix_display.py`, `lcd_display.py`, `sound.py`).
- **Orchestration** (`main.py`) — initialises everything, waits for an RFID login,
  loads/creates the wallet, shows the game menu, runs the chosen session, saves the
  balance, treats card removal as logout, and cleans up on exit.
- **Persistence** (`database.py`) — a small SQLite layer storing one wallet per RFID
  UID.

### Challenges & solutions

| Challenge | Solution |
|-----------|----------|
| Confirming the correct GPIO pins for the Joy-Pi buttons | Verified with a dedicated `test_buttons.py` script (the four green buttons map to GPIO 25 / 19 / 26 / 13). |
| Two SPI devices on one bus | The RFID reader (MFRC522) runs on chip-select **CE0**, the LED matrix (MAX7219) on **CE1**, so they don't conflict. |
| Getting the I²C LCD to respond | Identified address **0x21** with the **PCF8574** expander (diagnosed via `test_lcd_debug.py`). |
| Developing without always having the hardware | All hardware imports (`RPi.GPIO`, `mfrc522`, `luma`, `RPLCD`, `pygame`) are wrapped in `try/except`, so the pure-logic parts run on any PC (e.g. `test_slot.py`). |
| Balancing the slot machine | Tuned symbol probabilities, a payout table and an RTP check (`test_slot_5x3.py`). |

### Status & limitations

**Working on the hardware:**

- ✅ RFID login and **persistent wallet** (SQLite)
- ✅ Button navigation and gameplay (debounce + auto-repeat)
- ✅ 8×8 LED matrix animations
- ✅ Sound effects
- ✅ All five games

**Known limitations:**

- The **16×2 LCD** was tested separately (`test_lcd.py`, `test_lcd_debug.py`) but is
  **not wired into the main game loop** (`main.py`). The class `LCDDisplay` exists and
  the config is prepared (`LCD_ENABLED = True`).
- `RGB_LEDS` is prepared in `config.py` but currently empty/unused.
- There is **no automated test suite** — the `test_*.py` files are manual hardware
  and software checks.
- On the Pi the project was run directly from a USB drive folder (`.../slot_machine`).

### Possible future work

- Integrate the LCD into the live game loop (status / balance display).
- Add unit tests for the engines (they are pure logic and easy to test).
- Use the prepared `RGB_LEDS` for win/lose lighting effects.
- Package dependencies more strictly (pinned versions).

---

## 2. Technical reference

### Hardware

Designed for a **Raspberry Pi 3 Model B** with the **Joy-Pi** kit (by Joy-IT).

| Component | Detail |
|-----------|--------|
| Board computer | Raspberry Pi 3 Model B |
| RFID reader | MFRC522 (SPI, CE0) |
| Buttons | 4 × green Joy-Pi push buttons (`SPIN`, `AUTOSPIN`, `BET_UP`, `BET_DOWN`) |
| LED matrix | 8×8, MAX7219 over SPI (CE1) |
| LCD | 16×2 character display over I²C (PCF8574 expander) — *tested, not in main loop* |
| Buzzer / audio | Buzzer pin + audio via `pygame` |
| Storage | SQLite database on the filesystem |

### GPIO & bus configuration

All hardware settings live in [`config.py`](config.py).

**Button pins (BCM numbering):**

| Function | GPIO |
| --- | ---: |
| SPIN | 25 |
| AUTOSPIN | 19 |
| BET_UP | 26 |
| BET_DOWN | 13 |
| Buzzer | 18 |

**LED matrix:** SPI port `0`, device `1` (CE1), rotation `2`, brightness `4`.

**LCD:** I²C address `0x21`, port `1`, expander `PCF8574`, charmap `A02`, size 16×2.

### Software & dependencies

Written in **Python 3**. Dependencies (see [`requirements.txt`](requirements.txt)):

- `RPi.GPIO` — buttons & GPIO
- `mfrc522` — RFID reader
- `luma.led_matrix` — MAX7219 LED matrix
- `RPLCD` — I²C LCD
- `pygame` — sound playback
- `sqlite3` — part of the Python standard library

These are **Raspberry Pi hardware libraries**. On a normal PC they aren't usable, but
the engines' `try/except` import guards let the software parts still run.

### Installation & running

On the Raspberry Pi:

```bash
# 1. Enable SPI and I2C
sudo raspi-config        # Interface Options -> SPI + I2C -> enable

# 2. Install dependencies (a virtual environment is recommended)
pip install -r requirements.txt

# 3. Run
python3 main.py
```

Flow: the program initialises the database and hardware, shows the welcome screen
(`"Chip auflegen"`), waits for an RFID card, loads/creates the wallet, then lets the
player pick a game. Removing the card ends the session and saves the balance. Quit
with `Ctrl+C`.

On a normal PC (no hardware) you can still play the slot engine in the terminal:

```bash
python3 test_slot.py        # playable slot machine in the terminal
python3 test_slot_5x3.py    # 5x3 engine, paylines & RTP test
```

### Project structure

```text
Joy-Pi-Casino/
├── main.py            # orchestrates login, menu, sessions, persistence
├── config.py          # GPIO pins, I2C, game settings & payout tables
├── modules/
│   ├── *_engine.py    # game rules, randomness, payouts (no I/O)
│   ├── *_display.py   # terminal rendering per game
│   ├── buttons.py     # button polling, debounce, auto-repeat
│   ├── rfid_reader.py # reads the RFID UID
│   ├── matrix_display.py / lcd_display.py / sound.py / cmd_display.py
│   └── database.py    # SQLite wallet storage
├── sounds/            # .wav effects
├── assets/            # photos used in the documentation
├── db/                # SQLite database (created at runtime)
└── test_*.py          # manual hardware & software test scripts
```

### Architecture

`main.py` wires everything together and runs the session loop. The deliberate split is:

- **`*_engine.py`** — rules, randomness, evaluation, payouts (no hardware → testable).
- **`*_display.py`** — presentation per game.
- **Hardware modules** — one per device (buttons, RFID, matrix, LCD, sound).

### The games

#### 🎰 Slot machine

The most complete game: a **5×3 grid** (5 reels, 3 rows) with **9 paylines**. Wins are
evaluated **left to right**; at least **3 matching symbols** on a payline pay out.

- `WILD` substitutes every symbol except `BONUS`.
- `BONUS` is a **scatter** counted anywhere in the grid.
- **3+ `BONUS`** trigger free spins.
- Consecutive wins raise a **streak multiplier**.
- A **super-multiplier round** can activate after a number of spins.
- **5× `SEVEN`** or **5× `WILD`** on a line count as a **jackpot**.

Tuning lives in `config.py`: `START_BALANCE`, `BET_LEVELS`, `DEFAULT_BET`, `NUM_REELS`,
`NUM_ROWS`, `NUM_PAYLINES`, `SYMBOLS`, `PAYOUTS`, `FREE_SPINS_TABLE`.

#### 🃏 Blackjack

A shuffled 52-card deck, player vs. dealer. Aces count as 11 or 1; the dealer draws to
at least 17 (and hits soft 17).

Controls (as shown on screen): `SPIN` = draw card (Hit), `BET_UP` = Stand,
`BET_DOWN` = Double Down, `AUTOSPIN` = back to menu.

Payouts: normal win pays 2× the bet; **Blackjack pays 3:2**; push returns the bet;
loss/bust pays 0.

#### 🪙 Coinflip

Heads or tails. `SPIN` = heads, `AUTOSPIN` = tails, `BET_UP`/`BET_DOWN` adjust the bet.
A win normally pays 2×; streak bonuses: from a 3-streak ×1.2, from a 5-streak ×1.5.

#### 🔼 Higher / Lower

A number between 1 and 10 is shown; guess whether the next is higher or lower (equal
counts as a win). `BET_UP` = higher, `BET_DOWN` = lower, `SPIN` = keep playing after a
win, `AUTOSPIN` = cash out. The potential payout grows with the streak.

#### 🎲 Dice

Two six-sided dice with several bet types: **High** (sum ≥ 8), **Low** (sum ≤ 6),
**Even**, **Odd**, **Exactly 7**, **Pair**. `BET_UP`/`BET_DOWN` choose the bet type,
`SPIN` rolls, `AUTOSPIN` leaves the session.

### Wallet & database

Player balances are stored in `db/wallets.db` (SQLite). The `wallets` table:

| Column | Meaning |
|--------|---------|
| `rfid_uid` | unique UID of the RFID card (the key) |
| `balance` | current balance |
| `created_at` | when the wallet was created |
| `last_played` | last time it was saved |

The starting balance for a new card is `START_BALANCE = 1000`.

### Configuration reference

Key values in [`config.py`](config.py):

- `START_BALANCE = 1000`, `DEFAULT_BET = 10`
- `BET_LEVELS = [0.10, 0.25, 0.50, 1, 2, 5, 10, 20, 50, 100, 200, 500]`
- Slot grid: `NUM_REELS = 5`, `NUM_ROWS = 3`, `NUM_PAYLINES = 9`
- `SYMBOLS` — relative symbol weights (higher = more common)
- `PAYOUTS` — multipliers per symbol and match length
- `FREE_SPINS_TABLE` — `{3: 8, 4: 12, 5: 18}`
- `MULTIPLIER_LEVELS`, `SUPER_MULTI_*` — streak & super-multiplier tuning

### Test & diagnostic scripts

Mostly **manual** scripts; many require real Joy-Pi hardware.

| File | Purpose |
| --- | --- |
| `test_buttons.py` | find the GPIO pins for the buttons |
| `test_button_handler.py` | test the ButtonManager and event names |
| `test_database.py` | test the wallet database |
| `test_lcd.py` | test LCD functions |
| `test_lcd_debug.py` | diagnose LCD address, expander and contrast |
| `test_matrix.py` | test the LED matrix and animations |
| `test_rfid.py` | test the RFID reader, database and sound |
| `test_slot.py` | playable slot machine in the terminal (no hardware) |
| `test_slot_5x3.py` | 5×3 slot engine, paylines & RTP test |
| `test_sound.py` | play the existing sound files |

---
---

## 🇩🇪 Deutsch

Ein Casino-Terminal auf einem **Raspberry Pi 3 Model B** mit dem **Joy-Pi**-Lernkit.
Spieler melden sich per **RFID-Karte** an, ihr Guthaben liegt in einem lokalen
**SQLite**-Wallet, und sie können über physische Buttons, eine LED-Matrix und Sound
fünf Spiele spielen.

> ℹ️ Das gesamte Programm — Menüs, Spieltexte und alle Ausgaben — läuft **auf Deutsch**.

### Inhalt

- [1. Projektbericht](#1-projektbericht)
  - [Motivation & Ziel](#motivation--ziel)
  - [Konzept & Planung](#konzept--planung)
  - [Umsetzung](#umsetzung)
  - [Probleme & Lösungen](#probleme--lösungen)
  - [Status & Einschränkungen](#status--einschränkungen)
  - [Mögliche Erweiterungen](#mögliche-erweiterungen)
- [2. Technische Referenz](#2-technische-referenz)
  - [Hardware](#hardware-1)
  - [GPIO- & Bus-Konfiguration](#gpio---bus-konfiguration)
  - [Software & Abhängigkeiten](#software--abhängigkeiten)
  - [Installation & Start](#installation--start)
  - [Projektstruktur](#projektstruktur)
  - [Architektur](#architektur)
  - [Die Spiele](#die-spiele)
  - [Wallet & Datenbank](#wallet--datenbank)
  - [Konfigurations-Referenz](#konfigurations-referenz)
  - [Test- & Diagnose-Skripte](#test---diagnose-skripte)

---

## 1. Projektbericht

### Motivation & Ziel

Joy-Pi Casino entstand als praktischer Weg, **echte Hardware-Programmierung auf dem
Raspberry Pi** zu lernen. Das Joy-Pi-Kit bündelt viele Komponenten — RFID-Reader,
Buttons, 8×8-LED-Matrix, LCD, Buzzer — und das Ziel war, möglichst viele davon zu
**einem zusammenhängenden, interaktiven Produkt** zu verbinden, statt jede einzeln zu
testen.

Ein Casino-Terminal passte perfekt als Thema:

- die **RFID-Karte** wird zur persönlichen Spielerkarte und zum Wallet,
- die **Buttons** steuern die Spiele,
- **LED-Matrix und Sound** geben Feedback, und
- das **Guthaben bleibt** zwischen den Sitzungen in einer Datenbank erhalten.

Dazu kam echte Spiellogik — Gewinnlinien, Auszahlungstabellen, RTP-Abstimmung,
Dealer-Regeln — wodurch es sowohl um **Elektronik-Integration** als auch um
**Software-Design** ging.

> 💡 *Das ist die Motivation in Kurzform — ersetze sie gern durch deine eigenen Worte
> und die ursprüngliche Geschichte hinter dem Projekt.*

### Konzept & Planung

Die Grundidee: eine eigenständige „Arcade-Box", bei der man einen Chip auflegt und spielt.

- **Login-Modell:** die RFID-UID ist der Wallet-Schlüssel. Erstes Auflegen → neues
  Wallet mit Startguthaben; bekannte Karte → gespeichertes Guthaben wird geladen.
- **Hardware-Plattform:** das Joy-Pi-Kit wurde gewählt, weil es alle benötigten
  Komponenten (RFID, Buttons, LED-Matrix, LCD, Buzzer) bereits auf einem Board vereint.
- **Spiele:** Start mit einer umfangreichen Slot Machine, danach klassische
  Glücks-/Kartenspiele (Blackjack, Coinflip, Higher/Lower, Würfel) für Abwechslung.
- **Trennung der Zuständigkeiten:** Spiel*regeln* unabhängig von der *Darstellung*
  halten, damit die Logik ohne Hardware testbar ist.

### Umsetzung

Die Anwendung ist in klar getrennte Schichten aufgeteilt:

- **Spiel-Engines** (`*_engine.py`) — Regeln, Zufall, Auswertung, Payouts. Keine
  Hardware, kein I/O → auf einem normalen PC entwickel- und testbar.
- **Displays** (`*_display.py`) — Terminal-Darstellung pro Spiel.
- **Hardware-Module** — jedes Gerät in einem eigenen Modul (`buttons.py`,
  `rfid_reader.py`, `matrix_display.py`, `lcd_display.py`, `sound.py`).
- **Steuerung** (`main.py`) — initialisiert alles, wartet auf RFID-Login, lädt/erstellt
  das Wallet, zeigt das Menü, startet die Session, speichert das Guthaben, erkennt
  Kartenentfernung als Logout und räumt beim Beenden auf.
- **Persistenz** (`database.py`) — kleine SQLite-Schicht mit einem Wallet pro RFID-UID.

### Probleme & Lösungen

| Problem | Lösung |
|---------|--------|
| Richtige GPIO-Pins der Joy-Pi-Buttons bestätigen | Mit eigenem `test_buttons.py` verifiziert (die vier grünen Buttons liegen auf GPIO 25 / 19 / 26 / 13). |
| Zwei SPI-Geräte an einem Bus | RFID-Reader (MFRC522) auf Chip-Select **CE0**, LED-Matrix (MAX7219) auf **CE1**, damit kein Konflikt entsteht. |
| I²C-LCD zum Laufen bringen | Adresse **0x21** mit **PCF8574**-Expander ermittelt (diagnostiziert über `test_lcd_debug.py`). |
| Entwickeln ohne ständige Hardware | Alle Hardware-Imports (`RPi.GPIO`, `mfrc522`, `luma`, `RPLCD`, `pygame`) sind in `try/except` gekapselt, sodass die reine Logik auf jedem PC läuft (z. B. `test_slot.py`). |
| Slot Machine ausbalancieren | Symbolwahrscheinlichkeiten, Auszahlungstabelle und ein RTP-Test (`test_slot_5x3.py`) abgestimmt. |

### Status & Einschränkungen

**Funktioniert auf der Hardware:**

- ✅ RFID-Login und **persistentes Wallet** (SQLite)
- ✅ Button-Navigation und Spiel (Debounce + Autorepeat)
- ✅ 8×8-LED-Matrix-Animationen
- ✅ Soundeffekte
- ✅ Alle fünf Spiele

**Bekannte Einschränkungen:**

- Das **16×2-LCD** wurde separat getestet (`test_lcd.py`, `test_lcd_debug.py`), ist
  aber **nicht in die Hauptschleife** (`main.py`) eingebunden. Die Klasse `LCDDisplay`
  existiert und die Konfiguration ist vorbereitet (`LCD_ENABLED = True`).
- `RGB_LEDS` ist in `config.py` vorbereitet, aber aktuell leer/ungenutzt.
- Es gibt **keine automatisierte Test-Suite** — die `test_*.py`-Dateien sind manuelle
  Hardware- und Software-Tests.
- Auf dem Pi lief das Projekt direkt aus einem USB-Stick-Ordner (`.../slot_machine`).

### Mögliche Erweiterungen

- LCD in die laufende Spielschleife einbinden (Status-/Guthabenanzeige).
- Unit-Tests für die Engines (reine Logik, leicht testbar).
- Vorbereitete `RGB_LEDS` für Gewinn-/Verlust-Lichteffekte nutzen.
- Abhängigkeiten strenger versionieren (gepinnte Versionen).

---

## 2. Technische Referenz

### Hardware

Ausgelegt für einen **Raspberry Pi 3 Model B** mit dem **Joy-Pi**-Kit (von Joy-IT).

| Komponente | Detail |
|------------|--------|
| Rechner | Raspberry Pi 3 Model B |
| RFID-Reader | MFRC522 (SPI, CE0) |
| Buttons | 4 × grüne Joy-Pi-Buttons (`SPIN`, `AUTOSPIN`, `BET_UP`, `BET_DOWN`) |
| LED-Matrix | 8×8, MAX7219 über SPI (CE1) |
| LCD | 16×2 über I²C (PCF8574-Expander) — *getestet, nicht in der Hauptschleife* |
| Buzzer / Audio | Buzzer-Pin + Audio über `pygame` |
| Speicher | SQLite-Datenbank im Dateisystem |

### GPIO- & Bus-Konfiguration

Alle Hardware-Einstellungen stehen in [`config.py`](config.py).

**Button-Pins (BCM):**

| Funktion | GPIO |
| --- | ---: |
| SPIN | 25 |
| AUTOSPIN | 19 |
| BET_UP | 26 |
| BET_DOWN | 13 |
| Buzzer | 18 |

**LED-Matrix:** SPI-Port `0`, Device `1` (CE1), Rotation `2`, Helligkeit `4`.

**LCD:** I²C-Adresse `0x21`, Port `1`, Expander `PCF8574`, Charmap `A02`, Größe 16×2.

### Software & Abhängigkeiten

Geschrieben in **Python 3**. Abhängigkeiten (siehe [`requirements.txt`](requirements.txt)):

- `RPi.GPIO` — Buttons & GPIO
- `mfrc522` — RFID-Reader
- `luma.led_matrix` — MAX7219 LED-Matrix
- `RPLCD` — I²C-LCD
- `pygame` — Soundausgabe
- `sqlite3` — Teil der Python-Standardbibliothek

Das sind **Raspberry-Pi-Hardware-Bibliotheken**. Auf einem normalen PC sind sie nicht
nutzbar; dank der `try/except`-Imports laufen die Software-Teile trotzdem.

### Installation & Start

Auf dem Raspberry Pi:

```bash
# 1. SPI und I2C aktivieren
sudo raspi-config        # Interface Options -> SPI + I2C -> aktivieren

# 2. Abhängigkeiten installieren (virtuelle Umgebung empfohlen)
pip install -r requirements.txt

# 3. Starten
python3 main.py
```

Ablauf: Das Programm initialisiert Datenbank und Hardware, zeigt den Welcome-Screen
(`"Chip auflegen"`), wartet auf eine RFID-Karte, lädt/erstellt das Wallet und lässt
dann ein Spiel auswählen. Wird die Karte entfernt, endet die Session und das Guthaben
wird gespeichert. Beenden mit `Strg+C`.

Auf einem normalen PC (ohne Hardware) lässt sich die Slot-Engine im Terminal spielen:

```bash
python3 test_slot.py        # spielbare Slot Machine im Terminal
python3 test_slot_5x3.py    # 5x3 Engine, Paylines & RTP-Test
```

### Projektstruktur

```text
Joy-Pi-Casino/
├── main.py            # Login, Menü, Sessions, Persistenz
├── config.py          # GPIO-Pins, I2C, Spieleinstellungen & Payout-Tabellen
├── modules/
│   ├── *_engine.py    # Spielregeln, Zufall, Payouts (kein I/O)
│   ├── *_display.py   # Terminal-Darstellung pro Spiel
│   ├── buttons.py     # Button-Polling, Debounce, Autorepeat
│   ├── rfid_reader.py # liest die RFID-UID
│   ├── matrix_display.py / lcd_display.py / sound.py / cmd_display.py
│   └── database.py    # SQLite-Wallet-Speicher
├── sounds/            # .wav-Effekte
├── assets/            # Fotos für die Dokumentation
├── db/                # SQLite-Datenbank (zur Laufzeit erstellt)
└── test_*.py          # manuelle Hardware- & Software-Tests
```

### Architektur

`main.py` verbindet alles und führt die Session-Schleife aus. Die bewusste Trennung:

- **`*_engine.py`** — Regeln, Zufall, Auswertung, Payouts (keine Hardware → testbar).
- **`*_display.py`** — Darstellung pro Spiel.
- **Hardware-Module** — eins pro Gerät (Buttons, RFID, Matrix, LCD, Sound).

### Die Spiele

#### 🎰 Slot Machine

Das umfangreichste Spiel: ein **5×3-Grid** (5 Walzen, 3 Reihen) mit **9 Gewinnlinien**.
Gewinne werden **von links nach rechts** ausgewertet; mindestens **3 gleiche Symbole**
auf einer Linie zahlen aus.

- `WILD` ersetzt jedes Symbol außer `BONUS`.
- `BONUS` ist ein **Scatter** und zählt überall im Grid.
- **3+ `BONUS`** lösen Freispiele aus.
- Gewinnserien erhöhen den **Streak-Multiplikator**.
- Eine **Super-Multiplikator-Runde** kann nach einigen Spins aktiviert werden.
- **5× `SEVEN`** oder **5× `WILD`** auf einer Linie gelten als **Jackpot**.

Einstellungen in `config.py`: `START_BALANCE`, `BET_LEVELS`, `DEFAULT_BET`,
`NUM_REELS`, `NUM_ROWS`, `NUM_PAYLINES`, `SYMBOLS`, `PAYOUTS`, `FREE_SPINS_TABLE`.

#### 🃏 Blackjack

Gemischtes 52-Karten-Deck, Spieler gegen Dealer. Asse zählen 11 oder 1; der Dealer
zieht bis mindestens 17 (und zieht bei Soft 17).

Steuerung (wie auf dem Bildschirm): `SPIN` = Karte ziehen (Hit), `BET_UP` = Halten
(Stand), `BET_DOWN` = Verdoppeln (Double Down), `AUTOSPIN` = zurück zum Menü.

Auszahlungen: normaler Gewinn 2× Einsatz; **Blackjack zahlt 3:2**; Push gibt den
Einsatz zurück; Verlust/Bust zahlt 0.

#### 🪙 Coinflip

Kopf oder Zahl. `SPIN` = Kopf, `AUTOSPIN` = Zahl, `BET_UP`/`BET_DOWN` ändern den
Einsatz. Gewinn zahlt grundsätzlich 2×; Streak-Boni: ab 3er-Serie ×1,2, ab
5er-Serie ×1,5.

#### 🔼 Higher / Lower

Eine Zahl zwischen 1 und 10 wird gezeigt; raten, ob die nächste höher oder niedriger
ist (gleich zählt als Gewinn). `BET_UP` = höher, `BET_DOWN` = niedriger,
`SPIN` = nach Gewinn weiterspielen, `AUTOSPIN` = auszahlen. Der mögliche Gewinn steigt
mit der Streak-Länge.

#### 🎲 Würfelspiel

Zwei sechsseitige Würfel mit mehreren Wettarten: **Hoch** (Summe ≥ 8), **Niedrig**
(Summe ≤ 6), **Gerade**, **Ungerade**, **Genau 7**, **Pasch**. `BET_UP`/`BET_DOWN`
wählen die Wettart, `SPIN` würfelt, `AUTOSPIN` verlässt die Session.

### Wallet & Datenbank

Guthaben liegen in `db/wallets.db` (SQLite). Die Tabelle `wallets`:

| Spalte | Bedeutung |
|--------|-----------|
| `rfid_uid` | eindeutige UID der RFID-Karte (Schlüssel) |
| `balance` | aktuelles Guthaben |
| `created_at` | Erstellungszeitpunkt |
| `last_played` | letzter Speicherzeitpunkt |

Das Startguthaben für eine neue Karte ist `START_BALANCE = 1000`.

### Konfigurations-Referenz

Wichtige Werte in [`config.py`](config.py):

- `START_BALANCE = 1000`, `DEFAULT_BET = 10`
- `BET_LEVELS = [0.10, 0.25, 0.50, 1, 2, 5, 10, 20, 50, 100, 200, 500]`
- Slot-Grid: `NUM_REELS = 5`, `NUM_ROWS = 3`, `NUM_PAYLINES = 9`
- `SYMBOLS` — relative Symbolgewichte (höher = häufiger)
- `PAYOUTS` — Multiplikatoren je Symbol und Trefferlänge
- `FREE_SPINS_TABLE` — `{3: 8, 4: 12, 5: 18}`
- `MULTIPLIER_LEVELS`, `SUPER_MULTI_*` — Streak- & Super-Multiplikator-Abstimmung

### Test- & Diagnose-Skripte

Überwiegend **manuelle** Skripte; viele benötigen echte Joy-Pi-Hardware.

| Datei | Zweck |
| --- | --- |
| `test_buttons.py` | GPIO-Pins für Buttons herausfinden |
| `test_button_handler.py` | ButtonManager und Event-Namen testen |
| `test_database.py` | Wallet-Datenbank testen |
| `test_lcd.py` | LCD-Funktionen testen |
| `test_lcd_debug.py` | LCD-Adresse, Expander und Kontrast diagnostizieren |
| `test_matrix.py` | LED-Matrix und Animationen testen |
| `test_rfid.py` | RFID-Reader, Datenbank und Sound testen |
| `test_slot.py` | spielbare Slot Machine im Terminal (ohne Hardware) |
| `test_slot_5x3.py` | 5×3 Slot-Engine, Paylines & RTP-Test |
| `test_sound.py` | vorhandene Sounddateien abspielen |

---

<p align="center"><sub>🎰 Joy-Pi Casino · Raspberry Pi 3 Model B + Joy-Pi · Python 3</sub></p>
