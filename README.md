# 🎰 Joy-Pi Casino

> A multi-game casino terminal built on the **Raspberry Pi** with the **Joy-Pi** kit — RFID login, a persistent wallet, and five games driven by physical buttons, an LED matrix, an LCD and sound.

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-Joy--Pi-A22846?logo=raspberrypi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-wallet%20storage-003B57?logo=sqlite&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-2EA44F.svg)
![Language](https://img.shields.io/badge/Interface-Deutsch%20%F0%9F%87%A9%F0%9F%87%AA-000000.svg)

> 🇩🇪 **Language note:** This is a **German-language project**. The entire running
> application — menus, game text and all on-screen output — is in **German**.
> This README is bilingual (English + Deutsch) so the project is easy to browse
> internationally, but the software itself speaks German.
> Eine deutsche Beschreibung findest du [weiter unten](#-deutsch).

---

## 📸 Screenshots

| Welcome screen (RFID login) | Blackjack against the dealer |
|:---:|:---:|
| ![Welcome screen — tap your RFID chip to open your wallet](assets/welcome.jpg) | ![Blackjack in play](assets/blackjack.jpg) |

> 📷 Running on the real hardware — a Raspberry Pi 3 Model B inside the Joy-Pi case.

---

## ✨ Features

- 🪪 **RFID login & wallet** — each player taps an RFID card; the card UID is the wallet key. Balances persist in a local **SQLite** database between sessions.
- 🎮 **Five games** in one terminal, each split into a rules *engine* and a *display* layer.
- 🕹️ **Physical controls** — four Joy-Pi buttons for navigation and play (debounce + auto-repeat).
- 💡 **8×8 LED matrix** animations (MAX7219 over SPI) and a **16×2 LCD** (I²C).
- 🔊 **Sound effects** for spins, wins, losses, game-over and logout.
- 🧩 **Clean modular architecture** — hardware drivers, engines and displays are decoupled, so the games are testable on a normal PC without any hardware.

## 🎲 The games

| Game | Description |
|------|-------------|
| 🎰 **Slot Machine** | 5×3 grid, 9 paylines, `WILD` & `BONUS`/scatter symbols, free spins, streak & super multipliers, and a jackpot. The most complete game in the project. |
| 🃏 **Blackjack** | Classic play against the dealer, soft-17 rule, Blackjack pays 3:2. |
| 🪙 **Coinflip** | Heads or tails with streak-based bonus multipliers. |
| 🔼 **Higher / Lower** | Guess whether the next number (1–10) is higher or lower; payout grows with the streak. |
| 🎲 **Dice** | Two six-sided dice with several bet types (high / low / even / odd / exactly 7 / pair). |

## 🔌 Hardware

Built on a **Raspberry Pi 3 Model B** with the **Joy-Pi** education kit (by Joy-IT) — a portable lab in a suitcase.

![The Joy-Pi board: Raspberry Pi, RFID reader, buttons, LED matrix, LCD and more](assets/hardware.jpg)

<p align="center">
  <img src="assets/hardware2.jpg" alt="The opened Joy-Pi portable case" width="320">
  <br><sub>The whole project runs inside the portable Joy-Pi case.</sub>
</p>

| Component | Detail |
|-----------|--------|
| Board computer | Raspberry Pi 3 Model B |
| RFID reader | MFRC522 (SPI, CE0) |
| Buttons | 4 × Joy-Pi push buttons (`SPIN`, `AUTOSPIN`, `BET_UP`, `BET_DOWN`) |
| LED matrix | 8×8, MAX7219 over SPI (CE1) |
| LCD | 16×2 character display over I²C (PCF8574 expander) |
| Buzzer / audio | Buzzer pin + audio via `pygame` |
| Storage | SQLite database on the filesystem |

GPIO pins, I²C addresses and all game tuning live in [`config.py`](config.py).

## 🛠️ Tech stack

**Python 3** · `RPi.GPIO` · `mfrc522` · `luma.led_matrix` · `RPLCD` · `pygame` · `sqlite3`

## 🚀 Getting started

### On the Raspberry Pi (full hardware)

```bash
# 1. Enable the SPI and I2C interfaces
sudo raspi-config        # Interface Options -> SPI + I2C -> enable

# 2. Install dependencies (a virtual environment is recommended)
pip install -r requirements.txt

# 3. Run
python3 main.py
```

The program initialises the database and hardware, shows a welcome screen
(`"Chip auflegen"`), waits for an RFID card, loads or creates the wallet, then
lets the player pick a game. Removing the card ends the session and saves the
balance. Quit with `Ctrl+C`.

### On a normal PC (no hardware needed)

The hardware imports are wrapped in `try/except`, so the pure-software parts
still run. You can play the slot engine in the terminal:

```bash
python3 test_slot.py        # playable slot machine in the terminal
python3 test_slot_5x3.py    # 5x3 engine, paylines & RTP test
```

## 🗂️ Project structure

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
├── db/                # SQLite database (created at runtime)
└── test_*.py          # manual hardware & software test scripts
```

## 🏗️ Architecture

`main.py` wires everything together: it sets up the infrastructure, waits for an
RFID login, loads/creates wallets, shows the game menu, runs the chosen session,
saves the balance, treats card removal as logout, and cleans up the hardware on
exit.

The design deliberately separates concerns:

- **`*_engine.py`** — rules, randomness, evaluation and payouts. No hardware, no I/O → easy to test.
- **`*_display.py`** — presentation for each game.
- **Hardware modules** — each device (buttons, RFID, LED matrix, LCD, sound) is wrapped in its own module.

## 📖 Documentation

A detailed **bilingual** project documentation lives in
[`Projekt-Doku.md`](Projekt-Doku.md) — a project report (motivation, planning,
challenges, status) plus a full technical reference (hardware, configuration,
architecture and game rules).

## 📝 License

Released under the [MIT License](LICENSE).

---

## 🇩🇪 Deutsch

**Joy-Pi Casino** ist ein Casino-Terminal auf einem **Raspberry Pi** mit dem
**Joy-Pi-Kit**. Spieler melden sich per **RFID-Karte** an; das Guthaben (Wallet)
wird in einer lokalen **SQLite-Datenbank** gespeichert und bleibt zwischen den
Sitzungen erhalten. Gesteuert wird alles über vier physische Tasten, eine
8×8-**LED-Matrix**, ein **LCD** und Sound.

> ℹ️ Das gesamte Projekt — Menüs, Spieltexte und alle Ausgaben — ist **auf Deutsch**.

**Enthaltene Spiele:**

- 🎰 **Slot Machine** — 5×3-Grid, 9 Gewinnlinien, `WILD` & `BONUS`/Scatter, Freispiele, Streak- & Super-Multiplikatoren, Jackpot
- 🃏 **Blackjack** — gegen den Dealer, Soft-17-Regel, Blackjack zahlt 3:2
- 🪙 **Coinflip** — Kopf oder Zahl mit Streak-Bonus
- 🔼 **Higher / Lower** — höher oder niedriger raten, steigender Gewinn
- 🎲 **Würfelspiel** — zwei Würfel, mehrere Wettarten (hoch/niedrig/gerade/ungerade/genau 7/Pasch)

**Hardware:** Raspberry Pi 3 Model B + Joy-Pi · MFRC522 (RFID) · 4 Buttons · MAX7219 LED-Matrix ·
16×2 LCD (I²C) · Buzzer/Sound · SQLite.

**Starten** (auf dem Pi): SPI & I²C in `raspi-config` aktivieren,
`pip install -r requirements.txt`, dann `python3 main.py`.
Ohne Hardware lässt sich die Slot-Engine im Terminal testen: `python3 test_slot.py`.

Die vollständige zweisprachige Dokumentation (Projektbericht + technische
Referenz) steht in [`Projekt-Doku.md`](Projekt-Doku.md).

## Contact

You can find more of my work on [GitHub](https://github.com/MyNameIsKillua?tab=repositories), visit [mynameiskillua.de](https://mynameiskillua.de), or contact me directly on Discord.

<a href="https://discord.com/users/873559728825974874">
  <img src="https://img.shields.io/badge/Discord-MyNameIsKillua-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Contact me on Discord" />
</a>
