"""The adventure itself: the party, the maps and what lives in them, time, saving. No drawing here."""
import base64
import json
import os
import random
import time
import zlib
from collections import deque

import battle as B
import realm as W
import rules as R
from ui import DATA, SAVES

DAY = 288                   # steps in a day, five minutes each
WEEK, MONTH, YEAR = 7, 4, 12     # days, weeks and months in each. The shops change on the first day of every week
HP_STEP, SP_STEP = .12, .005     # x regeneration, and x all the spell points of the hero: recovered with every step
QUICK = B.QUICK_ENEMY
EVEN = 1.34, .32, 9      # how strong a group is, next to the party, when it wins half of the fights (a * level ** b), and how fast that changes (k). The masters have numbers of their own: rules.RIVAL
VERSION = 2         # of the saved games: those of another version have other creatures and other rules, and are not opened

# How uneven the fixed enemies are: share of the groups, levels above the place, how crowded, how good the reward
TIERS = [dict(name='stragglers', share=.24, lv=-1, hard=-.55, luck=0), dict(name='band', share=.36, lv=0, hard=.25, luck=.1), dict(name='strong band', share=.24, lv=2, hard=.9, luck=.6), dict(name='guardians', share=.16, lv=5, hard=1.2, luck=1.3)]
SPOTS, CHESTS = 19, 11      # per region
ROAD = (-.25, .05, .35)      # how hard the groups that attack on the road can be
KIND = .6, 14              # but the first roads are kinder: so much less at level 1, nothing from this level on


# ------------------------------------------------------------------------------------------------ maps as they were painted
class MapData:
    _all = {}

    def __init__(self, name):
        d = json.loads((DATA / 'maps' / (name + '.json')).read_text('utf-8'))
        self.name, self.cols, self.rows, self.tw, self.th, self.cw, self.ch = name, d['cols'], d['rows'], d['tw'], d['th'], d['cw'], d['ch']
        self.walk = [bytes(int(c) for c in r) for r in d['walk']]
        self.outside = name == 'world'
        self.h = d.get('h')
        self.reg = [bytes(int(c) for c in r) for r in d['reg']] if self.outside else None
        self.road = [bytes(int(c) for c in r) for r in d['road']] if self.outside else None
        self.floor = None if self.outside else [bytes(int(c) for c in r) for r in d['floor']]
        self.pois = d.get('pois', [])
        self.foes, self.chests, self.front = d['foes'], d['chests'], d['front']
        self.start, self.boss = d.get('start'), d.get('boss')
        self.doors = {(p['i'], p['j']): n for n, p in enumerate(self.pois) if p['k'] != 'start'}

    @classmethod
    def get(cls, name):
        if name not in cls._all:
            cls._all[name] = cls(name)
        return cls._all[name]

    def height(self, i, j):
        return self.h[j * self.cols + i] if self.h else 0

    def spot(self, i, j):
        """Centre of a tile in the picture."""
        return (i + .5) * self.tw, (j + .5) * self.th - self.height(i, j)

    def ok(self, i, j):
        return 0 <= i < self.cols and 0 <= j < self.rows and self.walk[j][i]

    def near(self, i, j, free=None, r=6):
        """Closest tile where one can stand."""
        q, seen = deque([(i, j)]), {(i, j)}
        while q:
            a, b = q.popleft()
            if self.ok(a, b) and (free is None or free(a, b)) and (a, b) != (i, j):
                return a, b
            for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (a + x, b + y)
                if c not in seen and abs(c[0] - i) <= r and abs(c[1] - j) <= r:
                    seen.add(c)
                    q.append(c)
        return None


class Place:
    """What the party knows and what is left alive in one map."""

    def __init__(self, name):
        self.name, m = name, MapData.get(name)
        self.map = m
        self.seen = bytearray(m.cols * m.rows)
        self.foes, self.chests = [], []
        self.index()

    def index(self):
        self.foe_at = {(f['i'], f['j']): f for f in self.foes if f['on'] and 'in' not in f}
        self.chest_at = {(c['i'], c['j']): c for c in self.chests if 'in' not in c}
        self.house = {(c['i'], c['j']): c for c in self.chests if 'in' in c}

    def grade(self):
        """How hard the lock of every chest is, 0 to 4, and with it how good the treasure: as strong as the enemies that live around it, more in a dungeon."""
        for n, c in enumerate(self.chests):
            own = next((f['t'] for f in self.foes if f['c'] == n), None)
            near = sorted((f for f in self.foes if 'in' not in f), key=lambda f: (f['i'] - c['i']) ** 2 + (f['j'] - c['j']) ** 2)[:3]
            c['hard'] = 4 if c['big'] else own if own is not None else min(3, round(sum(f['t'] for f in near) / len(near)) + (not self.map.outside))

    def known(self, i, j):
        return 0 <= i < self.map.cols and 0 <= j < self.map.rows and self.seen[j * self.map.cols + i]

    def dump(self):
        return dict(name=self.name, seen=base64.b64encode(zlib.compress(bytes(self.seen))).decode(), foes=self.foes, chests=self.chests)

    @classmethod
    def load(cls, d):
        p = cls(d['name'])
        p.seen[:] = zlib.decompress(base64.b64decode(d['seen']))
        p.foes, p.chests = d['foes'], d['chests']
        p.index()
        return p

    # -- what can be seen from a tile; returns the tiles that are new
    def look(self, i, j, r=None):
        m, new = self.map, []
        C, Rw = m.cols, m.rows

        def show(a, b):
            if 0 <= a < C and 0 <= b < Rw and not self.seen[b * C + a]:
                self.seen[b * C + a] = 1
                new.append((a, b))
        if m.outside:
            r = r or 7
            for b in range(-r, r + 1):
                for a in range(-r - 1, r + 2):
                    if (a / (r + 1)) ** 2 + (b / r) ** 2 <= 1.02:
                        show(i + a, j + b)
            return new
        r = r or 9
        F = m.floor
        for b in range(max(0, j - r), min(Rw, j + r + 1)):
            for a in range(max(0, i - r), min(C, i + r + 1)):
                if not F[b][a] or (a - i) ** 2 + (b - j) ** 2 > r * r or not self._line(i, j, a, b):
                    continue
                for y in range(-3, 2):
                    for x in (-1, 0, 1):
                        if y >= -1 or not (0 <= b + y < Rw and 0 <= a + x < C and F[b + y][a + x]) or self._line(i, j, a + x, b + y):
                            show(a + x, b + y)
        return new

    def _line(self, x0, y0, x1, y1):
        F, n = self.map.floor, max(abs(x1 - x0), abs(y1 - y0))
        for k in range(1, n):
            a, b = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            if not F[int(b + .5)][int(a + .5)] and not F[int(b + .499)][int(a + .499)]:
                return False
        return True


# ------------------------------------------------------------------------------------------------ filling the maps with enemies and chests
def _pick(rng, spots, n, gap, used, keep=()):
    """n spots at least gap tiles apart."""
    out = []
    for s in rng.sample(spots, len(spots)):
        if len(out) >= n:
            break
        if all(abs(s[0] - a) + abs(s[1] - b) >= gap for a, b in used) and all(abs(s[0] - a) + abs(s[1] - b) >= g for a, b, g in keep):
            out.append(s)
            used.append((s[0], s[1]))
    return out


def fill_world(place, rng):
    m = place.map
    keep = [(p['i'], p['j'], 14 if p['k'] == 'start' else 4) for p in m.pois]
    for r, reg in enumerate(W.REGIONS):
        lo, hi = reg['lv']
        door = next((p for p in m.pois if p['r'] == r and p['k'] == ('start' if r == 0 else 'inn')), None) or next(p for p in m.pois if p['r'] == r)
        far = lambda s: abs(s[0] - door['i']) + abs(s[1] - door['j'])
        used = []
        boxes = _pick(rng, [c for c in m.chests if c[2] == r], CHESTS, 7, used, [(a, b, 3) for a, b, _ in keep])
        spots = sorted(_pick(rng, [f for f in m.foes if f[2] == r], SPOTS, 6, used, keep), key=far)
        kinds = []
        for t, q in enumerate(TIERS):
            kinds += [t] * round(q['share'] * len(spots))
        kinds = (kinds + [1] * len(spots))[:len(spots)]
        kinds.sort()
        # mostly the weak near the entrance and the strong far away, but not always
        order = sorted(range(len(kinds)), key=lambda k: k / len(kinds) + rng.uniform(-.28, .28))
        for n, s in enumerate(spots):
            t = kinds[order[n]]
            if r == 0 and n < 3:
                t = 0
            q = n / max(1, len(spots) - 1)
            put_group(place, s[0], s[1], r, t, lo + q * (hi - lo), reg['bands'], rng)
        for n, s in enumerate(sorted(boxes, key=far)):
            q = n / max(1, len(boxes) - 1)
            lv = max(1, round(lo + q * (hi - lo)))
            guarded = rng.random() < (.35 + .3 * q)
            c = dict(i=s[0], j=s[1], lv=lv, open=False, big=False)
            if guarded:
                t = rng.choice([1, 2, 2, 3])
                f = m.near(s[0], s[1], lambda a, b: (a, b) not in place.foe_at)
                if f:
                    c['lv'] = lv + t
                    put_group(place, f[0], f[1], r, t, lv, reg['bands'], rng, len(place.chests))
            place.chests.append(c)
        for p in m.pois:                    # landmarks: always the same master and the same treasure, not seen from outside
            if p['r'] == r and p['k'] in W.LANDMARK:
                place.chests.append({'i': p['i'], 'j': p['j'], 'lv': hi + 3, 'open': False, 'big': True, 'in': True, 'prize': reg['id']})
                place.foes.append({'i': p['i'], 'j': p['j'], 'g': [list(e) for e in W.lair(p)['foes']], 't': 3, 'r': r, 'c': len(place.chests) - 1, 'on': True, 'in': True})
    place.grade()
    place.index()


def put_group(place, i, j, r, t, lv, bands, rng, chest=None):
    q = TIERS[t]
    l = max(1, round(lv + q['lv']))
    if t == 3:                              # guardians are often something from the next land
        nxt = W.REGIONS[min(7, r + 1)]['bands']
        bands = bands if rng.random() < .5 else nxt
    g = W.build_group(bands, l, W.budget(l, q['hard']), rng)
    place.foes.append(dict(i=i, j=j, g=[list(e) for e in g], t=t, r=r, c=chest, on=True))
    place.foe_at[(i, j)] = place.foes[-1]


def fill_dungeon(place, rng):
    m, d = place.map, W.DUNGEONS[place.name]
    lo, hi = d['lv']
    s = m.start
    far = lambda q: abs(q[0] - s[0]) + abs(q[1] - s[1])
    spots = sorted(m.foes, key=far)
    keep = sorted(rng.sample(range(len(spots)), min(len(spots), 11)))
    for n, k in enumerate(keep):
        t = rng.choices([0, 1, 2], [2, 6, 2 + n * .3])[0]
        put_group(place, spots[k][0], spots[k][1], d['r'], t, lo + (hi - lo) * n / max(1, len(keep) - 1) - (1 if t == 2 else 0), d['bands'], rng)
    for c in m.chests:
        place.chests.append(dict(i=c[0], j=c[1], lv=rng.randint(lo, hi), open=False, big=False))
    b = tuple(m.boss)
    place.foes = [f for f in place.foes if (f['i'], f['j']) != b]
    place.foes.append(dict(i=b[0], j=b[1], g=[[d['boss'], hi]], t=4, r=d['r'], c=None, on=True, boss=True))
    place.index()
    h = m.near(b[0], b[1], lambda x, y: y < b[1] and (x, y) not in place.foe_at and (x, y) not in place.chest_at) or m.near(b[0], b[1])
    if h:
        place.foes[-1]['c'] = len(place.chests)
        place.chests.append(dict(i=h[0], j=h[1], lv=hi + 2, open=False, big=True))
    place.grade()
    place.index()


# ------------------------------------------------------------------------------------------------ the game
class Game:
    def __init__(self, heroes=None):
        self.seed = random.Random().randrange(1 << 30)      # the luck of the whole game comes from here: see luck()
        self.party = heroes or []
        self.bag, self.gold, self.steps = [], 250, 96
        self.potions, self.ammo = {'heal1': 4, 'mana1': 2, 'antidote': 1}, {'arrow': 0, 'poison': 0}
        if any(h.weapon_kind == 'bow' for h in self.party):
            self.ammo['arrow'] = 60
        self.runes, self.slain, self.visited = [], [], []
        self.where, self.pos, self.back = 'world', [0, 0], None
        self.places, self.shops = {}, {}
        self.inn = None                     # tile of the last inn
        self.calm = 0                       # steps since the last surprise
        self.risk = 0.0                     # grows with every step until the next one
        self.roads, self.nights = 0, 0      # surprises on the road and camps so far
        self.pending = None                 # enemies of the road who are still waiting for their fight
        self.gift = 0                       # levels that the cheat gave at the beginning
        self.count = dict(fights=0, won=0, lost=0, quick=0, chests=0, blown=0, inns=0, raised=0, played=0.0)
        self.done = False

    # -- starting
    def begin(self):
        w = self.places['world'] = Place('world')
        s = next(p for p in w.map.pois if p['k'] == 'start')
        self.pos = [s['i'], s['j']]
        self.inn = [s['i'], s['j']]
        fill_world(w, random.Random(self.seed))
        w.look(*self.pos, 8)

    def give_levels(self, n):
        """The cheat of the options: everybody goes up n levels at once, exactly as after a fight. Returns what the page of the new levels shows."""
        self.gift, ups = n, []
        for h in self.party:
            was = (h.level, h.xp)
            ups.append((h, was, h.add_xp(sum(R.xp_need(l) for l in range(h.level, h.level + n)))))
            h.hp, h.sp = float(h.maxhp), float(h.maxsp)
        return dict(gold=0, items=[], potions={}, ammo={}, ups=ups)

    # -- luck
    def luck(self, *what):
        """Dice that belong to one thing: a chest, a group, the next night. They are always the same, so loading the game and trying again changes nothing."""
        return random.Random(' '.join(map(str, (self.seed, *what))))

    def who(self, foe, camp=0):
        """Name of a fight. The groups of the map are known by their place; those who come by surprise, by how many came before."""
        return ('foe', self.where, foe['i'], foe['j']) if foe else ('night', self.nights) if camp else ('road', self.roads)

    kinds = property(lambda s: sorted(h.cls for h in s.party))      # what is found must not depend on the order of the party

    place = property(lambda s: s.places[s.where])
    map = property(lambda s: s.places[s.where].map)
    alive = property(lambda s: [h for h in s.party if h.alive])
    level = property(lambda s: sum(h.level for h in s.party) / max(1, len(s.party)))
    top_level = property(lambda s: max(h.level for h in s.party))
    day = property(lambda s: s.steps // DAY + 1)
    hour = property(lambda s: s.steps % DAY / 12)

    @property
    def region(self):
        """Index of the land where the party is."""
        if self.where != 'world':
            return W.DUNGEONS[self.where]['r']
        return self.map.reg[self.pos[1]][self.pos[0]]

    def date(self):
        """Week and day; the month too once the first one has passed, and then the year."""
        w, d = divmod(self.day - 1, WEEK)
        m, w = divmod(w, MONTH)
        y, m = divmod(m, YEAR)
        a = [f'year {y + 1}', f'month {m + 1}', f'week {w + 1}', f'day {d + 1}']
        return ', '.join(a[0 if y else 1 if m else 2:]).capitalize()

    def when(self):
        h = self.hour
        n = 'night' if h < 5 or h >= 22 else 'dawn' if h < 8 else 'morning' if h < 11.5 else 'noon' if h < 13.5 else 'afternoon' if h < 18 else 'evening'
        return f'{self.date()}, {n}'

    def dark(self):
        """0 by day, 1 at midnight."""
        h = self.hour
        return max(0, min(1, (h - 19.5) / 3)) if h > 12 else max(0, min(1, (6.5 - h) / 2.5))

    # -- walking
    def rest(self, n):
        """n steps of time."""
        self.steps += n
        for h in self.party:
            if h.alive:
                h.hp = min(h.maxhp, h.hp + h.stat('reg') * HP_STEP * n)
                h.sp = min(h.maxsp, h.sp + h.maxsp * SP_STEP * n)

    def step(self, i, j):
        """The party moves to a tile. Returns (new tiles seen, surprise group or None)."""
        self.pos = [i, j]
        self.rest(1)
        new = self.place.look(i, j)
        self.calm += 1
        return new, self.surprise()

    def surprise(self):
        m, (i, j) = self.map, self.pos
        if self.calm < 24:
            return None
        if m.outside:
            if any(abs(p['i'] - i) + abs(p['j'] - j) < 5 for p in m.pois):
                return None
            p = .006 if m.road[j][i] else .014
        else:
            p = .009 if not any(f.get('boss') and not f['on'] for f in self.place.foes) else .003
        if self.dark() > .6:
            p *= 1.4
        self.risk += p
        if self.risk < self.luck('road', self.roads).expovariate(1):        # it was decided when the last one ended
            return None
        self.calm, self.risk, self.roads = 0, 0.0, self.roads + 1
        rng = random.Random()                   # the moment was already decided; who they are is not, so that nobody is stuck with the same ones after loading
        self.pending = self.wanderers(rng, rng.choice(ROAD))
        return self.pending

    here = property(lambda s: W.DUNGEONS[s.where] if s.where != 'world' else W.REGIONS[s.region])

    def wild_level(self, rng):
        """Level of the random enemies: that of the party, more or less. Levels given by the cheat do not count, or they would bring enemies nobody is dressed for."""
        lv = min(self.level, max(self.level - self.gift, self.here['lv'][0])) if self.gift else self.level
        top = self.here['lv'][1] + 1
        lv = min(lv, top + (lv - top) * (.3 if self.here is W.REGIONS[-1] else .4))        # every land has its own beasts: they grow less than a party that has outgrown the place
        return max(1, round(lv + rng.triangular(-2.5, 3, 0)))

    def wanderers(self, rng, hard=0.0, lv=None):
        """Random enemies: the kind depends on the land, the level on the party."""
        lv = lv or self.wild_level(rng)
        return W.build_group(self.here['bands'], lv, W.budget(lv, hard - KIND[0] * max(0, 1 - (lv - 1) / (KIND[1] - 1))), rng)

    def bold(self):
        """How many times stronger than the ones on the road are those who would find a camp made now. Down in the dungeons it is always dark."""
        return R.DAYLIGHT if self.map.outside and self.dark() <= .4 else R.NIGHT

    def prowlers(self, rng, bold=None):
        """Those who find a camp: so many times stronger than the ones on the road, because they are more and of higher levels."""
        lv, k, best = self.wild_level(rng), (bold or self.bold()) ** .5, None         # threat grows with health and with attack; strength is the product of both
        goal = k * sum(R.threat(self.wanderers(rng, h, lv)) for h in ROAD * 4) / (4 * len(ROAD))
        for _i in range(14):
            g = W.build_group(self.here['bands'], lv, W.budget(lv) * k, rng)
            while R.threat(g) < goal:
                n = min(range(len(g)), key=lambda q: g[q][1])
                if g[n][1] >= lv + 4:
                    break
                g[n] = (g[n][0], g[n][1] + 1)
            d = abs(R.threat(g) / goal - 1)
            if best is None or d < best[0]:
                best = d, g
            if d < .07:
                break
        return best[1]

    def route(self, target, limit=6000):
        """Shortest way over known land, as a list of tiles. The last one may hold an enemy, a chest or a door."""
        p, m = self.place, self.map
        s, t = tuple(self.pos), tuple(target)
        if s == t or not p.known(*t) or not m.ok(*t):
            return []
        came, q, n = {s: None}, deque([s]), 0
        steps = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
        while q and n < limit:
            c = q.popleft()
            n += 1
            if c == t:
                break
            for x, y in steps:
                a = (c[0] + x, c[1] + y)
                if a in came or not m.ok(*a) or not p.known(*a):
                    continue
                if a != t and (a in p.foe_at or a in p.chest_at and not p.chest_at[a]['open'] or a in m.doors):
                    continue
                if x and y and not (m.ok(c[0] + x, c[1]) and m.ok(c[0], c[1] + y)):
                    continue
                came[a] = c
                q.append(a)
        if t not in came:
            return []
        out = []
        while t != s:
            out.append(t)
            t = came[t]
        return out[::-1]

    # -- dungeons
    def inside(self, name):
        """A dungeon and what lives in it, even if nobody has gone in yet."""
        if name not in self.places:
            self.places[name] = Place(name)
            fill_dungeon(self.places[name], random.Random(self.seed + sum(map(ord, name)) * 7919))
        return self.places[name]

    def enter(self, name):
        self.back = list(self.pos)
        self.inside(name)
        self.where = name
        self.pos = list(self.map.start)
        self.calm = 0
        self.place.look(*self.pos)

    def leave(self):
        self.where = 'world'
        self.pos = list(self.back or self.inn)
        self.calm = 0
        self.place.look(*self.pos)

    # -- fights
    def battle(self, foes, quick=False, ambush=0, foe=None):
        """foes: list of (key, level). foe: the group of the map they are, if any.
        A fight played by hand rolls new dice every time. A quick one costs nothing to repeat, so each group has its own dice for it, and they never change."""
        self.count['fights'] += 1
        foes = [tuple(f) for f in foes]
        if not quick:
            return B.Battle(self.party, foes, self.ammo, self.potions, ambush=ambush)
        name = ' '.join(map(str, (self.seed, 'dice', *self.who(foe, ambush))))
        make = lambda k, ammo, potions: B.Battle(self.party, foes, ammo, potions, None, QUICK, ambush, f'{name} {k}')
        return make(B.usual(lambda k: make(k, dict(self.ammo), dict(self.potions))), self.ammo, self.potions)

    def chance(self, foes, quick=False):
        """More or less how often a party like this one beats such a group: a guess by number, kind and level. The rest is trial and error."""
        foes, us = [tuple(f) for f in foes], max(.1, sum(h.power() for h in self.party))
        boss = next((k for k, _l in foes if R.ENEMIES[k]['boss']), None)
        if boss:
            return 1 / (1 + (R.RIVAL[boss] * R.HARD ** .55 * (1.7 if quick else 1) / us) ** 5)
        a, b, k = EVEN
        return 1 / (1 + (R.threat(foes) * (1.16 if quick else 1) / us / (a * self.level ** b)) ** k)

    def looks(self, foes, quick=False):
        """How a group looks next to the party, 0 harmless ... 5 invincible."""
        p = self.chance(foes, quick)
        return sum(p < a for a in (.95, .8, .55, .3, .08))

    def reward(self, foes, foe=None, camp=0):
        """Loot and experience of a won fight; the stronger or the more numerous the enemies, the better. Everything goes to the bag."""
        self.count['won'] += 1
        self.pending = None
        xp = int(sum(R.enemy_xp(k, l) for k, l in foes))
        self.owned()
        L = R.group_loot([tuple(f) for f in foes], self.luck('spoils', *self.who(foe, camp)), self.kinds, R.spoils(foes))
        self.take(L)
        ups = []
        for h in self.party:
            if h.alive:
                was = (h.level, h.xp)
                n = h.add_xp(xp)
                ups.append((h, was, n))
        L.update(xp=xp, ups=ups)
        self.slain += [k for k, _ in foes if R.ENEMIES[k]['boss']]
        return L

    def owned(self):
        """Tells the rules which sets have been begun."""
        R.OWNED.clear()
        for it in self.bag + [i for h in self.party for i in h.gear.values() if i]:
            if it['set']:
                R.OWNED.setdefault(it['set'], set()).add(it['slot'])

    def take(self, L):
        self.gold += L['gold']
        self.bag += L['items']
        for k, v in L['potions'].items():
            self.potions[k] = self.potions.get(k, 0) + v
        for k, v in L['ammo'].items():
            v = L['ammo'][k] = max(0, min(v, R.MAX_AMMO - self.ammo.get(k, 0)))
            self.ammo[k] = self.ammo.get(k, 0) + v

    def clear(self, foe):
        """A fixed group has been beaten."""
        foe['on'] = False
        if foe.get('woken'):                # the guardians of a chest: it can be tried now
            self.place.chests[foe['c']]['calm'] = True
        self.place.index()

    @property
    def homeless(self):
        """No inn has been visited yet: the only safe place is the one where the road begins."""
        s = next(p for p in self.places['world'].map.pois if p['k'] == 'start')
        return list(self.inn) == [s['i'], s['j']]

    def wipe(self):
        """All four fell: somebody drags them to the last inn. Half the gold and the experience of the level are gone."""
        lost = self.gold // 2
        self.gold -= lost
        if self.where != 'world':
            self.leave()
        self.pos = list(self.inn)
        for h in self.party:
            h.xp, h.hp, h.sp = 0, float(h.maxhp), float(h.maxsp)
        self.steps += 96
        self.calm, self.pending = 0, None
        self.place.look(*self.pos)
        return lost

    # -- chests
    def picker(self, c):
        """Best hand for a lock, and the chance."""
        h = max(self.alive, key=lambda q: R.lock_chance(q, c))
        return h, R.lock_chance(h, c)

    def unlock(self, c):
        """Tries the lock. Returns (opened well, loot, damages). Every chest has its own luck: only better hands change how it ends."""
        h, p = self.picker(c)
        at = self.where, c['i'], c['j']
        ok = self.luck('lock', *at).random() * 100 < p
        self.owned()
        c['open'] = True
        self.count['chests'] += 1
        rng = self.luck('chest', *at)
        L, hurt = R.chest_loot(c['lv'], c['hard'], rng, self.kinds), []
        if c['big']:
            L['gold'] = int(L['gold'] * 2.2)
            L['items'].append(R.make_item(c['lv'], rng.choices(['rare', 'epic', 'set', 'legendary'], [53, 34, 11, 2])[0], rng=rng, want=rng.choice(self.kinds)))
        if not ok:
            self.count['blown'] += 1
            rng = self.luck('trap', *at)
            for q in self.alive:
                n = R.trap_damage(c, rng.uniform(.75, 1.25))
                q.hp = max(0.0, q.hp - n)
                hurt.append((q, n))
            L.update(gold=L['gold'] // 2, items=[], potions={}, ammo={})
        if c.get('prize'):                  # nothing breaks these
            L['items'].insert(0, R.make_trophy(c['prize']))
        self.take(L)
        return ok, L, hurt, h

    def keepers(self, c):
        """Guardians of a lonely chest that is well above the level of the party: always the same ones, as strong as the chest. None if nobody comes."""
        n = self.place.chests.index(c)
        if c['lv'] <= self.level + R.KEEPERS or c.get('calm') or any(f['c'] == n for f in self.place.foes):
            return None
        r = self.map.reg[c['j']][c['i']] if self.map.outside else W.DUNGEONS[self.where]['r']
        bands = (W.REGIONS[r] if self.map.outside else W.DUNGEONS[self.where])['bands']
        g = W.build_group(bands, c['lv'], W.budget(c['lv'], .3 * c['hard'] + c['lv'] / 25), self.luck('keepers', self.where, c['i'], c['j']))
        return dict(i=c['i'], j=c['j'], g=[list(e) for e in g], t=min(3, c['hard']), r=r, c=n, on=True, woken=True)

    def guard(self, c):
        """Living group that watches a chest."""
        n = self.place.chests.index(c)
        return next((f for f in self.place.foes if f['on'] and f['c'] == n), None)

    # -- inns, shops, camp
    def poi(self, n):
        return MapData.get('world').pois[n]

    def shop(self, n):
        """Goods of a shop, for the level of its land. All of them change on the first day of every week."""
        p, w = self.poi(n), (self.day - 1) // WEEK
        s = self.shops.get(str(n))
        if not s or s.get('week') != w:
            r = random.Random(f'{self.seed} shop {n} week {w}')
            lo, hi = W.REGIONS[p['r']]['lv']
            s = dict(week=w, items=[], spells=[])
            if p['k'] == 'arms':
                for q in range(18):
                    want = self.kinds[q % 4] if q < 10 else None
                    s['items'].append(R.make_item(r.randint(lo, hi + 1), r.choices(['common', 'fine', 'rare', 'epic'], [34, 40, 21, 5])[0], slot='weapon' if q % 4 == 0 else None, rng=r, want=want))
                a = [k for k, q in R.SETS.items() if q.get('shop') and q['lv'][0] <= hi and q['lv'][1] >= lo]
                if a:                       # every smith works on one set, two pieces at a time
                    k = random.Random(self.seed + n * 53).choice(a)
                    for i, q in zip(r.sample(range(8, len(s['items'])), 2), self.turns(R.SETS[k]['pieces'], 2, w, f'shop {n} set')):
                        s['items'][i] = R.make_set_item(k, q, r.randint(lo, hi + 1))
                s['items'].sort(key=lambda it: (R.SLOTS.index(it['slot']), it['price']))
            else:
                a = [k for k, q in R.SPELLS.items() if R.TIER_LEVEL[q['tier']] <= hi + 1 and (q['rare'] or R.TIER_LEVEL[q['tier']] >= lo - 9)]
                for rare, m in ((True, 2), (False, 6)):
                    s['spells'] += self.turns([k for k in a if bool(R.SPELLS[k]['rare']) == rare], m, w, f'shop {n} {rare}')
                s['spells'].sort(key=lambda k: (R.SPELLS[k]['tier'], k))
            self.shops[str(n)] = s
        return s

    def turns(self, a, m, w, key):
        """The m of a list that are for sale in week w. They take turns, in an order of its own in each shop: none comes back while there are others that were not there the week before."""
        a = sorted(a)
        random.Random(f'{self.seed} {key}').shuffle(a)
        return [a[(w * m + i) % len(a)] for i in range(min(m, len(a)))]

    def next_goods(self):
        """Days until the shops change what they sell."""
        return WEEK - (self.day - 1) % WEEK

    def potions_for_sale(self, r):
        a = [k for k, p in R.POTIONS.items() if p['lv'] <= W.REGIONS[r]['lv'][1]]
        for kind in ('heal', 'mana'):
            b = [k for k in a if k.startswith(kind) and k[-1].isdigit()]
            for k in b[:-2]:
                a.remove(k)
        return a

    def sleep(self, price):
        self.gold -= price
        self.steps += 96
        self.count['inns'] += 1
        for h in self.party:
            if h.alive:
                h.hp, h.sp = float(h.maxhp), float(h.maxsp)
        self.calm = 0

    def camp(self):
        """Eight hours under the open sky. Returns a group if something finds the fire."""
        night, bold = self.luck('night', self.nights), self.bold()      # the next one is already decided, wherever and whenever it is; only that by day they are not so strong
        self.nights += 1
        self.steps += 48
        found = night.random() < R.NIGHT_RISK
        k = .25 if found else .6
        for h in self.party:
            if h.alive:
                h.hp, h.sp = min(h.maxhp, h.hp + h.maxhp * k), min(h.maxsp, h.sp + h.maxsp * k)
        self.calm = 0
        if found:
            return self.prowlers(night, bold)
        self.steps += 48
        return None

    # -- saving
    def dump(self):
        k = ('seed', 'bag', 'gold', 'steps', 'potions', 'ammo', 'runes', 'slain', 'visited', 'where', 'pos', 'back', 'shops', 'inn', 'calm', 'risk', 'roads', 'nights', 'pending', 'gift', 'count', 'done')
        d = {q: getattr(self, q) for q in k}
        d.update(version=VERSION, party=[h.dump() for h in self.party], places=[p.dump() for p in self.places.values()])
        d['head'] = dict(time=time.time(), day=self.when(), gold=self.gold, place=W.DUNGEONS[self.where]['name'] if self.where != 'world' else W.REGIONS[self.region]['name'], runes=len(self.runes), party=[(h.cls, h.name, h.level) for h in self.party])
        return d

    def save(self, slot):
        SAVES.mkdir(exist_ok=True)
        f = SAVES / f'{slot}.json'
        t = SAVES / f'{slot}.tmp'
        t.write_text(json.dumps(self.dump()), 'utf-8')
        os.replace(t, f)

    @classmethod
    def load(cls, slot):
        d = json.loads((SAVES / f'{slot}.json').read_text('utf-8'))
        if d['version'] != VERSION:
            raise ValueError('saved by another version of the game')
        g = cls([R.Hero.load(h) for h in d['party']])
        for k in ('seed', 'bag', 'gold', 'steps', 'potions', 'ammo', 'runes', 'slain', 'visited', 'where', 'pos', 'back', 'shops', 'inn', 'calm', 'done', 'gift', 'risk', 'roads', 'nights', 'pending'):
            setattr(g, k, d[k])
        g.count.update(d['count'])
        g.places = {p['name']: Place.load(p) for p in d['places']}
        for it in g.bag + [i for s in g.shops.values() for i in s['items']]:
            R._uid[0] = max(R._uid[0], it['id'])
        return g


def slots():
    """Saved games of this version: list of (slot, head) from newest to oldest."""
    out = []
    for f in SAVES.glob('*.json'):
        if f.stem == 'options':
            continue
        try:
            d = json.loads(f.read_text('utf-8'))
            if d['version'] == VERSION:
                out.append((f.stem, d['head']))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(out, key=lambda a: -a[1]['time'])
