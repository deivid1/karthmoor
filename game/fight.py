"""The battle on screen: the party from behind, the enemies in front, the order of turns above and the commands below."""
import math
import random

import pygame

import battle as B
import realm as W
import rules as R
import ui
from party import PartyScreen, item_lines
from ui import CREAM, INK, RED, SOFT, Button, Screen, text

EL = dict(phys=(255, 236, 190), fire=(255, 146, 46), ice=(150, 220, 255), bolt=(255, 246, 150), poison=(150, 235, 90), holy=(255, 236, 150), dark=(200, 110, 255), heal=(150, 255, 150), arcane=(150, 180, 255), nature=(170, 240, 110))
FXI = {'poison': 's_venom', 'stun': 's_hold', 'ini-': 's_slow', 'ini+': 's_haste', 'atk+': 's_bless', 'atk-': 's_curse', 'dfn+': 's_stoneskin', 'dfn-': 's_disintegrate', 'regen': 's_regrowth'}
FXT = {'poison': 'Poisoned', 'stun': 'Cannot act', 'ini-': 'Slowed', 'ini+': 'Faster', 'atk+': 'More attack', 'atk-': 'Less attack', 'dfn+': 'More defense', 'dfn-': 'Less defense', 'regen': 'Regenerating'}
CASTER = ('witch', 'ashmage', 'wraith', 'lich', 'witchmother', 'goblinmage', 'orcmage', 'skelmage', 'sorcerer', 'legionmage', 'icewitch', 'flamepriest', 'salamander', 'corvin', 'eirik', 'phoenix')
ORB = dict(witch='poison', witchmother='poison', ashmage='fire', goblinmage='fire', orcmage='bolt', sorcerer='fire', legionmage='fire', icewitch='ice', flamepriest='fire', salamander='fire', eirik='ice', phoenix='fire')
FLOAT = ('wraith', 'reaper', 'fire', 'gargoyle', 'ghostking', 'phoenix')
GHOST = ('wraith', 'reaper', 'fire')
HERO_SPOT = [(520, 806, .90), (712, 796, .90), (118, 886, 1.0), (284, 878, 1.0)]       # the front row is the pair nearer to the enemies
# One creature for each hero at most, so four places for each kind: in front, behind, and at the back of the land for the biggest ones, whose heads show between the heroes
ALLY_SPOT = ([(846, 796, .74), (616, 712, .64), (408, 650, .58), (972, 804, .74)], [(386, 600, .54), (208, 606, .54), (58, 616, .55), (606, 602, .54)],
             [(612, 588, .72), (410, 592, .72), (232, 596, .72), (790, 576, .72)])
ROW = ('Front', (150, 34, 20)), ('Back', (36, 66, 128))
TELL = 3.5              # seconds that those words stay over the heads
PANEL = pygame.Rect(18, 776, 1564, 108)


class Fig:
    """How a fighter looks right now."""

    def __init__(self, u, x, y, k, name, flip=False, hot=None):
        self.u, self.x, self.y, self.k, self.name, self.flip, self.hot = u, x, y, k, name, flip, hot
        self.dx = self.dy = self.shake = self.flash = self.rot = 0.0
        self.zoom, self.sq, self.hold = 1.0, 1.0, False      # size, height (1 standing, 0 flat), moved by the script
        self.bar = 0                                         # the bar of health walks in with its owner; later it stays still
        self.tint, self.alpha, self.act = (255, 255, 255), 255 if u.alive else 0, 0.0
        self.hp, self.sp, self.fx, self.phase = u.hp, u.sp, dict(u.fx), random.random() * 6
        self.shown = u.hp                                    # the pale part of the bar follows the real one slowly
        self.dir = 1 if u.side == 0 else -1                  # where it looks
        self.hover = 8 * k if u.key in FLOAT else 0
        self.tell = TELL


def fx_words(fx):
    """What is going on with a fighter: list of (icon, text)."""
    out = []
    for k, v in fx.items():
        if k in FXT:
            t = FXT[k] + (' and spell power' if k in ('atk+', 'atk-') and 'pow' + k[-1] in fx else '')
            t += f' ({some(v[0])} each turn)' if k in ('poison', 'regen') else f' {v[0]:.0%}' if k[-1] in '+-' else ''
            out.append(('i/' + FXI[k], t + (f', {v[1]} {"turn" if v[1] == 1 else "turns"}' if v[1] < 90 else '')))
    return out


def some(n):
    """An amount in whole numbers. Whatever does something never does less than 1."""
    return max(1, round(n)) if n > 0 else 0


NUMBER = ('None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight')


def span(a, z):
    """'30 to 38', from the least to the most; only one number when luck makes no difference."""
    a, z = some(a), some(z)
    return f'{a} to {z}' if a != z else str(a)


def cure(n):
    """The same for what a spell heals."""
    return span(n * (1 - B.CURE), n * (1 + B.CURE))


class HeroSheet(PartyScreen):
    """The page of the party in the middle of a battle, only to look at: what each hero is, wears and knows right now."""

    def __init__(self, app, fight, n):
        super().__init__(app, n, 'spells')
        self.figs = [f for u, f in fight.figs.items() if u.hero]

    fig = property(lambda s: next(f for f in s.figs if f.u.hero is s.h))

    def build(self):
        self.spells = sorted(self.h.spells, key=lambda k: (R.SPELLS[k]['tier'], R.SPELLS[k]['name']))
        self.buttons = [Button((24, 784, 270, 60), 'Back to the fight', self.back, None, 'tan', (pygame.K_p, pygame.K_RETURN, pygame.K_SPACE))]
        self.app.dirty = True

    def click(self, pos):
        q = self.find(pos)
        if q and q[0] == 'hero':
            self.pick(q[1])

    def vital(self, h):
        f = next(f for f in self.figs if f.u.hero is h)
        return max(0, f.hp), f.sp

    def value(self, k, n):
        return int(round(self.fig.u.eff(k))) if k in ('atk', 'dfn', 'ini', 'pow') else n

    def draw_right(self, s):
        text(s, 'Spells', 860, 64, 34, 'b', RED, 'lm')
        text(s, f'{int(self.vital(self.h)[1])} spell points', 1552, 64, 24, 't', (40, 70, 140), 'rm')
        self.draw_spells(s)
        a = fx_words(self.fig.fx)               # under the four cards
        h = min(28, 134 // max(1, len(a)))
        for n, (i, t) in enumerate(a):
            y = 652 + n * h + h // 2
            s.blit(ui.fitted(i, h - 4, h - 4), (28, y - h // 2 + 2))
            text(s, t, 34 + h, y, 19, 't', CREAM, 'lm', ui.SH, fit=258 - h)

    def lines(self, kind, k):
        if kind == 'slot':
            return item_lines(self.h.gear[k], self.h, None, True) if self.h.gear[k] else None
        return super().lines(kind, k)


class BattleScreen(Screen):
    robot = False           # the tests let the heroes decide by themselves
    nosave = 'You cannot save in the middle of a fight.'

    def __init__(self, app, b, scene, done):
        super().__init__(app)
        self.b, self.scene, self.done = b, scene, done
        self.meta = ui.sprites('sprites.json')
        self.figs, self.parts, self.nums, self.lines = {}, [], [], []
        self.active, self.choice, self.mode, self.menu, self.want = None, None, 'wait', None, None
        self.order, self.title, self.quake, self.hover = b.order(9), None, 0.0, None
        self.sleep, self.dt, self.t = .1, 0.0, 0.0
        self.light = None                       # flash of the whole scene: colour, strength
        self.arrows = {}
        self.last = {}
        self.pointed = None
        self.gear = Button((694, 32, 132, 54), 'Menu', self.options, 'u/ic_gear', 'brown', pygame.K_m, size=23)     # the same one as on the map, always at hand
        self.buttons = [self.gear]
        self.place_all()
        self.film = self.script()
        self.over_ = False

    def music(self):
        e = self.b.boss and R.ENEMIES[self.b.boss.key]
        return 'final' if e and e.get('final') else 'boss' if e else 'battle'

    # -- where everybody stands
    def place_all(self):
        for n, u in enumerate([u for u in self.b.units if u.hero]):
            x, y, k = HERO_SPOT[n]
            self.figs[u] = Fig(u, x, y, k * .98, 'h/b_' + u.art, False, 'h/a_' + u.art)
        self.cards = sorted(self.figs, key=lambda u: self.figs[u].x)        # below, the heroes are in the same order as in the picture
        self.free = {}
        foes = self.b.side(1)
        if self.b.boss:
            self.free = {0: [(1470, 748), (925, 752)], 1: [(1475, 610), (896, 600)]}
            u = self.b.boss
            e, m = R.ENEMIES[u.key], self.meta[u.art]
            k = e.get('scale', 1.0) * 1.25
            k = min(k, 566 / m['h'], 730 / m['w'])
            self.figs[u] = Fig(u, 1135, 742, k, 'e/' + u.art)
            foes = [q for q in foes if q is not u]
            for q in foes:
                self.join(q)
            return
        for row, y, kk, x0, x1 in ((0, 706, 1.0, 812, 1580), (1, 596, .80, 880, 1560)):
            a = [u for u in foes if u.row == row]
            if not a:
                continue
            sc = [R.ENEMIES[u.key].get('scale', 1.0) for u in a]
            ws = [self.meta[u.art]['w'] * .86 * q for u, q in zip(a, sc)]
            k = min(kk, (x1 - x0) / max(1, sum(ws)), *[(500 if row == 0 else 420) / self.meta[u.art]['h'] / q for u, q in zip(a, sc)])
            gap = ((x1 - x0) - sum(ws) * k) / (len(a) + 1)
            x = x0
            for n, (u, w, q) in enumerate(zip(a, ws, sc)):
                x += gap + w * k / 2
                self.figs[u] = Fig(u, x, y + (12 if n % 2 else 0), k * q, 'e/' + u.art)
                x += w * k / 2
            if row == 1:
                self.gaps(a)

    def gaps(self, back):
        """Moves the back row to where the front one hides it the least."""
        wall = [self.box(f)[0] for q, f in self.figs.items() if q.side == 1 and q.row == 0]
        for u in sorted(back, key=lambda q: self.figs[q].x):
            f = self.figs[u]
            best = None
            for x in range(850, 1561, 15):
                f.x = x
                r = self.box(f)[0]
                body = r.inflate(-r.w * .3, 0)
                cost = abs(x - 1230) * .02 + max(0, 800 - body.x) + max(0, body.right - 1590) * 3
                for q in wall:
                    o = body.clip(q.inflate(-q.w * .16, 0))
                    cost += o.w * o.h / 90
                if best is None or cost < best[0]:
                    best = (cost, x)
            f.x = best[1]
            wall.append(self.box(f)[0].inflate(20, 0))

    def join(self, u):
        """A place for somebody who arrives in the middle of the fight."""
        m = self.meta[u.art]
        if u.side == 0:
            used = [f.spot for q, f in self.figs.items() if q.summoner and q.side == 0 and q.alive and q is not u]
            low = m['h'] < 250              # a wolf or a spider would be hidden among the heroes or by the panel
            p = min(ALLY_SPOT[2 if m['big'] else u.row], key=lambda p: (p in used) * 4 + any(abs(p[0] - q[0]) < 100 for q in used) * 2 + (low and p[1] < 770))
            y = min(p[1], 770) if low else p[1]
            self.figs[u] = Fig(u, p[0] - 100 * (u.art == 'reddragon'), y, p[2] * min(1, 446 / m['h'], 446 / m['w']), 'e/' + u.art, True)      # the head of a dragon is far from its feet
            self.figs[u].spot = p
            return
        used = [(f.x, f.y) for q, f in self.figs.items() if q.side == 1 and q.alive and q is not u]
        open_ = sorted(self.free.get(u.row, []), key=lambda p: any(abs(p[0] - q[0]) < 140 for q in used))      # not one behind the other
        spots = open_ + self.free.get(1 - u.row, []) + [(850, 640), (1420, 640), (1000, 760), (1300, 760)]
        x, y = next((p for p in spots if p not in used), spots[0])
        self.figs[u] = Fig(u, x, y, min(.92 if y > 700 else .76, 360 / m['h'], 330 / m['w']), 'e/' + u.art)

    def box(self, f):
        """Rectangle of a figure on screen (standing straight) and its picture name."""
        name = f.hot if f.act > 0 and f.hot else f.name
        m = self.meta[name.split('/')[1]]
        k = f.k * f.zoom
        ax = m['ax'] * k if not f.flip else (m['w'] - m['ax']) * k
        up = f.hover * (1 + math.sin(self.t * 2.3 + f.phase)) if f.hover else 0
        return pygame.Rect(round(f.x + f.dx - ax), round(f.y + f.dy - up - m['ay'] * k), round(m['w'] * k), round(m['h'] * k)), name

    def mid(self, u, q=.55):
        """A point inside the body, for effects."""
        f = self.figs[u]
        m = self.meta[f.name.split('/')[1]]
        return f.x + f.dx * .5, min(f.y - m['ay'] * f.k * q, 740)

    # -- the story of the fight, one frame at a time
    def script(self):
        b = self.b
        q = 0                                   # both sides walk in
        while q < 1:
            q = min(1, q + self.dt / .55)
            for u, f in self.figs.items():
                f.hold = q < 1
                f.dx, f.dy = (460 * (1 - q) ** 2, 0) if u.side else (-60 * (1 - q) ** 2, 300 * (1 - q) ** 2)
                f.bar = f.dx
            yield 0
        if b.boss:
            self.say(b.boss.name)
            self.app.play('roar')
            self.quake = 1.0
            yield 1.1
        while not b.over:
            u, ev = b.start_turn()
            self.order = b.order(9)
            yield from self.show(ev)
            if u is None or not u.alive:
                continue
            self.active = u
            if u.hero:
                if self.robot:
                    act = b.auto(u)
                    yield .05
                else:
                    act = yield from self.ask(u)
                self.mode, self.menu, self.want, self.buttons, self.hot = 'wait', None, None, [self.gear], None
                ev = b.act(u, act)
            else:
                yield .22
                ev = b.do_think(u)
            yield from self.show(ev)
            self.active = None
            yield .10
        self.sync()
        yield .7
        self.over_ = True
        b.settle()
        self.app.fade = 1.0
        self.done(b)

    def ask(self, u):
        """Waits until the player chooses."""
        self.choice = None
        self.command(u)
        self.app.play('turn', .6)
        while self.choice is None:
            yield 0
        c, self.choice = self.choice, None
        return c

    def sync(self):
        for u, f in self.figs.items():
            f.hp, f.sp, f.fx = u.hp, u.sp, dict(u.fx)

    # -- events, one after another
    def show(self, events):
        area = 0
        for n, e in enumerate(events):
            t = e['t']
            same = n + 1 < len(events) and events[n + 1]['t'] in ('hit', 'heal', 'fx', 'miss', 'immune')
            yield from getattr(self, 'on_' + t, self.on_none)(e, same)
        self.sync()

    def on_none(self, e, same):
        yield 0

    def on_attack(self, e, same):
        u, v, f = e['u'], e['v'], self.figs[e['u']]
        g, D = self.figs[v], f.dir
        x, y = self.mid(v)
        if e['shot']:
            orb = u.key in CASTER
            el = ORB.get(u.key, 'dark') if orb else 'phys'
            f.act = .5
            yield from self.pose(f, -12 * D, 0, 5 * D, 1, .14)
            self.app.play({'fire': 'fire', 'ice': 'ice', 'bolt': 'cast', 'poison': 'poison'}.get(el, 'dark') if orb else 'bow', .8)
            f.dx, f.rot, f.hold = -20 * D, 8 * D, False
            yield from self.missile(u, v, el, 'poison' if e.get('ammo') == 'poison' else None)
            self.app.play('arrowhit' if not orb else 'miss', .7)
            return
        f.act = .55
        yield from self.pose(f, -26 * D, 0, 7 * D, 1, .13)              # leans back...
        self.app.play('swing', .9)
        q = .46 if not u.boss else .16
        far = g.x - f.x - 60 * D
        yield from self.pose(f, far * q, (g.y - f.y) * q * .8, -9 * D, .86 if D > 0 else 1.13 if not u.boss else 1.05, .12)     # ...and jumps on the target
        self.slash(x, y, not u.hero, u.big)
        f.hold = False

    def on_hit(self, e, same):
        u, f, el = e['u'], self.figs[e['u']], e['el']
        x, y = self.mid(u)
        n = e['n']
        hard = min(1.0, .35 + n / max(1, u.maxhp) * 1.6) * (.45 if u.boss else 1)
        f.flash, f.tint, f.shake = 1.0, EL[el] if el != 'phys' else (255, 255, 255), hard
        if el != 'poison':                      # thrown back by the blow
            f.dx, f.rot = f.dx - 44 * hard * f.dir, f.rot + 11 * hard * f.dir
        f.hp = e['hp']
        self.burst(el, x, y, 26 if e['crit'] else 14)
        c = dict(phys=(255, 244, 214), poison=(190, 255, 130)).get(el, EL[el])
        self.number(('-%d' if not e['crit'] else '-%d!') % n, u, c, 62 if e['crit'] else 46, (140, 32, 18) if u.side == 0 else (70, 36, 26))
        if u.side == 0 and n > u.maxhp * .22 or e['crit']:
            self.quake = max(self.quake, .5)
        self.app.play('crit' if e['crit'] else {'phys': 'hit', 'poison': 'poison'}.get(el, el + 'hit'), .9)
        yield .07 if same else .26

    def on_miss(self, e, same):
        f = self.figs[e['u']]
        self.number('Miss', e['u'], (226, 236, 250), 38, (50, 60, 90))
        self.app.play('miss')
        yield from self.pose(f, -46 * f.dir, 0, 6 * f.dir, 1, .10)      # steps aside
        f.hold = False
        yield .20

    def on_immune(self, e, same):
        self.number('Immune', e['u'], (226, 236, 250), 36, (50, 60, 90))
        yield .08 if same else .25

    def on_mirror(self, e, same):
        """The spell comes back to whoever cast it."""
        self.number('Mirrored!', e['u'], (214, 232, 255), 42, (50, 60, 110))
        self.ring(*self.mid(e['u'], .5), (150, 190, 255), .5)
        yield .12
        yield from self.missile(e['u'], e['to'], e['el'])

    def on_resist(self, e, same):
        self.number('Immune' if e['u'].boss else 'Resists', e['u'], (226, 236, 250), 36, (50, 60, 90))
        yield .3

    def on_heal(self, e, same):
        f = self.figs[e['u']]
        f.hp = e['hp']
        self.number(f"+{e['n']}", e['u'], (176, 255, 150), 30 if e.get('quiet') else 44, (30, 84, 34))
        if not e.get('quiet'):
            x, y = self.mid(e['u'], .5)
            for _i in range(12):
                self.part('u/fx_cross', x + random.uniform(-60, 60), y + random.uniform(-70, 90), 0, random.uniform(-90, -40), random.uniform(.5, 1.0), None, random.uniform(.3, .6))
            self.glow(x, y, (90, 170, 80), 2.2, .5)
            self.app.play('heal', .8)
        yield .05 if same or e.get('quiet') else .28

    def on_sp(self, e, same):
        self.number(f"+{e['n']} SP", e['u'], (170, 210, 255), 40, (34, 54, 110))
        yield .25

    def on_fx(self, e, same):
        f, x = self.figs[e['u']], self.mid(e['u'], .5)
        self.sync_fx(e['u'])
        k = e['fx']
        if k in ('stun', 'ini+', 'ini-', 'cleanse'):       # the bar at the top changes at that very moment
            self.order = self.order[:1] + self.b.order(8)
        c = EL['poison'] if k == 'poison' else EL['nature'] if k in ('regen', 'cleanse') else EL['holy'] if k.endswith('+') else EL['dark']
        if e['text']:
            self.number(e['text'], e['u'], tuple(min(255, a + 50) for a in c), 30, (60, 36, 40), 34)
        self.ring(*x, c, .45)
        self.app.play('poison' if k == 'poison' else 'buff' if k.endswith('+') or k in ('regen', 'cleanse') else 'curse', .6)
        yield .05 if same else .22

    def sync_fx(self, u):
        self.figs[u].fx = dict(u.fx)

    def on_die(self, e, same):
        """Everybody falls in their own way: heroes sink, bones and stones collapse, ghosts and flames go up, bodies topple."""
        u, f = e['u'], self.figs[e['u']]
        f.hp, f.fx, f.hold = 0, {}, True
        tags = R.ENEMIES[u.key]['tags'] if u.key else ()
        how = 'sink' if u.hero else 'boss' if u.boss else 'rise' if u.key in GHOST else 'collapse' if 'undead' in tags or 'stone' in tags else 'topple'
        self.app.play('fall' if u.hero else 'die' if how != 'collapse' else 'bones')
        x, y = self.mid(u, .4)
        if how in ('collapse', 'boss'):
            for _i in range(18):
                self.part('u/fx_rock', x + random.uniform(-60, 60), y + random.uniform(-110, 60), random.uniform(-170, 170), random.uniform(-260, -40), random.uniform(.6, 1.1), None, random.uniform(.25, .6), random.uniform(0, 180), 1.0, 900)
        for _i in range(9):
            self.part('u/fx_soft', x + random.uniform(-50, 50), y + random.uniform(-60, 80), random.uniform(-30, 30), random.uniform(-70, -20), random.uniform(.5, .9), (46, 42, 50) if how != 'rise' else (90, 80, 56), random.uniform(.4, .9))
        x0, r0, q = f.dx, f.rot, 0
        while q < 1:
            q = min(1, q + self.dt / (.5 if not u.boss else 1.7))
            f.alpha = int(255 * (1 - max(0, q - .35) / .65))
            if how == 'sink':
                f.dy, f.rot = 230 * q * q, -14 * q
            elif how == 'rise':
                f.dy, f.zoom = -90 * q, 1 + .15 * q
            elif how == 'collapse':
                f.sq = 1 - .8 * q * q
            elif how == 'topple':
                f.dx, f.rot, f.dy = x0 + 40 * q, r0 - 82 * q * q, -8 * math.sin(q * math.pi)
            else:
                f.sq, self.quake = 1 - .35 * q * q, .8
                f.dx = math.sin(self.t * 50) * 8
                if random.random() < .5:
                    self.burst('fire', x + random.uniform(-180, 180), y + random.uniform(-180, 160), 8)
            yield 0
        f.dx = f.dy = f.rot = 0.0
        f.sq = f.zoom = 1.0
        f.hold, f.alpha = False, 0

    def on_leave(self, e, same):
        f = self.figs.get(e['u'])
        if not f:
            return
        t = 0
        while t < 1:
            t = min(1, t + self.dt / .3)
            f.alpha = int(255 * (1 - t))
            yield 0

    def on_rebirth(self, e, same):
        u, f = e['u'], self.figs[e['u']]
        self.app.play('roar')
        self.say(e['text'], 3.0)
        x, y = self.mid(u)
        for n in range(14):
            self.quake = 1.0
            self.burst(e['el'], x + random.uniform(-200, 200), y + random.uniform(-200, 160), 16)
            f.flash, f.tint = 1.0, (255, 150, 60) if e['el'] == 'fire' else (170, 120, 230)
            f.hp = u.hp * n / 13
            yield .12
        f.hp = u.hp

    def on_stunned(self, e, same):
        self.number('Cannot act', e['u'], (226, 214, 255), 34, (70, 40, 100))
        yield .45

    def on_wait(self, e, same):
        self.order = self.b.order(9)        # the hero moves to the right at once
        self.number('Waits', e['u'], (255, 236, 190), 32, (96, 60, 24))
        yield .3

    def on_say(self, e, same):
        self.say(e['text'], 2.6)
        self.app.play('charge')
        u = e['u']
        for n in range(12):
            x, y = self.mid(u, .7)
            a = random.uniform(0, 6.28)
            el = R.ENEMIES[u.key].get('charge', {}).get('el', 'fire')
            for _i in range(3):
                a = random.uniform(0, 6.28)
                self.part('u/fx_glow', x + math.cos(a) * 240, y + math.sin(a) * 200, -math.cos(a) * 420, -math.sin(a) * 350, .5, EL[el], .5)
            yield .08

    def on_cast(self, e, same):
        u, s, f = e['u'], R.SPELLS[e['spell']], self.figs[e['u']]
        c = EL[s['school']]
        f.act = 1.0
        f.flash, f.tint = .7, c
        rank = u.hero.spells.get(e['spell'], 1) if u.hero else 1
        self.say(s['name'] + (' ' + R.ROMAN[rank] if rank > 1 else ''), 1.3)
        self.app.play('cast', .7)
        x, y = self.mid(u, .75)
        self.glow(x, y, tuple(a * .7 for a in c), 2.4, .5)
        for _i in range(14):
            self.part('u/fx_star', x + random.uniform(-70, 70), y + random.uniform(-10, 150), 0, random.uniform(-190, -80), random.uniform(.35, .7), c, random.uniform(.3, .7))
        yield from self.pose(f, 0, -16, -3 * f.dir, 1.04, .22)
        yield .10
        f.hold = False
        k, el = s['kind'], e.get('el')
        vs = [v for v in e['vs'] if v in self.figs]
        if k == 'dmg' and vs:
            if el in ('bolt', 'holy'):
                self.strike(el, vs[0])
                yield .16
            else:
                yield from self.missile(u, vs[0], el, big=True)
        elif k == 'all':
            yield from self.storm(el, vs)
        elif k == 'chain':
            for v in vs:
                self.strike('bolt', v)
            yield .2
        elif k in ('buff', 'buffall', 'heal', 'healall', 'regen', 'regenall', 'cleanse'):
            for v in vs:
                q = self.mid(v, .45)
                self.glow(*q, tuple(a * .55 for a in c), 2.0, .5)
            yield .1
        elif k in ('curseall', 'hold'):
            for v in vs:
                q = self.mid(v, .5)
                self.fade('u/fx_web' if k == 'hold' else 'u/fx_ring', *q, c, 1.0, .6)
            yield .15

    def on_move(self, e, same):
        """Special attacks of the enemies."""
        u, m, f = e['u'], e, self.figs[e['u']]
        self.say(e['name'], 1.4)
        x, y = self.mid(e['v'] or u)
        k, el = e['k'], e['el']
        vs = [v for v in e['vs'] if v in self.figs]
        if k in ('all', 'front') and el != 'phys':
            self.app.play('roar' if u.big else 'cast', .9)
            yield from self.pose(f, 24, 0, -5, 1.03, .22)
            f.dx, f.rot, f.hold = -30, 6, False
            if u.key in CASTER and not u.boss:
                yield from self.storm(el, vs)
            else:
                yield from self.breath(u, vs, el)
        elif k in ('all', 'front', 'multi') or k == 'attack' and not e['shot']:
            self.app.play('growl' if not u.big else 'roar', .6)
            D = f.dir
            yield from self.pose(f, -34 * D, 0, 9 * D, 1, .17)
            self.app.play('swing')
            to = self.figs[vs[0]].x if vs else f.x + 500 * D
            yield from self.pose(f, (to - f.x - 60 * D) * (.52 if not u.boss else .2), 40 if D < 0 else -20, -11 * D, 1.16 if D < 0 and not u.boss else 1.06, .13)
            for v in vs or [w for w in self.figs if w.side != u.side and w.alive][:3]:
                self.slash(*self.mid(v), True, u.big)
            if u.big:
                self.quake = .8
            f.hold = False
        elif k == 'attack':
            f.act = .5
            yield from self.pose(f, -16 * f.dir, -8, 6 * f.dir, 1.03, .20)
            f.hold = False
            self.app.play('cast' if u.key in CASTER or el != 'phys' else 'bow', .7)
            yield from self.missile(u, e['v'], el if el != 'phys' else (ORB.get(u.key, 'dark') if u.key in CASTER else 'phys'), big=True)
        elif k in ('curse', 'rally', 'healally'):
            c = EL['dark'] if k == 'curse' else EL['fire'] if k == 'rally' else EL['heal']
            self.app.play('curse' if k == 'curse' else 'cast', .8)
            self.glow(*self.mid(u, .7), tuple(a * .7 for a in c), 3.0, .6)
            yield .4

    def on_summon(self, e, same):
        u = e['u']
        self.join(u)
        f = self.figs[u]
        f.alpha = 0
        self.app.play('summon')
        c = (110, 150, 255) if u.side == 0 else (230, 90, 50)
        self.fade('u/fx_circle', f.x, min(f.y, 760), c, max(.6, f.k * 1.1), 1.0)
        self.fade('u/fx_pillar', f.x, min(f.y, 760) - 170, tuple(a * .8 for a in c), .7, .9)
        t = 0
        while t < 1:
            t = min(1, t + self.dt / .5)
            f.alpha = int(255 * t)
            yield 0

    def on_revive(self, e, same):
        u, f = e['u'], self.figs[e['u']]
        self.app.play('revive')
        self.fade('u/fx_pillar', f.x, 470, (255, 236, 170), 1.2, 1.3)
        self.glow(f.x, 600, (200, 170, 90), 4.0, 1.0)
        f.hp = e['hp']
        t = 0
        while t < 1:
            t = min(1, t + self.dt / .8)
            f.alpha = int(255 * t)
            yield 0
        self.number(u.name + ' stands again', u, (255, 246, 200), 34, (110, 70, 20))
        yield .3

    def on_item(self, e, same):
        p = R.POTIONS[e['item']]
        self.say(p['name'], 1.2)
        self.app.play('potion')
        x, y = self.mid(e['v'], .6)
        self.glow(x, y, tuple(a * .6 for a in p['color']), 2.4, .6)
        for _i in range(10):
            self.part('u/fx_star', x + random.uniform(-60, 60), y + random.uniform(-40, 110), 0, random.uniform(-150, -60), random.uniform(.4, .8), p['color'], random.uniform(.3, .7))
        yield .35

    # -- small animations
    def pose(self, f, dx, dy, rot, zoom, d):
        """Moves, leans and resizes a figure in d seconds. It stays there until hold is taken away; then it comes back by itself."""
        a, b, f.hold, q = (f.dx, f.dy, f.rot, f.zoom), (dx, dy, rot, zoom), True, 0
        while q < 1:
            q = min(1, q + self.dt / d)
            w = q * q * (3 - 2 * q)
            f.dx, f.dy, f.rot, f.zoom = (x + (y - x) * w for x, y in zip(a, b))
            yield 0

    def missile(self, u, v, el, ammo=None, big=False):
        a, b = self.mid(u, .72), self.mid(v, .55)
        d = max(.12, math.hypot(b[0] - a[0], b[1] - a[1]) / (2600 if el == 'phys' else 1900))
        t, m = 0, dict(a=a, b=b, el=el, ammo=ammo, t=0)
        if el != 'phys':
            self.app.play({'fire': 'fire', 'ice': 'ice', 'poison': 'poison', 'dark': 'dark'}.get(el, 'cast'), .8)
        self.lines.append(('missile', m))
        while t < 1:
            t = min(1, t + self.dt / d)
            m['t'] = t
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - math.sin(t * math.pi) * 26
            m['p'] = (x, y)
            if el != 'phys':
                for _i in range(2):
                    self.part('u/fx_glow' if el != 'fire' else 'u/fx_flame', x + random.uniform(-10, 10), y + random.uniform(-10, 10), random.uniform(-40, 40), random.uniform(-60, 20), random.uniform(.2, .45), EL[el], random.uniform(.3, .6) * (1.4 if big else 1))
            yield 0
        self.lines.remove(('missile', m))

    def storm(self, el, vs):
        """An area spell falls on all of them."""
        self.app.play({'fire': 'fire', 'ice': 'ice', 'holy': 'holy', 'poison': 'poison', 'bolt': 'bolt'}.get(el, 'dark'))
        self.light = [tuple(c * .28 for c in EL[el]), 1.4]
        for n in range(9):
            for v in vs:
                x, y = self.mid(v, .3)
                if el == 'holy' and n % 4 == 0:
                    self.strike('holy', v, False)
                elif el == 'fire':
                    for _i in range(2):
                        self.part('u/fx_flame', x + random.uniform(-90, 90) - 130, y - 420 + random.uniform(-50, 50), 300, 980, .42, EL['fire'], random.uniform(.8, 1.5))
                    self.part('u/fx_flame', x + random.uniform(-80, 80), y + random.uniform(-30, 60), 0, -90, .5, EL['fire'], random.uniform(.9, 1.6))
                elif el == 'ice':
                    for _i in range(2):
                        self.part('u/fx_shard', x + random.uniform(-110, 110) - 60, y - 400, 160, 1050, .40, None, random.uniform(.6, 1.1), 81)
                elif el == 'poison':
                    self.part('u/fx_soft', x + random.uniform(-80, 80), y + random.uniform(-60, 60), random.uniform(-30, 30), random.uniform(-50, 0), .9, (70, 130, 40), random.uniform(.9, 1.6))
                else:
                    self.part('u/fx_soft', x + random.uniform(-80, 80), y + random.uniform(-80, 60), 0, -40, .7, EL[el], random.uniform(.6, 1.1))
            if el in ('fire', 'holy'):
                self.quake = max(self.quake, .35)
            yield .05

    def breath(self, u, vs, el):
        """A cone from the mouth of the monster to the party."""
        self.app.play({'fire': 'fire', 'ice': 'ice', 'poison': 'poison', 'holy': 'holy'}.get(el, 'dark'))
        a = self.mid(u, .82)
        if u.side == 1 and u.boss:
            a = (a[0] - 90, a[1] + 10)
        side = [self.mid(v, .6) for v in vs] or [(400, 600)]
        for n in range(15):
            for _i in range(6):
                b = random.choice(side)
                b = (b[0] + random.uniform(-70, 70), b[1] + random.uniform(-60, 80))
                d = .40
                self.part('u/fx_flame' if el == 'fire' else 'u/fx_soft' if el in ('poison', 'dark') else 'u/fx_glow', a[0], a[1], (b[0] - a[0]) / d, (b[1] - a[1]) / d, d * random.uniform(.8, 1.05), tuple(c * (.42 if el in ('ice', 'holy') else .7) for c in EL[el]), random.uniform(.5, 1.0), None, 2.0)
            self.quake = max(self.quake, .3 if not u.big else .6)
            yield .045

    def strike(self, el, v, sound=True):
        x, y = self.mid(v, .35)
        if el == 'bolt':
            p, n = [(x + random.uniform(-120, 120), -10)], 9
            for i in range(1, n + 1):
                q = i / n
                p.append((p[0][0] + (x - p[0][0]) * q + (random.uniform(-34, 34) if i < n else 0), y * q))
            self.lines.append(('bolt', dict(p=p, t=.28)))
            self.light = [(70, 80, 130), 1.0]
            self.glow(x, y, (150, 170, 255), 3.0, .35)
        else:
            self.fade('u/fx_pillar', x, y - 210, (255, 232, 150), 1.1, .6)
            self.light = [(70, 60, 26), 1.0]
            self.glow(x, y, (220, 190, 100), 2.6, .5)
        if sound:
            self.app.play('bolt' if el == 'bolt' else 'holy')

    def slash(self, x, y, foe, big=False):
        self.fade('u/fx_claws' if foe and random.random() < .6 or big else 'u/fx_slash', x, y, (255, 240, 220), (.8 if not big else 1.2), .22, random.random() < .5)

    def burst(self, el, x, y, n):
        kind = dict(fire='u/fx_flame', ice='u/fx_shard', poison='u/fx_bubble', phys='u/fx_star').get(el, 'u/fx_glow')
        for _i in range(n):
            a, v = random.uniform(0, 6.28), random.uniform(60, 330)
            self.part(kind, x, y, math.cos(a) * v, math.sin(a) * v - 60, random.uniform(.25, .6), EL[el] if kind not in ('u/fx_shard', 'u/fx_bubble') else None, random.uniform(.25, .7), math.degrees(-a) if kind == 'u/fx_shard' else None, 1.0, 420)
        self.glow(x, y, tuple(a * .6 for a in EL[el]), 1.8, .25)

    def part(self, name, x, y, vx, vy, life, color, k, turn=None, grow=1.0, g=0):
        if len(self.parts) < 260:
            self.parts.append([name, x, y, vx, vy, life, life, color, k, turn, grow, g])

    def glow(self, x, y, color, k, life):
        self.part('u/fx_glow', x, y, 0, 0, life, color, k)

    def ring(self, x, y, color, life):
        self.part('u/fx_ring', x, y, 0, 0, life, color, .25, None, 4.0)

    def fade(self, name, x, y, color, k, life, flip=False):
        self.part(name, x, y, 0, 0, life, color, k)

    def number(self, s, u, color, size, out, up=0):
        x, y = self.mid(u, .95)
        near = sum(1 for n in self.nums if abs(n[1] - x) < 80 and n[3] < .35)
        self.nums.append([s, x + random.uniform(-10, 10), max(130, min(y, 640)) - up - near * 34, 0.0, color, size, out])

    def say(self, s, t=1.6):
        self.title = [s, t]

    # -- time
    def update(self, dt):
        super().update(dt)
        for f in self.figs.values():
            f.tell = max(0, f.tell - dt)        # the same time to read at any speed
        sp = (1.0, 1.5, 2.2)[int(self.app.options.get('speed', 1))]
        dt *= sp if not self.app.test or not self.robot else sp
        self.dt = dt
        self.t += dt
        for p in self.parts:
            p[1] += p[3] * dt
            p[2] += p[4] * dt
            p[4] += p[11] * dt
            p[5] -= dt
        self.parts = [p for p in self.parts if p[5] > 0]
        for n in self.nums:
            n[3] += dt
        self.nums = [n for n in self.nums if n[3] < 1.15]
        for f in self.figs.values():
            f.flash = max(0, f.flash - dt * 4.5)
            f.shake = max(0, f.shake - dt * 3.5)
            f.act = max(0, f.act - dt)
            f.shown += (f.hp - f.shown) * min(1, dt * (3.2 if f.hp < f.shown else 9))
            if not f.hold and (f.dx or f.dy or f.rot or f.zoom != 1):
                q = max(0, 1 - dt * 9)
                f.dx, f.dy, f.rot, f.zoom = f.dx * q, f.dy * q, f.rot * q, 1 + (f.zoom - 1) * q
                if abs(f.dx) + abs(f.dy) + abs(f.rot) < .8:
                    f.dx = f.dy = f.rot = 0.0
                    f.zoom = 1.0
        if self.light:
            self.light[1] -= dt * 3.4
            if self.light[1] <= 0:
                self.light = None
        for l in list(self.lines):
            if l[0] == 'bolt':
                l[1]['t'] -= dt
                if l[1]['t'] <= 0:
                    self.lines.remove(l)
        self.quake = max(0, self.quake - dt * 2.2)
        if self.title:
            self.title[1] -= dt
            if self.title[1] <= 0:
                self.title = None
        if self.over_:
            return
        self.sleep -= dt
        n = 0
        while self.sleep <= 0 and n < 50 and not self.over_:
            n += 1
            try:
                w = next(self.film)
            except StopIteration:
                self.over_ = True
                return
            if w:
                self.sleep += w
            else:
                self.sleep = 0
                break

    # -- commands of the player
    def command(self, u):
        self.mode, self.menu, self.want = 'command', None, None
        a = [('Attack', 'u/ic_sword' if not u.ranged else 'u/ic_bow', self.attack, (pygame.K_a,), True), ('Spell', 'u/ic_flame', self.spells, (pygame.K_s,), bool(u.hero.spells)), ('Item', 'u/ic_bag', self.items, (pygame.K_i,), bool(self.b.potions)),
             ('Wait', 'u/ic_glass', self.wait, (pygame.K_w,), self.b.later(u) is not None)]
        self.buttons = [self.gear] + [Button((884 + n * 91, 786, 83, 64), '', f, i, 'gold' if n == 0 else 'brown', k, on, under=l, sound='click') for n, (l, i, f, k, on) in enumerate(a)]
        if u.ranged and self.b.ammo.get('poison', 0) > 0:
            kind = self.arrow(u)
            for n, (k, i) in enumerate((('arrow', 'i/arrow'), ('poison', 'i/poison'))):
                on = self.b.ammo.get(k, 0) > 0
                self.buttons.append(Button((884 + n * 60, 712, 54, 52), '', lambda k=k: self.pick_arrow(k), i, 'tan', None, on, lit=k == kind))
        self.app._mouse()

    def arrow(self, u):
        k = self.arrows.get(u, 'arrow')
        return k if self.b.ammo.get(k, 0) > 0 else 'arrow' if self.b.ammo.get('arrow', 0) > 0 else 'poison'

    def pick_arrow(self, k):
        self.arrows[self.active] = k
        self.command(self.active)

    def wait(self):
        self.choice = ('wait',)

    def attack(self):
        if self.mode == 'target' and self.want[0] == 'attack':
            return self.command(self.active)
        self.menu = None
        self.aim('attack', None, self.b.reach(self.active))

    def aim(self, what, sid, targets):
        self.mode, self.want = 'target', (what, sid, targets)
        self.menu = None
        q = self.last.get(self.active)
        self.pointed = q if q in targets else min(targets, key=lambda v: v.hp / v.maxhp) if targets else None

    def spells(self):
        if self.menu and self.menu['kind'] == 'spell':
            return self.command(self.active)
        u, rows = self.active, []
        for k in sorted(u.hero.spells, key=lambda k: (R.SPELLS[k]['tier'], R.SPELLS[k]['name'])):
            s, c = R.SPELLS[k], self.b.cost(u, k)
            rows.append(dict(id=k, icon='i/s_' + k, name=s['name'] + ' ' + R.ROMAN[u.hero.spells[k]], info=str(c), on=self.b.can_cast(u, k), text=self.spell_text(u, k)))
        self.open_menu('spell', 'Spells', rows)

    def items(self):
        if self.menu and self.menu['kind'] == 'item':
            return self.command(self.active)
        rows = []
        for k in R.POTIONS:
            if self.b.potions.get(k, 0) > 0:
                p = R.POTIONS[k]
                on = p['kind'] != 'revive' or bool(self.b.fallen())
                rows.append(dict(id=k, icon='i/' + k, name=p['name'], info='x' + str(self.b.potions[k]), on=on, text=p['text']))
        self.open_menu('item', 'Items', rows)

    def spell_text(self, u, k):
        s = R.SPELLS[k]
        t = R.spell_text(k, *self.b.skill(u, k))
        if s['kind'] in ('heal', 'healall'):
            t += f' {cure(self.b.mend(u, s))} health.'
        elif s['kind'] in ('regen', 'regenall'):
            t += f' {some(self.b.mend(u, s))} health each turn.'
        elif s['kind'] == 'summon':
            t += f' It would be level {R.summon_stats(s["what"], self.b.spell_power(u, k))["lv"]}.'
        elif s['kind'] in ('all', 'chain'):     # nobody is pointed at with these, so it is said here
            foes = self.b.side(1)
            hurt = [v for v in foes if v.res.get(s['el'], 1) > 0]
            n, safe = [x for v in hurt for x in self.b.reckon(u, v, k)], len(foes) - len(hurt)
            q = [self.b.venom(u, v, s) for v in hurt] if s.get('poison') else []
            t += f' {span(min(n), max(n))} damage ' + ('each bolt' if s['kind'] == 'chain' else 'to each') + (f', then {span(min(q), max(q))} each turn' if q else '') + '.' if n else ''
            t += f' {"All" if not n else NUMBER[safe] if safe < len(NUMBER) else safe} {"is" if safe == 1 and n else "are"} immune.' if safe else ''
        return t

    def favour(self, u, v, k):
        """What a spell would do for an ally."""
        s = R.SPELLS[k]
        n = R.spell_effect(k, *self.b.skill(u, k)) if 'v' in s else self.b.mend(u, s)
        q, t = v.fx.get('regen' if s['kind'] == 'regen' else s.get('stat', '') + '+', (0, 0)), s.get('turns', 0)
        n, t = max(n, q[0]), max(t, q[1])
        if s['kind'] == 'heal':
            return f'{s["name"]}: {cure(n)} health'
        if s['kind'] == 'regen':
            return f'{s["name"]}: +{some(n)} health each turn, {t} turns'
        if s['kind'] == 'buff':
            return f'{s["name"]}: ' + (f'acts {n:.0%} more often' if s['stat'] == 'ini' else f'+{n:.0%} {R.STAT_NAME[s["stat"]].lower()}') + f', {t} turns'
        return f'{s["name"]}: comes back with {max(1, int(v.maxhp * n))} health'

    def poison_line(self, v, vals, turns, start='Poison'):
        """What a poison would do to somebody, together with the one that is already there."""
        a = [self.b.mixed(v, n, turns) for n in vals]
        return f'{start}: {span(a[0][0], a[-1][0])} each turn, {a[0][1]} turns', 21, 'b', ui.DGREEN

    def open_menu(self, kind, title, rows):
        self.mode, self.want = 'menu', None
        cols = 1 if len(rows) <= 9 else 2 if len(rows) <= 22 else 3
        n = math.ceil(len(rows) / cols)
        w, h = 390 * cols + 40, n * 46 + 150
        r = pygame.Rect(1580 - w, 760 - h, w, h)
        for i, q in enumerate(rows):
            q['r'] = pygame.Rect(r.x + 20 + (i // n) * 390, r.y + 52 + (i % n) * 46, 384, 43)
        self.menu = dict(kind=kind, title=title, rows=rows, r=r, at=None, n=n if cols > 1 else 0)

    def pick(self, row):
        if not row['on']:
            self.app.play('no')
            return
        self.app.play('click')
        u, k = self.active, row['id']
        if self.menu['kind'] == 'spell':
            t = self.b.targets(u, k)
            if t is None:
                self.choice = ('spell', k, None)
            else:
                self.aim('spell', k, dict(foe=self.b.side(1), ally=self.b.side(0), dead=self.b.fallen())[t])
        else:
            t = self.b.item_targets(k)
            self.aim('item', k, [q for q in self.b.side(0) if q.hero] if t == 'ally' else self.b.fallen())
            if u in self.want[2]:
                self.pointed = u

    def shoot(self, v):
        """The target has been chosen."""
        what, sid, targets = self.want or ('attack', None, self.b.reach(self.active))
        if v not in targets:
            self.app.play('no')
            if v.side == 1:
                self.say('Out of reach: the front row is in the way.', 1.4)
            return
        self.app.play('click')
        if v.side == 1:
            self.last[self.active] = v
        self.choice = ('attack', v, self.arrow(self.active) if self.active.ranged else None) if what == 'attack' else (what, sid, v)

    def unit_at(self, pos):
        """Fighter under the mouse, also on the panel below and on the bar of turns."""
        for n, u in enumerate(self.order[:9]):
            if u.alive and pygame.Rect(27 + n * 72, 25, 60, 68).collidepoint(pos):
                return u
        for n, u in enumerate(self.cards):
            if pygame.Rect(26 + n * 208, 782, 204, 98).collidepoint(pos):
                return u
        want = self.want[2] if self.want else None
        best = None
        for u, f in sorted(self.figs.items(), key=lambda a: a[1].y):
            if not u.alive and not (want and u in want):
                continue
            r, name = self.box(f)
            if r.collidepoint(pos):
                m = ui.keep(('mask', name, round(f.k, 3), f.flip), lambda: pygame.mask.from_surface(ui.scaled(name, f.k, f.flip), 30))
                p = (pos[0] - r.x, pos[1] - r.y)
                if not u.alive or (0 <= p[0] < m.get_size()[0] and 0 <= p[1] < m.get_size()[1] and m.get_at(p)):
                    if want is None or u in want or best is None or best not in want:
                        best = u
        return best

    def move(self, pos):
        self.hover = None
        if self.menu:
            self.menu['at'] = next((q for q in self.menu['rows'] if q['r'].collidepoint(pos)), None)
            if self.menu['r'].collidepoint(pos):
                return
        if pos[1] < 770 or self.want or True:
            self.hover = self.unit_at(pos)
        if self.mode == 'target' and self.hover in self.want[2]:
            self.pointed = self.hover

    def click(self, pos):
        if self.mode == 'wait':
            return
        if self.menu:
            q = next((q for q in self.menu['rows'] if q['r'].collidepoint(pos)), None)
            if q:
                self.pick(q)
                return
            if self.menu['r'].collidepoint(pos):
                return
        u = self.unit_at(pos)
        if self.mode == 'target':
            if u:
                self.shoot(u)
            return
        if u and u.side == 1 and u.alive:
            self.menu, self.want = None, None
            self.shoot(u)

    def back(self):
        if self.mode in ('target', 'menu') and self.active:
            self.app.play('click')
            self.command(self.active)
        else:
            self.options()

    def options(self):
        from pages import MenuScreen
        self.app.push(MenuScreen(self.app, True))

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3 and self.mode in ('command', 'wait'):      # while choosing something, that button goes back
            u = self.unit_at(e.pos)
            if u and u.hero:
                self.look(u)
                return
        if self.menu and (e.type == pygame.MOUSEMOTION or e.type == pygame.MOUSEBUTTONDOWN and e.button == 1) and self.menu['r'].collidepoint(e.pos):
            self.hot = None                     # an open list is over the buttons: those under it feel nothing
            (self.move if e.type == pygame.MOUSEMOTION else self.click)(e.pos)
            return
        super().handle(e)

    def look(self, u):
        """The page of a hero. Nothing can be changed there and it takes no time."""
        self.app.play('click')
        self.app.push(HeroSheet(self.app, self, self.game.party.index(u.hero)))

    def key(self, k, e):
        if k == pygame.K_ESCAPE:
            self.back()
            return
        if k == pygame.K_p:                     # the same key that opens that page on the road
            self.look(self.active if self.active and self.active.hero else next(u for u in self.b.units if u.hero))
            return
        if self.mode == 'target':
            a = sorted([v for v in self.want[2]], key=lambda v: self.figs[v].x)
            if not a:
                return
            i = a.index(self.pointed) if self.pointed in a else 0
            if k in (pygame.K_LEFT, pygame.K_UP):
                self.pointed = a[(i - 1) % len(a)]
            elif k in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB):
                self.pointed = a[(i + 1) % len(a)]
            elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.shoot(a[i])
            elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < len(a):
                self.shoot(a[k - pygame.K_1])
        elif self.mode == 'menu':
            rows = self.menu['rows']
            at = self.menu['at']
            i = rows.index(at) if at in rows else -1
            if k == pygame.K_UP:
                self.menu['at'] = rows[(i - 1) % len(rows)]
            elif k in (pygame.K_DOWN, pygame.K_TAB):
                self.menu['at'] = rows[(i + 1) % len(rows)]
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                n = self.menu['n'] * (1 if k == pygame.K_RIGHT else -1)
                if 0 <= i + n < len(rows):
                    self.menu['at'] = rows[i + n]
            elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER) and at:
                self.pick(at)
            elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < len(rows):
                self.pick(rows[k - pygame.K_1])
        elif self.mode == 'command' and k in (pygame.K_RETURN, pygame.K_SPACE):
            self.attack()

    # -- drawing
    def draw(self, s):
        q = self.quake
        ox = int(math.sin(self.t * 61) * 9 * q)
        oy = int(math.cos(self.t * 47) * 6 * q)
        s.blit(ui.img('s/' + self.scene), (ox, oy))
        if self.light:
            s.fill(tuple(int(c * min(1, self.light[1])) for c in self.light[0]), special_flags=pygame.BLEND_RGB_ADD)
        if ox or oy:
            pygame.draw.rect(s, (30, 20, 18), (0, 0, ui.W, ui.H), max(1, abs(ox), abs(oy)))
        want = self.want[2] if self.mode == 'target' else ()
        s.set_clip((0, 0, ui.W, PANEL.y + 40))          # the boots of the front row do not show under the panel
        for u, f in sorted(self.figs.items(), key=lambda a: a[1].y):
            self.figure(s, u, f, ox, oy, u in want)
        s.set_clip(None)
        self.effects(s, ox, oy)
        for u, f in self.figs.items():
            if u.alive and u.side == 1 and not u.boss or u.summoner and u.alive:
                self.tag(s, u, f)
        for u, f in self.figs.items():
            if f.tell > 0 and u.alive:
                c = ui.keep(('row', u.row), lambda: _plate(*ROW[u.row]))
                c.set_alpha(int(255 * min(1, f.tell / .4, (TELL - f.tell) / .3)))
                s.blit(c, self.plate(u))
        for n in self.nums:
            a = 255 if n[3] < .7 else int(255 * max(0, 1 - (n[3] - .7) / .45))
            k = min(1, n[3] / .12)
            w = ui.words(n[0], n[5], 'b', n[4], (*n[6], 3))
            if k < 1:
                z = 1.7 - .7 * k
                w = pygame.transform.smoothscale(w, (int(w.get_width() * z), int(w.get_height() * z)))
            if a < 255:
                w = w.copy()
                w.set_alpha(a)
            s.blit(w, (n[1] - w.get_width() / 2, n[2] - 62 * (1 - (1 - min(1, n[3] / .9)) ** 2) - w.get_height() / 2))
        self.bars(s)
        self.gear.draw(s, self.hot is self.gear)
        self.panel(s)
        if self.title:
            t, a = self.title
            w = ui.font('b', 32).size(t)[0] + 60
            r = pygame.Rect(800 - w // 2, 118, w, 50)
            c = ui.keep(('title', t), lambda: self._title(t, w))
            c.set_alpha(int(255 * min(1, a * 3)))
            s.blit(c, r.move(-12, -12))
        if self.menu:
            self.draw_menu(s)
        elif self.hover and self.mode != 'wait' and self.app.top is self:
            self.about(s, self.hover)

    def plate(self, u):
        """Where the word of a fighter goes: over the head, or over the bar of health."""
        f = self.figs[u]
        if u.hero or u.boss:                    # a staff or a sword in the air is not the head; the head of a dragon is not over its feet
            m, q = self.meta[f.name.split('/')[1]], ui.scaled(f.name, f.k, f.flip)
            top = ui.keep(('head', f.name, round(f.k, 3)), lambda: q.subsurface(pygame.Rect(m['ax'] * f.k - 16, 0, 33, q.get_height()).clip(q.get_rect())).get_bounding_rect(60).y)
            y = max(112, f.y + f.dy - m['ay'] * f.k + (top if top < q.get_height() * .4 else 0)) - 4 - 2 * f.hover
        else:
            y = max(112, self.box(f)[0].y - 12) - 6 - 27 * any(k in FXI for k in f.fx)
        c = ui.font('b', 23).size(ROW[u.row][0])[0] + 30
        return pygame.Rect(round(f.x + f.dx - c / 2), y - 33, c, 33)

    def _title(self, t, w):
        c = pygame.Surface((w + 24, 74), pygame.SRCALPHA)
        ui.panel(c, (12, 12, w, 50), 'parch', 'gold5', True, 4)
        text(c, t, 12 + w / 2, 37, 32, 'b', (128, 28, 18), 'mm')
        return c

    def figure(self, s, u, f, ox, oy, target):
        if f.alpha <= 0:
            if target:
                x, y = f.x + ox, min(f.y, 760) + oy
                ui.add(s, 'u/fx_circle', (110, 100, 60) if u is not self.pointed else (255, 220, 120), x, y, .7)
                ui.add(s, 'u/fx_glow', (110, 100, 70), x, y - 150, 2.0)
            return
        r, name = self.box(f)
        r = r.move(ox, oy)
        if f.shake > 0:
            r.x += int(math.sin(self.t * 90 + f.phase) * 9 * f.shake)
        if f.y < 768:
            w = int(r.w * .92)
            sh = ui.fitted('u/fx_shadow', max(30, w // 4 * 4), max(12, w // 16 * 4))
            sh.set_alpha(f.alpha)
            s.blit(sh, (f.x + f.dx + ox - sh.get_width() / 2 + 14, f.y + oy - sh.get_height() * .55))
            sh.set_alpha(255)
        if target or self.active is u:
            hot = u is self.pointed if target else True
            y = f.y if f.y < 768 else 764
            c = (255, 214, 110) if u.side == 0 or not target else (255, 120, 80)
            q = .8 + .2 * math.sin(self.t * 6)
            ui.add(s, 'u/fx_circle', tuple(a * (q if hot else .42) for a in c), f.x + ox, y + oy, min(1.5, max(.55, r.w / 330)))
        n = int((math.sin(self.t * 1.9 + f.phase) + 1) * 2.99) if u.alive and not f.act and f.sq == 1 else 0
        k = round(f.k * round(f.zoom * 50) / 50, 3)
        q = ui.keep(('breath', name, k, f.flip, n), lambda: self.breathe(name, k, f.flip, n))
        x, y = r.x, r.bottom - q.get_height()
        if f.sq < 1:
            h = max(4, int(q.get_height() * f.sq))
            q = pygame.transform.scale(q, (q.get_width(), h))
            y = r.bottom - h
        a = int(round(f.rot / 2) * 2)
        if a:
            m = self.meta[name.split('/')[1]]
            ax = (m['ax'] if not f.flip else m['w'] - m['ax']) * k
            ay = q.get_height() - (m['h'] - m['ay']) * k
            q, (px, py) = ui.keep(('turn', name, k, f.flip, n, a), lambda: _turn(q, ax, ay, a)) if f.sq == 1 else _turn(q, ax, ay, a)
            x, y = x + ax - px, y + ay - py
        if f.flash > .05 or target and u is self.pointed:
            c = f.tint if f.flash > .05 else (255, 240, 200)
            g = f.flash * .85 if f.flash > .05 else .16
            q = q.copy()
            q.fill(tuple(int(v * g) for v in c) + (0,), special_flags=pygame.BLEND_RGBA_ADD)
        if f.alpha < 255:
            q = q.copy()
            q.set_alpha(f.alpha)
        s.blit(q, (x, y))

    def breathe(self, name, k, flip, n):
        q = ui.scaled(name, k, flip)
        if not n:
            return q
        return pygame.transform.smoothscale(q, (q.get_width(), q.get_height() + n))

    def effects(self, s, ox, oy):
        for kind, m in self.lines:
            if kind == 'missile' and m.get('p'):
                a, b = m['a'], m['b']
                if m['el'] == 'phys':
                    ang = math.degrees(math.atan2(-(b[1] - a[1]) + math.cos(m['t'] * math.pi) * 60, b[0] - a[0]))
                    q = pygame.transform.rotate(ui.img('u/fx_arrowp' if m['ammo'] else 'u/fx_arrow'), ang)
                    s.blit(q, (m['p'][0] - q.get_width() / 2, m['p'][1] - q.get_height() / 2))
                else:
                    ui.add(s, 'u/fx_glow', EL[m['el']], *m['p'], 1.0)
                    ui.add(s, 'u/fx_glow', (255, 255, 255), *m['p'], .4)
            elif kind == 'bolt':
                p = [(x + ox, y + oy) for x, y in m['p']]
                pygame.draw.lines(s, (120, 150, 255), False, p, 13)
                pygame.draw.lines(s, (210, 224, 255), False, p, 7)
                pygame.draw.lines(s, (255, 255, 240), False, p, 3)
        for name, x, y, vx, vy, left, life, color, k, turn, grow, g in self.parts:
            q = left / life
            kk = k * (1 + (grow - 1) * (1 - q))
            if color is None:
                p = ui.scaled(name, max(.1, round(kk * 5) / 5 if kk > .3 else .2))
                if turn is not None:
                    p = ui.keep(('turned', name, round(kk, 1), int(turn) // 15), lambda: pygame.transform.rotate(p, turn))
                if q < .5:
                    p = p.copy()
                    p.set_alpha(int(510 * q))
                s.blit(p, (x + ox - p.get_width() / 2, y + oy - p.get_height() / 2))
            else:
                a = round(min(1, q * 1.7) * 5) / 5
                if a > 0:
                    ui.add(s, name, tuple(c * a for c in color), x + ox, y + oy, max(.1, round(kk * 6) / 6 if kk > .5 else round(kk * 10) / 10))

    def tag(self, s, u, f):
        """Small health bar over an enemy or a summoned creature."""
        r, _ = self.box(f)
        x, y = int(f.x + f.bar), max(112, r.y - 12)
        w = 96
        pygame.draw.rect(s, (40, 22, 18), (x - w // 2 - 2, y - 2, w + 4, 12))
        n = int(w * max(0, f.shown) / u.maxhp)
        pygame.draw.rect(s, (255, 232, 160), (x - w // 2, y, n, 8))
        n = int(w * max(0, f.hp) / u.maxhp)
        c = ((255, 128, 74), (190, 36, 24)) if u.side == 1 else ((130, 190, 240), (50, 92, 170))
        pygame.draw.rect(s, c[1], (x - w // 2, y, n, 8))
        pygame.draw.rect(s, c[0], (x - w // 2, y, n, 4))
        self.effects_row(s, f.fx, x - w // 2, y - 27)

    def effects_row(self, s, fx, x, y, k=22):
        for n in fx:
            if n in FXI:
                s.blit(ui.fitted('i/' + FXI[n], k, k), (x, y))
                pygame.draw.rect(s, (60, 36, 26), (x, y, k, k), 1)
                x += k + 2

    def bars(self, s):
        a = self.order[:9]
        ui.panel(s, (18, 16, 72 * 9 + 8, 86), 'sand', 'gold9')
        for n, u in enumerate(a):
            x = 27 + n * 72
            if u.hero:
                s.blit(ui.face(u.art, 60, 68, 2), (x, 25))
            else:
                s.blit(ui.foe_face(u.art, 60, 68, u.side == 0), (x, 25))
            if n == 0:
                ui.frame(s, 'lit8', (x + 2, 27, 56, 64))
            else:
                ui.frame(s, 'red4' if u.side == 1 else 'blue4', (x, 25, 60, 68))
            if u.side == 1 and not u.boss and sum(1 for q in self.b.units if q.side == 1 and q.name == u.name) > 1:
                text(s, u.tag, x + 57, 92, 18, 'n', (255, 246, 220), 'rb', out=(60, 24, 18, 2))
        if self.hover and self.app.top is self:         # an arrow under every turn of whoever is under the pointer
            y = 94 + round(2 * math.sin(self.t * 5))
            for n, u in enumerate(a):
                if u is self.hover:
                    x = 57 + n * 72
                    pygame.draw.polygon(s, (74, 30, 16), [(x, y - 5), (x - 21, y + 21), (x + 21, y + 21)])
                    pygame.draw.polygon(s, (255, 222, 84), [(x, y + 2), (x - 14, y + 17), (x + 14, y + 17)])
        u = self.b.boss
        if u:
            f = self.figs[u]
            ui.panel(s, (1052, 16, 530, 86), 'sand', 'gold9')
            text(s, u.name, 1317, 40, 30, 'title', (128, 28, 18), 'mm', fit=510)
            ui.bar(s, 1072, 62, 490, 26, f.hp, u.maxhp, 'foe', size=18, ghost=f.shown)
            for q in (1, 2):
                pygame.draw.rect(s, (226, 184, 110), (1074 + 486 * q // 3, 62, 3, 26))
            self.effects_row(s, f.fx, 1072, 110, 28)
            if u.charge:
                text(s, 'Gathering strength!', 1562, 122, 25, 'b', (255, 214, 120), 'rm', out=(110, 24, 14, 2))

    def panel(self, s):
        ui.panel(s, PANEL, 'sand', 'gold9')
        for n, u in enumerate(self.cards):
            x, f = 30 + n * 208, self.figs[u]
            s.blit(ui.face(u.art, 74, 86, 2, f.hp <= 0), (x, 787))
            ui.frame(s, 'lit8' if self.active is u else 'red4' if f.flash > .3 else 'gold3', (x, 787, 74, 86))
            text(s, u.name, x + 86, 784, 27, 'b', INK if self.active is not u else (150, 40, 20), fit=108)
            ui.bar(s, x + 86, 822, 108, 19, f.hp, u.maxhp, 'hp' if 'poison' not in f.fx else 'poison', label=str(int(math.ceil(max(0, f.hp)))) if f.hp > 0 else 'Fallen', size=15, ghost=f.shown)
            ui.bar(s, x + 86, 845, 108, 17, f.sp, u.maxsp, 'sp', label=str(int(f.sp)), size=14)
            self.effects_row(s, f.fx, x + 2, 849, 20)
        u = self.active
        if u and u.hero and self.mode != 'wait':
            for q in self.buttons[1:]:
                q.draw(s, q is self.hot)
            r = pygame.Rect(1262, 787, 310, 86)
            ui.panel(s, r, 'parch', 'gold3', False, 5)
            a, c = self.hint(u)
            text(s, a, r.x + 14, r.y + 6, 25, 'b', RED, fit=286)
            ui.para(s, c, r.x + 14, r.y + 36, 286, 20, gap=.98)
        elif u and not u.hero:
            text(s, u.name + (' fights for you' if u.side == 0 else ' acts'), 1228, 830, 27, 'b', (128, 28, 18) if u.side else (40, 70, 130), 'mm')
        elif u:
            text(s, u.name, 1228, 830, 27, 'b', INK, 'mm')

    def hint(self, u):
        b = self.b
        if self.hot and self.hot.under == 'Wait':
            return 'Wait', self.wait_text(u)
        if self.mode == 'target':
            w = self.want
            name = 'Attack' if w[0] == 'attack' else R.SPELLS[w[1]]['name'] if w[0] == 'spell' else R.POTIONS[w[1]]['name']
            return name, 'Choose a target. Right button or Esc to go back.'
        if u.ranged:
            n = b.ammo.get('arrow', 0) + b.ammo.get('poison', 0)
            return u.name + "'s turn", f'Arrows left: {b.ammo.get("arrow", 0)}' + (f', poisoned: {b.ammo["poison"]}.' if b.ammo.get('poison') else '.') if n else 'No arrows left! Very weak shots.'
        if b.behind(u):
            return u.name + "'s turn", f'From the back row only {B.MELEE_BACK:.0%} of the Attack counts.'
        return u.name + "'s turn", 'Click an enemy to attack it, or choose below.'.replace('below', 'a command')

    def wait_text(self, u):
        """Who will act before, if this hero waits."""
        t = self.b.later(u)
        if t is None:
            return 'You have already waited: now it is time to act.' if u.waited else 'Nobody else acts before your next turn.'
        a = list(dict.fromkeys(q.name.split(',')[0] for q in sorted((q for q in self.b.units if q.alive and q is not u and self.b.when(q) < t), key=self.b.when)))
        for n in range(len(a), 0, -1):              # as many names as there is room for
            q = a[:n] + [f'{len(a) - n} more'] * (n < len(a))
            s = 'Acts later, after ' + ' and '.join([', '.join(q[:-1])] * (len(q) > 1) + q[-1:]) + '.'
            if len(ui.wrap(s, 't', 20, 286)) < 3:
                break
        return s

    def draw_menu(self, s):
        m = self.menu
        r = m['r']
        ui.panel(s, r, 'parch', 'gold5', True, 1)
        text(s, m['title'], r.x + 22, r.y + 10, 30, 'b', RED)
        if m['kind'] == 'spell':
            text(s, f'{int(self.active.sp)} spell points', r.right - 22, r.y + 16, 23, 't', (40, 70, 140), 'ra')
        for q in m['rows']:
            if q is m['at'] and q['on']:
                pygame.draw.rect(s, (246, 214, 140), q['r'])
                pygame.draw.rect(s, (176, 130, 70), q['r'], 2)
            i = ui.scaled(q['icon'], 38 / 84, False, 0 if q['on'] else 1.0)
            s.blit(i, (q['r'].x + 4, q['r'].y + 3))
            c = INK if q['on'] else (150, 128, 104)
            text(s, q['name'], q['r'].x + 50, q['r'].centery, 25, 't' if q is not m['at'] else 'b', c, 'lm', fit=270)
            text(s, q['info'], q['r'].right - 10, q['r'].centery, 22, 'n', (40, 80, 160) if m['kind'] == 'spell' and q['on'] else c, 'rm')
        y = r.bottom - 88
        pygame.draw.line(s, (176, 140, 96), (r.x + 20, y), (r.right - 20, y), 2)
        q = m['at']
        ui.para(s, q['text'] if q else 'Point at a line to read about it. Right button to go back.', r.x + 22, y + 8, r.w - 44, 21, c=INK if q else ui.SOFT, gap=1.0)

    def about(self, s, u):
        """What is known about the fighter under the mouse."""
        f, b, a = self.figs[u], self.b, self.active
        L = [(f'{u.name}, level {u.level}', 25, 'b', INK), (f'{int(math.ceil(max(0, f.hp)))} of {u.maxhp} health', 21, 't', INK)]
        if u.summoner:                          # a called creature has no page of its own, so its attributes are here
            L.append((', '.join(f'{R.STAT_NAME[k]} {int(round(n))}' for k, n in [(k, u.eff(k)) for k in ('atk', 'dfn', 'ini')] + [('reg', u.reg)] if n), 21, 't', INK))
        L += [(t, 20, 't', (120, 60, 20)) for _i, t in fx_words(f.fx)]
        if u.hero and self.mode in ('command', 'wait'):
            L.append(('Right button: attributes, equipment and spells.', 19, 't', SOFT))
        if not u.hero and a and a.hero:
            weak = [R.ELEMENT[k] for k, v in u.res.items() if v > 1.05]
            safe = [R.ELEMENT[k] for k, v in u.res.items() if 0 < v < .95]
            never = [R.ELEMENT[k] for k, v in u.res.items() if not v]
            if weak:
                L.append(('Weak to ' + ', '.join(weak) + '.', 20, 't', ui.DGREEN))
            if safe:
                L.append(('Resists ' + ', '.join(safe) + '.', 20, 't', RED))
            if never:
                L.append(('Immune to ' + ', '.join(never) + '.', 20, 't', RED))
            if u.mirror:
                L.append((f'{u.mirror:.0%} of damage spells bounce back to the caster.', 20, 't', RED))
        if u.side == 1 and a and a.hero:
            w = self.want
            if w and w[0] == 'spell' and R.SPELLS[w[1]]['kind'] == 'dmg':
                q, n, c = R.SPELLS[w[1]], b.reckon(a, u, w[1]), b.crit(a, True)
                L.append((f'{q["name"]}: {span(*n)} damage', 21, 'b', INK) if n[1] else (f'{q["name"]}: no effect, it is immune', 21, 'b', RED))
                if n[1] and c:
                    L.append((f'{c:.0%} critical: double damage', 19, 't', SOFT))
                if q.get('poison') and u.res.get('poison', 1) > 0:
                    L.append(self.poison_line(u, [b.venom(a, u, q)], q['poison'][1]))
            elif w and w[0] == 'spell' and R.SPELLS[w[1]]['kind'] == 'hold':
                L.append(('Hold: no effect, bosses are immune', 21, 'b', RED) if u.boss else ('Hold: no effect until it acts again', 21, 'b', RED) if u.dazed else (f'Hold: {R.spell_effect("hold", *b.skill(a, "hold")):.0%} chance', 21, 'b', INK))
            elif u in b.reach(a):
                n = b.reckon(a, u)
                L.append((f'Attack: {span(*n)} damage', 21, 'b', INK))
                L.append((f'{b.crit(a):.0%} critical: double damage. {B.MISS:.0%} miss.', 19, 't', SOFT))
                tip = a.ranged and self.arrow(a) == 'poison' and b.ammo.get('poison', 0) > 0
                if tip or a.wfx.get('venom'):
                    pr = u.res.get('poison', 1)
                    L.append(self.poison_line(u, [max(1, x * B.TIP[0] * pr) for x in n], B.TIP[1], 'Poison' if tip else 'Half of the blows poison') if pr > 0 else ('Immune to poison', 21, 'b', RED))
            else:
                L.append(('Out of reach for a melee attack', 21, 'b', RED))
        elif a and a.hero and self.want and self.want[0] == 'spell' and u in self.want[2]:
            L.append((self.favour(a, u, self.want[1]), 21, 'b', ui.DGREEN))
        p = self.app.mouse()
        ui.tooltip(s, (p[0], min(p[1], 640)), L, 380)


def _plate(t, color):
    w = ui.font('b', 23).size(t)[0] + 22
    c = pygame.Surface((w + 8, 33), pygame.SRCALPHA)
    ui.panel(c, (4, 2, w, 29), 'parch', 'gold3', False, 5)
    text(c, t, 4 + w / 2, 16, 23, 'b', color, 'mm')
    return c


def _turn(s, ax, ay, a):
    """The picture leaning a degrees around its feet, and where the feet are now."""
    r = pygame.transform.rotate(s, a)
    v = pygame.Vector2(ax - s.get_width() / 2, ay - s.get_height() / 2).rotate(-a)
    return r, (r.get_width() / 2 + v.x, r.get_height() / 2 + v.y)


def scene_of(game):
    return W.DUNGEONS[game.where]['scene'] if game.where != 'world' else W.REGIONS[game.region]['scene']
