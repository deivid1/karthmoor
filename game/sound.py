"""Music and sounds. If the computer has no sound card the game simply stays silent."""
import pygame

from ui import DATA

SND = DATA / 'snd'


def loud(x):
    """Strength of the sound for a mark of the options, 0 to 1. Ears count in steps, not in amounts: every tenth sounds equally softer than the one before, down to almost nothing."""
    return 100 ** (x - 1) if x > 0 else 0.0


class Sound:
    def __init__(self, app):
        self.app, self.fx = app, {}
        self.now, self.next, self.level = None, None, 0.0
        pygame.mixer.set_num_channels(20)

    def music(self, name):
        """Asks for a tune: the old one fades out first."""
        if name != (self.next or self.now):
            self.next = name

    def play(self, name, vol=1.0):
        v = loud(self.app.options['sound']) * vol
        if v <= 0:
            return
        s = self.fx.get(name)
        if s is None:
            try:
                s = pygame.mixer.Sound(str(SND / (name + '.ogg')))
            except (OSError, pygame.error):
                s = False
            self.fx[name] = s
        if s:
            c = s.play()
            if c:
                c.set_volume(max(1 / 128, min(1.0, v)))

    def update(self, dt):
        top = loud(self.app.options['music'])
        if self.next:
            if self.now and self.level > 0:
                self.level = max(0.0, self.level - dt * 2.2)
            else:
                self.now, self.next = self.next, None
                try:
                    pygame.mixer.music.load(str(SND / (self.now + '.ogg')))
                    pygame.mixer.music.set_volume(0)
                    pygame.mixer.music.play(-1)
                except (OSError, pygame.error):
                    pass
        elif self.level < 1:
            self.level = min(1.0, self.level + dt * 1.4)
        v = round(top * self.level ** 1.5, 4)
        if v != getattr(self, 'last', None):
            self.last = v
            pygame.mixer.music.set_volume(v)


def start(app):
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.init(44100, -16, 2, 1024)
        except pygame.error:
            return None
    return Sound(app)
