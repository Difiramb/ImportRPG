import array
import math
import random
import sys
from pathlib import Path
import pygame

_sample_rate = 44100
_sounds = {}
_music = None
_initialized = False
_current_category = None
_last_tracks = {}

# RMS измерен по декодированным пользовательским файлам; новые файлы играют без поправки.
_TRACK_RMS = {
    '05. Boss 1.mp3': .17166, '12. Boss 2.mp3': .15624,
    '27 BOSS BATTLE BEATING.mp3': .38268, '05 BLACK POWDER STOMP.mp3': .31069,
    '13. Autumn.mp3': .11232, '01 - Main Menu.mp3': .13465,
    '023. Dungeon.mp3': .09310, '09 OUBLIETTE STING.mp3': .35876,
    '20 - Battle - Haven (alternative).mp3': .17928,
    '20 SHOP KEEPS SUITE.mp3': .26467,
    '22 - Battle - Inferno (alternative).mp3': .16293,
}

_INT16_MIN = -32768
_INT16_MAX = 32767


def _clamp_sample(v):
    if v > _INT16_MAX:
        return _INT16_MAX
    if v < _INT16_MIN:
        return _INT16_MIN
    return v


def _make_tone(freq_start, freq_end, duration, volume=0.5, wave='sine'):
    n = int(_sample_rate * duration)
    buf = array.array('h')
    phase = 0.0
    two_pi = 2.0 * math.pi

    for i in range(n):
        t = i / n
        freq = freq_start + (freq_end - freq_start) * t
        phase += two_pi * freq / _sample_rate

        if wave == 'sine':
            s = math.sin(phase)
        elif wave == 'square':
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        else:
            frac = (phase / two_pi) - math.floor(phase / two_pi)
            s = 2.0 * frac - 1.0

        if s > 1.0:
            s = 1.0
        elif s < -1.0:
            s = -1.0

        env = 1.0 - t
        sample = _clamp_sample(int(s * env * volume * 32767.0))
        buf.append(sample)
        buf.append(sample)

    return pygame.mixer.Sound(buffer=buf.tobytes())


def _make_chord(freqs, duration, volume=0.4):
    n = int(_sample_rate * duration)
    buf = array.array('h')
    phases = [0.0] * len(freqs)
    two_pi = 2.0 * math.pi
    inv = 1.0 / max(1, len(freqs))

    for i in range(n):
        t = i / n
        s = 0.0
        for j, f in enumerate(freqs):
            phases[j] += two_pi * f / _sample_rate
            s += math.sin(phases[j]) * inv
        env = 1.0 - t
        sample = _clamp_sample(int(s * env * volume * 32767.0))
        buf.append(sample)
        buf.append(sample)

    return pygame.mixer.Sound(buffer=buf.tobytes())


def _make_music_loop():
    duration = 6.0
    n = int(_sample_rate * duration)
    buf = array.array('h')
    f1 = 110.0
    f2 = 164.81
    two_pi = 2.0 * math.pi

    for i in range(n):
        t = i / _sample_rate
        s = 0.25 * math.sin(two_pi * f1 * t) + 0.15 * math.sin(two_pi * f2 * t)
        env = min(1.0, t / 0.6, (duration - t) / 0.6)
        if env < 0.0:
            env = 0.0
        sample = _clamp_sample(int(s * env * 0.35 * 32767.0))
        buf.append(sample)
        buf.append(sample)

    return pygame.mixer.Sound(buffer=buf.tobytes())


def init_audio():
    global _initialized, _music
    if _initialized:
        return
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=_sample_rate, size=-16,
                              channels=2, buffer=512)
        _sounds['step'] = _make_tone(155, 95, 0.07, 0.18, 'sine')
        _sounds['slash'] = _make_tone(780, 240, 0.12, 0.26, 'sine')
        _sounds['hit'] = _make_tone(170, 62, 0.13, 0.34, 'sine')
        _sounds['break'] = _make_tone(120, 45, 0.2, 0.35, 'sine')
        _sounds['enemy_die'] = _make_tone(300, 80, 0.3, 0.45, 'sine')
        _sounds['pickup'] = _make_tone(880, 1320, 0.09, 0.4, 'sine')

        # Sword skills — разные по звучанию
        _sounds['skill1'] = _make_tone(700, 250, 0.22, 0.55, 'saw')
        _sounds['skill2'] = _make_tone(900, 400, 0.26, 0.55, 'saw')
        _sounds['skill3'] = _make_tone(1400, 500, 0.16, 0.6, 'saw')

        # Level up — мажорный аккорд
        _sounds['level_up'] = _make_chord([523.25, 659.25, 783.99], 0.5, 0.45)

        # Ошибка кулдауна / нехватка фокуса
        _sounds['focus_error'] = _make_tone(150, 100, 0.14, 0.4, 'square')

        _music = _make_music_loop()
        _initialized = True
    except Exception as e:
        print(f"Audio init error: {e}")
        _initialized = False


def play(name, volume=1.0):
    if not _initialized:
        return
    snd = _sounds.get(name)
    if snd:
        snd.set_volume(max(0.0, min(1.0, volume)))
        snd.play()


def play_music(volume=0.5):
    global _current_category
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    _current_category = None
    if not _initialized or _music is None:
        return
    try:
        _music.stop()
        _music.set_volume(max(0.0, min(1.0, volume)))
        _music.play(loops=-1)
    except Exception as e:
        print(f"Music error: {e}")


def play_category(category, volume=0.5, force=False):
    global _current_category
    if not _initialized or (category == _current_category and not force):
        return
    if category not in ('menu', 'waves', 'boss', 'shop'):
        return
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
    folder = 'waves' if category == 'shop' else category
    files = [p for p in (root / 'music' / folder).glob('*')
             if p.suffix.lower() in ('.ogg', '.mp3', '.wav') and p.is_file()]
    if category == 'shop':
        files = [p for p in files if 'shop' in p.stem.lower()]
    elif category == 'waves':
        files = [p for p in files if 'shop' not in p.stem.lower()]
    if not files:
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
        if _music is not None:
            _music.set_volume(max(0.0, min(1.0, volume)))
            _music.play(loops=-1)
        _current_category = category
        return
    try:
        choices = [p for p in files if p != _last_tracks.get(category)] or files
        track = random.choice(choices)
        pygame.mixer.music.load(str(track))
        if _music is not None:
            _music.stop()
        gain = min(1.0, .11232 / _TRACK_RMS[track.name]) if track.name in _TRACK_RMS else 1.0
        pygame.mixer.music.set_volume(max(0.0, min(1.0, volume * gain)))
        pygame.mixer.music.play(-1)
        _last_tracks[category] = track
        _current_category = category
    except pygame.error as exc:
        print(f'Music error: {exc}')


def stop_music():
    global _current_category
    _current_category = None
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    if _music is not None:
        try:
            _music.stop()
        except Exception:
            pass