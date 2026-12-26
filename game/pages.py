"""Every page that is not the map, the battle or the party: title, new game, encounters, loot, chests, doors, menus and the end."""
import math
import random
import time

import pygame

import realm as W
import rules as R
import ui
import world as X
from party import ArmsScreen, InnScreen, LevelScreen, MagicScreen, NameScreen, PartyScreen, DARK, coin, draw_item, item_lines   # noqa: F401
from ui import CREAM, GOLD, INK, RED, SOFT, Button, Screen, text

OKAY = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)
STRONG = (222, 230, 178), (140, 162, 84)       # behind the spells that a class is best at: inside and border


# ------------------------------------------------------------------------------------------------ going from one place to another
def load_game(app, slot):
    """Goes back to a saved game. Returns False if there is none."""
    from mapview import MapScreen
    try:
        g = X.Game.load(slot)
    except (OSError, ValueError, KeyError):
        app.play('no')
        app.note('There is no saved game yet.' if slot == 'quick' else 'This game cannot be opened.')
        return False
    app.game = g
    app.reset(MapScreen(app))
    if g.pending:                           # saved in the middle of a surprise: they are still there
        app.push(EncounterScreen(app, None, g.pending))
    app.play('door')
    return True


def to_title(app):
    app.game = None
    app.reset(TitleScreen(app))


def fight(app, foe, group, quick=False, ambush=0, scene=None):
    """Saves, fights and shows how it ended. The encounter page is on top when this is called."""
    from fight import BattleScreen, scene_of
    g = app.game
    if not ambush:                          # a camp was saved before going to sleep: trying again must not give the rest for free
        g.save('auto')
    b = g.battle(group, quick, ambush, foe)
    if quick:
        before = [(h, h.hp, h.sp) for h in g.party]
        pots, ammo = dict(g.potions), dict(g.ammo)
        b.run()
        used = dict(turns=sum(u.turns for u in b.units), before=before, pots={k: v - g.potions.get(k, 0) for k, v in pots.items() if v > g.potions.get(k, 0)}, ammo=sum(ammo.values()) - sum(g.ammo.values()))
        after(app, foe, group, b, used, ambush)
    else:
        app.swap(BattleScreen(app, b, scene or scene_of(g), lambda q: after(app, foe, group, q, None, ambush)), True)


def after(app, foe, group, b, used=None, camp=0):
    g = app.game
    if not b.won:
        app.swap(DefeatScreen(app, foe, camp, used is not None), True)
        return
    boss = foe and foe.get('boss')
    L = g.reward(group, foe, camp)
    if foe:
        g.clear(foe)
    if boss and W.DUNGEONS[g.where].get('rune'):
        g.runes.append(g.where)
        L['rune'] = g.where
    app.play('victory')
    if boss and W.DUNGEONS[g.where].get('final'):
        g.done = True
        app.swap(EndingScreen(app), True)
        return
    app.swap(VictoryScreen(app, L, foe, group, used), not used)


# ------------------------------------------------------------------------------------------------ the title
class TitleScreen(Screen):
    music = 'title'
    nosave = 'There is nothing to save here.'

    def __init__(self, app):
        super().__init__(app)
        a = X.slots()
        rows = ([('Continue', lambda: load_game(app, a[0][0]), 'gold')] if a else []) + [('New game', lambda: app.push(CreateScreen(app), True), 'gold' if not a else 'red')]
        if a:
            rows.append(('Load game', lambda: app.push(SlotsScreen(app, False)), 'red'))
        rows += [('Options', lambda: app.push(OptionsScreen(app)), 'red'), ('How to play', lambda: app.push(HelpScreen(app)), 'red'), ('Quit', app.quit, 'red')]
        self.buttons = [Button((130, 306 + n * 74, 300, 60), l, f, None, c, OKAY if n == 0 else None, size=28) for n, (l, f, c) in enumerate(rows)]
        self.sparks = [[random.uniform(0, 1600), random.uniform(0, 900), random.uniform(.4, 1.2), random.uniform(0, 6)] for _i in range(46)]

    def update(self, dt):
        super().update(dt)
        for p in self.sparks:
            p[0] += (34 + 30 * math.sin(self.age * .7 + p[3])) * p[2] * dt
            p[1] -= 52 * p[2] * dt
            if p[1] < -10 or p[0] > 1620:
                p[0], p[1] = random.uniform(-60, 1500), 910

    def draw(self, s):
        s.blit(ui.img('s/title'), (0, 0))
        q = .5 + .5 * math.sin(self.age * 2.2)
        ui.add(s, 'u/fx_glow', (60 + 30 * q, 34 + 16 * q, 8), 860, 268, 2.6)
        for x, y, k, a in self.sparks:
            b = .55 + .45 * math.sin(self.age * 5 + a)
            ui.add(s, 'u/fx_glow', (255 * b, 150 * b, 50 * b), x, y, .1 if k < .8 else .2)
        text(s, 'Karthmoor', 334, 128, 100, 'title', (255, 226, 150), 'mm', out=(96, 22, 14, 5))
        text(s, 'The Last Flame', 280, 226, 44, 'b', (255, 240, 206), 'mm', out=(96, 22, 14, 3))
        self.draw_buttons(s)


# ------------------------------------------------------------------------------------------------ four companions
NAMES = dict(knight=['Roland', 'Edric', 'Gwenda'], paladin=['Aldric', 'Seren', 'Hugh'], barbarian=['Brenna', 'Torvald', 'Ragna'], ranger=['Lyra', 'Corin', 'Wren'], rogue=['Shade', 'Pip', 'Nyra'], mage=['Merek', 'Isolde', 'Quill'],
             cleric=['Elia', 'Osric', 'Mabel'], necro=['Vesper', 'Mortimer', 'Sable'])


EVERY = {1: 'a new spell every level', 2: 'a new spell every second level', 3: 'a new spell every third level'}


def first_spell(k):
    return ' and '.join(R.SPELLS[q]['name'] for q in R.Hero(k).spells)


class CreateScreen(Screen):
    still = True
    music = 'title'
    nosave = 'The adventure has not begun yet.'

    def __init__(self, app):
        super().__init__(app)
        self.party, self.at, self.k = [], None, 'cleric'        # at: under the mouse; k: the one described below
        for c in ('knight', 'rogue', 'mage', 'cleric'):
            self.add(c)

    def add(self, c):
        used = [h.name for h in self.party]
        self.party.append(R.Hero(c, next((n for n in NAMES[c] if n not in used), NAMES[c][0])))

    def enter(self):
        self.build()

    def build(self):
        self.buttons = []
        for n, _h in enumerate(self.party):
            y = 104 + n * 148
            if n:
                self.buttons.append(Button((1436, y + 4, 118, 38), 'Move up', lambda n=n: self.lift(n), None, 'tan', size=19))
            self.buttons.append(Button((1436, y + 47, 118, 38), 'Rename', lambda n=n: self.app.push(NameScreen(self.app, self.party[n])), None, 'tan', size=19))
            self.buttons.append(Button((1436, y + 90, 118, 38), 'Dismiss', lambda n=n: self.drop(n), None, 'brown', size=19))
        self.buttons += [Button((1072, 712, 154, 56), 'By chance', self.chance, None, 'brown', size=22), Button((1236, 712, 154, 56), 'Spells', lambda: self.app.push(SpellsScreen(self.app, self.k)), None, 'brown', pygame.K_s, size=22),
                         Button((1400, 712, 154, 56), 'Back', self.back, None, 'tan', size=22),
                         Button((1072, 780, 482, 76), 'Begin the adventure' + (f' (+{R.CHEAT} levels)' if self.app.options['cheat'] else ''), self.begin, None, 'gold', OKAY, len(self.party) == 4, size=30, lit=len(self.party) == 4)]
        self.app.dirty = True

    def lift(self, n):
        p = self.party
        p[n - 1], p[n] = p[n], p[n - 1]
        self.build()

    def drop(self, n):
        self.party.pop(n)
        self.build()

    def chance(self):
        self.party = []
        for c in random.sample(['knight', 'paladin', 'barbarian', 'rogue'], 2) + random.sample(['mage', 'necro', 'cleric', 'ranger'], 2):
            self.add(c)
        self.build()

    def back(self):
        self.app.pop(fade=True)

    def begin(self):
        g = X.Game(self.party)
        g.begin()
        self.app.game = g
        self.app.push(StoryScreen(self.app), True)

    def card(self, n):
        return pygame.Rect(48 + n % 4 * 242, 104 + n // 4 * 286, 226, 270)

    def move(self, pos):
        self.at = next((k for n, k in enumerate(R.CLASSES) if self.card(n).collidepoint(pos)), None)
        self.k = self.at or self.k

    def click(self, pos):
        self.move(pos)
        if self.at:
            if len(self.party) < 4:
                self.app.play('click')
                self.add(self.at)
                self.build()
            else:
                self.app.play('no')
                self.app.note('The party is full: dismiss somebody first.')

    def draw(self, s):
        s.blit(ui.img('u/tex_red'), (0, 0))
        ui.panel(s, (24, 24, 1006, 852), 'parch', 'gold9')
        ui.panel(s, (1054, 24, 522, 852), 'parch', 'gold9', seed=1)
        text(s, 'Choose four companions', 527, 64, 42, 'title', RED, 'mm')
        text(s, 'Your party', 1315, 64, 42, 'title', RED, 'mm')
        for n, (k, c) in enumerate(R.CLASSES.items()):
            r = self.card(n)
            s.blit(ui.face(k, r.w, r.h - 44, n), r)
            pygame.draw.rect(s, (112, 58, 40) if self.at != k else (168, 84, 44), (r.x, r.bottom - 44, r.w, 44))
            text(s, c['name'], r.centerx, r.bottom - 22, 28, 'b', CREAM if self.at != k else GOLD, 'mm', ui.SH)
            ui.frame(s, 'lit4' if self.at == k else 'gold5', r)
        k = self.k
        c = R.CLASSES[k]
        text(s, c['name'], 52, 668, 32, 'b', RED)
        text(s, c['text'], 52 + ui.font('b', 32).size(c['name'])[0] + 16, 676, 24, 'm', SOFT)
        y = ui.para(s, c['gift'], 52, 702, 950, 24, 'b', INK, 1.0)
        arm = ('robes only', 'up to leather', 'any armor')[c['armor']] + (' and shields' if c['shield'] else '')
        text(s, f'Weapons: {", ".join(c["weapons"])}. Armor: {arm}. Magic: {first_spell(k)}, {R.Hero(k).maxsp} spell points, {EVERY[c["every"]]}.', 52, y - 3, 22, 't', INK, fit=950)
        for n, q in enumerate(R.POINT):         # what they have at the beginning, and what every level gives them
            x = 108 + n * 119.7
            if n % 2 == 0:
                pygame.draw.rect(s, (238, 216, 172), (x - 60, 765, 120, 72))
            text(s, R.POINT_NAME[q], x, 777, 19, 'b', INK, 'mm', fit=116)
            text(s, c['lock'][0] if q == 'lock' else c['base'][q], x, 801, 26, 'n', (40, 84, 150), 'mm')
            text(s, R.per_level(k, q), x, 825, 18, 'b', (40, 106, 38), 'mm', fit=116)
        text(s, 'The first two stand in front, the other two behind: swords in front, bows and magic behind.', 527, 854, 20, 't', SOFT, 'mm')
        for n in range(4):
            y = 104 + n * 148
            r = pygame.Rect(1076, y, 112, 132)
            if n < len(self.party):
                h = self.party[n]
                s.blit(ui.face(h.cls, r.w, r.h, n), r)
                ui.frame(s, 'gold5', r)
                text(s, h.name, 1204, y + 14, 34, 'b', RED, fit=222)
                text(s, R.CLASSES[h.cls]['name'], 1204, y + 56, 24, 't', INK)
                text(s, 'Front row' if n < 2 else 'Back row', 1204, y + 88, 21, 't', SOFT)
            else:
                pygame.draw.rect(s, (206, 178, 132), r)
                ui.frame(s, 'gold3', r)
                text(s, '?', r.centerx, r.centery, 60, 'title', (150, 118, 80), 'mm')
                text(s, 'Choose somebody', 1204, y + 66, 24, 't', SOFT, 'lm')
        self.draw_buttons(s)


class SpellsScreen(Screen):
    """Every spell of the game, in the order in which they can be learned, as one class sees them: a help to choose the heroes."""
    still = True

    def __init__(self, app, k):
        super().__init__(app)
        self.k, self.at = k, None
        self.buttons = [Button((660, 812, 280, 50), 'Back', self.back, None, 'tan', OKAY)]

    def face(self, n):
        return pygame.Rect(806 + n * 94, 42, 66, 72)

    def back(self):
        self.app.play('click')
        self.app.pop()

    def move(self, pos):
        self.at = next((k for n, k in enumerate(R.CLASSES) if self.face(n).inflate(20, 40).collidepoint(pos)), None)

    def click(self, pos):
        self.move(pos)
        if self.at:
            self.app.play('click')
            self.k = self.at

    def key(self, k, e):
        if k in (pygame.K_LEFT, pygame.K_RIGHT):
            a = list(R.CLASSES)
            self.k = a[(a.index(self.k) + (1 if k == pygame.K_RIGHT else -1)) % len(a)]
        elif k == pygame.K_ESCAPE:
            self.back()

    def draw(self, s):
        c, h = R.CLASSES[self.k], R.Hero(self.k)
        name = c['name'].lower()
        s.blit(ui.img('u/tex_red'), (0, 0))
        ui.panel(s, (24, 24, 1552, 852), 'parch', 'gold9')
        text(s, 'Spells', 56, 64, 46, 'title', RED, 'lm')
        ui.para(s, f'{c["name"]}: {first_spell(self.k)} and {h.maxsp} spell points at the beginning, {EVERY[c["every"]]}. {R.SCHOOL_NAME[c["school"]]} spells{" and every summoned creature" if self.k == "necro" else ""} have 20% more power.', 58, 96, 700, 22, 't', INK, 1.0)
        for n, (k, q) in enumerate(R.CLASSES.items()):
            r = self.face(n)
            s.blit(ui.face(k, r.w, r.h, n), r)
            ui.frame(s, 'lit8' if k == self.k else 'lit4' if k == self.at else 'gold3', r)
            text(s, q['name'], r.centerx, 134, 18, 'b', RED if k == self.k else INK, 'mm')
        for t in R.TIER_LEVEL:
            x, y = 42 + (t - 1) * 218, 182
            text(s, f'Learned from level {R.TIER_LEVEL[t]}', x + 105, 167, 21, 'b', RED, 'mm', fit=212)
            for k, q in R.SPELLS.items():
                if q['tier'] == t:
                    y = self.cell(s, k, q, x, y, R.mastery(self.k, k) > 1, k in h.spells)
        y = 837
        pygame.draw.rect(s, STRONG[0], (52, y - 11, 22, 22))
        pygame.draw.rect(s, STRONG[1], (52, y - 11, 22, 22), 2)
        text(s, f'20% more for a {name}', 82, y, 20, 't', INK, 'lm')
        ui.frame(s, 'lit4', (340, y - 9, 18, 18))
        text(s, 'already known at level 1', 370, y, 20, 't', INK, 'lm')
        r = text(s, 'Like this:', 972, y, 20, 'b', DARK['legendary'], 'lm')
        r = text(s, 'only sold in magic shops.', r.right + 7, y, 20, 't', INK, 'lm')
        text(s, 'Any hero can learn any spell.', r.right + 14, y, 20, 'b', INK, 'lm')
        self.draw_buttons(s)

    def cell(self, s, k, q, x, y, strong, known):
        """One spell. Returns the y for the next one."""
        lh, t = ui.font('t', 17).get_linesize() * .92, R.spell_text(k, 1, self.k)
        r = pygame.Rect(x, y, 210, 42 + int(lh * len(ui.wrap(t, 't', 17, 200))))
        if strong:
            pygame.draw.rect(s, STRONG[0], r)
            pygame.draw.rect(s, STRONG[1], r, 2)
        if known:
            ui.frame(s, 'lit4', r.inflate(-6, -6))
        s.blit(ui.scaled('i/s_' + k, 34 / 84), (x + 5, y + 5))
        text(s, q['name'], x + 45, y + 2, 20, 'b', DARK['legendary'] if q['rare'] else INK, fit=160)
        text(s, f'{q["cost"]} spell points', x + 45, y + 22, 17, 't', (40, 80, 160))
        ui.para(s, t, x + 6, y + 39, 200, 17, 't', INK, .92)
        return r.bottom + 4


class StoryScreen(Screen):
    music = 'title'
    nosave = 'The adventure has not begun yet.'

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [Button((650, 786, 300, 64), 'Take the road', self.go, None, 'gold', OKAY, size=28)]

    def go(self):
        from mapview import MapScreen
        L = self.game.give_levels(R.CHEAT) if self.app.options['cheat'] else None
        self.game.save('auto')
        self.app.play('door')
        self.app.reset(MapScreen(self.app))
        self.app.push(GiftScreen(self.app, L) if L else HelpScreen(self.app))

    def click(self, pos):
        self.age = 99

    def draw(self, s):
        s.blit(ui.img('s/title'), (0, 0))
        ui.dim(s, 70)
        ui.paper(s, 'p_big', 310, 110)
        y = 168
        for n, l in enumerate(W.STORY):
            a = max(0, min(1, (self.age - .4 - n * 1.3) * 1.2))
            if a > 0:
                c = tuple(int(INK[i] + (236 - INK[i]) * (1 - a)) if i == 0 else int(INK[i] + ((214, 170)[i - 1] - INK[i]) * (1 - a)) for i in range(3))
                y = ui.para(s, l, 390, y, 820, 33, 't', c, 1.12, 'm') + 22
        self.draw_buttons(s)


# ------------------------------------------------------------------------------------------------ parchment with a picture
class Popup(Screen):
    """Wide parchment over the map: a framed picture on the left, words and buttons on the right."""
    over, still = True, True
    R_ = pygame.Rect(210, 150, 1180, 560)
    PIC = pygame.Rect(256, 200, 500, 434)
    X0, W0 = 806, 540

    def back(self):
        self.app.play('click')
        self.app.pop()

    def row(self, items, y=None):
        """Buttons side by side at the foot of the page."""
        y = y or 622
        n = len(items)
        w = min(260, (self.W0 - 12 * (n - 1)) // n)
        x = self.X0 + (self.W0 - w * n - 12 * (n - 1)) // 2
        self.buttons = [Button((x + k * (w + 12), y, w, 58), l, f, None, c, key, on, size=24 if n < 3 else 22) for k, (l, f, c, key, on) in enumerate(items)]

    def picture(self, s):
        pass

    def draw(self, s):
        ui.dim(s, 90)
        ui.paper(s, 'p_wide', self.R_.x, self.R_.y)
        clip = s.get_clip()
        s.set_clip(self.PIC)
        self.picture(s)
        s.set_clip(clip)
        ui.frame(s, 'gold9', self.PIC)
        self.words(s)
        self.draw_buttons(s)

    def words(self, s):
        pass


def place_picture(s, name, r):
    """Painted picture of a place, cut to the frame."""
    q = ui.img('s/' + name)
    k = max(r.w / q.get_width(), r.h / q.get_height())
    q = ui.keep(('pic', name, r.w, r.h), lambda: pygame.transform.smoothscale(q, (round(q.get_width() * k), round(q.get_height() * k))))
    s.blit(q, (r.centerx - q.get_width() / 2, r.centery - q.get_height() / 2))


def foes_picture(scene, group, w, h):
    """The land with the enemies standing on it."""
    def make():
        c = pygame.Surface((w, h)).convert()
        q = pygame.transform.smoothscale(ui.img('s/' + scene), (1120, 630))
        c.blit(q, (-330, -(630 - h) + 40))
        meta = ui.sprites('sprites.json')
        put, wall = [], []
        for row, y, k0 in ((0, h - 26, .64), (1, h - 92, .52)):
            a = [k for k, _l in group if R.ENEMIES[k]['row'] == row]
            if not a:
                continue
            ms = [(meta[R.ENEMIES[k]['art']], R.ENEMIES[k]['art'], R.ENEMIES[k].get('scale', 1.0)) for k in a]
            ws = [m['w'] * sc * .84 for m, _a, sc in ms]
            k = min(k0, (w - 30) / sum(ws), *[(h - 40) * (1 if row == 0 else .72) / (m['h'] * sc) for m, _a, sc in ms])
            gap = (w - sum(ws) * k) / (len(a) + 1)
            x = 0
            for (m, art, sc), ww in zip(ms, ws):
                x += gap + ww * k / 2
                q, X = k * sc, x
                if row and wall:            # those behind look for a gap
                    def hidden(z):
                        r = pygame.Rect(z - m['ax'] * q, y - m['ay'] * q, m['w'] * q, m['h'] * q)
                        return sum(o.w * o.h for o in (r.clip(z_) for z_ in wall)) + abs(z - x) * 6
                    X = min(range(int(ww * k * .5), int(w - ww * k * .5) + 1, 6), key=hidden, default=x)
                wall.append(pygame.Rect(X - m['ax'] * q, y - m['ay'] * q, m['w'] * q, m['h'] * q))
                put.append((row, X, y, m, art, q))
                x += ww * k / 2
        for _row, x, y, m, art, q in sorted(put, key=lambda p: -p[0]):
            f = ui.scaled('e/' + art, round(q, 3))
            sh = ui.fitted('u/fx_shadow', max(20, int(f.get_width() * .8)), max(8, int(f.get_width() * .2)))
            c.blit(sh, (x - sh.get_width() / 2 + 8, y - sh.get_height() * .55))
            c.blit(f, (x - m['ax'] * q, y - m['ay'] * q))
        return c
    return ui.keep(('foes', scene, tuple(k for k, _l in group), w, h), make)


SPOILS = [(.25, 'poor'), (.8, 'fair'), (1.4, 'good'), (2.0, 'rich'), (9, 'a treasure')]


class EncounterScreen(Popup):
    """Who they are and how many. Of those who stand on the map, also how dangerous, and leaving them alone costs nothing. Those who come by themselves, on the road
    or to a camp, leave no choice and tell nothing: knowing at once whether they are too strong would only be a reason to load the game and look again."""

    def __init__(self, app, foe, group=None, ambush=0, place=None):
        super().__init__(app)
        from fight import scene_of
        self.foe, self.group, self.ambush, self.place = foe, [tuple(e) for e in (group or foe['g'])], ambush, place
        self.scene = W.lair(place)['scene'] if place else scene_of(app.game)
        g = app.game
        self.free, self.one = foe is not None and not foe.get('woken'), len(self.group) == 1
        if not self.free:
            self.nosave = 'It is already upon you!' if self.one else 'They are already upon you!'
            if not ambush:
                g.save('auto')
        self.blind = foe is None
        self.risk, self.quick = g.looks(self.group), g.looks(self.group, True)
        a = [('Attack', self.fight, 'red', OKAY + (pygame.K_a,), True)]
        if not ambush:                      # who finds a camp never changes: a quick fight would tell in a moment whether that night is a good one
            a.append(('Quick fight', self.fast, 'brown', (pygame.K_q,), True))
        if self.free:
            a.append(('Cancel', self.back, 'tan', (pygame.K_c,), True))
        self.row(a)
        app.play('growl' if not self.free else 'click')

    def fight(self):
        fight(self.app, self.foe, self.group, False, self.ambush, self.scene)

    def fast(self):
        fight(self.app, self.foe, self.group, True, self.ambush)

    def back(self):
        if self.free:
            super().back()
        else:
            self.app.play('no')
            self.app.note(self.nosave)

    def picture(self, s):
        s.blit(foes_picture(self.scene, self.group, self.PIC.w, self.PIC.h), self.PIC)

    def words(self, s):
        from mapview import ODDS, ODDS_COLOR, PLURAL, QUICK_ODDS, count_foes, group_name
        g, x, one = self.game, self.X0, self.one
        boss = next((k for k, _l in self.group if R.ENEMIES[k]['boss']), None)
        if boss:
            t, line = R.ENEMIES[boss]['name'], R.ENEMIES[boss].get('line', 'The master of this place turns to look at you.')
        elif self.place:
            t, line = W.lair(self.place)['name'], 'Somebody is waiting inside.'
        elif self.foe and not self.free:
            t, line = ('The guardian wakes up!', 'It was waiting for somebody to touch the chest.') if one else ('The guardians wake up!', 'They were waiting for somebody to touch the chest.')
        elif not self.free:
            t, line = 'You are attacked!', f'{"It comes" if one else "They come"} out of nowhere. There is no time to run.' if not self.ambush else f'Something has found your fire. {"It strikes" if one else "They strike"} first.'
        else:
            t, line = group_name(self.foe), f'{"It has" if one else "They have"} not seen you yet.'
        text(s, t, x + self.W0 / 2, 212, 40, 'title', RED, 'mm', fit=self.W0)
        y = ui.para(s, line, x, 242, self.W0, 23, 't', SOFT, 1.0, 'm') + 10
        n = len(self.group)
        text(s, f'{n} {"enemy" if n == 1 else "enemies"}', x + self.W0 / 2, y + 12, 25, 'b', INK, 'mm')
        y += 32
        for m, c in count_foes(self.group):
            ls = sorted({l for k, l in self.group if R.ENEMIES[k]['name'] == m})
            k = next(k for k, _l in self.group if R.ENEMIES[k]['name'] == m)
            e = R.ENEMIES[k]
            s.blit(ui.foe_face(e['art'], 38, 42), (x + 24, y))
            ui.frame(s, 'gold3', (x + 24, y, 38, 42))
            text(s, m if e['boss'] else f'{c} {m if c == 1 else PLURAL.get(m, m + "s")}', x + 78, y + 21, 25, 'b', INK, 'lm', fit=300)
            if not self.blind:
                text(s, f'level {ls[0]}' + (f' to {ls[-1]}' if len(ls) > 1 else ''), x + self.W0 - 20, y + 21, 22, 't', SOFT, 'rm')
            y += 49
        y = 536
        pygame.draw.line(s, (176, 140, 96), (x, y), (x + self.W0, y), 2)
        if self.blind:
            text(s, f'Nobody can tell how strong {"it is" if one else "they are"}.', x + self.W0 / 2, y + 40, 25, 't', INK, 'mm')
            return
        text(s, f'{"It looks" if one else "They look"} {ODDS[self.risk]}', x + 10, y + 26, 28, 'b', ODDS_COLOR[self.risk], 'lm')
        text(s, f'Quick fight: {QUICK_ODDS[self.quick]}', x + 10, y + 58, 21, 't', ODDS_COLOR[self.quick], 'lm')
        q = R.spoils(self.group)
        text(s, 'Spoils: ' + ('a treasure' if boss else next(w for a, w in SPOILS if q < a)), x + self.W0 - 10, y + 26, 24, 'b', INK, 'rm')       # a master always leaves two good things, whatever his level
        text(s, f'{ui.money(sum(R.enemy_xp(k, l) for k, l in self.group))} experience', x + self.W0 - 10, y + 58, 21, 't', SOFT, 'rm')


class HouseScreen(Popup):
    """A keep, a tower, a nest: nobody knows who is inside until the door is open."""

    def __init__(self, app, n):
        super().__init__(app)
        self.p = app.game.poi(n)
        w = app.game.places['world']
        self.c = w.house[(self.p['i'], self.p['j'])]
        self.f = app.game.guard(self.c)
        self.row([('Go inside', self.inside, 'red', OKAY, True), ('Leave', self.back, 'tan', None, True)] if not self.c['open'] else [('Leave', self.back, 'tan', OKAY, True)])

    def inside(self):
        if self.f:
            self.app.swap(EncounterScreen(self.app, self.f, place=self.p))
        else:
            self.app.swap(ChestScreen(self.app, self.c))

    def picture(self, s):
        place_picture(s, 'p_' + W.lair(self.p).get('pic', self.p['k']), self.PIC)

    def words(self, s):
        name, line = W.lair(self.p)['name'], W.lair(self.p)['text']
        x = self.X0
        text(s, name, x + self.W0 / 2, 230, 42, 'title', RED, 'mm', fit=self.W0)
        y = ui.para(s, line if self.f else 'It is quiet now.' if self.c['open'] else 'Nobody is left to guard it.', x, 290, self.W0, 28, 't', INK, 1.1, 'm') + 16
        if self.c['open']:
            t = 'There is nothing left here but dust.'
        elif self.f:
            t = 'People say that there is a great treasure inside. They also say that nobody has come back with it.'
        else:
            t = 'The treasure is still there.'
        ui.para(s, t, x, y, self.W0, 25, 't', SOFT, 1.1, 'm')


class GateScreen(Popup):
    def __init__(self, app, k):
        super().__init__(app)
        self.k, self.d = k, W.DUNGEONS[k]
        g = app.game
        self.shut = bool(self.d.get('final')) and len(g.runes) < len(W.RUNES)
        self.clear = self.d['boss'] in g.slain
        self.row([('Go in', self.enter_, 'red', OKAY, not self.shut), ('Leave', self.back, 'tan', None, True)])

    def enter_(self):
        self.game.enter(self.k)
        self.game.save('auto')
        self.app.play('door')
        self.app.pop(fade=True)

    def picture(self, s):
        place_picture(s, 'p_' + self.k, self.PIC)

    def words(self, s):
        d, x, g = self.d, self.X0, self.game
        text(s, d['name'], x + self.W0 / 2, 230, 42, 'title', RED, 'mm', fit=self.W0)
        y = ui.para(s, d['text'], x, 280, self.W0, 28, 't', INK, 1.1, 'm') + 18
        lv = [l for f in g.inside(self.k).foes if f['on'] for _k, l in f['g']]
        if lv:
            text(s, f'Enemies of level {min(lv)} to {max(lv)}' if min(lv) < max(lv) else f'Enemies of level {lv[0]}', x + self.W0 / 2, y + 10, 25, 'b', INK, 'mm')
            y += 44
        if self.shut:
            ui.para(s, f'Seven locks, seven runes. You carry {len(g.runes)}.', x, y, self.W0, 26, 'b', RED, 1.05, 'm')
        elif self.clear:
            ui.para(s, 'Its master is dead, but somebody still walks down there.' if lv else 'Its master is dead. Only echoes are left.', x, y, self.W0, 25, 't', SOFT, 1.05, 'm')
        elif d.get('rune'):
            ui.para(s, 'One of the seven runes is down there.', x, y, self.W0, 25, 't', (30, 90, 140), 1.05, 'm')
        if d.get('final') or d.get('rune'):
            for n, k in enumerate(W.RUNES):
                q = ui.scaled('u/ic_rune', .8)
                X_ = x + self.W0 / 2 + (n - 3) * 58
                if k in g.runes:
                    ui.add(s, 'u/fx_glow', (30, 50, 60), X_, 560, .5)
                    s.blit(q, (X_ - q.get_width() / 2, 560 - q.get_height() / 2))
                else:
                    pygame.draw.circle(s, (196, 166, 122), (X_, 560), 17)
                    pygame.draw.circle(s, (150, 114, 76), (X_, 560), 17, 2)


class CampScreen(Popup):
    def __init__(self, app):
        super().__init__(app)
        self.row([('Make camp', self.go, 'red', OKAY, True), ('Not now', self.back, 'tan', None, True)])

    def go(self):
        g = self.game
        g.save('auto')
        found = g.camp()
        self.app.play('sleep')
        if found:
            self.app.swap(EncounterScreen(self.app, None, found, 1))
        else:
            self.app.pop(fade=True)
            self.app.fade = 1.6
            self.app.note('Nobody came. You rested well. ' + g.when() + '.')

    def picture(self, s):
        from fight import scene_of
        n = round(4 * (self.game.dark() if self.game.map.outside else 1))
        q = ui.keep(('camp', scene_of(self.game), n), lambda: self.night(scene_of(self.game), n / 4))
        s.blit(q, self.PIC)

    def night(self, scene, dark):
        """dark: 0 by day, 1 at midnight or under the ground."""
        r = self.PIC
        c = pygame.Surface(r.size).convert()
        c.blit(pygame.transform.smoothscale(ui.img('s/' + scene), (1040, 585)), (-270, -130))
        c.fill(tuple(int(a + (b - a) * dark) for a, b in ((226, 120), (222, 128), (224, 190))), special_flags=pygame.BLEND_RGB_MULT)
        t = ui.img('m/tent')
        t = pygame.transform.smoothscale(t, (int(t.get_width() * 2.1), int(t.get_height() * 2.1)))
        c.blit(t, (40, r.h - t.get_height() - 60))
        ui.add(c, 'u/fx_glow', (190, 120, 46), 350, r.h - 90, 4.2)
        for n in range(7):
            ui.add(c, 'u/fx_flame', (255, 150, 50), 350 + (n - 3) * 9, r.h - 96 - (3 - abs(n - 3)) * 9, 1.2)
        for h, x in zip(self.game.alive, (250, 420, 470, 205)):
            q = ui.scaled('h/f_' + h.cls, 1.15, x > 340)
            c.blit(q, (x - q.get_width() / 2, r.h - 30 - q.get_height() - (18 if x in (470, 205) else 0)))
        return c

    def words(self, s):
        x, g = self.X0, self.game
        out, late = g.map.outside, g.dark() > .4
        text(s, 'Make camp?', x + self.W0 / 2, 230, 42, 'title', RED, 'mm')
        y = ui.para(s, f'Sleeping {"under the sky" if out else "on the bare stones"} costs nothing. {"A quiet night" if out and late else "Eight quiet hours"} {"gives" if out and late else "give"} back 60% of all health and spell points.', x, 284, self.W0, 26, 't', INK, 1.1, 'm') + 14
        y = ui.para(s, f'But the {"fire" if late or not out else "smoke"} can be seen from far away. The chance of an attack is {R.NIGHT_RISK:.0%}, by enemies {g.bold():g} times stronger than the ones {"on the road" if out else "that walk down here"}, and they strike first.', x, y, self.W0, 26, 't', INK, 1.1, 'm') + 14
        ui.para(s, 'Inns cost money, and there everybody wakes up.', x, y, self.W0, 23, 't', SOFT, 1.1, 'm')


# ------------------------------------------------------------------------------------------------ loot
def loot_list(L):
    out = [('item', it) for it in L['items']] + [('pot', k, v) for k, v in L['potions'].items()] + [('ammo', k, v) for k, v in L['ammo'].items() if v]
    return out


class LootMixin:
    """Two columns of things with their names; the pointer tells more."""
    LX, LY, LW, LN, LH = 0, 0, 440, 4, 62

    def cell(self, n):
        return pygame.Rect(self.LX + n // self.LN * (self.LW + 12), self.LY + n % self.LN * self.LH, self.LW, self.LH - 6)

    def draw_loot(self, s):
        for n, q in enumerate(self.loot):
            r = self.cell(n)
            if self.at == n:
                pygame.draw.rect(s, (246, 214, 140), r)
            b = pygame.Rect(r.x + 2, r.y + 2, r.h - 4, r.h - 4)
            if q[0] == 'item' and r.h < 50:         # many things: one line each
                draw_item(s, b, q[1], None)
                x = text(s, f'{R.RARITY_NAME[q[1]["rarity"]]}, level {q[1]["lv"]}', r.right - 6, r.centery, 18, 't', SOFT, 'rm').x
                text(s, q[1]['name'], r.x + 64, r.centery, 22, 'b', DARK[q[1]['rarity']], 'lm', fit=x - r.x - 76)
            elif q[0] == 'item':
                draw_item(s, b, q[1], None)
                text(s, q[1]['name'], r.x + 64, r.y + 6, 23, 'b', DARK[q[1]['rarity']], fit=r.w - 70)
                text(s, f'{R.RARITY_NAME[q[1]["rarity"]]}, level {q[1]["lv"]}', r.x + 64, r.y + 31, 18, 't', SOFT)
            else:
                ui.slot_box(s, b, 'i/' + q[1])
                m = R.POTIONS[q[1]]['name'] if q[0] == 'pot' else R.AMMO[q[1]]['name']
                text(s, (f'{q[2]} ' if q[2] > 1 or q[0] == 'ammo' else '') + m, r.x + 64, r.centery, 23, 'b', INK, 'lm', fit=r.w - 70)

    def move(self, pos):
        self.at = next((n for n in range(len(self.loot)) if self.cell(n).collidepoint(pos)), None)

    def loot_tip(self, s):
        if self.at is None or self.at >= len(self.loot) or self.app.top is not self:
            return
        q = self.loot[self.at]
        if q[0] == 'item':
            h = max(self.game.party, key=lambda h: (h.better(q[1]) > .4, R.suits(h.cls, q[1]['slot'], q[1]['kind']), h.gain(q[1])))     # who has most use for it: not just the first one who can put it on
            ui.tooltip(s, self.app.mouse(), item_lines(q[1], h), 400)
        elif q[0] == 'pot':
            ui.tooltip(s, self.app.mouse(), [(R.POTIONS[q[1]]['name'], 25, 'b', INK), (R.POTIONS[q[1]]['text'], 21, 't', INK)])


class VictoryScreen(LootMixin, Screen):
    over = True

    def __init__(self, app, L, foe, group, used=None):
        super().__init__(app)
        self.L, self.foe, self.group, self.used, self.at = L, foe, group, used, None
        self.loot = loot_list(L)[:8]
        self.LX, self.LY = 366, 430
        self.R_ = pygame.Rect(310, 90, 980, 640)
        n = any(h.free or h.picks for h in app.game.party)
        self.ups = [u for u in L['ups'] if u[2]]
        self.buttons = [Button((640 if not n else 500, 742, 320, 64), 'Continue', self.go, None, 'tan' if n else 'gold', OKAY, size=27)]
        if n:
            self.buttons.append(Button((840, 742, 320, 64), 'Level up!', self.level, 'u/ic_plus', 'gold', pygame.K_l, size=27, lit=True))
        if self.ups:
            app.play('levelup')

    def go(self):
        f, g = self.foe, self.game
        self.app.pop()
        if f and f.get('c') is not None and not f.get('boss'):
            c = g.place.chests[f['c']]
            if not c['open']:
                self.app.push(ChestScreen(self.app, c))

    back = go

    def level(self):
        h = next(h for h in self.game.party if h.free or h.picks)
        self.app.push(LevelScreen(self.app, h))

    def enter(self):
        if not any(h.free or h.picks for h in self.game.party):
            self.buttons = [Button((640, 742, 320, 64), 'Continue', self.go, None, 'gold', OKAY, size=27)]
        self.app.dirty = True

    def draw(self, s):
        g, L = self.game, self.L
        ui.dim(s, 90)
        ui.paper(s, 'p_big', self.R_.x, self.R_.y)
        text(s, 'Victory' if not L.get('rune') else 'The master has fallen', 800, 142, 52, 'title', RED, 'mm')
        k = min(1, self.age / .9)
        coin(s, 560, 200, L['gold'] * k, 34, INK, 'm', None)
        text(s, f'{ui.money(L["xp"] * k)} experience', 800, 200, 30, 'b', INK, 'lm')
        for n, h in enumerate(g.party):
            x = 362 + n * 224
            s.blit(ui.face(h.cls, 74, 88, n, not h.alive), (x, 232))
            ui.frame(s, 'gold3', (x, 232, 74, 88))
            text(s, h.name, x + 84, 228, 25, 'b', INK if h.alive else SOFT, fit=126)
            if h.alive:
                ui.bar(s, x + 84, 258, 124, 17, h.hp, h.maxhp, 'hp', size=13)
                ui.bar(s, x + 84, 279, 124, 17, h.sp, h.maxsp, 'sp', size=13)
                ui.bar(s, x + 84, 300, 124, 17, h.xp, R.xp_need(h.level), 'xp', label='experience', size=12)
            else:
                text(s, 'Fallen', x + 146, 288, 24, 'b', (176, 40, 24), 'mm')
            u = next((u for u in self.ups if u[0] is h), None)
            if u:
                q = .5 + .5 * math.sin(self.age * 5)
                text(s, f'Level {h.level}!', x + 104, 340, 27, 'b', (200, 90 + 40 * q, 10), 'mm')
        y = 372
        pygame.draw.line(s, (176, 140, 96), (362, y), (1240, y), 2)
        if L.get('rune'):
            ui.add(s, 'u/fx_glow', (40, 60, 70), 420, y + 30, .7)
            q = ui.scaled('u/ic_rune', .8)
            s.blit(q, (420 - q.get_width() / 2, y + 30 - q.get_height() / 2))
            n = len(g.runes)
            text(s, f'A rune of the Dragonmaw. You have {n} of {len(W.RUNES)}.' if n < len(W.RUNES) else 'The seventh rune. The Dragonmaw can be opened.', 460, y + 30, 26, 'b', (30, 90, 140), 'lm')
        elif self.used:
            u = self.used
            d = [f'{sum(u["pots"].values())} potions' if sum(u['pots'].values()) != 1 else '1 potion'] if u['pots'] else []
            if u['ammo'] > 0:
                d.append(f'{u["ammo"]} arrow{"s" * (u["ammo"] != 1)}')
            text(s, 'A short and ugly fight.' + (' Used: ' + ' and '.join(d) + '.' if d else ''), 800, y + 30, 24, 't', SOFT, 'mm')
        else:
            text(s, 'What they leave behind' if self.loot else 'They carried nothing else.', 800, y + 30, 25, 't', SOFT, 'mm')
        self.draw_loot(s)
        self.draw_buttons(s)
        self.loot_tip(s)


class GiftScreen(VictoryScreen):
    """The cheat of the options: before the first step everybody goes up several levels, as at the end of a fight."""

    def __init__(self, app, L):
        super().__init__(app, L, None, None)

    def go(self):
        self.app.pop()
        self.app.push(HelpScreen(self.app))

    back = go

    def draw(self, s):
        ui.dim(s, 90)
        ui.paper(s, 'p_big', self.R_.x, self.R_.y)
        text(s, 'A head start', 800, 146, 52, 'title', RED, 'mm')
        text(s, f'The cheat is on: everybody begins {R.CHEAT} levels stronger.', 800, 206, 27, 't', INK, 'mm')
        q = .5 + .5 * math.sin(self.age * 5)
        for n, h in enumerate(self.game.party):
            x = 392 + n * 214
            s.blit(ui.face(h.cls, 168, 198, n), (x, 256))
            ui.frame(s, 'gold5', (x, 256, 168, 198))
            text(s, h.name, x + 84, 484, 30, 'b', RED, 'mm', fit=190)
            text(s, f'Level {h.level}!', x + 84, 520, 29, 'b', (200, 90 + 40 * q, 10), 'mm')
            ui.bar(s, x, 546, 168, 20, h.hp, h.maxhp, 'hp', size=14)
            ui.bar(s, x, 570, 168, 20, h.sp, h.maxsp, 'sp', size=14)
        wait = any(h.free or h.picks for h in self.game.party)
        text(s, 'Points and spells are waiting for them.' if wait else 'They are ready for the road.', 800, 640, 26, 't', SOFT, 'mm')
        self.draw_buttons(s)


class ChestScreen(LootMixin, Popup):
    """A locked chest: somebody tries, and if it goes wrong it explodes."""
    still = False

    def __init__(self, app, c):
        super().__init__(app)
        self.c, self.done, self.at, self.loot, self.boom = c, None, None, [], 0.0
        self.who, self.p = app.game.picker(c)
        self.keepers = app.game.keepers(c)
        self.row([(f'Open it', self.open, 'gold', OKAY, True), ('Leave it', self.back, 'tan', None, True)])

    def open(self):
        g = self.game
        if self.keepers:                    # first those who come out; then, if they are beaten, the lock
            self.app.swap(EncounterScreen(self.app, self.keepers))
            return
        g.save('auto')
        ok, L, hurt, h = g.unlock(self.c)
        if not g.alive:
            self.nosave = DefeatScreen.nosave
        self.done, self.L, self.hurt, self.who = ok, L, hurt, h
        self.loot = loot_list(L)
        self.LN = max(4, len(self.loot))        # a single column, as tight as it needs to be
        self.LX, self.LY, self.LW, self.LH = self.X0 + 10, 354, 520, 252 // self.LN if self.LN > 4 else 62
        self.app.play('chest' if ok else 'explosion')
        self.boom = 0 if ok else 1.0
        self.age = 0
        self.row([('Continue', self.back, 'gold', OKAY, True)])

    def back(self):
        if self.game.alive:
            super().back()
        else:
            self.app.swap(DefeatScreen(self.app, None, chest=True), True)

    def risk(self):
        """Who could die if it explodes, in words."""
        n = R.trap_damage(self.c)
        L = [h.name for h in self.game.alive if h.hp <= n]
        return ('everybody will be hurt' if not L else 'it can kill the whole party' if len(L) == len(self.game.alive) else 'it can kill ' + (', '.join(L[:-1]) + ' and ' if L[1:] else '') + L[-1])

    def update(self, dt):
        super().update(dt)
        self.boom = max(0, self.boom - dt * 1.2)

    def picture(self, s):
        from fight import scene_of
        r = self.PIC
        q = ui.keep(('chestbg', scene_of(self.game)), lambda: pygame.transform.smoothscale(ui.img('s/' + scene_of(self.game)), (1120, 630)))
        s.blit(q, (r.x - 300, r.y - 160))
        c = ui.scaled('m/chestpo' if self.done is not None else 'm/chestp', (.92 if self.c['big'] else .8) if self.done is None else .74)
        x, y = r.centerx + (math.sin(self.age * 70) * 12 * self.boom), r.bottom - 34
        sh = ui.fitted('u/fx_shadow', 340, 80)
        s.blit(sh, (r.centerx - 160, y - 56))
        s.blit(c, (x - c.get_width() / 2, y - c.get_height()))
        if self.done:
            k = min(1, self.age * 2)
            ui.add(s, 'u/fx_glow', (150 * k, 116 * k, 40 * k), r.centerx, y - 190, 3.4)
            for n in range(9):
                a = self.age * 40 + n * 47
                ui.add(s, 'u/fx_star', (255, 220, 130), r.centerx + math.sin(n * 2.4 + self.age) * 110, y - 160 - a % 200, .4)
        if self.boom:
            k = self.boom
            for n in range(9):
                a = n * 2.4
                d = (1 - k) * 260
                ui.add(s, 'u/fx_flame', (255 * k, 130 * k, 40 * k), r.centerx + math.cos(a) * d, y - 150 + math.sin(a) * d * .8, 2.4)
            ui.add(s, 'u/fx_glow', (255 * k, 170 * k, 70 * k), r.centerx, y - 150, 6)

    def words(self, s):
        x, g = self.X0, self.game
        if self.done is None:
            text(s, 'A treasure hoard' if self.c['big'] else 'A locked chest', x + self.W0 / 2, 226, 42, 'title', RED, 'mm')
            e = R.lock_ease(self.c)
            y = ui.para(s, f'{"A simple" if e >= 6 else "A good" if e > -6 else "A hard"} lock ({e:+d}%). Something behind it clicks.', x, 270, self.W0, 26, 't', INK, 1.1, 'm') + 16
            s.blit(ui.face(self.who.cls, 100, 118, g.party.index(self.who)), (x + 70, y))
            ui.frame(s, 'gold5', (x + 70, y, 100, 118))
            text(s, self.who.name, x + 194, y + 4, 32, 'b', INK)
            text(s, f'has the best hands: Open locks {int(self.who.lock())}.', x + 194, y + 42, 23, 't', INK, fit=self.W0 - 200)
            c = (40, 106, 38) if self.p >= 70 else (170, 100, 20) if self.p >= 45 else (176, 40, 24)
            text(s, f'{self.p}% to open it', x + 194, y + 74, 30, 'b', c)
            if self.keepers:
                ls = [l for _k, l in self.keepers['g']]
                t = f'It is well above your level. Its {"guardian" if len(ls) == 1 else "guardians"}, of level {max(ls)}, will come out as soon as you touch it. The lock can only be tried if you beat {"it" if len(ls) == 1 else "them"}.'
            else:
                t = f'If it fails, it explodes: only half of the gold is left, and {self.risk()}. It can only be tried once, and loading the game does not change its luck.'
            ui.para(s, t, x, y + 142, self.W0, 23, 't', SOFT, 1.08, 'm')
            return
        text(s, 'It opens!' if self.done else 'The trap explodes!', x + self.W0 / 2, 226, 42, 'title', RED if not self.done else (40, 106, 38), 'mm')
        if not self.done:
            ui.para(s, '   '.join(f'{h.name} -{n}' if h.alive else f'{h.name} falls' for h, n in self.hurt), x, 258, self.W0, 23, 'b', (176, 40, 24), 1.0, 'm')
        else:
            text(s, f'{self.who.name} smiles, for once.', x + self.W0 / 2, 272, 24, 't', SOFT, 'mm')
        coin(s, x + self.W0 / 2, 322, self.L['gold'], 34, INK, 'm', None)
        self.draw_loot(s)
        if not self.loot:
            text(s, 'There was nothing else inside.' if self.done else 'Everything else is ashes.', x + self.W0 / 2, 400, 25, 't', SOFT, 'mm')

    def draw(self, s):
        super().draw(s)
        self.loot_tip(s)


# ------------------------------------------------------------------------------------------------ defeat and the end
class DefeatScreen(Screen):
    music = 'defeat'
    nosave = 'It is too late to save.'

    def __init__(self, app, foe, camp=0, quick=False, chest=False):
        super().__init__(app)
        self.advice = ('The game was saved just before you touched the chest. Its luck does not change: come back later with better hands.' if chest else
                       'The game was saved just before you made camp. The same enemies will come again: an inn may be a better choice.' if camp else
                       'The game was saved just before this fight. Another quick fight would end in the same way: play it yourself' + (', or try another enemy.' if foe else '.') if quick else
                       'The game was saved just before this fight. Luck changes with every try' + (', but another enemy may be a better choice.' if foe else '.'))
        g = app.game
        B_ = lambda n, l, f, c, k: Button((590, 372 + n * 78, 420, 64), l, f, None, c, k, size=27)
        self.buttons = [B_(0, 'Try again', self.again, 'gold', OKAY), B_(1, 'Load a game', lambda: app.push(SlotsScreen(app, False)), 'red', None), B_(2, 'Wake up where the road begins' if g.homeless else 'Wake up at the last inn', self.wake, 'brown', None), B_(3, 'Main menu', lambda: to_title(app), 'tan', None)]
        g.count['lost'] += 1

    def again(self):
        load_game(self.app, 'auto')

    def wake(self):
        from mapview import MapScreen
        lost, where = self.game.wipe(), 'where the road begins' if self.game.homeless else 'at the inn'
        self.game.save('auto')
        self.app.reset(MapScreen(self.app))
        self.app.note(f'You wake up {where}. {ui.money(lost)} coins are gone.')

    def draw(self, s):
        from fight import scene_of
        s.blit(ui.keep(('gray', scene_of(self.game)), lambda: pygame.transform.grayscale(ui.img('s/' + scene_of(self.game)))), (0, 0))
        ui.dim(s, 110, (60, 14, 10))
        ui.paper(s, 'p_big', 310, 130)
        text(s, 'The party has fallen', 800, 204, 56, 'title', RED, 'mm')
        ui.para(s, 'Four shapes on the ground, and nobody left to tell the story.', 430, 250, 740, 28, 't', INK, 1.0, 'm')
        ui.para(s, self.advice, 430, 300, 740, 23, 't', SOFT, 1.0, 'm')
        self.draw_buttons(s)
        text(s, 'You wake up healed, but with half the gold and without the experience of this level.', 800, 712, 22, 't', SOFT, 'mm')


class EndingScreen(Screen):
    music = 'ending'
    nosave = 'The story is over.'

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [Button((650, 812, 300, 60), 'The end', self.go, None, 'gold', OKAY, size=28)]
        self.game.save('auto')

    def go(self):
        to_title(self.app)

    def draw(self, s):
        g = self.game
        s.blit(ui.img('s/snow'), (0, 0))
        ui.dim(s, 40, (60, 60, 90))
        for n in range(90):
            x = (n * 173 + self.age * (14 + n % 7 * 5) + math.sin(self.age + n) * 20) % 1640 - 20
            y = (n * 97 + self.age * (40 + n % 5 * 14)) % 940 - 20
            ui.add(s, 'u/fx_glow', (220, 226, 240), x, y, .1 if n % 3 else .2)
        ui.paper(s, 'p_big', 310, 60)
        y = 112
        for n, l in enumerate(W.ENDING):
            if self.age > .6 + n * 2.6:
                y = ui.para(s, l, 382, y, 836, 29, 't', INK, 1.08, 'm') + 16
        if self.age > .6 + len(W.ENDING) * 2.6:
            for n, h in enumerate(g.party):
                x = 510 + n * 150
                s.blit(ui.face(h.cls, 96, 114, n, not h.alive), (x, 478))
                ui.frame(s, 'gold5', (x, 478, 96, 114))
                text(s, h.name, x + 48, 612, 25, 'b', RED, 'mm')
                text(s, f'level {h.level}', x + 48, 636, 20, 't', SOFT, 'mm')
            c = g.count
            text(s, f'{g.day} day{"s" * (g.day != 1)}, {c["won"]} fights won, {c["chests"]} chests opened, {ui.money(g.gold)} coins.', 800, 668, 24, 't', INK, 'mm')
        self.draw_buttons(s)


# ------------------------------------------------------------------------------------------------ menus
class Sheet(Screen):
    """Parchment in the middle of whatever is below."""
    over, still = True, True

    def back(self):
        self.app.play('click')
        self.app.pop()


class MenuScreen(Sheet):
    def __init__(self, app, fighting=False):
        super().__init__(app)
        self.fighting = fighting
        rows = [('Continue', self.back, 'gold')]
        if not fighting:
            rows.append(('Save game', lambda: app.push(SlotsScreen(app, True)), 'red'))
        rows += [('Load game', lambda: app.push(SlotsScreen(app, False)), 'red'), ('Options', lambda: app.push(OptionsScreen(app)), 'red'), ('How to play', lambda: app.push(HelpScreen(app)), 'red'), ('Main menu', lambda: to_title(app), 'tan'), ('Quit the game', app.quit, 'tan')]
        self.r = pygame.Rect(450, 450 - (len(rows) * 70 + 150) // 2, 700, len(rows) * 70 + 150)
        self.buttons = [Button((610, self.r.y + 96 + n * 70, 380, 58), l, f, None, c, OKAY if n == 0 else None, size=26) for n, (l, f, c) in enumerate(rows)]

    def draw(self, s):
        ui.dim(s, 110)
        ui.panel(s, self.r, 'parch', 'gold9')
        text(s, 'There is no way out of a fight' if self.fighting else 'Karthmoor', 800, self.r.y + 52, 40 if not self.fighting else 34, 'title', RED, 'mm')
        self.draw_buttons(s)


SLOT_NAMES = dict(quick='Quick save (F5)', auto='Autosave', rescue='Rescued')


class SlotsScreen(Sheet):
    def __init__(self, app, save):
        super().__init__(app)
        self.save, self.at, self.sure = save, None, None
        self.build()

    def build(self):
        a = dict(X.slots())
        names = ([k for k in ('auto', 'quick', 'rescue') if k in a] if not self.save else []) + [f'slot{n}' for n in range(1, 9)]
        self.rows = [(n, a.get(n)) for n in names if self.save or n in a][:9]
        self.buttons = [Button((660, 806, 280, 56), 'Back', self.back, None, 'tan', OKAY)]
        self.app.dirty = True

    def line(self, n):
        return pygame.Rect(236, 116 + n * 76, 1128, 68)

    def move(self, pos):
        self.at = next((n for n in range(len(self.rows)) if self.line(n).collidepoint(pos)), None)

    def click(self, pos):
        self.move(pos)
        if self.at is None:
            return
        slot, head = self.rows[self.at]
        if not self.save:
            load_game(self.app, slot)
            return
        if head and self.sure != self.at:
            self.sure = self.at
            self.app.play('click')
            return
        self.game.save(slot)
        self.app.play('save')
        self.app.note('Game saved.')
        self.sure = None
        self.build()

    def draw(self, s):
        ui.dim(s, 120)
        ui.panel(s, (200, 30, 1200, 846), 'parch', 'gold9')
        text(s, 'Save game' if self.save else 'Load game', 800, 74, 42, 'title', RED, 'mm')
        if not self.rows:
            text(s, 'There are no saved games.', 800, 400, 28, 't', SOFT, 'mm')
        for n, (slot, h) in enumerate(self.rows):
            r = self.line(n)
            pygame.draw.rect(s, (246, 214, 140) if self.at == n else (238, 216, 172), r)
            pygame.draw.rect(s, (176, 130, 70), r, 2)
            text(s, SLOT_NAMES.get(slot, 'Slot ' + slot[-1]), r.x + 16, r.centery, 25, 'b', RED, 'lm')
            if not h:
                text(s, 'empty', r.x + 220, r.centery, 24, 't', SOFT, 'lm')
                continue
            for k, (c, name, lv) in enumerate(h['party']):
                x = r.x + 216 + k * 62
                s.blit(ui.face(c, 50, 58, k), (x, r.y + 5))
                text(s, lv, x + 48, r.bottom - 4, 17, 'n', CREAM, 'rb', out=(50, 26, 18, 2))
            if self.sure == n:
                text(s, 'Click again to replace it', r.x + 480, r.centery, 26, 'b', (176, 40, 24), 'lm')
                continue
            text(s, h['place'], r.x + 480, r.y + 20, 24, 'b', INK, 'lm', fit=340)
            text(s, f'{h["day"]}. {h["runes"]} rune{"s" * (h["runes"] != 1)}', r.x + 480, r.y + 48, 20, 't', SOFT, 'lm', fit=340)
            coin(s, r.right - 180, r.centery, h['gold'], 22, INK, 'r', None)
            text(s, time.strftime('%d %b, %H:%M', time.localtime(h['time'])), r.right - 16, r.centery, 20, 't', SOFT, 'rm')
        self.draw_buttons(s)


class OptionsScreen(Sheet):
    Y0 = 236

    def enter(self):
        self.build()

    def build(self):
        o = self.app.options
        self.buttons = []
        for n, k in enumerate(('music', 'sound')):
            y = self.Y0 + n * 82
            self.buttons.append(Button((770, y, 52, 50), '-', lambda k=k: self.vol(k, -.1), None, 'tan', None, o[k] > .01, size=30))
            self.buttons.append(Button((1090, y, 52, 50), '+', lambda k=k: self.vol(k, .1), None, 'tan', None, o[k] < .99, size=30))
        for n, l in enumerate(('Normal', 'Fast', 'Very fast')):
            self.buttons.append(Button((770 + n * 126, self.Y0 + 164, 120, 50), l, lambda n=n: self.put('speed', n), None, 'gold' if o['speed'] == n else 'tan', size=21))
        for n, (l, v) in enumerate((('Full screen', True), ('Window', False))):
            self.buttons.append(Button((770 + n * 189, self.Y0 + 246, 183, 50), l, lambda v=v: self.screen(v), None, 'gold' if o['full'] == v else 'tan', size=21))
        self.buttons.append(Button((770, self.Y0 + 328, 372, 50), 'Cheat: on' if o['cheat'] else 'Cheat: off', lambda: self.app.push(CheatScreen(self.app)), None, 'gold' if o['cheat'] else 'tan', size=21))
        self.buttons.append(Button((660, self.Y0 + 426, 280, 60), 'Back', self.back, None, 'gold', OKAY, size=26))
        self.app.dirty = True

    def vol(self, k, d):
        self.put(k, round(max(0, min(1, self.app.options[k] + d)), 2))

    def put(self, k, v):
        self.app.options[k] = v
        self.app.save_options()
        self.build()

    def screen(self, v):
        if self.app.options['full'] != v:
            self.app.toggle_full()
        self.build()

    def draw(self, s):
        o = self.app.options
        ui.dim(s, 110)
        ui.panel(s, (400, 120, 800, 642), 'parch', 'gold9')
        text(s, 'Options', 800, 174, 44, 'title', RED, 'mm')
        for n, l in enumerate(('Music', 'Sounds', 'Battle speed', 'Screen', 'New games')):
            text(s, l, 460, self.Y0 + 25 + n * 82, 30, 'b', INK, 'lm')
        for n, k in enumerate(('music', 'sound')):
            ui.bar(s, 834, self.Y0 + 12 + n * 82, 244, 26, o[k], 1, 'xp', label=f'{int(round(o[k] * 100))}%', size=18)
        self.draw_buttons(s)


class CheatScreen(Sheet):
    """Asks before it changes anything; the answer stays until somebody comes back here."""

    def __init__(self, app):
        super().__init__(app)
        on = self.on = app.options['cheat']
        self.buttons = [Button((496, 530, 290, 62), 'Turn it off' if on else 'Accept', lambda: self.put(not on), None, 'red' if on else 'gold', OKAY, size=26), Button((814, 530, 290, 62), 'Cancel', self.back, None, 'tan', size=26)]

    def put(self, v):
        self.app.options['cheat'] = v
        self.app.save_options()
        self.app.pop()

    def draw(self, s):
        ui.dim(s, 110)
        ui.panel(s, (430, 270, 740, 366), 'parch', 'gold9')
        text(s, 'Cheat', 800, 324, 44, 'title', RED, 'mm')
        y = ui.para(s, f'When a new game begins, the whole party gains {R.CHEAT} levels.', 480, 364, 640, 29, 'b', INK, 1.08, 'm') + 12
        ui.para(s, 'It is on now.' if self.on else 'It stays on until you turn it off here. Games that have already begun do not change.', 480, y, 640, 23, 't', SOFT, 1.05, 'm')
        self.draw_buttons(s)


HELP = [('Walking', 'Arrows, W A S D, or click where you want to go. Hold the right button to look around. Tab shows the whole map, as far as you have seen it. Every step takes time, and at night there are more ambushes.'),
        ('Enemies', 'Point at them to see how many they are and how dangerous they look. They stay there and never change with your level: leave the strong ones, fight on the roads to grow, and come back. The stronger, the better they pay.'),
        ('Saving', 'F5 saves, anywhere but in a fight. F9 loads, at any time. The game also saves itself just before every fight and every chest. Loading does not change what a chest, a night or a quick fight will bring, nor when an ambush comes: only who comes in it, and the fights that you play yourself.'),
        ('Fighting', 'Attack, Spell or Item; or Wait, to act half a turn later. More initiative means more turns. The front row, the two heroes nearer to the enemy, protects the back row while one of them stands; but masters sometimes reach over it, and bows and spells reach everybody. A blow that takes much of the health can stun: the next turn is lost. The right button on a hero shows attributes, equipment and spells. If one hero is still standing, you win, but the fallen earn no experience.'),
        ('Magic', 'Spells always cost the same and magic comes back slowly: intelligence gives more of it, spell power makes spells and summoned creatures stronger. A called creature leaves when its caller falls or calls another. A hero can be brought back only once in each fight.'),
        ('Chests', 'If the lock wins, the chest explodes. Hard locks guard better treasures and make worse explosions. A chest well above your level wakes up its own guardians. Thieves have the best hands.'),
        ('Resting', 'Inns cost money and are safe. A camp is free, but most nights something comes to the fire, and it is far worse than what walks the roads: those fights cannot be quick ones. Of those who come by themselves, to a camp or on the road, you only see who they are and how many. Magic shops heal and raise the dead, for a price. All shops change what they sell every week.'),
        ('The goal', 'Seven runes, one in each land, open the Dragonmaw. Behind that door is Vorax. On the way, look into castles, broken towers and old bones: each has a master and a treasure of its own.')]


class HelpScreen(Sheet):
    def __init__(self, app):
        super().__init__(app)
        self.buttons = [Button((660, 762, 280, 58), 'Close', self.back, None, 'gold', OKAY, size=26)]

    def draw(self, s):
        ui.dim(s, 110)
        ui.panel(s, (90, 50, 1420, 800), 'parch', 'gold9')
        text(s, 'How to play', 800, 104, 44, 'title', RED, 'mm')
        for n in range(2):                     # two columns
            y = 152
            for a, b in HELP[n * 4:n * 4 + 4]:
                text(s, a, 142 + n * 680, y, 25, 'b', RED)
                y = ui.para(s, b, 142 + n * 680, y + 29, 636, 21, 't', INK, 1.0) + 10
        self.draw_buttons(s)
