"""Звук. Все звуки создаются кодом (модуль wave), поэтому внешние файлы не нужны.

При первом запуске файлы появляются в assets/sounds/. Их можно заменить своими
.wav-файлами с такими же именами.
"""
import math
import random
import struct
import wave

import pygame

import settings as cfg

NOTE_C4, NOTE_D4, NOTE_E4, NOTE_G4 = 261.6, 293.7, 329.6, 392.0
NOTE_A3, NOTE_F3, NOTE_C3, NOTE_G3 = 220.0, 174.6, 130.8, 196.0
NOTE_A4, NOTE_C5, NOTE_E5, NOTE_G5, NOTE_B4 = 440.0, 523.3, 659.3, 784.0, 493.9
NOTE_F4 = 349.2
NOISE_SEED = 7
SAMPLE_MAX = 32767


def _sweep(freq_start, freq_end, duration, volume, square=False):
    """Тон, у которого частота плавно меняется, а громкость затухает."""
    count = int(cfg.SAMPLE_RATE * duration)
    samples = []
    phase = 0.0
    for i in range(count):
        progress = i / count
        freq = freq_start + (freq_end - freq_start) * progress
        phase += 2 * math.pi * freq / cfg.SAMPLE_RATE
        value = math.sin(phase)
        if square:
            value = 0.6 if value >= 0 else -0.6
        samples.append(value * volume * (1 - progress) ** 2)
    return samples


def _noise(duration, volume):
    """Шум (для ударов и взрывов)."""
    rng = random.Random(NOISE_SEED)
    count = int(cfg.SAMPLE_RATE * duration)
    return [rng.uniform(-1, 1) * volume * (1 - i / count) ** 2 for i in range(count)]


def _melody(freqs, note_length, volume):
    samples = []
    for freq in freqs:
        samples += _sweep(freq, freq, note_length, volume)
    return samples


def _mix(first, second):
    length = max(len(first), len(second))
    first = first + [0.0] * (length - len(first))
    second = second + [0.0] * (length - len(second))
    return [a + b for a, b in zip(first, second)]


def _write_wav(path, samples):
    frames = b"".join(
        struct.pack("<h", int(max(-1.0, min(1.0, s)) * SAMPLE_MAX)) for s in samples
    )
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(cfg.SAMPLE_RATE)
        wav_file.writeframes(frames)


def _music():
    bass_line = [NOTE_A3, NOTE_F3, NOTE_C3, NOTE_G3]
    arpeggio = {
        NOTE_A3: (NOTE_A4, NOTE_C5, NOTE_E5, NOTE_C5),
        NOTE_F3: (NOTE_F4, NOTE_A4, NOTE_C5, NOTE_A4),
        NOTE_C3: (NOTE_G4, NOTE_C5, NOTE_E5, NOTE_C5),
        NOTE_G3: (NOTE_G4, NOTE_B4, NOTE_D4 * 2, NOTE_B4),
    }
    samples = []
    for bass in bass_line * 2:
        part = _mix(_melody([bass] * 2, 0.5, 0.25), _melody(arpeggio[bass] * 2, 0.125, 0.16))
        samples += part
    return samples


SOUND_RECIPES = {
    "shoot": lambda: _sweep(900, 420, 0.12, 0.35, square=True),
    "hurt": lambda: _noise(0.18, 0.5),
    "pickup": lambda: _melody([NOTE_E5, NOTE_G5], 0.08, 0.4),
    "levelup": lambda: _melody([NOTE_C5, NOTE_E5, NOTE_G5, NOTE_C5 * 2], 0.1, 0.4),
    "nova": lambda: _mix(_sweep(200, 700, 0.35, 0.4), _noise(0.35, 0.3)),
    "dash": lambda: _mix(_sweep(300, 1200, 0.15, 0.25), _noise(0.15, 0.2)),
    "zap": lambda: _mix(_sweep(1800, 200, 0.25, 0.4, square=True), _noise(0.25, 0.3)),
    "ice": lambda: _melody([NOTE_G5, NOTE_E5, NOTE_C5 * 2], 0.07, 0.35),
    "whoosh": lambda: _mix(_sweep(200, 900, 0.25, 0.3), _noise(0.25, 0.2)),
    "ultimate": lambda: _mix(_sweep(120, 900, 0.6, 0.45), _noise(0.6, 0.35)),
    "destroy": lambda: _mix(_noise(0.6, 0.6), _sweep(160, 40, 0.6, 0.6)),
    "game_over": lambda: _melody([NOTE_G4, NOTE_E4, NOTE_D4, NOTE_C4], 0.22, 0.4),
    "music": _music,
}


def ensure_sounds():
    """Создаёт wav-файлы, если их ещё нет."""
    cfg.SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
    for name, recipe in SOUND_RECIPES.items():
        path = cfg.SOUNDS_DIR / f"{name}.wav"
        if not path.exists():
            _write_wav(path, recipe())


class Audio:
    """Загружает и проигрывает звуки. Если звуковой карты нет - молча отключается."""

    def __init__(self, music_volume=cfg.DEFAULT_SETTINGS["music"],
                 sfx_volume=cfg.DEFAULT_SETTINGS["sfx"]):
        self.enabled = False
        self.sounds = {}
        self.music_volume = music_volume
        self.sfx_volume = sfx_volume
        try:
            pygame.mixer.init(frequency=cfg.SAMPLE_RATE, size=-16, channels=1)
            ensure_sounds()
            for name in SOUND_RECIPES:
                if name == "music":
                    continue
                sound = pygame.mixer.Sound(str(cfg.SOUNDS_DIR / f"{name}.wav"))
                sound.set_volume(self.sfx_volume)
                self.sounds[name] = sound
            self.enabled = True
        except (pygame.error, OSError):
            self.enabled = False

    def set_volumes(self, music_volume, sfx_volume):
        """Меняет громкость музыки и звуковых эффектов на лету."""
        self.music_volume = music_volume
        self.sfx_volume = sfx_volume
        if not self.enabled:
            return
        for sound in self.sounds.values():
            sound.set_volume(sfx_volume)
        pygame.mixer.music.set_volume(music_volume)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def start_music(self):
        if not self.enabled:
            return
        try:
            pygame.mixer.music.load(str(cfg.MUSIC_FILE))
            pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(-1)
        except (pygame.error, OSError):
            self.enabled = False
