"""Pages about the heroes: equipment, bag, spells, new levels, shops and inns."""
import math

import pygame

import battle as B
import realm as W
import rules as R
import ui
from ui import CREAM, GOLD, INK, RED, SOFT, Button, Screen, text

DARK = dict(common=INK, fine=(40, 106, 38), rare=(26, 76, 168), epic=(126, 38, 158), set=(0, 112, 96), legendary=(184, 80, 8))
KIND_WORD = dict(cloth='cloth', light='leather', heavy='heavy', scale='scale')
OK, BAD = (34, 104, 34), (176, 40, 24)


# ------------------------------------------------------------------------------------------------ words about things
def cap(s):
    return s[0].upper() + s[1:]


def bonus_text(b):
    return ', '.join(f'+{v}% {R.STAT_NAME[s]}' if s in R.STAT_NAME else R.FX_NAME[s].format(v) for s, v in b.items())


def item_kind(it):
    if it['slot'] == 'weapon':
        return it['kind']
    k = KIND_WORD.get(it['kind'], '')
    return (k + ' ' if k and it['slot'] != 'shield' else '') + R.SLOT_NAME[it['slot']].lower()


def changes(h, it):
    """What would change if the hero wore it: list of (text, colour)."""
    a, b = h.totals()[0], h.trial(it)[0]
    out = []
    for s in R.STATS:
        d = int(round(b[s])) - int(round(a[s]))
        if d:
            out.append((f'{"+" if d > 0 else "-"}{abs(d)} {R.STAT_NAME[s]}', OK if d > 0 else BAD))
    return out


def instead(h, it):
    """What the hero takes off to wear it: the reason why the same thing gives more to some than to others."""
    a = [it['slot']]
    if it['slot'] == 'weapon' and it['kind'] in ('bow', 'staff'):
        a.append('shield')
    if it['slot'] == 'shield' and h.weapon_kind in ('bow', 'staff'):
        a.append('weapon')
    a = [k for k in a if h.gear[k]]
    return 'instead of the weapon and the shield' if len(a) > 1 else f'instead of {h.gear[a[0]]["name"]}' if a else 'has none now'


def item_lines(it, h=None, price=None, worn=False):
    """Everything about an item, for a tooltip or a card."""
    L = [(it['name'], 26, 'b', DARK[it['rarity']]), (f'{R.RARITY_NAME[it["rarity"]]} {item_kind(it)}, level {it["lv"]}' if it['rarity'] != 'set' else f'Set piece, {item_kind(it)}, level {it["lv"]}', 19, 't', SOFT)]
    st = [f'{v:+d} {R.STAT_NAME[s]}'.replace('-', '-') for s, v in it['stats'].items()]
    for k in range(0, len(st), 2):
        L.append((',  '.join(st[k:k + 2]), 22, 't', INK))
    for f, v in it['fx'].items():
        L.append((cap(R.FX_NAME[f].format(v)), 21, 't', (150, 70, 10)))
    if it['set']:
        q = R.SETS[it['set']]
        n, m = h.set_count().get(it['set'], 0) if h else 0, len(q['pieces'])
        L += [None, (f'{q["name"]}: {n} of {m} worn', 21, 'b', DARK['set']), (f'Every piece: {bonus_text(q["each"])}', 19, 't', DARK['set'] if n else SOFT),
              (f'All {m} pieces: {bonus_text(q["full"])}', 19, 'b' if n >= m else 't', DARK['set'] if n >= m else SOFT)]
    if it['text']:
        L.append((it['text'], 19, 'm', SOFT))
    if h and not worn:
        L.append(None)
        if not R.can_use(h.cls, it):
            L.append((f'A {R.CLASSES[h.cls]["name"].lower()} cannot use this.', 20, 'b', BAD))
        else:
            c = changes(h, it)
            L.append((f'If {h.name} wears it:', 20, 'b', INK))
            if c:
                for k in range(0, len(c), 2):
                    good = [q for q in c[k:k + 2]]
                    L.append((',  '.join(q[0] for q in good), 20, 't', OK if all(q[1] == OK for q in good) else BAD if all(q[1] == BAD for q in good) else INK))
            else:
                L.append(('nothing changes', 20, 't', SOFT))
    if price:
        L += [None, (price, 20, 'b', INK)]
    return L


def too_dear(h, k):
    """A spell that costs more than all the spell points of this hero."""
    return round(R.SPELLS[k]['cost'] * (1 - min(50, h.fx('spcost')) / 100)) > h.maxsp


def spell_lines(k, h=None, rank=None):
    s = R.SPELLS[k]
    r = rank or (h.spells.get(k, 1) if h else 1)
    L = [(f'{s["name"]} {R.ROMAN[r]}', 26, 'b', INK), (f'{R.SCHOOL_NAME[s["school"]]} magic, circle {s["tier"]}, {s["cost"]} spell points', 19, 't', SOFT), (R.spell_text(k, r, h and h.cls), 21, 't', INK)]
    if r < R.max_rank(k) and h and k in h.spells or R.max_rank(k) == 1:
        L.append((R.rank_text(k), 18, 't', SOFT))
    if h and R.mastery(h.cls, k) > 1:
        L.append((f'{h.name} is a master of ' + ('this school' if R.CLASSES[h.cls]['school'] == s['school'] else 'summoning') + ': 20% ' + ('more power.' if 'v' not in s else 'stronger.'), 19, 't', OK))
    if h and too_dear(h, k):
        L.append((f'{h.name} has only {h.maxsp} spell points: not enough to cast it.', 19, 't', BAD))
    return L


def mend(h, k):
    """How much a healing spell restores outside a battle."""
    u = B.hero_unit(h, 0)
    s = R.SPELLS[k]
    return (s.get('flat', 0) + u.pow * R.spell_mult(k, h.spells[k], h.cls) * s.get('m', 0)) * (1 + u.wfx.get('heal', 0) / 100)


def spell_price_now(h, k):
    return int(round(R.SPELLS[k]['cost'] * (1 - min(50, h.fx('spcost')) / 100)))


def coin(s, x, y, n, size=28, c=GOLD, a='l', sh=ui.SH):
    """A coin and an amount."""
    q = ui.scaled('u/ic_coin', size * 1.15 / 56)
    w = ui.font('b', size).size(ui.money(n))[0]
    if a == 'r':
        x -= w + q.get_width() + 6
    elif a == 'm':
        x -= (w + q.get_width() + 6) / 2
    s.blit(q, (x, y - q.get_height() / 2))
    text(s, ui.money(n), x + q.get_width() + 6, y, size, 'b', c, 'lm', sh)


class Grid:
    """Boxes with things in rows and columns; the wheel moves it."""

    def __init__(self, r, cell, size, high=None):
        self.r, self.cell, self.high, self.size, self.top = pygame.Rect(r), cell, high or cell, size, 0
        self.cols, self.rows = self.r.w // cell, self.r.h // self.high

    def box(self, n):
        n -= self.top * self.cols
        if not 0 <= n < self.cols * self.rows:
            return None
        return pygame.Rect(self.r.x + n % self.cols * self.cell, self.r.y + n // self.cols * self.high, self.size, self.size)

    def at(self, pos, count):
        return next((n for n in range(self.top * self.cols, min(count, (self.top + self.rows) * self.cols)) if self.box(n).collidepoint(pos)), None)

    def wheel(self, d, count):
        self.top = max(0, min(max(0, math.ceil(count / self.cols) - self.rows), self.top + d))

    def bar(self, s, count):
        n = math.ceil(count / self.cols)
        if n > self.rows:
            h = self.r.h - 8
            x = self.r.right + 2
            pygame.draw.rect(s, (176, 146, 104), (x, self.r.y, 7, h))
            pygame.draw.rect(s, (112, 70, 40), (x, self.r.y + h * self.top / n, 7, h * self.rows / n))


def draw_item(s, r, it, hero=None, hot=False, better=False):
    ui.slot_box(s, r, ui.item_icon(it), R.RARITY_COLOR[it['rarity']] if it['rarity'] != 'common' else None, hot)
    if hero and not R.can_use(hero.cls, it):
        s.blit(ui.keep(('fade', r.w), lambda: _veil(r.w)), r)
    elif better:
        x, y = r.right - 15, r.y + 15
        pygame.draw.polygon(s, (24, 60, 20), [(x - 11, y + 7), (x + 11, y + 7), (x, y - 12)])
        pygame.draw.polygon(s, (120, 220, 90), [(x - 8, y + 5), (x + 8, y + 5), (x, y - 8)])


def _veil(w):
    q = pygame.Surface((w, w), pygame.SRCALPHA)
    q.fill((214, 188, 146, 165))
    return q


# ------------------------------------------------------------------------------------------------ name of a hero
class NameScreen(Screen):
    over, still = True, False

    def __init__(self, app, h):
        super().__init__(app)
        self.h, self.name = h, h.name
        self.buttons = [Button((640, 490, 150, 54), 'Accept', self.done, style='green'), Button((810, 490, 150, 54), 'Cancel', self.back)]

    def done(self):
        self.h.name = self.name.strip() or self.h.name
        self.app.pop()

    def back(self):
        self.app.pop()

    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.done()
            elif e.key == pygame.K_ESCAPE:
                self.back()
            elif e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif getattr(e, 'unicode', '') and e.unicode.isprintable() and len(self.name) < 12:
                self.name += e.unicode
            return
        super().handle(e)

    def draw(self, s):
        ui.dim(s, 120)
        ui.paper(s, 'p_small', 570, 300)
        text(s, 'A name for the songs', 800, 350, 32, 'b', RED, 'mm')
        r = pygame.Rect(630, 392, 340, 60)
        pygame.draw.rect(s, (250, 238, 210), r)
        pygame.draw.rect(s, (150, 104, 62), r, 3)
        q = text(s, self.name, 800, 422, 34, 'b', INK, 'mm')
        if self.age % 1 < .6:
            pygame.draw.rect(s, INK, (q.right + 3, 404, 3, 36))
        self.draw_buttons(s)


# ------------------------------------------------------------------------------------------------ the party
BUFF = 'Only useful in battle.'


class PartyScreen(Screen):
    still = True

    def __init__(self, app, n=0, tab='bag'):
        super().__init__(app)
        self.n, self.tab, self.cast, self.at, self.note = min(n, len(app.game.party) - 1), tab, None, None, ''
        self.grid = Grid((858, 104, 704, 528), 88, 82)
        self.good = {}

    h = property(lambda s: s.game.party[s.n])

    def enter(self):
        self.build()

    def build(self):
        g, h = self.game, self.h
        self.good = {it['id']: h.better(it) > .4 for it in g.bag}
        key = lambda it: (R.SLOTS.index(it['slot']), -R.RARITY.index(it['rarity']), -it['lv'])
        g.bag.sort(key=key)
        up = bool(h.free or h.picks)
        self.buttons = [Button((24, 654, 131, 54), 'Move up', self.lift, None, 'brown', pygame.K_u, self.n > 0, size=22),
                        Button((163, 654, 131, 54), 'Rename', lambda: self.app.push(NameScreen(self.app, self.h)), None, 'brown', pygame.K_n, size=22),
                        Button((24, 716, 270, 60), 'Level up!' if up else 'Level up', lambda: self.app.push(LevelScreen(self.app, self.h)), 'u/ic_plus', 'gold' if up else 'brown', pygame.K_l, up, lit=up),
                        Button((24, 784, 270, 60), 'Back to the road', self.back, None, 'tan', (pygame.K_i, pygame.K_p, pygame.K_RETURN)),
                        Button((858, 40, 122, 48), 'Bag', lambda: self.show('bag'), None, 'gold' if self.tab == 'bag' else 'tan', pygame.K_b),
                        Button((988, 40, 122, 48), 'Spells', lambda: self.show('spells'), None, 'gold' if self.tab == 'spells' else 'tan', pygame.K_s)]
        if self.tab == 'bag':
            self.buttons.append(Button((1126, 40, 190, 48), 'Wear the best', self.best, None, 'green', pygame.K_w, any(self.good.values()), size=22))
        self.spells = sorted(h.spells, key=lambda k: (R.SPELLS[k]['tier'], R.SPELLS[k]['name']))
        self.pots = [k for k in R.POTIONS if g.potions.get(k, 0) > 0]
        self.app.dirty = True

    def show(self, tab):
        self.tab, self.cast, self.note = tab, None, ''
        self.build()

    def lift(self):
        p = self.game.party
        p[self.n - 1], p[self.n] = p[self.n], p[self.n - 1]
        self.n -= 1
        self.build()

    def best(self):
        a = self.h.wear_best(self.game.bag)
        self.app.play('wear')
        self.note = f'{self.h.name} puts on: ' + ', '.join(a) + '.' if a else 'Nothing better in the bag.'
        self.build()

    def back(self):
        if self.cast:
            self.cast, self.note = None, ''
        else:
            self.app.play('click')
            self.app.pop()

    # places on the page
    def card(self, n):
        return pygame.Rect(24, 24 + n * 156, 270, 146)

    def slot(self, k):
        n = ['helm', 'armor', 'gloves', 'boots', 'amulet', 'ring', 'weapon', 'shield'].index(k)
        return pygame.Rect(338 if n < 4 else 714, 128 + n % 4 * 98, 84, 84)

    def pot(self, n):
        return pygame.Rect(858 + n % 9 * 78, 674 + n // 9 * 76, 70, 70)

    def line(self, n):
        w = 708 // (2 if len(self.spells) <= 26 else 3)
        return pygame.Rect(858 + n // 13 * w, 104 + n % 13 * 54, w - 8, 50)

    def stat_box(self, n):
        return pygame.Rect(338 + n // 4 * 240, 528 + n % 4 * 34, 220, 32)

    def find(self, pos):
        """What is under the mouse: (kind, thing)."""
        g = self.game
        for n in range(len(g.party)):
            if self.card(n).collidepoint(pos):
                return 'hero', n
        for k in R.SLOTS:
            if self.slot(k).collidepoint(pos):
                return 'slot', k
        for n in range(8):
            if self.stat_box(n).collidepoint(pos):
                return 'stat', n
        if self.tab == 'bag':
            n = self.grid.at(pos, len(g.bag))
            if n is not None:
                return 'item', n
            for n, k in enumerate(self.pots + ['arrow', 'poison']):
                if self.pot(n).collidepoint(pos):
                    return ('pot', k) if n < len(self.pots) else ('ammo', k)
        else:
            for n, k in enumerate(self.spells):
                if self.line(n).collidepoint(pos):
                    return 'spell', k
        return None

    def move(self, pos):
        self.at = self.find(pos)

    def wheel(self, d, pos):
        self.grid.wheel(d, len(self.game.bag))
        self.at = self.find(pos)

    def key(self, k, e):
        if pygame.K_1 <= k <= pygame.K_4 and k - pygame.K_1 < len(self.game.party):
            self.pick(k - pygame.K_1)
        else:
            super().key(k, e)

    def pick(self, n):
        if self.cast:
            self.heal(self.game.party[n])
            return
        self.n, self.note = n, ''
        self.app.play('click')
        self.build()

    def click(self, pos):
        q = self.find(pos)
        if not q:
            return
        g, h, (kind, k) = self.game, self.h, q
        if kind == 'hero':
            self.pick(k)
        elif kind == 'slot' and h.gear[k]:
            h.unequip(k, g.bag)
            self.app.play('wear')
            self.build()
        elif kind == 'item' and k < len(g.bag):
            it = g.bag[k]
            if not R.can_use(h.cls, it):
                self.app.play('no')
                self.note = f'A {R.CLASSES[h.cls]["name"].lower()} cannot use this.'
                return
            h.equip(it, g.bag)
            self.app.play('wear')
            self.note = ''
            self.build()
        elif kind == 'pot':
            self.drink(k)
        elif kind == 'spell':
            self.begin_cast(k)
        self.at = self.find(pos)

    def drink(self, k):
        g, h, p = self.game, self.h, R.POTIONS[k]
        t = p['kind']
        why = BUFF if t == 'buff' else 'Nobody is poisoned.' if t == 'cure' else f'{h.name} has fallen.' if not h.alive and t != 'revive' else f'{h.name} is alive.' if h.alive and t == 'revive' else \
            f'{h.name} is in perfect health.' if t == 'heal' and h.hp >= h.maxhp - .5 else f'{h.name} is full of magic.' if t == 'mana' and h.sp >= h.maxsp - .5 else ''
        if why:
            self.app.play('no')
            self.note = why
            return
        if t == 'revive':
            h.hp = h.maxhp * p['v']
        if t in ('heal', 'full'):
            h.hp = min(h.maxhp, h.hp + (p['v'] or h.maxhp))
        if t in ('mana', 'full'):
            h.sp = min(h.maxsp, h.sp + (p['v'] or h.maxsp))
        g.potions[k] -= 1
        if not g.potions[k]:
            del g.potions[k]
        self.app.play('potion')
        self.note = f'{h.name} uses a {p["name"].lower()}.'
        self.build()

    def begin_cast(self, k):
        h, s = self.h, R.SPELLS[k]
        if s['kind'] not in ('heal', 'healall'):
            self.note = 'Only while the fight lasts. Afterwards it is a matter for a magic shop, and for gold.' if s['kind'] == 'revive' else 'This spell is for battle.'
        elif not h.alive:
            self.note = f'{h.name} has fallen.'
        elif h.sp < spell_price_now(h, k):
            self.note = 'Not enough spell points.'
        elif s['kind'] == 'healall':
            self.cast = k
            self.heal(None)
            return
        else:
            self.cast, self.note = k, f'Choose who receives {s["name"]}. Right button to cancel.'
            self.app.play('click')
            return
        self.app.play('no')

    def heal(self, t):
        h, k = self.h, self.cast
        s = R.SPELLS[k]
        self.cast = None
        who = self.game.alive if t is None else [t]
        if any(not q.alive for q in who):
            self.note = f'{t.name} has fallen.'
            self.app.play('no')
            return
        for q in who:
            q.hp = min(q.maxhp, q.hp + mend(h, k))
        self.app.play('heal')
        h.sp -= spell_price_now(h, k)
        self.note = f'{h.name} casts {s["name"]}.'
        self.build()

    def vital(self, h):
        """Health and spell points at this moment."""
        return h.hp, h.sp

    def value(self, k, n):
        """What an attribute is worth at this moment. n: without blessings or curses."""
        return n

    def draw(self, s):
        from mapview import hero_card
        s.blit(ui.img('u/tex_red'), (0, 0))
        for n, q in enumerate(self.game.party):
            r = self.card(n)
            hero_card(s, r, q, n, True, n == self.n, self.vital(q))
            s.blit(ui.scaled('u/ic_shield' if n < 2 else 'u/ic_bow', .5), (r.x + 8, r.bottom - 36))
            if n == self.n or self.cast:
                ui.frame(s, 'lit4', r)
        self.draw_hero(s)
        ui.panel(s, (838, 24, 738, 852), 'parch', 'gold5', seed=1)
        self.draw_right(s)
        self.draw_buttons(s)
        if self.at and self.app.top is self:
            L = self.lines(*self.at)
            if L:
                ui.tooltip(s, self.app.mouse(), L, 400)

    def draw_hero(self, s):
        h = self.h
        hp, sp = self.vital(h)
        ui.panel(s, (318, 24, 500, 852), 'parch', 'gold5')
        text(s, h.name, 568, 58, 40, 'title', RED, 'mm', fit=440)
        text(s, f'{R.CLASSES[h.cls]["name"]}, level {h.level}.  ' + ('Front row' if self.n < 2 else 'Back row'), 568, 98, 24, 't', INK, 'mm')
        s.blit(ui.face(h.cls, 248, 270, self.n, hp <= 0), (444, 128))
        ui.frame(s, 'gold5', (444, 128, 248, 270))
        ui.bar(s, 440, 412, 256, 25, hp, h.maxhp, 'hp', size=18)
        ui.bar(s, 440, 442, 256, 25, sp, h.maxsp, 'sp', size=18)
        ui.bar(s, 440, 472, 256, 25, h.xp, R.xp_need(h.level), 'xp', size=18)
        for k in R.SLOTS:
            r, it = self.slot(k), h.gear[k]
            hot = self.at == ('slot', k)
            if it:
                draw_item(s, r, it, None, hot)
            else:
                ui.slot_box(s, r, None, None, hot)
                text(s, R.SLOT_NAME[k], r.centerx, r.centery, 20, 't', (140, 110, 78), 'mm')
        st = h.totals()[0]
        for n, k in enumerate(R.POINT):
            r = self.stat_box(n)
            if self.at == ('stat', n):
                pygame.draw.rect(s, (244, 222, 170), r)
            text(s, R.POINT_NAME[k], r.x + 6, r.centery, 23, 't', INK, 'lm')
            v = int(round(st[k])) if k != 'lock' else int(h.lock())
            q = self.value(k, v)
            t = text(s, q, r.right - 6, r.centery, 22, 'n', (40, 84, 150) if q == v else OK if q > v else BAD, 'rm')
            if q != v:
                text(s, f'({v})', t.x - 5, r.centery, 16, 'n', SOFT, 'rm')
        pygame.draw.line(s, (176, 140, 96), (338, 670), (798, 670), 2)
        y = ui.para(s, R.CLASSES[h.cls]['gift'], 344, 676, 452, 20, 't', SOFT, .98)
        for k, n in h.set_count().items():
            q = R.SETS[k]
            if y < 840:
                y = ui.para(s, f'{q["name"]} {n}/{len(q["pieces"])}: {bonus_text(R.set_bonus(k, n))}', 344, y, 452, 19, 'b', DARK['set'], .96)
        fx = {}
        for it in h.gear.values():
            for f, v in (it['fx'] if it else {}).items():
                fx[f] = max(fx.get(f, 0), v) if v == 1 else fx.get(f, 0) + v
        if fx and y < 846:
            ui.para(s, cap('; '.join(R.FX_NAME[f].format(v) for f, v in fx.items())) + '.', 344, y, 452, 19, 't', (150, 70, 10), .96)

    def draw_right(self, s):
        """The bag or the spells."""
        coin(s, 159, 870, self.game.gold, 28, a='m')
        coin(s, 1556, 64, self.game.gold, 27, INK, 'r', None)
        if self.tab == 'bag':
            self.draw_bag(s)
        else:
            self.draw_spells(s)
            text(s, 'Healing spells can also be used here: click on them.', 1207, 822, 20, 't', SOFT, 'mm')
        if self.note:
            text(s, self.note, 1207, 852, 23, 'b', RED, 'mm', fit=700)
        elif self.tab == 'bag':
            text(s, 'Click on things to wear them, take them off or drink them.', 1207, 852, 20, 't', SOFT, 'mm')

    def draw_bag(self, s):
        g, h = self.game, self.h
        if not g.bag:
            text(s, 'The bag is empty.', 1207, 330, 26, 't', SOFT, 'mm')
        for n, it in enumerate(g.bag):
            r = self.grid.box(n)
            if r:
                draw_item(s, r, it, h, self.at == ('item', n), self.good.get(it['id']))
        self.grid.bar(s, len(g.bag))
        text(s, 'Potions and arrows', 860, 640, 25, 'b', RED)
        for n, k in enumerate(self.pots + ['arrow', 'poison']):
            r = self.pot(n)
            ui.slot_box(s, r, 'i/' + k, None, self.at in (('pot', k), ('ammo', k)) and n == (self.pots + ['arrow', 'poison']).index(k), g.potions[k] if n < len(self.pots) else g.ammo.get(k, 0))

    def draw_spells(self, s):
        h = self.h
        for n, k in enumerate(self.spells):
            q, r = R.SPELLS[k], self.line(n)
            if self.at == ('spell', k) or self.cast == k:
                pygame.draw.rect(s, (246, 214, 140), r)
                pygame.draw.rect(s, (176, 130, 70), r, 2)
            s.blit(ui.scaled('i/s_' + k, 42 / 84), (r.x + 4, r.y + 4))
            text(s, f'{q["name"]} {R.ROMAN[h.spells[k]]}', r.x + 54, r.centery, 23, 'b', INK, 'lm', fit=r.w - 96)
            text(s, spell_price_now(h, k), r.right - 8, r.centery, 21, 'n', (40, 80, 160), 'rm')

    def lines(self, kind, k):
        g, h = self.game, self.h
        if kind == 'slot':
            return item_lines(h.gear[k], h, 'Click to take it off', True) if h.gear[k] else None
        if kind == 'item' and k < len(g.bag):
            return item_lines(g.bag[k], h, f'Worth {ui.money(R.sell_price(g.bag[k]))} coins')
        if kind == 'pot':
            p = R.POTIONS[k]
            return [(p['name'], 25, 'b', INK), (p['text'], 21, 't', INK)]
        if kind == 'ammo':
            return [(R.AMMO[k]['name'], 25, 'b', INK), (R.AMMO[k]['text'], 21, 't', INK), (f'At most {R.MAX_AMMO} of each.', 19, 't', SOFT)]
        if kind == 'spell':
            return spell_lines(k, h)
        if kind == 'stat':
            q = list(R.POINT)[k]
            return [(R.POINT_NAME[q], 25, 'b', INK), (R.POINT_HELP[q], 21, 't', INK)]
        return None


# ------------------------------------------------------------------------------------------------ a new level
class LevelScreen(Screen):
    still = True

    def __init__(self, app, h):
        super().__init__(app)
        self.h, self.put, self.sel, self.at = h, {s: 0 for s in R.POINT}, [], None
        self.can = sorted(h.learnable(), key=lambda k: (k in h.spells, -R.SPELLS[k]['tier'], R.SPELLS[k]['name']))
        self.top, self.hold = 0, None
        self.build()

    left = property(lambda s: s.h.free - sum(s.put.values()))

    def build(self):
        self.buttons = []
        for n, k in enumerate(R.POINT):
            y = 236 + n * 74
            self.buttons.append(Button((544, y, 46, 46), '-', lambda k=k: self.add(k, -1), None, 'tan', None, self.put[k] > 0, size=30))
            self.buttons.append(Button((650, y, 46, 46), '+', lambda k=k: self.add(k, 1), None, 'green', None, self.left > 0, size=30, lit=False))
        n, enter = self.next(), (pygame.K_RETURN, pygame.K_KP_ENTER)
        done = not self.left and (len(self.sel) >= min(self.h.picks, len(self.can)))
        if n:
            self.buttons.append(Button((764, 806, 230, 62), 'Done', self.done, None, 'tan'))
        self.buttons.append(Button((1230, 806, 330, 62), 'Next hero' if n else 'Done', lambda: self.done(n), None, 'green' if done else 'tan', enter, lit=done))
        self.app.dirty = True

    def add(self, k, d):
        self.put[k] += d
        self.build()

    def knob(self):
        """The + or - under the pointer."""
        p = self.app.mouse()
        return next((b for b in self.buttons if b.label in ('+', '-') and b.r.collidepoint(p)), None)

    def handle(self, e):
        super().handle(e)
        if e.type == pygame.MOUSEBUTTONUP:
            self.hold = None
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.knob():
            self.hold = .4

    def update(self, dt):
        super().update(dt)
        if self.hold is not None:               # while the button is kept down it goes on by itself
            self.hold -= dt
            b = self.knob()
            if self.hold <= 0 and b and b.on:
                self.hold = .06
                b.act()

    def next(self):
        """The next hero, round the party, who has points to spend or a spell to choose."""
        p = self.game.party
        i = p.index(self.h)
        return next((q for q in p[i + 1:] + p[:i] if q.free or q.picks and q.learnable()), None)

    def done(self, then=None):
        """Keeps what was chosen, if anything, and goes to another hero or back to the page below."""
        h = self.h
        was = h.maxhp, h.maxsp
        for k, n in self.put.items():
            h.pts[k] += n
            h.free -= n
        h._cache = None
        if h.alive:
            h.hp += max(0, h.maxhp - was[0])
            h.sp += max(0, h.maxsp - was[1])
        h.changed()
        for k in self.sel:
            h.spells[k] = h.spells.get(k, 0) + 1
            h.picks -= 1
        if self.sel or any(self.put.values()):
            self.app.play('levelup')
        if then:
            self.app.swap(LevelScreen(self.app, then))
        else:
            self.app.pop()

    def back(self):
        self.app.play('click')
        self.app.pop()

    def line(self, n):
        n -= self.top * 2
        return pygame.Rect(768 + n % 2 * 396, 142 + n // 2 * 62, 388, 57) if 0 <= n < 20 else None

    def find(self, pos):
        return next((k for n, k in enumerate(self.can) if self.line(n) and self.line(n).collidepoint(pos)), None)

    def move(self, pos):
        self.at = self.find(pos)

    def wheel(self, d, pos):
        self.top = max(0, min(max(0, math.ceil(len(self.can) / 2) - 10), self.top + d))
        self.at = self.find(pos)

    def click(self, pos):
        k = self.find(pos)
        if not k or not self.h.picks:
            return
        if k in self.sel:
            self.sel.remove(k)
        elif len(self.sel) < self.h.picks:
            self.sel.append(k)
        else:
            self.sel = self.sel[1:] + [k]
        self.app.play('click')
        self.build()

    def draw(self, s):
        h = self.h
        s.blit(ui.img('u/tex_red'), (0, 0))
        ui.panel(s, (24, 24, 700, 852), 'parch', 'gold9')
        ui.panel(s, (748, 24, 828, 760), 'parch', 'gold9', seed=1)
        s.blit(ui.face(h.cls, 116, 136, self.game.party.index(h)), (48, 44))
        ui.frame(s, 'gold5', (48, 44, 116, 136))
        text(s, h.name, 190, 40, 42, 'title', RED, fit=500)
        text(s, f'{R.CLASSES[h.cls]["name"]}, level {h.level}', 192, 94, 26, 't', INK)
        n = self.left
        text(s, f'{n} {"point" if n == 1 else "points"} to spend' if n else 'All points are spent.' if h.free else 'No points to spend.', 192, 132, 30, 'b', (40, 106, 38) if n else SOFT)
        st = dict(h.totals()[0], lock=int(h.lock()))
        for i, k in enumerate(R.POINT):
            y = 214 + i * 74 + 22
            if i % 2 == 0:
                pygame.draw.rect(s, (238, 216, 172), (40, y - 14, 668, 74))
            x = text(s, R.POINT_NAME[k], 54, y - 10, 28, 'b', INK).right
            text(s, R.per_level(h.cls, k), x + 14, y - 4, 21, 'b', (40, 106, 38))
            ui.para(s, R.POINT_HELP[k], 54, y + 22, 400, 17, 't', SOFT, .92)
            each = R.point(h.cls, k)
            v = int(round(st[k] + self.put[k] * each))
            text(s, v, 520, y + 23, 27, 'n', (40, 106, 38) if self.put[k] else (40, 84, 150), 'rm')
            text(s, f'+{self.put[k] * each:g}' if self.put[k] else f'by {each:g}', 620, y + 23, 23 if self.put[k] else 20, 'b' if self.put[k] else 't', OK if self.put[k] else SOFT, 'mm')
        text(s, 'More spell points come from Intelligence, stronger spells from Spell Power.', 374, 830, 19, 't', SOFT, 'mm')
        text(s, 'They can also wait for another day. Keep the button down to go faster.' if h.free > 6 else 'The points can also wait for another day.', 374, 853, 19, 't', SOFT, 'mm')
        q = h.picks - len(self.sel)
        text(s, 'Choose a new spell' if h.picks == 1 else f'Choose {h.picks} spells' if h.picks else 'Spells', 1162, 66, 38, 'title', RED, 'mm')
        if h.picks:
            text(s, 'A new one, or a higher rank of one that is already known.' if self.can else 'There is nothing to learn yet. The choice will wait.', 1162, 112, 23, 't', INK, 'mm')
        else:
            e = R.CLASSES[h.cls]['every']
            nx = next(l for l in range(h.level + 1, 99) if (l - 1) % e == 0)
            text(s, f'{h.name} will choose the next spell at level {nx}.', 1162, 112, 23, 't', INK, 'mm')
        if h.picks:
            for n, k in enumerate(self.can):
                r = self.line(n)
                if not r:
                    continue
                sp, on = R.SPELLS[k], k in self.sel
                pygame.draw.rect(s, (246, 214, 140) if on or self.at == k else (240, 220, 180), r)
                pygame.draw.rect(s, (52, 120, 44) if on else (190, 154, 104), r, 4 if on else 2)
                s.blit(ui.scaled('i/s_' + k, 47 / 84), (r.x + 5, r.y + 5))
                known = h.spells.get(k, 0)
                text(s, sp['name'] + (' ' + R.ROMAN[known + 1] if known else ''), r.x + 60, r.y + 4, 24, 'b', INK, fit=250)
                text(s, f'{R.SCHOOL_NAME[sp["school"]]}, circle {sp["tier"]}' + (', higher rank' if known else ''), r.x + 60, r.y + 31, 18, 't', (150, 70, 10) if known else SOFT)
                text(s, sp['cost'], r.right - 10, r.centery, 21, 'n', BAD if too_dear(h, k) else (40, 80, 160), 'rm')
            if len(self.can) > 20:
                text(s, 'Mouse wheel for more', 1162, 771, 18, 't', SOFT, 'mm')
        elif h.spells:
            for n, k in enumerate(sorted(h.spells, key=lambda k: R.SPELLS[k]['tier'])[:20]):
                r = pygame.Rect(768 + n % 2 * 396, 142 + n // 2 * 62, 388, 57)
                s.blit(ui.scaled('i/s_' + k, 47 / 84), (r.x + 5, r.y + 5))
                text(s, f'{R.SPELLS[k]["name"]} {R.ROMAN[h.spells[k]]}', r.x + 60, r.centery, 24, 't', INK, 'lm')
        self.draw_buttons(s)
        if self.at and self.app.top is self:
            ui.tooltip(s, self.app.mouse(), spell_lines(self.at, h, h.spells.get(self.at, 0) + 1), 380)


# ------------------------------------------------------------------------------------------------ houses on the road
class House(Screen):
    """Picture of the house in its stone frame, the party below, the business on the right."""
    still = True
    music = 'inn'
    pic, line = 'inn', ''

    def __init__(self, app, poi):
        super().__init__(app)
        self.n, self.p, self.at, self.sel, self.said = poi, app.game.poi(poi), None, None, ''
        self.hero = 0

    h = property(lambda s: s.game.party[s.hero])

    def enter(self):
        self.build()

    def build(self):
        self.buttons = [Button((452, 800, 224, 58), 'Leave', self.back, 'u/ic_door', 'tan', pygame.K_l)]
        self.more()
        self.app.dirty = True

    def more(self):
        pass

    def back(self):
        self.app.play('door')
        self.app.pop(fade=True)

    def face(self, n):
        return pygame.Rect(44 + n * 98, 742, 84, 98)

    def pick(self, n):
        self.hero = n
        self.app.play('click')
        self.build()

    def click(self, pos):
        for n in range(len(self.game.party)):
            if self.face(n).collidepoint(pos):
                self.pick(n)

    def key(self, k, e):
        if pygame.K_1 <= k <= pygame.K_4 and k - pygame.K_1 < len(self.game.party):
            self.pick(k - pygame.K_1)
        else:
            super().key(k, e)

    def pay(self, n):
        """Takes the money if there is enough."""
        if self.game.gold < n:
            self.app.play('no')
            self.said = 'You do not have enough gold.'
            self.app.dirty = True
            return False
        self.game.gold -= n
        self.app.play('coin')
        return True

    title = ''

    def draw(self, s):
        g = self.game
        s.blit(ui.img('u/tex_wood'), (0, 0))
        s.blit(ui.img('s/' + self.pic), (60, 54))
        s.blit(ui.img('u/fr_mossy'), (14, 8))
        ui.panel(s, (24, 636, 672, 240), 'wine', 'gold5')
        text(s, self.title, 360, 668, 36, 'title', GOLD, 'mm', ui.SH, fit=640)
        text(s, self.said or self.line, 360, 706, 22, 't', CREAM if not self.said else (255, 220, 130), 'mm', ui.SH, fit=640)
        for n, h in enumerate(g.party):
            r = self.face(n)
            s.blit(ui.face(h.cls, r.w, r.h, n, not h.alive), r)
            ui.frame(s, 'lit4' if n == self.hero else 'gold3', r)
            text(s, h.name, r.centerx, r.bottom + 15, 20, 'b', GOLD if n == self.hero else CREAM, 'mm', ui.SH, fit=94)
        coin(s, 564, 762, g.gold, 34, a='m')

    def fresh(self, s, what):
        """In the corner: when there will be something else for sale, so that one can save for what is there now."""
        n = self.game.next_goods()
        text(s, f'New {what} ' + (f'in {n} days' if n > 1 else 'tomorrow'), 1556, 52, 24, 'b', RED, 'rm')
        text(s, 'They change every week', 1556, 78, 20, 't', SOFT, 'rm')


class ArmsScreen(House):
    pic, line = 'arms', 'Fair steel. The price is on the tag.'

    def __init__(self, app, poi):
        super().__init__(app, poi)
        self.title = W.ARMS[self.p['r']]
        self.tab = 'buy'
        self.grid = Grid((746, 98, 812, 372), 116, 88, 124)
        self.goods = app.game.shop(poi)['items']

    def things(self):
        return self.goods + ['arrow', 'poison'] if self.tab == 'buy' else self.game.bag

    def show(self, tab):
        self.tab, self.sel, self.said, self.grid.top = tab, None, '', 0
        self.build()

    def more(self):
        g = self.game
        a = self.things()
        if self.sel is not None and self.sel not in a:
            self.sel = None
        q = self.sel
        self.good = {it['id']: self.h.better(it) > .4 for it in a if isinstance(it, dict)}
        B_ = self.buttons
        B_.append(Button((746, 38, 150, 48), 'Buy', lambda: self.show('buy'), None, 'gold' if self.tab == 'buy' else 'tan', pygame.K_b))
        B_.append(Button((904, 38, 150, 48), 'Sell', lambda: self.show('sell'), None, 'gold' if self.tab == 'sell' else 'tan', pygame.K_s))
        if self.tab == 'sell':
            n = sum(R.sell_price(it) for it in self.junk())
            B_.append(Button((1250, 38, 308, 48), f'Sell what nobody needs: {ui.money(n)}', self.clean, None, 'brown', None, n > 0, size=20))
        if q is None:
            return
        if self.tab == 'sell':
            B_.append(Button((746, 802, 250, 58), f'Sell for {ui.money(R.sell_price(q))}', self.sell, None, 'gold', (pygame.K_RETURN,)))
        elif isinstance(q, str):
            n = self.bundle(q)
            c = int(math.ceil(n * R.AMMO[q]['price']))
            B_.append(Button((746, 802, 250, 58), f'Buy {n} for {c}' if n else 'The quiver is full', lambda: self.arrows(q, n, c), None, 'gold', (pygame.K_RETURN,), n > 0 and g.gold >= c))
        else:
            on = g.gold >= q['price']
            B_.append(Button((746, 802, 190, 58), 'Buy', lambda: self.buy(False), None, 'gold', None, on))
            w = R.can_use(self.h.cls, q)
            B_.append(Button((946, 802, 260, 58), f'Buy for {self.h.name}', lambda: self.buy(True), None, 'green', (pygame.K_RETURN,), on and w))

    def bundle(self, k):
        return max(0, min(20, R.MAX_AMMO - self.game.ammo.get(k, 0)))

    def arrows(self, k, n, c):
        if self.pay(c):
            self.game.ammo[k] = self.game.ammo.get(k, 0) + n
            self.said = 'Straight ones, I promise.'
            self.build()

    def buy(self, wear):
        q = self.sel
        if self.pay(q['price']):
            self.goods.remove(q)
            self.game.bag.append(q)
            if wear:
                self.h.equip(q, self.game.bag)
            self.said = 'A fine choice.'
            self.sel = None
            self.build()

    def junk(self):
        """Common and fine things that improve nobody."""
        return [it for it in self.game.bag if it['rarity'] in ('common', 'fine') and not any(h.better(it) > .4 for h in self.game.party)]

    def sell(self):
        q = self.sel
        self.game.gold += R.sell_price(q)
        a = self.game.bag
        i = a.index(q)
        a.remove(q)
        self.sel = a[min(i, len(a) - 1)] if a else None
        self.app.play('coin')
        self.said = 'I will find somebody for it.'
        self.build()

    def clean(self):
        for it in self.junk():
            self.game.gold += R.sell_price(it)
            self.game.bag.remove(it)
        self.app.play('coin')
        self.said = 'Everything has a price. Even this.'
        self.build()

    def move(self, pos):
        n = self.grid.at(pos, len(self.things()))
        self.at = n

    def wheel(self, d, pos):
        self.grid.wheel(d, len(self.things()))
        self.move(pos)

    def click(self, pos):
        super().click(pos)
        a = self.things()
        n = self.grid.at(pos, len(a))
        if n is not None:
            self.sel, self.said = a[n], ''
            self.app.play('click')
            self.build()

    def draw(self, s):
        super().draw(s)
        g = self.game
        ui.panel(s, (724, 24, 852, 852), 'parch', 'gold5', seed=1)
        a = self.things()
        if self.tab == 'buy':
            self.fresh(s, 'goods')
        if not a:
            text(s, 'The bag is empty.', 1150, 280, 26, 't', SOFT, 'mm')
        for n, it in enumerate(a):
            r = self.grid.box(n)
            if not r:
                continue
            on = self.at == n or it is self.sel
            if isinstance(it, str):
                ui.slot_box(s, r, 'i/' + it, None, on, g.ammo.get(it, 0))
                p = f'{R.AMMO[it]["price"]:g} each'
            else:
                draw_item(s, r, it, self.h, on, self.good.get(it['id']))
                p = ui.money(it['price'] if self.tab == 'buy' else R.sell_price(it))
            if it is self.sel:
                ui.frame(s, 'lit4', r)
            ok = self.tab == 'sell' or isinstance(it, str) or it['price'] <= g.gold
            text(s, p, r.centerx, r.bottom + 15, 21, 'b', INK if ok else BAD, 'mm')
        self.grid.bar(s, len(a))
        pygame.draw.line(s, (176, 140, 96), (746, 480), (1556, 480), 2)
        q = self.sel if self.sel is not None else a[self.at] if self.at is not None and self.at < len(a) else None
        if q is None:
            ui.para(s, 'Choose something to look at it closely. A green arrow means it is better than what ' + self.h.name + ' wears now. Click on a portrait to compare with somebody else.', 760, 500, 780, 23, 't', SOFT)
        elif isinstance(q, str):
            text(s, R.AMMO[q]['name'], 760, 494, 30, 'b', INK)
            ui.para(s, f'{R.AMMO[q]["text"]}\nYou carry {g.ammo.get(q, 0)} of {R.MAX_AMMO}. Every shot uses one.', 760, 534, 700, 23)
        else:
            y = 492
            for l in item_lines(q, self.h, None, True):
                if l is None:
                    y += 6
                    continue
                if y > 775:
                    break
                y = ui.para(s, l[0], 760, y, 390, l[1], l[2], l[3], .98)
            for n, h in enumerate(g.party):
                y = 492 + n * 76
                s.blit(ui.face(h.cls, 52, 62, n, not h.alive), (1176, y))
                ui.frame(s, 'lit4' if n == self.hero else 'gold3', (1176, y, 52, 62))
                if not R.can_use(h.cls, q):
                    text(s, 'cannot use it', 1242, y + 30, 21, 't', SOFT, 'lm')
                    continue
                if q in h.gear.values():
                    continue
                x, k, put = 1242, 0, []
                for t, col in (changes(h, q) or [('nothing changes', SOFT)])[:6]:
                    w = ui.font('t', 19).size(t)[0] + 14
                    if x + w > 1562:
                        x, k = 1242, k + 1
                    put.append((t, x, k, 19, col))
                    x += w
                put.append((instead(h, q), 1242, k + 1, 17, SOFT))
                for t, x, j, size, col in put:              # with four lines, smaller letters: they have to fit beside the face
                    text(s, t, x, y + (2 + j * 21 if k < 2 else j * 18 - 1), size if k < 2 else 16, 't', col, fit=1566 - x)
        self.draw_buttons(s)


class MagicScreen(House):
    pic, line = 'magic', 'Mind the blue one. It is still thinking.'

    def __init__(self, app, poi):
        super().__init__(app, poi)
        self.title = W.MAGIC[self.p['r']]
        g = app.game
        self.pots, self.scrolls = g.potions_for_sale(self.p['r']), g.shop(poi)['spells']
        self.tab = 'heal' if any(not h.alive or h.hp < h.maxhp * .7 for h in g.party) else 'pots'

    def show(self, tab):
        self.tab, self.said = tab, ''
        self.build()

    def more(self):
        g, b = self.game, self.buttons
        for n, (k, l) in enumerate((('pots', 'Potions'), ('spells', 'Spells'), ('heal', 'Healing'))):
            b.append(Button((746 + n * 164, 38, 156, 48), l, lambda k=k: self.show(k), None, 'gold' if self.tab == k else 'tan'))
        if self.tab == 'pots':
            for n, k in enumerate(self.pots):
                p = R.POTIONS[k]['price']
                b.append(Button((1388, 104 + n * 70 + 8, 170, 50), ui.money(p), lambda k=k, p=p: self.buy(k, p), 'u/ic_coin', 'brown', None, g.gold >= p, size=23))
        elif self.tab == 'spells':
            for n, k in enumerate(self.scrolls):
                p, why = self.offer(k)
                if not why:
                    b.append(Button((1388, 104 + n * 88 + 14, 170, 54), ui.money(p), lambda k=k, p=p: self.learn(k, p), 'u/ic_coin', 'brown', None, g.gold >= p, size=23))
        else:
            for n, h in enumerate(g.party):
                y = 110 + n * 164
                if not h.alive:
                    p = R.revive_price(h)
                    b.append(Button((1166, y + 78, 392, 56), f'Resurrect: {ui.money(p)}', lambda h=h, p=p: self.revive(h, p), 'u/ic_sun', 'gold', None, g.gold >= p, size=23))
                    continue
                p, q = R.heal_price(h) if h.hp < h.maxhp - .5 else 0, R.mana_price(h) if h.sp < h.maxsp - .5 else 0
                b.append(Button((1166, y + 78, 190, 56), f'Health: {ui.money(p)}' if p else 'Healthy', lambda h=h, p=p: self.mend(h, p, 0), None, 'red', None, 0 < p <= g.gold, size=22))
                b.append(Button((1368, y + 78, 190, 56), f'Spells: {ui.money(q)}' if q else 'Rested', lambda h=h, q=q: self.mend(h, 0, q), None, 'blue', None, 0 < q <= g.gold, size=22))
            p = sum(R.heal_price(h) for h in g.alive if h.hp < h.maxhp - .5)
            q = sum(R.mana_price(h) for h in g.alive if h.sp < h.maxsp - .5)
            b.append(Button((746, 796, 398, 60), f'Heal everybody: {ui.money(p)}', lambda: self.all(p, 0), None, 'red', None, 0 < p <= g.gold, size=23))
            b.append(Button((1160, 796, 398, 60), f'All spell points: {ui.money(q)}', lambda: self.all(0, q), None, 'blue', None, 0 < q <= g.gold, size=23))

    def buy(self, k, p):
        if self.pay(p):
            self.game.potions[k] = self.game.potions.get(k, 0) + 1
            self.said = 'Do not shake it.'
            self.build()

    def offer(self, k):
        """Price for the chosen hero and why it is not possible, if it is not."""
        h, s = self.h, R.SPELLS[k]
        r = h.spells.get(k, 0)
        need = R.TIER_LEVEL[s['tier']] + (r * 3 if r else 0)
        if r >= R.max_rank(k):
            return 0, 'Nothing more to learn'
        if h.level < need:
            return 0, f'Needs level {need}'
        return R.spell_price(k, r + 1), ''

    def learn(self, k, p):
        if self.pay(p):
            h = self.h
            h.spells[k] = h.spells.get(k, 0) + 1
            self.app.play('learn')
            self.said = f'{h.name} learns {R.SPELLS[k]["name"]} {R.ROMAN[h.spells[k]]}.'
            self.build()

    def mend(self, h, p, q):
        if self.pay(p + q):
            if p:
                h.hp = float(h.maxhp)
            if q:
                h.sp = float(h.maxsp)
            self.app.play('heal')
            self.build()

    def all(self, p, q):
        if self.pay(p + q):
            for h in self.game.alive:
                if p:
                    h.hp = float(h.maxhp)
                if q:
                    h.sp = float(h.maxsp)
            self.app.play('heal')
            self.build()

    def revive(self, h, p):
        if self.pay(p):
            h.hp = float(h.maxhp)
            self.game.count['raised'] += 1
            self.app.play('revive')
            self.said = f'{h.name} opens {"their"} eyes.'
            self.build()

    def move(self, pos):
        self.at = None
        if self.tab == 'spells' and 740 < pos[0] < 1380:
            n = (pos[1] - 104) // 88
            if 0 <= n < len(self.scrolls):
                self.at = self.scrolls[n]

    def draw(self, s):
        super().draw(s)
        g = self.game
        ui.panel(s, (724, 24, 852, 852), 'parch', 'gold5', seed=1)
        if self.tab == 'pots':
            for n, k in enumerate(self.pots):
                p, y = R.POTIONS[k], 104 + n * 70
                if n % 2 == 0:
                    pygame.draw.rect(s, (240, 220, 180), (740, y, 824, 68))
                ui.slot_box(s, (752, y + 5, 58, 58), 'i/' + k)
                text(s, p['name'], 826, y + 6, 26, 'b', INK)
                text(s, p['text'], 826, y + 36, 20, 't', SOFT)
                c = g.potions.get(k, 0)
                if c:
                    text(s, f'You have {c}', 1372, y + 34, 21, 't', (40, 84, 150), 'rm')
        elif self.tab == 'spells':
            self.fresh(s, 'spells')
            for n, k in enumerate(self.scrolls):
                q, y = R.SPELLS[k], 104 + n * 88
                if n % 2 == 0:
                    pygame.draw.rect(s, (240, 220, 180), (740, y, 824, 86))
                ui.slot_box(s, (752, y + 8, 70, 70), 'i/s_' + k, R.RARITY_COLOR['legendary'] if q['rare'] else None, self.at == k)
                r = self.h.spells.get(k, 0)
                text(s, q['name'] + (f' {R.ROMAN[r + 1]}' if 0 < r < R.max_rank(k) else ''), 838, y + 5, 26, 'b', DARK['legendary'] if q['rare'] else INK)
                text(s, f'{R.SCHOOL_NAME[q["school"]]}, circle {q["tier"]}' + (', only sold in shops' if q['rare'] else '') + (f'. {self.h.name} knows rank {R.ROMAN[r]}' if r else ''), 838, y + 34, 19, 't', SOFT)
                text(s, R.spell_text(k, min(R.max_rank(k), r + 1), self.h.cls), 838, y + 56, 20, 't', INK, fit=530)
                w = self.offer(k)[1]
                if w:
                    text(s, w, 1556, y + 42, 20, 'b', SOFT, 'rm')
            text(s, f'Prices for {self.h.name}. Click on a portrait to ask for somebody else.', 1150, 838, 21, 't', SOFT, 'mm')
        else:
            for n, h in enumerate(g.party):
                y = 110 + n * 164
                pygame.draw.rect(s, (240, 220, 180), (740, y - 6, 824, 154))
                s.blit(ui.face(h.cls, 112, 134, n, not h.alive), (754, y + 4))
                ui.frame(s, 'gold5', (754, y + 4, 112, 134))
                text(s, h.name, 890, y, 32, 'b', RED if h.alive else SOFT)
                text(s, f'{R.CLASSES[h.cls]["name"]}, level {h.level}', 890, y + 40, 21, 't', INK)
                if h.alive:
                    ui.bar(s, 1166, y + 6, 392, 27, h.hp, h.maxhp, 'hp', size=20)
                    ui.bar(s, 1166, y + 39, 392, 27, h.sp, h.maxsp, 'sp', size=20)
                else:
                    text(s, 'Fallen. We can call them back.', 1166, y + 34, 25, 't', INK, 'lm', fit=392)
        self.draw_buttons(s)
        if self.at and self.app.top is self:
            ui.tooltip(s, self.app.mouse(), spell_lines(self.at, self.h, min(R.max_rank(self.at), self.h.spells.get(self.at, 0) + 1)), 380)


class InnScreen(House):
    pic, line = 'inn', 'Wipe your boots.'

    def __init__(self, app, poi):
        super().__init__(app, poi)
        self.title = W.INNS[self.p['r']]
        app.game.inn = [self.p['i'], self.p['j']]

    price = property(lambda s: R.inn_price(W.REGIONS[s.p['r']]['lv'][0]))

    def more(self):
        self.buttons.append(Button((1010, 742, 280, 70), f'Sleep: {self.price} coins', self.sleep, 'u/ic_bed', 'gold', (pygame.K_RETURN, pygame.K_s), self.game.gold >= self.price, size=26))

    def sleep(self):
        g = self.game
        if g.gold < self.price:
            return
        p = self.price
        g.sleep(p)
        g.save('auto')
        self.app.play('sleep')
        self.said = 'You wake up rested. ' + g.when() + '.'
        self.app.fade = 1.6
        self.build()

    def draw(self, s):
        super().draw(s)
        g = self.game
        ui.panel(s, (724, 24, 852, 852), 'parch', 'gold5', seed=1)
        text(s, 'The common room', 1150, 74, 40, 'title', RED, 'mm')
        y = ui.para(s, W.INN_TEXT[self.p['r']], 780, 114, 740, 27, 't', INK, 1.1, 'm')
        for n, h in enumerate(g.party):
            y = 220 + n * 118
            pygame.draw.rect(s, (240, 220, 180), (770, y, 760, 108))
            s.blit(ui.face(h.cls, 78, 92, n, not h.alive), (784, y + 8))
            ui.frame(s, 'gold3', (784, y + 8, 78, 92))
            text(s, h.name, 886, y + 12, 30, 'b', RED if h.alive else SOFT)
            text(s, f'{R.CLASSES[h.cls]["name"]}, level {h.level}', 886, y + 52, 22, 't', INK)
            if h.alive:
                ui.bar(s, 1160, y + 20, 350, 27, h.hp, h.maxhp, 'hp', size=20)
                ui.bar(s, 1160, y + 58, 350, 27, h.sp, h.maxsp, 'sp', size=20)
            else:
                text(s, 'Fallen. Only magic can help.', 1335, y + 54, 23, 't', SOFT, 'mm')
        text(s, 'A bed is safe: eight hours, all health and all spell points.', 1150, 716, 22, 't', SOFT, 'mm')
        text(s, 'If the whole party falls, you will wake up here.', 1150, 836, 21, 't', SOFT, 'mm')
        self.draw_buttons(s)
