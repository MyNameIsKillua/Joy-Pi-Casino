# modules/cmd_display.py - Terminal-Anzeige fuer 5x3 Slot-Maschine
#
# ASCII-Art Darstellung mit 5 Walzen und 3 Reihen.
# Gewinnlinien werden farbig hervorgehoben.

import os
import random
import re
import time


# ============ ANSI Farben ============
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    BLINK = "\033[5m"

    BLACK = "\033[30m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"

    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"


# ============ Symbol-Darstellung ============
SYMBOL_DISPLAY = {
    'CHERRY': '♥',    # Herz
    'BELL':   '♦',    # Diamant/Raute
    'STAR':   '♣',    # Kreuz
    'SEVEN':  '7',    # Sieben (Jackpot!)
    'WILD':   '☻',    # Smiley (Wild)
    'BONUS':  '☀',    # Sonne
}

SYMBOL_COLOR = {
    'CHERRY': C.RED + C.BOLD,      # Herz in Rot
    'BELL':   C.BLUE + C.BOLD,     # Diamant in Blau
    'STAR':   C.GREEN + C.BOLD,    # Kreuz in Gruen
    'SEVEN':  C.YELLOW + C.BOLD,   # 7 in Gelb (Jackpot!)
    'WILD':   C.MAGENTA + C.BOLD,  # Smiley in Magenta (Wild)
    'BONUS':  C.YELLOW + C.BOLD,   # Sonne in Gelb
}

SYMBOL_NAME = {
    'CHERRY': 'KIRSCHE',
    'BELL':   'GLOCKE',
    'STAR':   'STERN',
    'SEVEN':  'SIEBEN',
    'WILD':   'WILD',
    'BONUS':  'BONUS',
}


# ============ Hilfsfunktionen ============
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def _strip_ansi(text):
    """Entfernt ANSI-Farbcodes fuer Laengenberechnung."""
    return re.sub(r'\x1b\[[0-9;]*m', '', text)


def pad_center(text, width):
    """Text zentrieren (ANSI-Codes ignorieren)."""
    visible = _strip_ansi(text)
    if len(visible) >= width:
        return text
    total_pad = width - len(visible)
    left = total_pad // 2
    return " " * left + text


# ============ Rahmen / Frame ============
FRAME_WIDTH = 60


def print_top_frame():
    print(C.CYAN + "+" + "=" * (FRAME_WIDTH - 2) + "+" + C.RESET)


def print_bottom_frame():
    print(C.CYAN + "+" + "=" * (FRAME_WIDTH - 2) + "+" + C.RESET)


def print_line(content=""):
    """Gibt eine Zeile im Rahmen aus."""
    visible_len = len(_strip_ansi(content))
    inner_width = FRAME_WIDTH - 2
    padding = max(0, inner_width - visible_len)
    print(C.CYAN + "|" + C.RESET + content + " " * padding + C.CYAN + "|" + C.RESET)


def print_separator():
    print(C.CYAN + "+" + "-" * (FRAME_WIDTH - 2) + "+" + C.RESET)


# ============ Header ============
def print_header():
    clear_screen()
    print_top_frame()
    title = C.YELLOW + C.BOLD + "*** JOY-PI SLOT MACHINE 5x3 ***" + C.RESET
    print_line(pad_center(title, FRAME_WIDTH - 2))
    print_top_frame()


# ============ Wallet Info ============
def _fmt(amount):
    """Formatiert einen Betrag: Cent-Betraege mit 2 Dezimalstellen, sonst ohne."""
    if amount < 1 and amount > 0:
        return "{:.2f}".format(amount)
    if amount != int(amount):
        return "{:.2f}".format(amount)
    return "{:g}".format(amount)


def print_wallet(balance, bet, last_win=0, autospin=False, free_spins=0):
    bal_str = C.GREEN + C.BOLD + "{:>8} EUR".format(_fmt(balance)) + C.RESET
    bet_str = C.CYAN + C.BOLD + "{:>6} EUR".format(_fmt(bet)) + C.RESET

    line1 = "  Guthaben: " + bal_str + "    Einsatz: " + bet_str
    print_line(line1)

    # Zweite Zeile: Letzter Gewinn oder Freispiele
    if free_spins > 0:
        fs_str = C.MAGENTA + C.BOLD + "FREISPIELE: {}".format(free_spins) + C.RESET
        print_line("  " + fs_str)
    elif last_win > 0:
        win_str = C.GREEN + C.BOLD + "+{} EUR".format(_fmt(last_win)) + C.RESET
        print_line("  Letzter Gewinn: " + win_str)
    else:
        print_line("")

    if autospin:
        as_str = C.MAGENTA + C.BOLD + ">> AUTOSPIN AKTIV <<" + C.RESET
        print_line(pad_center(as_str, FRAME_WIDTH - 2))
    else:
        print_line("")


# ============ 5x3 Grid zeichnen ============
CELL_WIDTH = 5  # Breite einer Zelle: | X |


def _build_grid_row(grid, row_idx, winning_positions=None):
    """
    Baut eine Zeile des Grids (alle 5 Walzen, eine Reihe).
    
    Args:
        grid: 2D-Liste [walze][reihe]
        row_idx: 0=oben, 1=mitte, 2=unten
        winning_positions: Set von (reel, row) Tupeln die gewinnen
    """
    if winning_positions is None:
        winning_positions = set()
    
    cells = []
    for reel_idx in range(5):
        sym = grid[reel_idx][row_idx]
        char = SYMBOL_DISPLAY.get(sym, '?')
        color = SYMBOL_COLOR.get(sym, C.WHITE)
        
        is_winner = (reel_idx, row_idx) in winning_positions
        
        if is_winner:
            # Gewinn: gruener Hintergrund
            cell = C.BG_GREEN + C.BLACK + C.BOLD + " " + char + " " + C.RESET
        else:
            cell = color + " " + char + " " + C.RESET
        cells.append(cell)
    
    return "|" + "|".join(cells) + "|"


def _build_separator_row():
    """Baut eine Trennlinie zwischen Reihen."""
    return "+" + "+".join(["---"] * 5) + "+"


def print_grid(grid, winning_positions=None):
    """
    Zeichnet das komplette 5x3 Grid.
    
    Args:
        grid: 2D-Liste [walze][reihe] - grid[0] = Walze 1 mit [oben, mitte, unten]
        winning_positions: Set von (reel_idx, row_idx) Tupeln
    """
    print_line("")
    
    # Walzen-Nummern
    header = "   " + "  ".join([" {} ".format(i+1) for i in range(5)]) + "   "
    print_line(pad_center(C.DIM + header + C.RESET, FRAME_WIDTH - 2))
    
    # Grid mit Rahmen
    sep = _build_separator_row()
    inner_width = FRAME_WIDTH - 2
    
    # Obere Linie
    pad = (inner_width - len(sep)) // 2
    print_line(" " * pad + sep)
    
    for row_idx in range(3):
        row_line = _build_grid_row(grid, row_idx, winning_positions)
        visible_len = len(_strip_ansi(row_line))
        pad = (inner_width - visible_len) // 2
        print_line(" " * pad + row_line)
        
        if row_idx < 2:
            print_line(" " * pad + sep)
    
    # Untere Linie
    print_line(" " * pad + sep)
    print_line("")


# ============ Spin Animation ============
def animate_spin(engine, final_grid, bet, balance, last_win, autospin=False,
                 free_spins=0, duration=1.8, fps=12, abort_check=None):
    """
    Spin-Animation fuer 5x3 Grid.
    Walzen stoppen von links nach rechts.
    """
    all_symbols = list(SYMBOL_DISPLAY.keys())
    frames = int(duration * fps)
    stop_frames = [int(frames * (i + 1) / 5) for i in range(5)]
    
    for f in range(frames):
        current_grid = []
        for reel_idx in range(5):
            if f >= stop_frames[reel_idx]:
                current_grid.append(final_grid[reel_idx])
            else:
                # Zufaellige Symbole waehrend Spin
                current_grid.append([random.choice(all_symbols) for _ in range(3)])
        
        _draw_full_frame(current_grid, balance, bet, last_win, autospin,
                         free_spins=free_spins, winning_positions=None)
        time.sleep(1.0 / fps)
        
        if abort_check and abort_check():
            break


def _draw_full_frame(grid, balance, bet, last_win, autospin,
                     winning_positions=None, free_spins=0, message=None,
                     line_wins=None):
    print_header()
    print_wallet(balance, bet, last_win, autospin, free_spins)
    print_separator()
    print_grid(grid, winning_positions)
    
    # Gewinn-Info anzeigen
    if line_wins:
        print_separator()
        for win in line_wins[:3]:  # Max 3 Linien anzeigen
            sym_name = SYMBOL_NAME.get(win['symbol'], win['symbol'])
            win_text = "  Linie {}: {}x {} = ".format(
                win['line_num'], win['count'], sym_name
            )
            win_text += C.GREEN + "+{} EUR".format(_fmt(win['payout'])) + C.RESET
            print_line(win_text)
        if len(line_wins) > 3:
            print_line(C.DIM + "  ... und {} weitere Gewinne".format(
                len(line_wins) - 3) + C.RESET)
    
    if message:
        print_separator()
        print_line(pad_center(message, FRAME_WIDTH - 2))
    
    print_separator()
    print_bottom_frame()
    print_controls_hint(autospin)


def draw_state(grid, balance, bet, last_win, autospin=False,
               winning_positions=None, message=None, free_spins=0,
               line_wins=None):
    """Zeichnet einen kompletten Zustand."""
    _draw_full_frame(grid, balance, bet, last_win, autospin,
                     winning_positions, free_spins, message, line_wins)


# ============ Ergebnis-Nachricht ============
def build_result_message(result):
    """Baut Nachricht fuer Spin-Ergebnis."""
    if result.get('is_jackpot'):
        return (C.YELLOW + C.BOLD + C.BLINK +
                "*** J A C K P O T !!! +{} EUR ***".format(
                    _fmt(result['total_payout'])) + C.RESET)
    
    if result.get('is_bonus'):
        return (C.GREEN + C.BOLD +
                "*** BONUS! {} FREISPIELE! ***".format(
                    result['free_spins_won']) + C.RESET)
    
    if result.get('is_win'):
        num_lines = len(result.get('line_wins', []))
        return (C.GREEN + C.BOLD +
                ">> GEWINN auf {} Linie(n)! +{} EUR <<".format(
                    num_lines, _fmt(result['total_payout'])) + C.RESET)
    
    return C.RED + "-- Kein Gewinn. Nochmal! --" + C.RESET


# ============ Controls ============
def print_controls_hint(autospin=False):
    if autospin:
        print(C.DIM + "  [AUTOSPIN] oder jeder Button = Stop" + C.RESET)
    else:
        print(C.DIM + "  [LINKS]=Spin  [RECHTS]=Autospin  [OBEN/UNTEN]=Bet" + C.RESET)
        print(C.DIM + "  Chip entfernen = Logout" + C.RESET)


# ============ Payline-Anzeige ============
def show_paylines():
    """Zeigt alle Paylines grafisch an."""
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "GEWINNLINIEN" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    
    lines = [
        "Linie 1: - - - - -  (Mitte)",
        "Linie 2: = = = = =  (Oben)",
        "Linie 3: _ _ _ _ _  (Unten)",
        "Linie 4: \\   /      (V-Form)",
        "Linie 5: /   \\      (Dach)",
        "Linie 6: \\\\        (Treppe ab)",
        "Linie 7:       //   (Treppe auf)",
        "Linie 8: U oben",
        "Linie 9: U unten",
    ]
    
    for line in lines:
        print_line("  " + line)
    
    print_separator()
    print_line(C.DIM + "  Mind. 3 gleiche Symbole von links = Gewinn" + C.RESET)
    print_bottom_frame()


# ============ Welcome & Stats ============
def show_welcome():
    clear_screen()
    print_top_frame()
    print_line("")
    print_line(pad_center(C.YELLOW + C.BOLD + "*** JOY-PI CASINO ***" + C.RESET,
                          FRAME_WIDTH - 2))
    print_line(pad_center(C.CYAN + "Ihr Casino des Vertrauens!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_bottom_frame()
    print_top_frame()
    print_line("")
    print_line(pad_center(C.CYAN + "Bitte RFID-Chip auflegen" + C.RESET,
                          FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("")
    print_line(pad_center(C.DIM + "Made by MyNameIsKillua & Fabi & Piotr" + C.RESET,
                          FRAME_WIDTH - 2))
    print_line("")
    print_bottom_frame()


def show_session_stats(stats):
    """Zeigt Session-Statistik beim Logout."""
    clear_screen()
    print_top_frame()
    title = C.YELLOW + C.BOLD + "*** SESSION ENDE ***" + C.RESET
    print_line(pad_center(title, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")

    duration_str = _fmt_duration(stats.get('duration_sec', 0))
    net = stats.get('ending_balance', 0) - stats.get('starting_balance', 0)
    
    if net > 0:
        net_str = C.GREEN + C.BOLD + "+{} EUR".format(_fmt(net)) + C.RESET
    elif net < 0:
        net_str = C.RED + C.BOLD + "{} EUR".format(_fmt(net)) + C.RESET
    else:
        net_str = "0 EUR"

    rows = [
        ("Spielzeit:", duration_str),
        ("Spins gesamt:", "{}".format(stats.get('num_spins', 0))),
        ("  Gewinne:", C.GREEN + "{}".format(stats.get('num_wins', 0)) + C.RESET),
        ("  Verluste:", C.RED + "{}".format(stats.get('num_losses', 0)) + C.RESET),
        ("  Jackpots:", C.YELLOW + "{}".format(stats.get('num_jackpots', 0)) + C.RESET),
        ("Hoechster Gewinn:", C.GREEN + "{} EUR".format(
            _fmt(stats.get('biggest_win', 0))) + C.RESET),
        ("", ""),
        ("Start:", "{} EUR".format(_fmt(stats.get('starting_balance', 0)))),
        ("Ende:", "{} EUR".format(_fmt(stats.get('ending_balance', 0)))),
        ("Netto:", net_str),
    ]

    for label, value in rows:
        if label == "":
            print_separator()
            continue
        visible_value_len = len(_strip_ansi(value))
        label_part = "  " + label
        inner = FRAME_WIDTH - 2
        pad = inner - len(label_part) - visible_value_len - 2
        if pad < 1:
            pad = 1
        line = label_part + " " * pad + value + "  "
        print_line(line)

    print_line("")
    print_bottom_frame()
    print()
    print(C.DIM + "  Chip wieder auflegen fuer neue Session..." + C.RESET)


def _fmt_duration(sec):
    sec = int(sec)
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    if h > 0:
        return "{}h {:02d}m {:02d}s".format(h, m, s)
    if m > 0:
        return "{}m {:02d}s".format(m, s)
    return "{}s".format(s)


def show_game_over():
    print()
    print(C.RED + C.BOLD + "=" * FRAME_WIDTH + C.RESET)
    print(C.RED + C.BOLD +
          pad_center(">>> G A M E   O V E R <<<", FRAME_WIDTH) + C.RESET)
    print(C.RED + pad_center("Dein Guthaben ist aufgebraucht.", FRAME_WIDTH) + C.RESET)
    print(C.RED + C.BOLD + "=" * FRAME_WIDTH + C.RESET)
    print()
