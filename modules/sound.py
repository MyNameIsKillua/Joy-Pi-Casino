# modules/sound.py - Sound-System fuer die Slot-Maschine
#
# Nutzt pygame.mixer fuer WAV-Wiedergabe.
# WAV-Dateien koennen einfach ausgetauscht werden (gleiche Namen behalten).

import os
import sys

try:
    # Pygame ohne GUI-Fenster starten
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    # SDL auf ALSA zwingen (stabiler auf dem Pi als pulseaudio)
    os.environ.setdefault('SDL_AUDIODRIVER', 'alsa')
    import pygame
    SOUND_AVAILABLE = True
except ImportError:
    SOUND_AVAILABLE = False
    print("[SOUND] WARNUNG: pygame nicht installiert. Sounds werden nicht abgespielt.")


class _SilenceStderr:
    """
    Unterdrueckt ALSA-Geschwafel ('underrun occurred', 'Unknown PCM cards.pcm...')
    das direkt aus der C-Lib auf stderr kommt und mit pygame nicht abfangbar ist.
    """
    def __enter__(self):
        try:
            self._old_fd = os.dup(2)
            self._devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(self._devnull, 2)
        except Exception:
            self._old_fd = None
        return self

    def __exit__(self, *a):
        if self._old_fd is not None:
            try:
                os.dup2(self._old_fd, 2)
                os.close(self._old_fd)
                os.close(self._devnull)
            except Exception:
                pass


class SoundManager:
    """
    Verwaltet alle Slot-Maschinen-Sounds.

    Erwartete Dateien im sounds/ Ordner:
      - spin.wav      -> wird beim Drehen abgespielt (loop optional)
      - win.wav       -> bei Gewinn
      - jackpot.wav   -> bei 5x SEVEN Jackpot
      - lose.wav      -> bei Verlust
      - coin.wav      -> optional: Einsatz-Klick
    """

    # Sound-Keys mit moeglichen Dateinamen-Prefixen.
    # Das System akzeptiert .wav, .mp3 und .ogg (nimmt die erste gefundene Datei)
    SOUND_KEYS = {
        'spin':     ['spin'],
        'win':      ['win'],
        'jackpot':  ['jackpot'],
        'lose':     ['lose'],
        'coin':     ['coin'],
        'gameover': ['gameover', 'game_over'],
        # RFID: unterstuetzt beliebige Dateinamen die 'card', 'chip' oder
        # 'lets-go-gambling' enthalten
        'card':     ['card', 'chip', 'lets-go-gambling', 'letsgogambling'],
        'newcard':  ['newcard', 'new_card', 'register'],
        'logout':   ['logout', 'goodbye', 'bye', 'cashout', 'tschuess'],
    }

    EXTENSIONS = ['.wav', '.mp3', '.ogg']

    def __init__(self, sound_path='sounds/', volume=0.8):
        self.sound_path = sound_path
        self.volume = volume
        self.enabled = SOUND_AVAILABLE
        self.sounds = {}

        if not self.enabled:
            return

        try:
            # Groesserer Buffer (2048) = keine Underruns auf dem Pi 3.
            # ALSA-stderr waehrend init stumm schalten (Warnungen von der C-Lib).
            with _SilenceStderr():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
                pygame.mixer.set_num_channels(8)
            self._load_all_sounds()
        except Exception as e:
            print("[SOUND] Fehler beim Init: {}".format(e))
            self.enabled = False

    def _find_sound_file(self, name_prefixes):
        """Sucht im sounds/ Ordner nach einer Datei mit passendem Prefix/Extension."""
        try:
            available = os.listdir(self.sound_path)
        except Exception:
            return None

        for prefix in name_prefixes:
            for ext in self.EXTENSIONS:
                target = (prefix + ext).lower()
                for filename in available:
                    if filename.lower() == target:
                        return os.path.join(self.sound_path, filename)
        return None

    def _load_all_sounds(self):
        """Laedt alle Sound-Dateien die existieren. Fehlende werden ignoriert."""
        for key, prefixes in self.SOUND_KEYS.items():
            path = self._find_sound_file(prefixes)
            if path:
                try:
                    snd = pygame.mixer.Sound(path)
                    snd.set_volume(self.volume)
                    self.sounds[key] = snd
                    print("[SOUND] Geladen: {} -> {}".format(key, os.path.basename(path)))
                except Exception as e:
                    print("[SOUND] Fehler bei {}: {}".format(path, e))
            else:
                print("[SOUND] (fehlt) {} - wird uebersprungen".format(key))

    def play(self, key, loops=0):
        """
        Spielt einen Sound ab.
        loops: 0 = einmal, -1 = unendlich bis stop, N = N+1 mal
        """
        if not self.enabled or key not in self.sounds:
            return
        try:
            with _SilenceStderr():
                self.sounds[key].play(loops=loops)
        except Exception as e:
            print("[SOUND] Fehler beim Abspielen {}: {}".format(key, e))

    def stop(self, key):
        """Stoppt einen bestimmten Sound."""
        if not self.enabled or key not in self.sounds:
            return
        try:
            self.sounds[key].stop()
        except Exception:
            pass

    def stop_all(self):
        """Stoppt alle Sounds."""
        if not self.enabled:
            return
        pygame.mixer.stop()

    def set_volume(self, volume):
        """Lautstaerke 0.0 - 1.0 fuer alle Sounds."""
        self.volume = max(0.0, min(1.0, volume))
        for snd in self.sounds.values():
            snd.set_volume(self.volume)

    # ----- Komfort-Methoden -----

    def play_spin(self):
        self.play('spin')

    def play_win(self):
        self.play('win')

    def play_jackpot(self):
        # Falls kein jackpot.wav vorhanden, fallback auf win.wav
        if 'jackpot' in self.sounds:
            self.play('jackpot')
        else:
            self.play('win')

    def play_lose(self):
        self.play('lose')

    def play_coin(self):
        self.play('coin')

    def play_gameover(self):
        # Falls kein gameover.wav vorhanden, fallback auf lose.wav
        if 'gameover' in self.sounds:
            self.play('gameover')
        else:
            self.play('lose')

    def play_logout(self):
        """Sound beim Ausloggen (Karte entfernen). Stille falls keiner vorhanden."""
        if 'logout' in self.sounds:
            self.play('logout')

    def play_card(self, is_new=False):
        """
        Sound beim Auflegen eines RFID-Chips.
        is_new wird akzeptiert fuer API-Kompatibilitaet, spielt aber immer
        denselben Sound (card). Falls eine separate newcard-Datei existiert,
        wird die bei Neu-Registrierung bevorzugt.
        """
        if is_new and 'newcard' in self.sounds:
            self.play('newcard')
        elif 'card' in self.sounds:
            self.play('card')
        elif 'newcard' in self.sounds:
            # Fallback falls nur newcard.wav da ist
            self.play('newcard')

    def close(self):
        if self.enabled:
            try:
                pygame.mixer.stop()
                pygame.mixer.quit()
            except Exception:
                pass
