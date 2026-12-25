"""Window, pictures, letters, panels and buttons shared by every screen. The picture is always 1600x900 and is stretched to the window."""
import json
import math
import os
import time
from collections import OrderedDict
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
IMG = DATA / 'img'


def _saves():
    """Saved games live beside the game, or in the home folder if nothing can be written there."""
    p = ROOT / 'saves'
    try:
        p.mkdir(exist_ok=True)
        t = p / 'test.tmp'
        t.write_text('ok', 'utf-8')
        t.unlink()
    except OSError:
        p = Path.home() / 'Karthmoor saves'
    return p


SAVES = _saves()
W, H = 1600, 900

INK, SOFT, RED = (62, 34, 22), (112, 78, 52), (168, 34, 22)
CREAM, PALE, GOLD, DGREEN = (250, 236, 206), (236, 206, 164), (255, 226, 140), (52, 112, 44)
SH = (0, 0, 0, 190)


# ------------------------------------------------------------------------------------------------ pictures
_img, _made = {}, OrderedDict()


def img(name):
    """Picture by name without extension, for example 'u/tex_red'."""
    s = _img.get(name)
    if s is None:
        p = IMG / (name + '.png')
        if not p.exists():
            p = IMG / (name + '.jpg')
        s = pygame.image.load(str(p))
        s = s.convert_alpha() if s.get_flags() & pygame.SRCALPHA else s.convert()
        _img[name] = s
    return s


def has(name):
    return name in _img or (IMG / (name + '.png')).exists() or (IMG / (name + '.jpg')).exists()


def keep(key, make, limit=900):
    """Remembers something that is slow to draw."""
    s = _made.get(key)
    if s is None:
        s = _made[key] = make()
        if len(_made) > limit:
            _made.popitem(last=False)
    else:
        _made.move_to_end(key)
    return s


def scaled(name, k, flip=False, gray=0.0):
    def make():
        s = img(name)
        if abs(k - 1) > .001:
            s = pygame.transform.smoothscale(s, (max(1, round(s.get_width() * k)), max(1, round(s.get_height() * k))))
        if flip:
            s = pygame.transform.flip(s, True, False)
        if gray:
            s = s.copy()
            g = pygame.transform.grayscale(s)
            g.set_alpha(int(255 * gray))
            s.blit(g, (0, 0))
        return s
    return keep(('sc', name, round(k, 3), flip, gray), make)


def fitted(name, w, h):
    return keep(('fit', name, w, h), lambda: pygame.transform.smoothscale(img(name), (w, h)))


def tinted(name, color, k=1.0):
    """Effect painted on black, coloured and resized; add it with BLEND_RGB_ADD."""
    def make():
        s = img(name)
        s = pygame.transform.smoothscale(s, (max(1, round(s.get_width() * k)), max(1, round(s.get_height() * k)))).convert()
        s.fill(tuple(max(0, min(255, int(c))) for c in color), special_flags=pygame.BLEND_RGB_MULT)
        return s
    return keep(('tint', name, tuple(int(c) // 6 * 6 for c in color), round(k, 2)), make)


def add(surf, name, color, x, y, k=1.0):
    s = tinted(name, color, k)
    surf.blit(s, (x - s.get_width() / 2, y - s.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)


def sprites(which):
    return _json('img/' + which)


_js = {}


def _json(name):
    if name not in _js:
        _js[name] = json.loads((DATA / name).read_text('utf-8'))
    return _js[name]


# ------------------------------------------------------------------------------------------------ letters
FACES = dict(t='Almendra-Regular.ttf', b='Almendra-Bold.ttf', title='UncialAntiqua-Regular.ttf', n='P052-Bold.otf', r='P052-Roman.otf', m='Macondo-Regular.ttf')
_fonts, _texts = {}, OrderedDict()


def font(face, size):
    k = (face, size)
    if k not in _fonts:
        _fonts[k] = pygame.font.Font(str(DATA / 'fonts' / FACES[face]), size)
    return _fonts[k]


def words(s, size, face, color, out=None):
    k = (s, size, face, color, out)
    t = _texts.get(k)
    if t is None:
        f = font(face, size)
        t = f.render(s, True, color[:3])
        if out:
            o = f.render(s, True, out[:3])
            n = out[3] if len(out) > 3 else 2
            c = pygame.Surface((t.get_width() + n * 2, t.get_height() + n * 2), pygame.SRCALPHA)
            for a in range(max(8, n * 6)):
                q = a / max(8, n * 6) * math.tau
                c.blit(o, (n + math.cos(q) * n, n + math.sin(q) * n))
            c.blit(t, (n, n))
            t = c
        elif len(color) > 3:
            t.set_alpha(color[3])
        _texts[k] = t
        if len(_texts) > 1800:
            _texts.popitem(last=False)
    else:
        _texts.move_to_end(k)
    return t


def text(surf, s, x, y, size=24, face='t', c=INK, a='la', sh=None, out=None, fit=0):
    """a: anchor, first letter l m r, second a (top) m (middle) b. sh: soft shadow colour. out: outline (r, g, b, width). fit: maximum width."""
    s = str(s)
    if fit:
        while size > 11 and font(face, size).size(s)[0] > fit:
            size -= 1
    t = words(s, size, face, c, out)
    w, h = t.get_size()
    x -= dict(l=0, m=w / 2, r=w)[a[0]]
    y -= dict(a=0, m=h / 2, b=h)[a[1]]
    if sh:
        surf.blit(words(s, size, face, sh), (x + 1, y + 2))
    surf.blit(t, (x, y))
    return pygame.Rect(x, y, w, h)


def wrap(s, face, size, width):
    f, out = font(face, size), []
    for par in str(s).split('\n'):
        line = ''
        for w in par.split(' '):
            q = (line + ' ' + w) if line else w
            if line and f.size(q)[0] > width:
                out.append(line)
                line = w
            else:
                line = q
        out.append(line)
    return out


def para(surf, s, x, y, width, size=22, face='t', c=INK, gap=1.08, a='l', sh=None):
    """Text in several lines. Returns the y below the last one."""
    lh = font(face, size).get_linesize() * gap
    for q in wrap(s, face, size, width):
        text(surf, q, x + (width / 2 if a == 'm' else 0), y, size, face, c, a + 'a', sh)
        y += lh
    return int(y)


def money(n):
    return f'{int(n):,}'


# ------------------------------------------------------------------------------------------------ panels
def _slice(name, w, h, t):
    """Frame of thickness t around a w x h hole, from a square picture."""
    s = img('u/fr_' + name)
    n = s.get_width()
    out = pygame.Surface((w + 2 * t, h + 2 * t), pygame.SRCALPHA)
    m = n - 2 * t
    for x in range(t, w + t, m):
        q = min(m, w + t - x)
        out.blit(s, (x, 0), (t, 0, q, t))
        out.blit(s, (x, h + t), (t, n - t, q, t))
    for y in range(t, h + t, m):
        q = min(m, h + t - y)
        out.blit(s, (0, y), (0, t, t, q))
        out.blit(s, (w + t, y), (n - t, t, t, q))
    for a, b, c, d in ((0, 0, 0, 0), (w + t, 0, n - t, 0), (0, h + t, 0, n - t), (w + t, h + t, n - t, n - t)):
        out.blit(s, (a, b), (c, d, t, t))
    return out


def thick(name):
    return int(''.join(c for c in name if c.isdigit()))


def frame(surf, name, r):
    r = pygame.Rect(r)
    t = thick(name)
    surf.blit(keep(('fr', name, r.w, r.h), lambda: _slice(name, r.w, r.h, t)), (r.x - t, r.y - t))


def _cut(name, w, h, ox=0, oy=0):
    s = img('u/tex_' + name)
    out = pygame.Surface((w, h)).convert()
    W0, H0 = s.get_size()
    for y in range(-(oy % H0), h, H0):
        for x in range(-(ox % W0), w, W0):
            out.blit(s, (x, y))
    return out


def tex(name, w, h, ox=0, oy=0):
    return keep(('tex', name, w, h, ox, oy), lambda: _cut(name, w, h, ox, oy))


def shade(w, h, a=110, r=10):
    """Soft shadow to put under a panel."""
    def make():
        k = 4
        s = pygame.Surface(((w + 4 * r) // k + 2, (h + 4 * r) // k + 2), pygame.SRCALPHA)
        for i in range(r // 2, -1, -1):
            pygame.draw.rect(s, (0, 0, 0, int(a * (1 - i / (r / 2 + 1)))), (r * 2 // k - i // 2, r * 2 // k - i // 2, w // k + i, h // k + i), border_radius=3)
        return pygame.transform.smoothscale(s, (w + 4 * r, h + 4 * r))
    return keep(('shade', w, h, a, r), make)


def panel(surf, r, name='parch', fr='gold5', sh=True, seed=0):
    r = pygame.Rect(r)
    if sh:
        surf.blit(shade(r.w, r.h), (r.x - 16, r.y - 12))
    surf.blit(tex(name, r.w, r.h, seed * 131, seed * 71), r)
    if fr:
        frame(surf, fr, r)


def paper(surf, name, x, y):
    """Torn parchment 'p_small', 'p_big' or 'p_wide' with its shadow."""
    s = img('u/' + name)

    def make():
        k = 5
        w, h = s.get_size()
        q = pygame.transform.smoothscale(s, (w // k, h // k))
        q.fill((0, 0, 0, 130), special_flags=pygame.BLEND_RGBA_MULT)
        c = pygame.Surface((w // k + 6, h // k + 6), pygame.SRCALPHA)
        c.blit(q, (3, 3))
        return pygame.transform.smoothscale(c, (w + 6 * k, h + 6 * k))
    surf.blit(keep(('ps', name), make), (x - 9, y - 5))
    surf.blit(s, (x, y))
    return pygame.Rect(x, y, *s.get_size())


def bar(surf, x, y, w, h, a, m, kind='hp', label=True, size=0, back=(54, 30, 24), ghost=0):
    c1, c2 = dict(hp=((240, 106, 76), (164, 34, 28)), sp=((124, 180, 236), (44, 82, 162)), xp=((246, 204, 96), (176, 118, 36)), poison=((160, 220, 100), (70, 130, 40)), foe=((255, 138, 76), (168, 30, 22)))[kind]
    pygame.draw.rect(surf, back, (x, y, w, h))
    if ghost > a:
        pygame.draw.rect(surf, (255, 228, 150), (x + 2, y + 2, int((w - 4) * min(1, ghost / max(1, m))), h - 4))
    n = int(round((w - 4) * max(0, min(1, a / max(1, m)))))
    if a > 0:
        n = max(1, n)
    for k in range(h - 4):
        q = k / max(1, h - 4)
        pygame.draw.line(surf, tuple(int(c1[i] + (c2[i] - c1[i]) * q) for i in range(3)), (x + 2, y + 2 + k), (x + 1 + n, y + 2 + k)) if n else None
    if label:
        s = f'{int(math.ceil(a)):,} / {int(m):,}' if label is True else label
        text(surf, s, x + w / 2, y + h / 2 + 1, size or max(11, h - 3), 'n', (255, 250, 236), 'mm', (0, 0, 0, 230))


def dim(surf, a=110, c=(30, 18, 14)):
    q = keep(('dim', a, c), lambda: _dim(a, c))
    surf.blit(q, (0, 0))


def _dim(a, c):
    q = pygame.Surface((W, H)).convert()
    q.fill(c)
    q.set_alpha(a)
    return q


# ------------------------------------------------------------------------------------------------ portraits and items
FACE_BG = [((232, 208, 158), (150, 112, 76)), ((204, 212, 176), (112, 122, 92)), ((204, 216, 226), (104, 122, 146)), ((240, 212, 170), (168, 120, 90))]


def _wash(w, h, a, b):
    s = pygame.Surface((9, 9)).convert()
    for y in range(9):
        for x in range(9):
            d = min(1, math.hypot(x / 8 - .42, y / 8 - .34) * 1.15)
            s.set_at((x, y), tuple(int(a[i] + (b[i] - a[i]) * d) for i in range(3)))
    return pygame.transform.smoothscale(s, (w, h))


def face(cls, w, h, bg=0, gray=False):
    """Portrait of a hero."""
    def make():
        s = _wash(w, h, *FACE_BG[bg % 4])
        p = img('h/c_' + cls)
        k = max(w / 200, h / 236)
        q = pygame.transform.smoothscale(p, (round(p.get_width() * k), round(p.get_height() * k)))
        s.blit(q, ((w - q.get_width()) // 2, h - q.get_height() + round(h * .05)))
        if gray:
            s = pygame.transform.grayscale(s)
            s.fill((170, 176, 190), special_flags=pygame.BLEND_RGB_MULT)
        return s
    return keep(('face', cls, w, h, bg, gray), make)


def foe_face(art, w, h, ally=False):
    def make():
        s = _wash(w, h, *(((214, 226, 236), (116, 138, 168)) if ally else ((255, 214, 160), (196, 110, 80))))
        p = img('e/p_' + art)
        k = max(w / p.get_width(), h / p.get_height())
        q = pygame.transform.smoothscale(p, (round(p.get_width() * k), round(p.get_height() * k)))
        s.blit(q, ((w - q.get_width()) // 2, h - q.get_height()))
        return s
    return keep(('foe', art, w, h, ally), make)


def art_level(it):
    r = ('common', 'fine', 'rare', 'epic', 'set', 'legendary').index(it['rarity'])
    return (0, 1, 2, 3, 4, 4)[r]


def item_icon(it):
    k, s = it['kind'], it['slot']
    n = {'helm': 'helm' + (k or 'heavy'), 'gloves': 'glove' + (k or 'light'), 'boots': 'boot' + (k or 'light'), 'armor': dict(cloth='robe', light='jerkin', heavy='plate', scale='scale').get(k, 'plate'), 'weapon': k}.get(s, s)
    return f'i/{n}{art_level(it)}'


def slot_box(surf, r, icon=None, color=None, hot=False, count=None, dark=False):
    """Little square for an item, a potion or a spell."""
    r = pygame.Rect(r)
    pygame.draw.rect(surf, (206, 180, 134) if not dark else (96, 66, 48), r)
    pygame.draw.rect(surf, (160, 130, 90) if not dark else (60, 40, 30), r, 2)
    if color:
        q = keep(('glowbox', r.w, r.h, color), lambda: _glowbox(r.w, r.h, color))
        surf.blit(q, r)
        pygame.draw.rect(surf, color, r, 2)
    if icon:
        k = (r.w - 6) / 84
        s = scaled(icon, k)
        surf.blit(s, (r.centerx - s.get_width() / 2, r.centery - s.get_height() / 2))
    if hot:
        pygame.draw.rect(surf, (255, 250, 220), r.inflate(2, 2), 2)
    if count is not None:
        text(surf, count, r.right - 4, r.bottom - 1, max(13, r.w // 4), 'n', (255, 250, 236), 'rb', out=(40, 24, 18, 2))


def _glowbox(w, h, c):
    s = pygame.Surface((9, 9), pygame.SRCALPHA)
    for y in range(9):
        for x in range(9):
            d = max(abs(x - 4), abs(y - 4)) / 4
            s.set_at((x, y), (*c, int(20 + 120 * d ** 1.6)))
    return pygame.transform.smoothscale(s, (w, h))


# ------------------------------------------------------------------------------------------------ buttons
class Button:
    def __init__(self, r, label='', act=None, icon=None, style='tan', key=None, on=True, tip=None, size=24, under=None, lit=False, sound='click'):
        self.r, self.label, self.act, self.icon, self.style = pygame.Rect(r), label, act, icon, style
        self.key, self.on, self.tip, self.size, self.under, self.lit, self.sound = key if isinstance(key, (tuple, list)) or key is None else (key,), on, tip, size, under, lit, sound

    def draw(self, s, hot):
        r = self.r
        surf = plate(self.style if self.on else 'grey', r.w, r.h, 1 if hot and self.on else 0)
        s.blit(shade(r.w, r.h, 90, 8), (r.x - 14, r.y - 12))
        s.blit(surf, r)
        if self.lit:
            pygame.draw.rect(s, (255, 236, 160), r.inflate(4, 4), 3, border_radius=2)
        x = r.centerx
        if self.icon:
            k = min(r.h - 14, r.w - 14, 50) / (84 if self.icon.startswith('i/') else 56)
            q = scaled(self.icon, k)
            if self.label:
                w = font('b', self.size).size(self.label)[0]
                gx = x - (w + q.get_width() + 8) / 2
                s.blit(q, (gx, r.centery - q.get_height() / 2))
                x = gx + q.get_width() + 8 + w / 2
            else:
                s.blit(q, (x - q.get_width() / 2, r.centery - q.get_height() / 2))
        if self.label:
            text(s, self.label, x, r.centery, self.size, 'b', (255, 246, 220) if self.on else (214, 210, 204), 'mm', (0, 0, 0, 200), fit=r.w - 12)
        if self.under:
            text(s, self.under, r.centerx, r.bottom + 13, 21, 'b', INK, 'mm')


def plate(color, w, h, hot=0):
    def make():
        n = min((36, 48, 66, 92), key=lambda a: abs(a - h))
        s = img(f'u/bt_{color}_{n}')
        if n != h:
            s = pygame.transform.smoothscale(s, (round(s.get_width() * h / n), h))
        out = pygame.Surface((w, h)).convert()
        W0 = s.get_width()
        a = w // 2
        if W0 < w:
            s = pygame.transform.smoothscale(s, (w + 4, h))
            W0 = w + 4
        out.blit(s, (0, 0), (0, 0, a, h))
        out.blit(s, (a, 0), (W0 - (w - a), 0, w - a, h))
        if hot:
            out.fill((34, 30, 22), special_flags=pygame.BLEND_RGB_ADD)
        return out
    return keep(('plate', color, w, h, hot), make)


class Screen:
    """One page of the game. The one on top receives the keys and the mouse."""
    over = False            # True: the page below is still visible
    still = False           # True: nothing moves by itself, so it is redrawn only after an event
    music = None

    def __init__(self, app):
        self.app, self.buttons, self.hot, self.tip, self.age = app, [], None, None, 0.0

    game = property(lambda s: s.app.game)

    def enter(self):
        """Called when it becomes the top page, the first time and every time it comes back."""

    def update(self, dt):
        self.age += dt

    def draw(self, s):
        pass

    def draw_buttons(self, s):
        for b in self.buttons:
            b.draw(s, b is self.hot)

    def press(self, b):
        if b.on and b.act:
            self.app.play(b.sound)
            b.act()
        elif not b.on:
            self.app.play('no')

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hot = next((b for b in reversed(self.buttons) if b.r.collidepoint(e.pos)), None)
            self.move(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                b = next((b for b in reversed(self.buttons) if b.r.collidepoint(e.pos)), None)
                if b:
                    self.press(b)
                else:
                    self.click(e.pos)
            elif e.button == 3:
                self.back()
            elif e.button in (4, 5):
                self.wheel(-1 if e.button == 4 else 1, e.pos)
        elif e.type == pygame.KEYDOWN:
            b = next((b for b in self.buttons if b.key and e.key in b.key and b.on), None)
            if b:
                self.press(b)
            else:
                self.key(e.key, e)

    def move(self, pos):
        pass

    def click(self, pos):
        pass

    def back(self):
        pass

    def wheel(self, d, pos):
        pass

    def key(self, k, e):
        if k == pygame.K_ESCAPE:
            self.back()


def tooltip(surf, pos, lines, width=360, pad=14):
    """lines: list of (text, size, face, colour) or None for a thin line. Drawn near pos and always inside the screen."""
    rows, h = [], pad
    w = 0
    for q in lines:
        if q is None:
            rows.append(None)
            h += 9
            continue
        s, size, fc, c = q
        for t in wrap(s, fc, size, width):
            rows.append((t, size, fc, c))
            w = max(w, font(fc, size).size(t)[0])
            h += int(font(fc, size).get_linesize() * 1.02)
    h += pad - 4
    w = min(width, w) + pad * 2
    x, y = pos[0] + 22, pos[1] + 18
    if x + w > W - 8:
        x = pos[0] - w - 14
    if y + h > H - 8:
        y = max(8, H - 8 - h)
    x = max(8, x)
    r = pygame.Rect(int(x), int(y), int(w), int(h))
    panel(surf, r, 'parch', 'gold3', seed=2)
    y = r.y + pad - 4
    for q in rows:
        if q is None:
            pygame.draw.line(surf, (176, 140, 96), (r.x + pad, y + 4), (r.right - pad, y + 4))
            y += 9
            continue
        text(surf, q[0], r.x + pad, y, q[1], q[2], q[3])
        y += int(font(q[2], q[1]).get_linesize() * 1.02)
    return r


# ------------------------------------------------------------------------------------------------ the window
class App:
    """Keeps the pages of the game in a pile and shows the top one."""

    def __init__(self, test=False):
        os.environ.setdefault('SDL_RENDER_SCALE_QUALITY', 'linear')
        os.environ.setdefault('SDL_HINT_RENDER_SCALE_QUALITY', '1')
        self.test = test
        self.options = dict(music=.3, sound=.9, full=True, speed=1, cheat=False)
        SAVES.mkdir(exist_ok=True)
        try:
            self.options.update(json.loads((SAVES / 'options.json').read_text('utf-8')))
        except (OSError, ValueError):
            pass
        pygame.display.set_caption('Karthmoor: The Last Flame')
        try:
            pygame.display.set_icon(pygame.image.load(str(IMG / 'icon.png')))
        except (OSError, pygame.error):
            pass
        self.window()
        self.pile, self.running, self.game, self.sound = [], True, None, None
        self.clock = pygame.time.Clock()
        self.notes, self.fade, self.dirty = [], 0.0, True
        self.canvas = pygame.Surface((W, H)).convert()

    def window(self):
        """SCALED lets the graphics card stretch the picture; if that fails the picture is stretched here."""
        self.own = False
        if self.test:
            self.win = pygame.display.set_mode((W, H))
            return
        flags = pygame.FULLSCREEN if self.options['full'] else pygame.RESIZABLE
        try:
            self.win = pygame.display.set_mode((W, H), pygame.SCALED | flags)
        except pygame.error:
            os.environ.pop('PYGAME_FORCE_SCALE', None)      # it would insist on the same mode
            size = pygame.display.get_desktop_sizes()[0]
            self.win = pygame.display.set_mode(size if self.options['full'] else (min(W, size[0] - 80), min(H, size[1] - 120)), flags)
            self.own = True

    def toggle_full(self):
        self.options['full'] = not self.options['full']
        self.window()
        self.save_options()
        self.dirty = True

    def save_options(self):
        try:
            (SAVES / 'options.json').write_text(json.dumps(self.options), 'utf-8')
        except OSError:
            pass

    def quick(self, save):
        """F5 keeps the game anywhere except in a fight, F9 goes back to it from anywhere."""
        if not save:
            from pages import load_game
            load_game(self, 'quick')
        elif self.nosave:
            self.play('no')
            self.note(self.nosave)
        else:
            self.game.save('quick')
            self.play('save')
            self.note('Game saved.')

    # -- pages
    top = property(lambda s: s.pile[-1] if s.pile else None)
    nosave = property(lambda s: next((p.nosave for p in reversed(s.pile) if getattr(p, 'nosave', '')), ''))      # why the game cannot be saved now

    def push(self, page, fade=False):
        self.pile.append(page)
        page.enter()
        self._changed(fade)

    def pop(self, n=1, fade=False):
        for _i in range(n):
            self.pile.pop()
        if self.pile:
            self.pile[-1].enter()
        self._changed(fade)

    def swap(self, page, fade=False):
        self.pile.pop()
        self.push(page, fade)

    def reset(self, page, fade=True):
        self.pile.clear()
        self.push(page, fade)

    def _changed(self, fade):
        if fade:
            self.fade = 1.0
        self.dirty = True
        for p in reversed(self.pile):
            if p.music:
                m = p.music() if callable(p.music) else p.music
                if self.sound:
                    self.sound.music(m)
                break
        self._mouse()

    def _mouse(self):
        if self.top:
            p = self.mouse()
            self.top.hot = next((b for b in reversed(self.top.buttons) if b.r.collidepoint(p)), None)

    def play(self, name, vol=1.0):
        if self.sound:
            self.sound.play(name, vol)

    def note(self, s, color=CREAM):
        """Short message that floats for a moment."""
        self.notes = [n for n in self.notes if n[0] != s][-2:] + [[s, color, 2.6]]
        self.dirty = True

    # -- mouse positions inside the 1600x900 picture
    def _box(self):
        w, h = self.win.get_size()
        k = min(w / W, h / H)
        return k, (w - W * k) / 2, (h - H * k) / 2

    def mouse(self):
        if self.test:
            return getattr(self, 'fake', (0, 0))
        p = pygame.mouse.get_pos()
        if not self.own:
            return p
        k, x, y = self._box()
        return int((p[0] - x) / k), int((p[1] - y) / k)

    def events(self):
        for e in pygame.event.get():
            if self.own and hasattr(e, 'pos'):
                k, x, y = self._box()
                e = pygame.event.Event(e.type, {**e.dict, 'pos': (int((e.pos[0] - x) / k), int((e.pos[1] - y) / k))})
            yield e

    # -- life
    def step(self, dt, events):
        for e in events:
            self.dirty = True
            if e.type == pygame.QUIT:
                self.quit()
                return
            if e.type == pygame.KEYDOWN and (e.key == pygame.K_F11 or e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                self.toggle_full()
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_TAB and e.mod & pygame.KMOD_ALT:
                continue                    # going to another window
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_F5, pygame.K_F9) and self.game:
                self.quick(e.key == pygame.K_F5)
                continue
            if self.fade > .55:
                continue
            if self.top:
                self.top.handle(e)
        if self.top:
            self.top.update(dt)
        if self.fade > 0:
            self.fade = max(0, self.fade - dt * 3.2)
            self.dirty = True
        if self.notes:
            for n in self.notes:
                n[2] -= dt
            self.notes = [n for n in self.notes if n[2] > 0]
            self.dirty = True
        if self.sound:
            self.sound.update(dt)

    def paint(self, s=None):
        s = s or self.canvas
        i = len(self.pile) - 1
        while i > 0 and self.pile[i].over:
            i -= 1
        for p in self.pile[max(0, i):]:
            p.draw(s)
        y = 872 - 50 * len(self.notes)
        for m, c, t in self.notes:
            a = int(255 * min(1, t * 2))
            q = words(m, 27, 'b', c)
            r = pygame.Rect(0, 0, q.get_width() + 48, 44)
            r.center = (W // 2, y)
            b = tex('brown', r.w, r.h).copy()
            b.set_alpha(a)
            s.blit(b, r)
            q = q.copy()
            q.set_alpha(a)
            s.blit(q, (r.x + 24, r.centery - q.get_height() / 2))
            y += 50
        if self.fade > 0:
            dim(s, int(255 * min(1, self.fade)) // 8 * 8, (24, 14, 10))
        return s

    def show(self):
        s = self.paint()
        if self.own:
            k, x, y = self._box()
            self.win.fill((0, 0, 0))
            self.win.blit(pygame.transform.smoothscale(s, (int(W * k), int(H * k))), (x, y))
        else:
            self.win.blit(s, (0, 0))
        pygame.display.flip()

    def run(self):
        idle, wall, work = 0, 0.0, 0.0
        self.pace = 60
        while self.running and self.pile:
            dt = min(.05, self.clock.tick(self.pace) / 1000)
            self.step(dt, self.events())
            if not self.running or not self.pile:
                break
            idle += dt
            if self.dirty or not self.top.still or idle > .4:
                self.dirty, idle = False, 0
                a, b = time.perf_counter(), time.process_time()
                self.show()
                wall += (time.perf_counter() - a - wall) * .04
                work += (time.process_time() - b - work) * .04
                # without a graphics card 30 even pictures look better than 45 uneven ones; waiting for the screen is not work
                self.pace = 30 if wall > .0145 and work > wall * .6 else 60 if wall < .0105 else self.pace

    def quit(self):
        self.running = False
