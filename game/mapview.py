"""The map on screen: painted land, parchment where nobody has been, the party and everything that waits for it."""
import math
from collections import OrderedDict

import pygame

import realm as W
import rules as R
import ui
from ui import CREAM, GOLD, INK, PALE, RED, Button, Screen, text

VIEW = pygame.Rect(24, 24, 1250, 806)
SIDE = pygame.Rect(1306, 24, 270, 806)
ICON = dict(inn='u/ic_bed', arms='u/ic_sword', magic='u/ic_book', castle='u/ic_key', ruin='u/ic_key', bones='u/ic_key', oasis='u/ic_key')
FOE_SIZE = .39


def foe_sprite(key):
    e = R.ENEMIES[key]
    return e['art'], e.get('scale', 1.0)


class Layer:
    """One painted piece of the map with its parchment on top."""

    def __init__(self, view, n):
        m, self.n = view.map, n
        cx, cy = n % view.nx, n // view.nx
        self.r = pygame.Rect(cx * m.cw, cy * m.ch, m.cw, m.ch)
        self.pic, self.fog = None, None
        self.view = view
        tiles = view.tiles_in(self.r)
        self.blank = not tiles
        if tiles:
            self.open(tiles)

    def open(self, tiles):
        m = self.view.map
        f = ui.DATA / 'maps' / (f'w_{self.n}.jpg' if m.outside else f'd_{m.name}.jpg')
        self.pic = pygame.image.load(str(f)).convert()
        self.fog = pygame.Surface(self.r.size, pygame.SRCALPHA).convert_alpha()
        self.view.parch(self.fog, self.r.x, self.r.y, self.fog.get_rect())
        self.blank = False
        self.stamp(tiles, tiles)

    def stamp(self, ink, cut):
        v = self.view
        for kind, group in (('ink', ink), ('cut', cut)):
            for i, j in group:
                for x, y in v.marks(i, j):
                    x, y = x - self.r.x - 75, y - self.r.y - 65
                    if -150 < x < self.r.w and -130 < y < self.r.h:
                        k = (i * 7 + j * 13 + int(y)) % 6
                        if kind == 'ink':
                            self.fog.blit(ui.img(f'u/fog_ink{k}'), (x, y))
                        else:
                            self.fog.blit(v.cutter(k), (x, y), special_flags=pygame.BLEND_RGBA_SUB)


class MapView:
    """Draws one map of the game around the party."""

    def __init__(self, game):
        self.game, self.map, self.place = game, game.map, game.place
        m = self.map
        self.nx, self.ny = max(1, round(m.cols * m.tw / m.cw)), max(1, round(m.rows * m.th / m.ch))
        self.size = (m.cols * m.tw, m.rows * m.th)
        self.layers = OrderedDict()
        self.k = .68 if m.outside else .92
        self.cam = [0.0, 0.0]
        self.px = list(m.spot(*game.pos))
        self.face, self.up, self.t, self.t0, self.walking = 1, False, 0.0, 0.0, False
        self.center(True)
        self.meta = ui.sprites('sprites.json')
        self.things = ui.sprites('m/sprites.json')
        self.grid = {}
        size = {}
        for q in m.front:
            w, h = size.get(q[0]) or size.setdefault(q[0], ui.img(q[0]).get_size())
            for a in range(int(q[1]) // 256, int(q[1] + w) // 256 + 1):
                for b in range(int(q[2]) // 256, int(q[2] + h) // 256 + 1):
                    self.grid.setdefault((a, b), []).append((q[3], q[1], q[2], q[0], w, h))
        self.marks_ = {}

    # -- parchment
    def cutter(self, k):
        def make():
            s = ui.img(f'u/fog_cut{k}').copy()
            s.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
            return s
        return ui.keep(('cutter', k), make)

    def parch(self, s, ox, oy, r):
        t = ui.img('u/fog')
        w, h = t.get_size()
        for y in range(r.y - (oy + r.y) % h, r.bottom, h):
            for x in range(r.x - (ox + r.x) % w, r.right, w):
                s.blit(t, (x, y))

    def marks(self, i, j):
        """Points of the picture that belong to a tile; several when it is a cliff."""
        q = self.marks_.get((i, j))
        if q is None:
            m = self.map
            x, y = m.spot(i, j)
            q = [(x, y)]
            if m.outside and j + 1 < m.rows:
                y2 = m.spot(i, j + 1)[1]
                y += 40
                while y < y2 - 20:
                    q.append((x, y))
                    y += 40
            self.marks_[(i, j)] = q
        return q

    def tiles_in(self, r):
        m, p = self.map, self.place
        i0, i1 = max(0, r.x // m.tw - 2), min(m.cols, r.right // m.tw + 3)
        j0, j1 = max(0, r.y // m.th - 2), min(m.rows, r.bottom // m.th + 8)
        return [(i, j) for j in range(j0, j1) for i in range(i0, i1) if p.seen[j * m.cols + i]]

    def reveal(self, new):
        if not new:
            return
        m, cut, p = self.map, set(new), self.place
        for i, j in new:
            for b in range(-2, 3):
                for a in range(-2, 3):
                    if p.known(i + a, j + b):
                        cut.add((i + a, j + b))
        xs, ys = [m.spot(*q)[0] for q in new], [m.spot(*q)[1] for q in new]
        box = pygame.Rect(min(xs) - 90, min(ys) - 80, max(xs) - min(xs) + 180, max(ys) - min(ys) + 400)
        for l in self.layers.values():
            if l.r.colliderect(box):
                if l.blank:
                    t = self.tiles_in(l.r)
                    if t:
                        l.open(t)
                else:
                    l.stamp(new, cut)

    def layer(self, n):
        if n not in self.layers:
            self.layers[n] = Layer(self, n)
            while len(self.layers) > 14:
                self.layers.popitem(last=False)
        self.layers.move_to_end(n)
        return self.layers[n]

    # -- camera
    def center(self, now=False, dt=0.0):
        tx, ty = self.px[0] - VIEW.w / 2, self.px[1] - VIEW.h / 2 - 10
        tx, ty = max(0, min(self.size[0] - VIEW.w, tx)), max(0, min(self.size[1] - VIEW.h, ty))
        q = 1 if now else min(1, dt * 7)
        self.cam[0] += (tx - self.cam[0]) * q
        self.cam[1] += (ty - self.cam[1]) * q

    def drag(self, dx, dy):
        self.cam[0] = max(0, min(self.size[0] - VIEW.w, self.cam[0] - dx))
        self.cam[1] = max(0, min(self.size[1] - VIEW.h, self.cam[1] - dy))

    def tile_at(self, pos):
        """Tile under the mouse, looking first at the figures and buildings."""
        if not VIEW.collidepoint(pos):
            return None
        x, y = pos[0] - VIEW.x + self.cam[0], pos[1] - VIEW.y + self.cam[1]
        m, g = self.map, self.game
        i = int(x // m.tw)
        best = None
        for f in self.place.foes:
            if f['on'] and 'in' not in f and self.place.known(f['i'], f['j']):
                fx, fy = m.spot(f['i'], f['j'])
                if abs(x - fx) < 40 and -95 * self.k - 10 < y - fy < 16 and (best is None or fy > best[0]):
                    best = (fy, (f['i'], f['j']))
        if best:
            return best[1]
        if m.outside:
            for (a, b), n in m.doors.items():
                p = m.pois[n]
                fx, fy = m.spot(a, b)
                if abs(x - fx) < 70 and p['top'] < y < fy + 16 and self.place.known(a, b):
                    return a, b
        if not m.outside:
            j = int(y // m.th)
            return (i, j) if 0 <= i < m.cols and 0 <= j < m.rows else None
        if not 0 <= i < m.cols:
            return None
        for j in range(min(m.rows - 1, int(y // m.th) + 7), -1, -1):
            cy = m.spot(i, j)[1]
            if abs(y - cy) <= m.th / 2 + 1:
                return i, j
            if cy < y - m.th:
                break
        return None

    # -- drawing
    def draw(self, s, marks=(), route=()):
        clip = s.get_clip()
        s.set_clip(VIEW)
        ox, oy = VIEW.x - int(self.cam[0]), VIEW.y - int(self.cam[1])
        m, v = self.map, pygame.Rect(int(self.cam[0]), int(self.cam[1]), VIEW.w, VIEW.h)
        ls = []
        for cy in range(v.y // m.ch, min(self.ny - 1, v.bottom // m.ch) + 1):
            for cx in range(v.x // m.cw, min(self.nx - 1, v.right // m.cw) + 1):
                ls.append(self.layer(cy * self.nx + cx))
        for l in ls:
            if l.pic:
                s.blit(l.pic, (l.r.x + ox, l.r.y + oy))
        for k, (i, j) in enumerate(route):
            x, y = m.spot(i, j)
            self.pebble(s, x + ox, y + oy, k == len(route) - 1)
        self.objects(s, ox, oy, v)
        d = self.game.dark() if m.outside else 0
        if d > .02:
            s.fill((int(255 - 92 * d), int(255 - 78 * d), int(255 - 28 * d)), VIEW, pygame.BLEND_RGB_MULT)
            ui.add(s, 'u/fx_glow', (96 * d, 66 * d, 26 * d), self.px[0] + ox, self.px[1] + oy - 20, 4.2)
        for l in ls:
            if l.fog:
                s.blit(l.fog, (l.r.x + ox, l.r.y + oy))
            else:
                r = l.r.move(ox, oy).clip(VIEW)
                s.set_clip(r)
                self.parch(s, int(self.cam[0]) - VIEW.x, int(self.cam[1]) - VIEW.y, r)
                s.set_clip(VIEW)
        self.signs(s, ox, oy)
        s.set_clip(clip)

    def pebble(self, s, x, y, last):
        r = 7 if last else 4
        pygame.draw.ellipse(s, (60, 40, 20), (x - r - 1, y - r * .7, 2 * r + 4, r * 1.7))
        pygame.draw.ellipse(s, (255, 214, 92) if not last else (240, 110, 70), (x - r, y - r * .8 - 1, 2 * r, r * 1.6))

    def objects(self, s, ox, oy, v):
        g, m, out = self.game, self.map, []
        big = v.inflate(260, 320)
        for c in self.place.chests:
            if 'in' in c:
                continue
            x, y = m.spot(c['i'], c['j'])
            if big.collidepoint(x, y) and self.place.known(c['i'], c['j']):
                out.append(((c['j'] + .5) * m.th, x, y, 'chest', c))
        for f in self.place.foes:
            if f['on'] and 'in' not in f:
                x, y = m.spot(f['i'], f['j'])
                if big.collidepoint(x, y) and self.place.known(f['i'], f['j']):
                    out.append(((f['j'] + .5) * m.th, x, y, 'foe', f))
        ground = self.ground()
        out.append((ground, self.px[0], self.px[1], 'party', None))
        for y0, x, y, kind, q in sorted(out, key=lambda a: a[0]):
            figs = getattr(self, '_' + kind)(q)
            for name, dx, dy, k, flip, a in sorted(figs, key=lambda f: f[2]):
                self.stand(s, ox, oy, name, x + dx, y + dy, y0 + dy, k, flip, a)

    def ground(self):
        """Depth of the party, following it between two tiles."""
        g, m = self.game, self.map
        return (g.pos[1] + .5) * m.th if not self.walking else self.gy

    def stand(self, s, ox, oy, name, x, y, ground, k, flip, anchor):
        """Draws a figure, its shadow, and then whatever is painted in front of it."""
        q = ui.keep(('bright', name, round(k, 3), flip), lambda: _bright(ui.scaled(name, k, flip)))
        w, h = q.get_size()
        ax, ay = anchor[0] * k, anchor[1] * k
        if flip:
            ax = w - ax
        X, Y = round(x - ax), round(y - ay)
        sw = max(16, min(150, int(w * .8)))
        sh = ui.fitted('u/fx_shadow', sw, max(6, int(sw * .30)))
        s.blit(sh, (x - sw / 2 + 5 + ox, y - sh.get_height() * .55 + oy))
        s.blit(q, (X + ox, Y + oy))
        r = pygame.Rect(X, Y, w, h)
        near = set()
        for a in range(r.x // 256, r.right // 256 + 1):
            for b in range(r.y // 256, r.bottom // 256 + 1):
                for t in self.grid.get((a, b), ()):
                    if t[0] > ground + 3 and t[1] < r.right and t[1] + t[4] > r.x and t[2] < r.bottom and t[2] + t[5] > r.y:
                        near.add(t)
        if near:
            c = s.get_clip()
            s.set_clip(r.move(ox, oy).clip(c))
            for t in sorted(near):
                s.blit(ui.img(t[3]), (t[1] + ox, t[2] + oy))
            s.set_clip(c)

    def _chest(self, c):
        n = ('m/chesto' if c['open'] else 'm/chest')
        q = self.things[n[2:]]
        return [(n, 0, 4, (.86 if not c['big'] else 1.15) * (1 if not self.map.outside else .8), False, (q['ax'], q['ay']))]

    def _foe(self, f):
        """One creature stands for the whole group, as big as it can be without hiding the land."""
        key = W.leader(f['g'])[0]
        art, sc = foe_sprite(key)
        a, boss = self.meta[art], R.ENEMIES[key]['boss']
        k = self.k * FOE_SIZE * sc * (1.3 if not boss else 1.1)
        top = (118 if not boss else 150) if self.map.outside else (165 if not boss else 235)
        k = min(k, top / a['h'], top * 1.35 / a['w'])
        k = round(k * (1 + .012 * round(math.sin(self.t0 * 2.1 + f['i'] * 1.7 + f['j']) * 2) / 2), 4)
        return [('e/' + art, 0, 5 * self.k / .68, k, False, (a['ax'], a['ay']))]

    def _party(self, _):
        al = [h for h in self.game.party if h.alive]
        q = self.k / .68
        spots = [(6, 11), (-27, 7), (31, -5), (-4, -14)] if not self.up else [(-4, -13), (29, -6), (-30, 3), (5, 11)]
        out = []
        for n, (h, (x, y)) in enumerate(zip(al, spots)):
            name = ('r_' if self.up else 'f_') + h.cls
            a = self.meta[name]
            bob = abs(math.sin(self.t * math.pi * 2 + n * 1.3)) * 3.2 if self.walking else 0
            out.append(('h/' + name, x * self.face * q, y * q, self.k, self.face > 0, (a['ax'], a['ay'] + bob / self.k)))
        return out

    def signs(self, s, ox, oy):
        """Little seals over the houses and doors that are already known."""
        for x, y, icon, done, *_ in self.places():
            X, Y = x + ox, y + oy - 14
            if VIEW.inflate(60, 60).collidepoint(X, Y):
                s.blit(seal(icon, done), (X - 20, max(Y, VIEW.y + 22) - 20))

    def places(self):
        """Houses and doors already known: their top in the picture, their seal, whether nothing is left to do there, and their name."""
        m, out = self.map, []
        if not m.outside:
            x, y = m.spot(*m.start)
            return [(x, y - 42, 'u/ic_door', False, 'Stairs to the outside', '')] if self.place.known(*m.start) else []
        for (i, j), n in m.doors.items():
            if self.place.known(i, j):
                p = m.pois[n]
                done = W.DUNGEONS[p['k']]['boss'] in self.game.slain if p['k'] in W.DUNGEONS else p['k'] in W.LANDMARK and self.place.house[(i, j)]['open']
                out.append((m.spot(i, j)[0], p['top'], ICON.get(p['k'], 'u/ic_skull'), done, *place_name(p)))
        return out


# ------------------------------------------------------------------------------------------------ the page
STEP = .135


class MapScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.held, self.path, self.goal, self.view = [], [], None, None
        self.msg, self.hover, self.hint, self.route = '', None, None, []
        self.banner = None
        self.wait = 0.0
        self.dragging = False
        self.reload()

    def music(self):
        g = self.game
        if g.where != 'world':
            return 'dungeon2' if W.DUNGEONS[g.where]['r'] >= 3 else 'dungeon1'
        return ('map1', 'map1', 'map2', 'map2', 'map3', 'map3', 'map3', 'map3')[g.region]

    def reload(self):
        self.view = MapView(self.game)
        self.path, self.goal, self.walk, self.hover, self.route = [], None, None, None, []
        self.land = None
        self.skin()

    def skin(self):
        """The frame around the map never changes, so it is drawn once."""
        s = self.back_ = pygame.Surface((ui.W, ui.H)).convert()
        out = self.game.map.outside
        s.blit(ui.img('u/tex_red' if out else 'u/tex_wood'), (0, 0))
        ui.frame(s, 'gold11' if out else 'bras12', VIEW)
        ui.panel(s, (24, 846, 1554, 42), 'wine' if out else 'brown', 'gold5' if out else 'bras4', False)
        x, y = SIDE.x, 652
        B = lambda k, l, i, f, key: Button((x + (k % 2) * 138, y + (k // 2) * 62, 132, 54), l, f, i, 'brown' if out else 'tan', key, size=23)
        self.buttons = [B(0, 'Party', 'u/ic_bag', self.party, (pygame.K_i, pygame.K_p)), B(1, 'Camp', 'u/ic_tent', self.camp, pygame.K_c), B(2, 'Save', 'u/ic_quill', self.save, pygame.K_F5), B(3, 'Menu', 'u/ic_gear', self.menu, pygame.K_m),
                        Button((1244, 850, 100, 34), 'Map', self.atlas, 'u/ic_map', 'brown' if out else 'tan', pygame.K_TAB, size=21)]

    # -- commands
    def party(self, n=0):
        from pages import PartyScreen
        self.halt()
        self.app.push(PartyScreen(self.app, n))

    def menu(self):
        from pages import MenuScreen
        self.halt()
        self.app.push(MenuScreen(self.app))

    def save(self):
        self.halt()
        self.game.save('quick')
        self.app.play('save')
        self.app.note('Game saved.')

    def atlas(self):
        from atlas import AtlasScreen
        self.halt()
        self.app.push(AtlasScreen(self.app, self.view))

    def camp(self):
        from pages import CampScreen
        self.halt()
        self.app.push(CampScreen(self.app))

    def halt(self):
        self.path, self.goal, self.held, self.route = [], None, [], []

    def back(self):
        self.menu()

    def enter(self):
        self.held, self.route = [], []
        if self.view.place is not self.game.place:
            self.reload()
        self.view.px = list(self.game.map.spot(*self.game.pos)) if not self.walk else self.view.px
        self.app.dirty = True

    # -- walking
    def begin(self, i, j):
        """Starts the step to a neighbour tile, or meets what is there."""
        g, p, m = self.game, self.game.place, self.game.map
        if not m.ok(i, j):
            self.halt()
            return False
        f, c = p.foe_at.get((i, j)), p.chest_at.get((i, j))
        if f:
            self.halt()
            self.meet(f)
            return False
        if c and not c['open']:
            self.halt()
            self.chest(c)
            return False
        a, b = m.spot(*g.pos), m.spot(i, j)
        dx, dy = i - g.pos[0], j - g.pos[1]
        if dx:
            self.view.face = 1 if dx > 0 else -1
        self.view.up = dy < 0 if dy else self.view.up
        self.walk = [a, b, 0.0, (i, j), STEP * (1.25 if dx and dy else 1), (g.pos[1] + .5) * m.th, (j + .5) * m.th]
        return True

    def meet(self, f, group=None, ambush=0):
        from pages import EncounterScreen
        self.app.push(EncounterScreen(self.app, f, group, ambush))

    def chest(self, c):
        from pages import ChestScreen
        f = self.game.guard(c)
        if f:
            self.meet(f)
        else:
            self.app.push(ChestScreen(self.app, c))

    def arrive(self, i, j):
        g = self.game
        new, wild = g.step(i, j)
        self.view.reveal(new)
        if g.steps % 2:
            self.app.play('step', .35)
        self.greet()
        fresh = [f for f in g.place.foe_at.values() if (f['i'], f['j']) in set(new)] if new else []
        if wild:
            self.halt()
            self.meet(None, wild)
            return
        door = g.map.doors.get((i, j))
        if door is not None and not self.path:
            self.halt()
            self.visit(door)
            return
        if not g.map.outside and [i, j] == g.map.start and not self.path:
            self.halt()
            self.leave()
            return
        if fresh and len(self.path) > 2:
            self.halt()
            self.msg = 'You see ' + describe(fresh[0]['g'], True) + ' ahead.'

    def greet(self):
        """Name of the land when it is entered."""
        g = self.game
        if g.where == 'world':
            r = W.REGIONS[g.region]
            if self.land != r['id']:
                self.land = r['id']
                first = r['id'] not in g.visited
                self.banner = [r['name'], r['text'], 5.0 if first else 2.6]
                if first:
                    g.visited.append(r['id'])
                self.app._changed(False)
        elif self.land != g.where:
            self.land = g.where
            d = W.DUNGEONS[g.where]
            self.banner = [d['name'], d['text'], 5.0]

    def visit(self, n):
        import pages
        p = self.game.poi(n)
        k = p['k']
        if k in W.DUNGEONS:
            self.app.push(pages.GateScreen(self.app, k))
        elif k == 'inn':
            self.app.push(pages.InnScreen(self.app, n), True)
        elif k == 'arms':
            self.app.push(pages.ArmsScreen(self.app, n), True)
        elif k == 'magic':
            self.app.push(pages.MagicScreen(self.app, n), True)
        else:
            self.app.push(pages.HouseScreen(self.app, n))

    def leave(self):
        self.game.leave()
        self.reload()
        self.greet()
        self.app.play('door')
        self.game.save('auto')
        self.app._changed(True)

    def go(self, tile):
        """Click on a tile: walk there. A second click on the same road is not needed."""
        g = self.game
        if tile == tuple(g.pos):
            n = g.map.doors.get(tile)
            if n is not None:
                self.visit(n)
            elif not g.map.outside and list(tile) == g.map.start:
                self.leave()
            return
        r = g.route(tile)
        if not r:
            c = g.place.known(*tile)
            self.app.play('no')
            self.msg = 'You know no way to get there yet.' if c else 'Nobody has been there yet.'
            return
        self.path, self.goal = r, tile
        self.msg = ''

    def update(self, dt):
        super().update(dt)
        v = self.view
        v.t0 += dt
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        if self.walk:
            w = self.walk
            w[2] += dt / w[4]
            q = min(1, w[2])
            v.px = [w[0][0] + (w[1][0] - w[0][0]) * q, w[0][1] + (w[1][1] - w[0][1]) * q]
            v.gy = w[5] + (w[6] - w[5]) * q
            v.walking = True
            v.t += dt * 3.0
            if q >= 1:
                self.walk = None
                self.arrive(*w[3])
        if not self.walk and self.app.top is self:
            if self.held:
                dx = sum(D[0] for D in self.held)
                dy = sum(D[1] for D in self.held)
                dx, dy = max(-1, min(1, dx)), max(-1, min(1, dy))
                i, j = self.game.pos
                if dx or dy:
                    self.path, m = [], self.game.map
                    if dx and dy and not (m.ok(i + dx, j) and m.ok(i, j + dy) and m.ok(i + dx, j + dy)):
                        dx, dy = (dx, 0) if m.ok(i + dx, j) else (0, dy)
                    if m.ok(i + dx, j + dy):
                        self.begin(i + dx, j + dy)
            elif self.path:
                self.begin(*self.path.pop(0))
            if not self.walk:
                v.walking = False
        if not self.dragging and (self.walk or self.follow):
            v.center(dt=dt)
        if self.walk:
            self.follow = True

    follow = True

    # -- input
    KEYS = {pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0), pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1)}

    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key in self.KEYS:
            if self.KEYS[e.key] not in self.held:
                self.held.append(self.KEYS[e.key])
            return
        if e.type == pygame.KEYUP:
            if e.key in self.KEYS and self.KEYS[e.key] in self.held:
                self.held.remove(self.KEYS[e.key])
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3 and VIEW.collidepoint(e.pos):
            self.dragging, self.moved = True, 0
            return
        if e.type == pygame.MOUSEBUTTONUP and e.button == 3:
            self.dragging = False
            return
        if e.type == pygame.MOUSEMOTION and self.dragging:
            self.view.drag(*e.rel)
            self.follow = False
            return
        super().handle(e)

    def key(self, k, e):
        if k == pygame.K_ESCAPE:
            self.menu()
        elif pygame.K_1 <= k <= pygame.K_4:
            self.party(k - pygame.K_1)

    def click(self, pos):
        for n in range(4):
            if self.hero_rect(n).collidepoint(pos) and n < len(self.game.party):
                self.app.play('click')
                self.party(n)
                return
        t = self.view.tile_at(pos)
        if t:
            if self.path or self.walk:
                self.path = []
                if self.goal == t:
                    self.goal = None
                    return
            self.go(t)

    def move(self, pos):
        t = self.view.tile_at(pos) if VIEW.collidepoint(pos) else None
        if t != self.hover:
            self.hover = t
            self.route = self.game.route(t, 1500) if t and self.game.place.known(*t) and not self.walk and not self.path else []
            self.hint = self.about(t) if t else None

    def about(self, t):
        """Lines that describe a tile."""
        g, p, m = self.game, self.game.place, self.game.map
        if not p.known(*t):
            return None
        f, c = p.foe_at.get(t), p.chest_at.get(t)
        if f:
            return foe_lines(g, f['g'], group_name(f))
        if c:
            if c['open']:
                return [('An empty chest', 22, 't', INK)]
            q = g.guard(c)
            out = [('Treasure hoard' if c['big'] else 'Chest', 25, 'b', INK)]
            if q:
                return out + [('Guarded by ' + describe(q['g'], True) + '.', 21, 't', RED)]
            h, n = g.picker(c)
            out.append((f'{h.name} has a {n}% chance to open it.', 21, 't', INK))
            q = g.keepers(c)
            return out + [(f'Well above your level: its {"guardian" if len(q["g"]) == 1 else "guardians"} will wake up.', 21, 't', RED)] if q else out
        n = m.doors.get(t)
        if n is not None:
            q = m.pois[n]
            name, line = place_name(q)
            return [(name, 25, 'b', INK), (line, 21, 't', ui.SOFT)]
        if not m.outside and list(t) == m.start:
            return [('Stairs to the outside', 23, 'b', INK)]
        return None

    # -- drawing
    def hero_rect(self, n):
        return pygame.Rect(SIDE.x, SIDE.y + n * 156, SIDE.w, 146)

    def date_left(self):
        """Where the date begins, at its widest. Months and years join it with time: the button of the map and the messages make room for them."""
        a = 'Year 10, month 10, week 4, day 4, afternoon'.split(', ')
        return 1560 - ui.font('t', 25).size(', '.join(a[-2 - self.game.date().count(','):]))[0]

    def draw(self, s):
        g = self.game
        s.blit(self.back_, (0, 0))
        self.view.draw(s, route=self.route if not self.path and not self.walk else ([self.goal] if self.goal else []))
        for n, h in enumerate(g.party):
            hero_card(s, self.hero_rect(n), h, n, g.map.outside)
        m = self.buttons[-1].r          # the one of the map, beside the date
        m.right = self.date_left() - 24
        self.draw_buttons(s)
        n = 0
        for k in W.RUNES:
            x = SIDE.x + 20 + n * 39
            q = ui.scaled('u/ic_rune', .62)
            if k in g.runes:
                ui.add(s, 'u/fx_glow', (50, 90, 120), x, 800, .42)
            else:
                q = ui.keep(('norune',), lambda: _ghost('u/ic_rune', .62))
            s.blit(q, (x - q.get_width() / 2, 800 - q.get_height() / 2))
            n += 1
        y = 868
        for icon, v, x in (('u/ic_coin', ui.money(g.gold), 40), ('u/ic_bow', g.ammo.get('arrow', 0), 190), ('i/heal1', sum(v for k, v in g.potions.items()), 296)):
            q = ui.scaled(icon, 34 / (84 if icon[0] == 'i' else 56))
            s.blit(q, (x, y - 17))
            text(s, v, x + 42, y, 25, 'b', CREAM, 'lm', ui.SH)
        text(s, g.when(), 1560, y, 25, 't', CREAM, 'rm', ui.SH)
        if self.msg:
            text(s, self.msg, (384 + m.x) / 2, y, 25, 't', GOLD, 'mm', ui.SH, fit=m.x - 404)
        if self.banner:
            self.draw_banner(s)
        if self.hint and self.app.top is self and not self.walk:
            ui.tooltip(s, self.app.mouse(), self.hint, 380)

    def draw_banner(self, s):
        name, line, t = self.banner
        a = max(0, min(1, t * 1.6))
        if a <= 0:
            return
        c = ui.keep(('banner', name, line), lambda: _banner(name, line), 900)
        c.set_alpha(int(255 * a))
        s.blit(c, (VIEW.centerx - c.get_width() / 2, 52))


def _banner(name, line):
    w = max(ui.font('title', 44).size(name)[0], ui.font('t', 25).size(line)[0]) + 90
    c = pygame.Surface((w, 124), pygame.SRCALPHA)
    ui.panel(c, (12, 10, w - 24, 100), 'parch', 'gold5', True, 3)
    text(c, name, w / 2, 42, 44, 'title', (128, 28, 18), 'mm')
    text(c, line, w / 2, 84, 25, 't', INK, 'mm')
    return c


def seal(icon, done=False):
    """Round mark of a place, with a green tick when nothing is left to do there."""
    def make():
        q = pygame.Surface((42, 42), pygame.SRCALPHA)
        pygame.draw.circle(q, (40, 24, 16, 120), (22, 23), 18)
        pygame.draw.circle(q, (206, 160, 92), (20, 20), 18)
        pygame.draw.circle(q, (250, 236, 198) if not done else (170, 176, 160), (20, 20), 15)
        i = ui.scaled(icon, 26 / 56)
        q.blit(i, (20 - i.get_width() / 2, 20 - i.get_height() / 2))
        if done:
            pygame.draw.lines(q, (52, 120, 50), False, [(12, 21), (18, 28), (30, 13)], 5)
        return q
    return ui.keep(('seal', icon, done), make)


def _bright(q, a=26):
    """Small figures need a little more light than the land around them."""
    q = q.copy()
    q.fill((a, a, int(a * .8), 0), special_flags=pygame.BLEND_RGBA_ADD)
    return q


def _ghost(name, k):
    q = pygame.transform.grayscale(ui.scaled(name, k))
    q.set_alpha(110)
    return q


def hero_card(s, r, h, n, out=True, lit=False, now=None):
    """Portrait, level, health and spell points of a hero. now: those two in the middle of a battle."""
    hp, sp = now or (h.hp, h.sp)
    fr = 'gold5' if out else 'bras4'
    ui.panel(s, r, ('wine' if out else 'brown') if not lit else 'amber', fr, False, n)
    s.blit(ui.face(h.cls, 100, r.h - 12, n, hp <= 0), (r.x + 6, r.y + 6))
    ui.frame(s, 'gold3', (r.x + 6, r.y + 6, 100, r.h - 12))
    x, w = r.x + 118, r.w - 126
    text(s, h.name, x, r.y + 5, 28, 'b', GOLD if h.free or h.picks else CREAM, sh=ui.SH, fit=w)
    text(s, f'{R.CLASSES[h.cls]["name"]}, level {h.level}', x, r.y + 38, 19, 't', PALE, sh=ui.SH, fit=w)
    if hp > 0:
        ui.bar(s, x, r.y + 66, w, 18, hp, h.maxhp, 'hp')
    else:
        text(s, 'Fallen', x + w / 2, r.y + 75, 22, 'b', (255, 130, 110), 'mm', ui.SH)
    ui.bar(s, x, r.y + 88, w, 18, sp if hp > 0 else 0, h.maxsp, 'sp')
    if h.free or h.picks:
        text(s, 'Level up!', x + w / 2, r.y + 121, 21, 'b', (255, 240, 160), 'mm', ui.SH)
    else:
        ui.bar(s, x, r.y + 112, w, 14, h.xp, R.xp_need(h.level), 'xp', label=False)
        text(s, 'experience', x + w / 2, r.y + 119, 12, 'n', (255, 250, 236), 'mm', (0, 0, 0, 230))


# ------------------------------------------------------------------------------------------------ words about places and enemies
TIER_NAME = ['Stragglers', 'A band', 'A strong band', 'Guardians', 'Master of this place']
TIER_ONE = ['A straggler', 'A lone enemy', 'A strong enemy', 'A guardian', 'Master of this place']
PLURAL = {'Frost Witch': 'Frost Witches', 'Phoenix': 'Phoenixes', 'Wolf': 'Wolves', 'Dire Wolf': 'Dire Wolves', 'Winter Wolf': 'Winter Wolves', 'Mummy': 'Mummies', 'Drowned Dead': 'Drowned Dead', 'Frozen Dead': 'Frozen Dead', 'Witch': 'Witches', 'Mire Witch': 'Mire Witches', 'Fallen Legionary': 'Fallen Legionaries', 'Dragonman': 'Dragonmen', 'Dragonman Lancer': 'Dragonman Lancers'}
ODDS_COLOR = [(70, 120, 60), (70, 120, 60), (120, 100, 30), (186, 96, 20), (176, 40, 24), (110, 20, 60)]


def count_foes(g):
    n, order = {}, []
    for k, l in g:
        m = R.ENEMIES[k]['name']
        if m not in n:
            order.append(m)
        n[m] = n.get(m, 0) + 1
    return [(m, n[m]) for m in order]


def group_name(f):
    return (TIER_ONE if len(f['g']) == 1 else TIER_NAME)[f['t']]


def describe(g, within=False):
    """Who they are, in words. within: in the middle of a sentence, where only those with a name of their own keep their capitals."""
    a, own = [], {R.ENEMIES[k]['name'] for k, _l in g if R.ENEMIES[k]['boss']}
    for m, n in count_foes(g):
        t = m if m in own else ('An ' if m[0] in 'AEIOU' else 'A ') + m if n == 1 else f'{n} {PLURAL.get(m, m + "s")}'
        a.append(t if not within else t.lower() if m not in own else 'the' + t[3:] if t.startswith('The ') else t)
    return a[0] if len(a) == 1 else ', '.join(a[:-1]) + ' and ' + a[-1]


def foe_lines(g, foes, title):
    lv = [l for _, l in foes]
    d = g.looks(foes)
    a = [(title, 25, 'b', INK)]
    for m, n in count_foes(foes):
        ls = sorted({l for k, l in foes if R.ENEMIES[k]['name'] == m})
        a.append((f'{n} {m if n == 1 else PLURAL.get(m, m + "s")}, level {ls[0] if len(ls) == 1 else str(ls[0]) + "-" + str(ls[-1])}', 21, 't', INK))
    return a + [None, (f'{"It looks" if len(foes) == 1 else "They look"} {ODDS[d]}', 24, 'b', ODDS_COLOR[d])]


ODDS = ['harmless', 'weak', 'a fair match', 'dangerous', 'deadly', 'invincible']         # how the enemies look
QUICK_ODDS = ['safe', 'easy', 'a fair match', 'dangerous', 'deadly', 'hopeless']         # and how a quick fight with them would be


def place_name(p):
    k, r = p['k'], p['r']
    if k == 'inn':
        return W.INNS[r], 'An inn: a safe bed.'
    if k == 'arms':
        return W.ARMS[r], 'Weapons, armor and arrows.'
    if k == 'magic':
        return W.MAGIC[r], 'Potions, spells, healing and resurrection.'
    if k in W.LANDMARK:
        return W.lair(p)['name'], W.lair(p)['text']
    d = W.DUNGEONS[k]
    return d['name'], d['text']
