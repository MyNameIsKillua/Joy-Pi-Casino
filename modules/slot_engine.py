# modules/slot_engine.py - 5x3 Slot-Maschine mit Paylines
#
# Klassisches 5-Walzen, 3-Reihen Layout mit echten Gewinnlinien.
# Gewinne werden von links nach rechts auf definierten Linien geprueft.

import random
from collections import Counter


# ============================================================
# PAYLINES - 9 klassische Gewinnlinien
# ============================================================
# Jede Linie ist ein Tupel von 5 Reihen-Indizes (0=oben, 1=mitte, 2=unten)
# z.B. (1,1,1,1,1) = mittlere Reihe durchgehend
#
#   Walze:  0   1   2   3   4
#   -------------------------
#   Reihe 0: X   X   X   X   X   (oben)
#   Reihe 1: X   X   X   X   X   (mitte)
#   Reihe 2: X   X   X   X   X   (unten)

PAYLINES = [
    (1, 1, 1, 1, 1),  # Linie 1: Mittlere Reihe (---)
    (0, 0, 0, 0, 0),  # Linie 2: Obere Reihe
    (2, 2, 2, 2, 2),  # Linie 3: Untere Reihe
    (0, 1, 2, 1, 0),  # Linie 4: V-Form
    (2, 1, 0, 1, 2),  # Linie 5: Umgekehrtes V (Dach)
    (0, 0, 1, 2, 2),  # Linie 6: Treppe runter
    (2, 2, 1, 0, 0),  # Linie 7: Treppe hoch
    (1, 0, 0, 0, 1),  # Linie 8: U-Form oben
    (1, 2, 2, 2, 1),  # Linie 9: U-Form unten
]


class SlotEngine:
    """
    5x3 Slot-Maschine mit echten Paylines.
    
    Features:
    - 5 Walzen, 3 Reihen (15 Symbole sichtbar)
    - 9 Gewinnlinien
    - Gewinne von links nach rechts (mind. 3 gleiche)
    - Scatter/Bonus fuer Freispiele
    - Streak-Multiplikator
    - Super-Multiplikator-Runde
    """

    def __init__(self, symbols_weights, payouts, 
                 num_reels=5, num_rows=3,
                 multiplier_levels=None, free_spins_table=None,
                 super_multi_range=(15, 25), super_multi_duration=3,
                 super_multi_factor=2.0):
        
        self.num_reels = num_reels
        self.num_rows = num_rows
        self.symbols = list(symbols_weights.keys())
        self.weights = list(symbols_weights.values())
        self.payouts = payouts
        
        # Bonus-Feature Konfiguration
        self.multiplier_levels = multiplier_levels or [1.0, 1.5, 2.0, 3.0, 5.0]
        self.free_spins_table = free_spins_table or {3: 5, 4: 10, 5: 15}
        self.super_multi_min, self.super_multi_max = super_multi_range
        self.super_multi_duration = super_multi_duration
        self.super_multi_factor = super_multi_factor

    def spin(self):
        """
        Dreht alle Walzen. Gibt 2D-Grid zurueck: grid[walze][reihe]
        
        Returns:
            list: 5 Listen mit je 3 Symbolen
                  grid[0] = Walze 1: [oben, mitte, unten]
                  grid[1] = Walze 2: [oben, mitte, unten]
                  ...
        """
        grid = []
        for _ in range(self.num_reels):
            reel = random.choices(self.symbols, weights=self.weights, k=self.num_rows)
            grid.append(reel)
        return grid

    def get_line_symbols(self, grid, payline):
        """Holt die Symbole einer Payline aus dem Grid."""
        return [grid[reel][payline[reel]] for reel in range(self.num_reels)]

    def check_line_win(self, line_symbols):
        """
        Prueft eine Linie auf Gewinn (von links nach rechts).
        WILD ersetzt alle Symbole ausser BONUS.
        
        Returns:
            tuple: (symbol, count) oder (None, 0) wenn kein Gewinn
        """
        if not line_symbols:
            return None, 0
        
        # BONUS/Scatter zaehlt nicht fuer Linien-Gewinne
        if line_symbols[0] == 'BONUS':
            return None, 0
        
        # Finde das erste "echte" Symbol (nicht WILD)
        base_symbol = None
        for sym in line_symbols:
            if sym == 'BONUS':
                # BONUS unterbricht die Linie
                break
            if sym != 'WILD':
                base_symbol = sym
                break
        
        # Wenn alles WILD ist, zaehlt als WILD (hoechster Wert wie SEVEN)
        if base_symbol is None:
            base_symbol = 'WILD'
        
        # Zaehle konsekutive Symbole von links nach rechts
        # WILD ersetzt alle (ausser BONUS)
        count = 0
        for sym in line_symbols:
            if sym == 'BONUS':
                # BONUS unterbricht die Gewinnlinie
                break
            if sym == base_symbol or sym == 'WILD':
                count += 1
            else:
                # Anderes Symbol bricht ab
                break
        
        # Mindestens 3 fuer Gewinn
        if count >= 3:
            return base_symbol, count
        return None, 0

    def count_scatters(self, grid):
        """Zaehlt BONUS/Scatter-Symbole im gesamten Grid."""
        count = 0
        positions = []
        for reel_idx, reel in enumerate(grid):
            for row_idx, sym in enumerate(reel):
                if sym == 'BONUS':
                    count += 1
                    positions.append((reel_idx, row_idx))
        return count, positions

    def evaluate(self, grid, bet, streak_level=0, super_multi_active=False,
                 active_lines=9):
        """
        Bewertet ein 5x3 Spin-Ergebnis.
        
        Args:
            grid: 2D-Liste [walze][reihe]
            bet: Einsatz (wird auf aktive Linien verteilt)
            streak_level: Aktueller Streak-Level (0-4)
            super_multi_active: Ob Super-Runde aktiv
            active_lines: Anzahl aktiver Paylines (1-9)

        Returns dict mit allen Gewinn-Infos
        """
        bet_per_line = bet / active_lines
        
        # Streak & Super Multiplikator
        streak_mult = self.multiplier_levels[min(streak_level, 
                                                  len(self.multiplier_levels) - 1)]
        super_mult = self.super_multi_factor if super_multi_active else 1.0
        
        result = {
            'grid': grid,
            'line_wins': [],           # Liste aller Linien-Gewinne
            'total_payout': 0.0,
            'is_win': False,
            'is_jackpot': False,
            'free_spins_won': 0,
            'is_bonus': False,
            'scatter_positions': [],
            'streak_multiplier': streak_mult,
            'super_multiplier': super_mult,
            'winning_positions': set(), # Alle gewinnenden (reel, row) Positionen
        }
        
        # 1. Pruefe alle aktiven Paylines
        for line_idx in range(active_lines):
            payline = PAYLINES[line_idx]
            line_symbols = self.get_line_symbols(grid, payline)
            symbol, count = self.check_line_win(line_symbols)
            
            if symbol and count >= 3:
                # Hole Payout-Multiplikator
                if symbol in self.payouts and count in self.payouts[symbol]:
                    base_mult = self.payouts[symbol][count]
                else:
                    base_mult = 0
                
                if base_mult > 0:
                    total_mult = base_mult * streak_mult * super_mult
                    line_payout = round(bet_per_line * total_mult, 2)
                    
                    # Minimum 0.01 EUR pro Linie (verhindert Rounding-Fehler)
                    if line_payout < 0.01 and line_payout > 0:
                        line_payout = 0.01
                    
                    # Positionen der gewinnenden Symbole
                    win_positions = []
                    for i in range(count):
                        win_positions.append((i, payline[i]))
                        result['winning_positions'].add((i, payline[i]))
                    
                    result['line_wins'].append({
                        'line_num': line_idx + 1,
                        'payline': payline,
                        'symbol': symbol,
                        'count': count,
                        'base_mult': base_mult,
                        'total_mult': total_mult,
                        'payout': line_payout,
                        'positions': win_positions,
                    })
                    
                    result['total_payout'] += line_payout
                    result['is_win'] = True
                    
                    # Jackpot: 5x SEVEN oder 5x WILD auf einer Linie
                    if symbol == 'SEVEN' and count == 5:
                        result['is_jackpot'] = True
                    if symbol == 'WILD' and count == 5:
                        result['is_jackpot'] = True
        
        # 2. Pruefe Scatter/Bonus (zaehlt ueberall im Grid)
        scatter_count, scatter_pos = self.count_scatters(grid)
        if scatter_count >= 3:
            free_spins = self.free_spins_table.get(scatter_count, 0)
            if free_spins > 0:
                result['free_spins_won'] = free_spins
                result['is_bonus'] = True
                result['scatter_positions'] = scatter_pos
                result['is_win'] = True
                # Scatter-Positionen auch als gewinnend markieren
                for pos in scatter_pos:
                    result['winning_positions'].add(pos)
        
        result['total_payout'] = round(result['total_payout'], 2)
        return result

    def should_trigger_super_multi(self, spins_since_last):
        """Prueft ob Super-Multiplikator-Runde starten soll."""
        if spins_since_last < self.super_multi_min:
            return False
        if spins_since_last >= self.super_multi_max:
            return True
        progress = (spins_since_last - self.super_multi_min) / \
                   (self.super_multi_max - self.super_multi_min)
        return random.random() < (progress * 0.3)


# ============================================================
# Hilfsfunktion: Grid als flache Liste (fuer alte Kompatibilitaet)
# ============================================================
def grid_to_flat(grid):
    """Konvertiert 5x3 Grid zu flacher 5er-Liste (nur mittlere Reihe)."""
    return [reel[1] for reel in grid]  # Index 1 = mittlere Reihe


def flat_to_grid(flat_symbols, num_rows=3):
    """
    Generiert ein volles Grid aus einer flachen Liste.
    Fuellt oben/unten mit zufaelligen Symbolen.
    """
    all_symbols = ['CHERRY', 'BELL', 'STAR', 'SEVEN', 'BONUS']
    grid = []
    for sym in flat_symbols:
        reel = [
            random.choice(all_symbols),  # oben
            sym,                          # mitte (das uebergebene)
            random.choice(all_symbols),  # unten
        ]
        grid.append(reel)
    return grid
