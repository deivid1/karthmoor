"""The whole map on one page, as far as the party has seen it. The rest is still parchment."""
import pygame

import realm as W
import ui
from mapview import seal
from ui import INK, RED, SOFT, Button, Screen, text

PAGE = pygame.Rect(24, 20, 1552, 860)
SEAL = 30
LEGEND = [('u/ic_bed', False, 'Inn'), ('u/ic_sword', False, 'Arms and armor'), ('u/ic_book', False, 'Magic shop'), ('u/ic_skull', False, 'Dungeon'), ('u/ic_key', False, 'Lair'), ('u/ic_skull', True, 'Cleared')]


class AtlasScreen(Screen):
    still = True

    def __init__(self, app, view):
        super().__init__(app)
        self.view, self.hint = view, None
        out = view.map.outside
        w, h = view.size
        box = pygame.Rect(40, 134, 1520, 527) if out else pygame.Rect(40, 98, 1520, 608)
        self.k = min(box.w / w, box.h / h)
        self.r = pygame.Rect(0, 0, round(w * self.k), round(h * self.k))
        self.r.center = box.center
        self.places = [(*self.at(x, y, 12), *q) for x, y, *q in view.places()]
        self.buttons = [Button((660, 794, 280, 56), 'Back', self.back, None, 'tan', (pygame.K_TAB, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER))]
        self.page = self.make()

    def at(self, x, y, up=0):
        """Where a point of the map is on this page; whatever is drawn `up` above it stays inside."""
        return self.r.x + x * self.k, max(self.r.y + 16, self.r.y + y * self.k - up)

    def make(self):
        """Nothing changes while the page is open, so it is drawn once."""
        g, v, r = self.game, self.view, self.r
        s = pygame.Surface((ui.W, ui.H)).convert()
        s.blit(ui.img('u/tex_red' if v.map.outside else 'u/tex_wood'), (0, 0))
        ui.panel(s, PAGE, 'parch', 'gold11', False)
        text(s, 'Karthmoor' if v.map.outside else W.DUNGEONS[g.where]['name'], 800, 62, 44, 'title', RED, 'mm')
        clip = r.inflate(8, 8)
        pygame.draw.rect(s, (120, 80, 48), clip.inflate(6, 6), 2)
        pygame.draw.rect(s, (150, 108, 68), clip, 1)
        s.set_clip(r)
        v.parch(s, 0, 0, r)
        s.blit(land(v, r.size, self.k), r)
        for x, y, icon, done, *_ in self.places:
            q = small(icon, done)
            s.blit(q, (x - q.get_width() / 2, y - q.get_height() / 2))
        x, y = self.at(*v.map.spot(*g.pos))
        left = x > r.right - 60
        s.blit(flag(left), (x - (47 if left else 9), y - 35))
        s.set_clip(None)
        if v.map.outside:
            for n, q in enumerate(W.REGIONS):       # the first four lands lie below, the others come back above them
                if q['id'] in g.visited:
                    text(s, q['name'], r.x + r.w * ((n if n < 4 else 7 - n) + .5) / 4, r.bottom + 24 if n < 4 else r.y - 22, 25, 'b', RED if n == g.region else INK, 'mm')
        self.legend(s)
        return s

    def legend(self, s):
        rows = [(flag(), 'You are here')] + ([(small(i, d), t) for i, d, t in LEGEND] if self.view.map.outside else [(small('u/ic_door', False), 'Stairs to the outside')])
        w = [q.get_width() + 8 + ui.font('t', 23).size(t)[0] for q, t in rows]
        x = 800 - (sum(w) + 40 * (len(w) - 1)) / 2
        for (q, t), n in zip(rows, w):
            s.blit(q, (x, 752 - q.get_height() / 2))
            text(s, t, x + q.get_width() + 8, 752, 23, 't', INK, 'lm')
            x += n + 40

    def back(self):
        self.app.play('click')
        self.app.pop()

    def move(self, pos):
        near = min(((abs(x - pos[0]) + abs(y - pos[1]), name, line) for x, y, _, _, name, line in self.places), default=None)
        self.hint = [(near[1], 25, 'b', INK)] + [(near[2], 21, 't', SOFT)] * bool(near[2]) if near and near[0] < 22 else None

    def draw(self, s):
        s.blit(self.page, (0, 0))
        self.draw_buttons(s)
        if self.hint:
            ui.tooltip(s, self.app.mouse(), self.hint, 380)


def land(v, size, k):
    """The painted land where somebody has been, with a torn brown edge, and nothing anywhere else."""
    m = v.map
    if m.outside:
        pic = ui.keep(('atlas',), lambda: pygame.image.load(str(ui.DATA / 'maps' / 'world_small.jpg')).convert())
    else:
        pic = pygame.transform.smoothscale(v.layer(0).pic, size)
    out, cut = pygame.Surface(size, pygame.SRCALPHA), pygame.Surface(size, pygame.SRCALPHA)
    cut.fill((255, 255, 255, 0))
    spots = []
    for n, known in enumerate(v.place.seen):
        if known:
            i, j = n % m.cols, n // m.cols
            spots += [((i * 7 + j * 13 + int(y)) % 6, x * k, y * k) for x, y in v.marks(i, j)]
    for s, name, q, c in ((out, 'u/fog_ink', k + .05, (96, 66, 44)), (cut, 'u/fog_cut', k, (255, 255, 255))):
        b = [brush(f'{name}{n}', q, c) for n in range(6)]
        dx, dy = b[0].get_width() / 2, b[0].get_height() / 2
        s.blits([(b[n], (x - dx, y - dy)) for n, x, y in spots], False)
    pic = pic.convert_alpha()
    pic.blit(cut, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    out.blit(pic, (0, 0))
    return out


def brush(name, k, c):
    """One colour up to its soft edge: a small brush would carry the black of its empty corners into the picture."""
    def make():
        q = ui.scaled(name, k).copy()
        q.fill((*c, 0), special_flags=pygame.BLEND_RGBA_MAX)
        return q
    return ui.keep(('brush', name, round(k, 3)), make)


def small(icon, done):
    return ui.keep(('small', icon, done), lambda: pygame.transform.smoothscale(seal(icon, done), (SEAL, SEAL)))


def flag(left=False):
    """A red flag stuck in the page where the party is, leaning away from the seal above. Its foot is at 9, 35, or at 47, 35 when it leans to the left."""
    def make():
        q, k = pygame.Surface((56 * 4, 42 * 4), pygame.SRCALPHA), 4
        cloth, pole = [(25, 4), (52, 10), (19, 17)], [(24.6, 2.6), (9, 34)]
        up = lambda a: [(x * k, y * k) for x, y in a]

        def line(a, w, c):
            pygame.draw.lines(q, c, False, up(a), round(w * k))
            for p in up(a):
                pygame.draw.circle(q, c, p, w * k / 2)
        pygame.draw.ellipse(q, (50, 22, 14), (1 * k, 29 * k, 16 * k, 12 * k))
        pygame.draw.ellipse(q, (255, 226, 140), (2.6 * k, 30.4 * k, 12.8 * k, 9.2 * k))
        line(cloth + cloth[:1], 3.2, (50, 22, 14))
        line(pole, 5.4, (50, 22, 14))
        pygame.draw.polygon(q, (222, 40, 26), up(cloth))
        pygame.draw.polygon(q, (255, 112, 78), up([cloth[0], cloth[1], (22, 10.4)]))
        line(pole, 2.6, (240, 204, 130))
        q = pygame.transform.smoothscale(q, (56, 42))
        return pygame.transform.flip(q, True, False) if left else q
    return ui.keep(('flag', left), make)
