"""Karthmoor: The Last Flame. This file starts the game: python3 main.py"""
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
os.environ.setdefault('PYGAME_FORCE_SCALE', 'photo')        # smooth when the screen is not 1600 x 900
WINDOWS = sys.platform == 'win32'
if WINDOWS:
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()           # real pixels, not a blurred copy
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Karthmoor')   # own icon on the task bar
    except (AttributeError, OSError):
        pass


def log():
    """Writes down what went wrong, to be able to mend it."""
    s = time.strftime('%Y-%m-%d %H:%M:%S\n') + traceback.format_exc() + '\n'
    try:
        import ui
        f = ui.SAVES / 'error.txt'
    except Exception:                       # noqa: BLE001
        f = Path.home() / 'karthmoor-error.txt'
    try:
        with open(f, 'a', encoding='utf-8') as q:
            q.write(s)
    except OSError:
        pass
    return s, f


def main():
    import pygame
    import sound
    import ui
    from pages import TitleScreen
    pygame.mixer.pre_init(44100, -16, 2, 1024)
    pygame.init()
    app = ui.App()
    app.sound = sound.start(app)
    app.reset(TitleScreen(app))
    last = 0
    while True:
        try:
            app.run()
            break
        except Exception:                   # noqa: BLE001  a mistake of mine must not cost the player the adventure
            log()
            if time.time() - last < 5:
                raise
            last = time.time()
            if app.game and not getattr(app.top, 'nosave', ''):     # before every fight it is saved anyway
                try:
                    app.game.save('rescue')
                except Exception:           # noqa: BLE001
                    log()
            app.game = None
            app.reset(TitleScreen(app))
            app.note('Something went wrong. Your game is safe: choose Continue.')
    pygame.quit()


if __name__ == '__main__':
    try:
        main()
    except Exception:                       # noqa: BLE001
        s, f = log()
        s = 'The game could not go on.\n\n' + s[-900:] + f'\nThis text is also in {f}'
        if WINDOWS:
            ctypes.windll.user32.MessageBoxW(None, s, 'Karthmoor', 0x10)
        else:
            print(s, file=sys.stderr)
        sys.exit(1)
