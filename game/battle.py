"""Turn-based battles without drawing: time bar, attacks, spells, items, enemy minds and quick combat.
Every action returns a list of events (dicts) that the battle screen animates one by one."""
import math
import random

import rules as R

QUICK_ENEMY = 1.15          # x health and x attack: about 30% stronger overall
DAZE = .55                  # chance that a blow costs the next turn, for each part of the whole health that it takes: half the health, one in four
WAIT = .5                   # part of a turn that is put off by waiting
MELEE_BACK = .85     # strength of a blow given from the back row
LUCK, CURE = .12, .06         # how much luck moves a blow or a spell, and what a spell heals, up or down
MISS, CRIT = .04, .04         # plain blows that miss, and those that do twice the damage
TIP = .30, 4         # poison on an arrow or a blade: what it takes every turn, for each point of the blow, and for how many turns
REACH = .6           # masters are big: this share of their blows can fall on anybody, not only on the front row


class Unit:
    """Anyone who fights: hero, enemy or summoned creature."""

    def __init__(self, name, side, level, art, hp, atk, dfn, ini, row=0, ranged=False, sp=0, maxsp=0, pow=0, reg=0, spreg=0):
        self.name, self.side, self.level, self.art = name, side, level, art
        self.hp, self.maxhp, self.sp, self.maxsp = hp, hp, sp, maxsp
        self.atk, self.dfn, self.ini, self.pow = atk, dfn, ini, pow
        self.reg, self.spreg, self.row, self.ranged = reg, spreg, row, ranged
        self.fx = {}                # effect -> [value, turns]
        self.wfx = {}               # effects of the equipment
        self.res, self.tags, self.moves = {}, (), []
        self.hero = None            # rules.Hero behind this unit
        self.key = None             # key in rules.ENEMIES
        self.who = ''               # name for the dice
        self.summoner = None
        self.boss = False
        self.turns = 0
        self.charge = None
        self.called = 0
        self.reborn = False
        self.dazed = False          # has just lost a turn: nobody can take another one from it until it acts
        self.waited = False         # has let others go first: it is still the same turn, only later
        self.raised = False         # a hero comes back from the dead only once in each fight
        self.time = 0.0
        self.big = False
        self.mirror = 0.0           # share of the harmful spells that bounce to whoever casts them

    alive = property(lambda s: s.hp > 0)

    def mood(self, stat, after=0):
        """What the blessings and curses of the moment multiply an attribute by. after: that many turns later, when some have worn off."""
        v = 1.0
        for k in (stat + '+', stat + '-'):
            if k in self.fx and self.fx[k][1] > after:
                v *= 1 + self.fx[k][0] if k[-1] == '+' else 1 - self.fx[k][0]
        return v

    def eff(self, stat):
        return getattr(self, stat) * self.mood(stat)

    def delay(self, after=0):
        """How long a turn takes. Who is 40% faster for a while has 40% more turns: it counts on the whole of the speed, not only on the initiative."""
        return 1000.0 / ((20 + max(1, self.ini)) * self.mood('ini', after))

    def ahead(self):
        """The moments in which it will act, one after another, if nothing else happens: whoever is stunned loses a turn before, and whatever speeds it up or slows it down wears off."""
        t, n, lost = self.time, 0, self.fx['stun'][1] if 'stun' in self.fx else 0
        while True:
            if n >= lost:
                yield t
            n += 1
            t += self.delay(n)


def hero_unit(h, row):
    st = h.totals()[0]
    u = Unit(h.name, 0, h.level, h.cls, h.maxhp, st['atk'], st['dfn'], st['ini'], row, h.ranged, h.sp, h.maxsp, st['pow'], st['reg'], h.maxsp * .015)
    u.hp, u.hero, u.wfx = h.hp, h, dict(h.totals()[1])
    if h.fx('resfire'):
        u.res['fire'] = max(.2, 1 - h.fx('resfire') / 100)
    if h.fx('respoison'):
        u.res['poison'] = 0
    return u


def enemy_unit(key, lv, side=1, mult=1.0, own=None):
    e, s = R.ENEMIES[key], R.enemy_stats(key, lv)
    if own:                 # numbers of their own: not like the rest of their kind
        s.update(own, hp=int(own['hp'] * R.HARD), atk=own['atk'] * R.HARD ** .55)
    u = Unit(e['name'], side, lv, e['art'], max(1, int(R.tidy(s['hp'] * mult))), s['atk'] * mult, s['dfn'], s['ini'], e['row'], e['ranged'], pow=s['atk'] * mult)
    u.key, u.res, u.tags, u.moves, u.boss, u.big = key, e['res'], e['tags'], e['moves'], e['boss'], e.get('big', False)
    u.reg, u.mirror = u.maxhp * e.get('regen', 0), e.get('mirror', 0)
    return u


class Battle:
    def __init__(self, heroes, foes, ammo=None, potions=None, rng=None, mult=1.0, ambush=0, key=None):
        """heroes: rules.Hero list in marching order (first two in front). foes: list of (key, level). ambush 1: enemies first; -1: heroes first.
        key: name of a quick fight. With it every turn of everybody has its own dice, and they are always the same. Without it they are new every time."""
        self.rng, self.key = rng or random.Random(), key
        self.ammo = ammo if ammo is not None else {}
        self.potions = potions if potions is not None else {}
        self.units, n = [], {}
        for i, h in enumerate(heroes):
            u = hero_unit(h, 0 if i < 2 else 1)
            n[h.cls] = n.get(h.cls, 0) + 1
            u.who = f'hero {h.cls} {n[h.cls]}'      # neither the name nor the place in the row: both can be changed
            self.units.append(u)
        n = {}
        for k, l in foes:
            u = enemy_unit(k, l, 1, mult)
            n[u.name] = n.get(u.name, 0) + 1
            u.tag = n[u.name]
            u.who = f'foe {k} {u.tag}'
            self.units.append(u)
        for u in self.units:
            self.dice(u)
            u.time = u.delay() * self.rng.uniform(.35, 1.0) * (1 if not ambush else (.4 if (ambush > 0) == (u.side == 1) else 1.15))
        self.clock, self.foes, self.dead_foes, self.log = 0.0, foes, [], []
        self.boss = next((u for u in self.units if u.boss), None)
        self.acting = None          # whose action is going on

    def dice(self, u):
        """The dice of one turn in a quick fight. They depend on nothing that happened before, so neither loading the game nor walking a little rolls them again."""
        if self.key:
            self.rng = random.Random(f'{self.key} {u.who} {u.turns}')

    # -- who is where
    def side(self, s, alive=True):
        return [u for u in self.units if u.side == s and (u.alive or not alive)]

    def front(self, s):
        """Those who can be reached with a blade. Summoned creatures fight in the front row, but they do not hold it: with no hero left there, nobody is safe behind."""
        a = self.side(s)
        f = [u for u in a if u.row == 0]
        return f if any(not u.summoner for u in f) else a

    def behind(self, u):
        """Strikes from the second row, with somebody in front who really holds the first one."""
        return not u.ranged and u not in self.front(u.side)

    def reach(self, u):
        return self.side(1 - u.side) if u.ranged else self.front(1 - u.side)

    def lots(self, a):
        """The same people always in the same order, for the dice: two heroes who change places in their row do not change anybody's luck."""
        return sorted(a, key=lambda u: u.who)

    @property
    def over(self):
        return not self.side(1) or not any(u.alive for u in self.units if u.hero)

    @property
    def won(self):
        return any(u.alive for u in self.units if u.hero) and not self.side(1)

    def when(self, u):
        """The moment in which u can act."""
        return next(u.ahead())

    def later(self, u):
        """The moment to which u can put off its turn: half a turn, or just after the next one if nobody acts before that, but never as far as its own next turn.
        None when there is nobody to wait for, or when it has already waited: then it has to act."""
        t = min((self.when(q) for q in self.units if q.alive and q is not u), default=math.inf)
        return None if u.waited or t >= u.time + u.delay() else max(u.time + u.delay() * WAIT, t + 1e-6)

    def order(self, n=10):
        """Next n turns, for the bar at the top. Whoever is stunned moves to the right at once: only the turns in which somebody can act are here."""
        t = [[next(a), i, u, a] for i, u, a in [(i, u, u.ahead()) for i, u in enumerate(self.units) if u.alive]]
        out = []
        while t and len(out) < n:
            q = min(t, key=lambda a: (a[0], a[1]))
            out.append(q[2])
            q[0] = next(q[3])
        return out

    def fallen(self):
        """The heroes who can still be raised: nobody comes back twice in the same fight."""
        return [u for u in self.units if u.hero and not u.alive and not u.raised]

    # -- numbers
    def _hit(self, a, d, power, el='phys', crit=1.0, pierce=1.0):
        return self._sum(a, d, power, el, self.rng.uniform(1 - LUCK, 1 + LUCK), crit, pierce)

    def _sum(self, a, d, power, el, luck, crit=1.0, pierce=1.0):
        """What a blow or a spell takes, once it is known how lucky it is."""
        n = power * power / (power + d.eff('dfn') * pierce) * luck * d.res.get(el, 1) * crit
        if d.hero and d.hero.cls == 'knight':
            n *= .9
        n *= self.wrath(a, d)
        return max(1 if d.res.get(el, 1) > 0 else 0, int(round(n)))

    def crit(self, u, magic=False):
        """Chance of doing twice the damage."""
        c = u.wfx.get('crit', 0) / 100
        return c / 2 if magic else CRIT + c + (.25 if u.hero and u.hero.cls == 'rogue' else 0)

    def _burn(self, u, v, n):
        """What a burning weapon adds to its blow."""
        return int(n * u.wfx['fire'] / 100 * v.res.get('fire', 1)) if u.wfx.get('fire') else 0

    def reckon(self, u, v, sid=None):
        """The least and the most that a plain blow, or a spell, takes at once from somebody, unless it misses or does twice the damage."""
        if not sid:
            return [n + self._burn(u, v, n) for n in (self._sum(u, v, self.force(u), 'phys', 1 + k) for k in (-LUCK, LUCK))]
        s = R.SPELLS[sid]
        p = self.spell_power(u, sid) * s['m'] * (1 + u.wfx.get('spdmg', 0) / 100)
        return [self._sum(u, v, p * (1 + k * s.get('var', 0)), s['el'], 1 + k * LUCK, 1.0, .85) for k in (-1, 1)]

    def wrath(self, u, v):
        """Holy wrath of the paladins."""
        return 1.3 if u.hero and u.hero.cls == 'paladin' and 'undead' in v.tags else 1.0

    def force(self, u):
        """Attack that counts in a plain blow at this moment."""
        p = u.eff('atk') * (1.3 if u.hero and u.hero.cls == 'barbarian' and u.hp < u.maxhp * .5 else 1)
        return p * (MELEE_BACK if self.behind(u) else .4 if u.hero and u.ranged and not sum(self.ammo.values()) else 1)

    def blow(self, u, v):
        """More or less what a plain blow takes."""
        p = self.force(u)
        return p * p / (p + v.eff('dfn')) * v.res.get('phys', 1) * self.wrath(u, v) * (1 + u.wfx.get('fire', 0) / 100 * v.res.get('fire', 1))

    def mend(self, u, s):
        """More or less what a healing spell gives: at once, or every turn."""
        return (s.get('flat', 0) + self.spell_power(u, s['id']) * s['m']) * (1 + u.wfx.get('heal', 0) / 100)

    def _damage(self, d, n, el, ev, crit=False, quiet=False):
        """Returns the health that was really taken."""
        was = d.hp
        n = min(n, int(d.hp) + (1 if d.hp % 1 else 0)) if not d.boss else n
        d.hp = max(0, d.hp - n)
        if d.hp < 1:
            d.hp = 0
        ev.append(dict(t='hit', u=d, n=n, el=el, crit=crit, hp=d.hp))
        took = was - d.hp
        if d.hp <= 0:
            self._die(d, ev)
        return took

    def _thorns(self, u, v, took, ev):
        """Part of a blow given from near comes back."""
        if v.wfx.get('thorns') and not u.ranged and u.alive and took > 0:
            self._damage(u, max(1, int(took * v.wfx['thorns'] / 100)), 'phys', ev)

    def _daze(self, v, n, ev, chance=0.0):
        """A blow can cost the next turn: the more of the whole health it takes, the more often. That is why it hardly ever happens to a master. chance: that of the move itself."""
        if v.alive and not v.dazed and self.rng.random() < max(chance, DAZE * n / v.maxhp):
            self._stun(v, 1, ev, 'Stunned')

    def _stun(self, v, turns, ev, text):
        v.dazed = True
        self._effect(v, 'stun', 1, turns, ev, text)

    def _die(self, d, ev):
        e = R.ENEMIES.get(d.key) if d.key else None
        d.fx, d.charge, d.dazed, d.waited = {}, None, False, False      # whoever comes back begins again: nothing of what was going on stays
        if e and e.get('rebirth') and not d.reborn:
            d.reborn, d.hp = True, d.maxhp * e['rebirth']
            was = d.delay()
            d.fx['atk+'], d.fx['ini+'] = [.22, 999], [.22, 999]
            self._pace(d, was)
            ev.append(dict(t='rebirth', u=d, text=e.get('reborn', 'The last flame refuses to die!'), el='fire' if e.get('final') or d.summoner else 'dark'))
            return
        ev.append(dict(t='die', u=d))
        if d.side == 1:
            self.dead_foes.append((d.key, d.level))
        for s in self.units:                        # summoned creatures leave with their master
            if s.summoner is d and s.alive:
                s.hp = 0
                ev.append(dict(t='leave', u=s))

    def _heal(self, u, n, ev):
        if not u.alive:
            return
        n = int(round(min(n, u.maxhp - u.hp)))
        if n > 0:
            u.hp = min(u.maxhp, u.hp + n)
            ev.append(dict(t='heal', u=u, n=n, hp=u.hp))

    def venom(self, u, v, s):
        """What the poison of a spell takes from somebody every turn. Part of it comes from the power, as in any other spell, and part only from the level, so it is of use to those who know little magic."""
        P, own = self.spell_power(u, s['id']) * (1 + u.wfx.get('spdmg', 0) / 100), s['poison'][2] * R.S(u.level) * R.spell_mult(s['id'], *self.skill(u, s['id']))
        return max(1, (P * P / (P + v.eff('dfn') * .6) * s['poison'][0] + own) * v.res.get('poison', 1))

    def mixed(self, u, val, turns):
        """Strength and turns of a poison once it joins the one that somebody already has."""
        old = u.fx.get('poison')
        return (max(old[0], val) + .5 * min(old[0], val), max(old[1], turns)) if old else (val, turns)

    def _effect(self, u, name, val, turns, ev, label=None):
        if not u.alive:
            return
        old = u.fx.get(name)
        if name == 'poison':
            val, turns = self.mixed(u, val, turns)
        elif old and old[1] < 900:
            val, turns = max(old[0], val), max(old[1], turns)
        elif old:
            return
        was = u.delay()
        u.fx[name] = [val, turns + (u is self.acting)]      # the turn in which somebody does this to itself does not count
        self._pace(u, was)
        ev.append(dict(t='fx', u=u, fx=name, text=label or ''))

    def _pace(self, u, was):
        """Whoever becomes faster or slower notices it at once: the turn that it is waiting for comes sooner or later too, not only those after it. was: what each turn took until now."""
        if u is not self.acting and u.time > self.clock:
            u.time = self.clock + (u.time - self.clock) * u.delay() / was

    # -- the turn
    def start_turn(self):
        """Returns (unit, events). unit is None when nobody can act now: just animate the events and call again."""
        a = [u for u in self.units if u.alive]
        u = min(a, key=lambda q: q.time)
        self.clock = u.time
        ev = []
        if not u.waited:                            # after waiting it is still the same turn: poison and rest have been counted already
            u.turns += 1
            self._pass(u, ev)
            if not u.alive:
                return None, ev
        self.dice(u)
        if 'stun' in u.fx:
            ev.append(dict(t='stunned', u=u))
            self._end(u)
            return None, ev
        return u, ev

    def _pass(self, u, ev):
        """What time does to somebody, once each turn."""
        if 'poison' in u.fx:
            self._damage(u, max(1, int(round(u.fx['poison'][0]))), 'poison', ev)
            if not u.alive:
                return
        g = (u.fx['regen'][0] if 'regen' in u.fx else 0) + u.reg
        if g >= 1 and u.hp < u.maxhp:
            self._heal(u, g, ev)
            if 'regen' not in u.fx and ev and ev[-1]['t'] == 'heal':
                ev[-1]['quiet'] = True
        if u.maxsp:
            u.sp = min(u.maxsp, u.sp + u.spreg)

    def _end(self, u):
        u.waited = False
        for k in list(u.fx):
            u.fx[k][1] -= 1
            if u.fx[k][1] <= 0:
                del u.fx[k]
        u.time += u.delay()

    def act(self, u, action):
        """action: ('attack', target, ammo) | ('spell', id, target) | ('item', id, target) | ('move', move dict, target) | ('wait',)"""
        ev, k = [], action[0]
        if k == 'wait':                             # nothing ends: the same turn, a little later
            u.time, u.waited = self.later(u), True
            return [dict(t='wait', u=u)]
        u.dazed, self.acting = False, u
        if k == 'attack':
            self._attack(u, action[1], ev, action[2] if len(action) > 2 else None)
            if u.key and u.alive and self.rng.random() < R.ENEMIES[u.key].get('twice', 0):     # some creatures strike again at once, the same enemy or another
                v = self._prey(u, u.eff('atk'))
                if v:
                    self._attack(u, v, ev)
        elif k == 'spell':
            self._spell(u, action[1], action[2] if len(action) > 2 else None, ev)
        elif k == 'item':
            self._item(u, action[1], action[2], ev)
        elif k == 'move':
            self._move(u, action[1], action[2], ev)
        self.acting = None
        if u.alive:
            self._end(u)
        self._calls(ev)
        return ev

    # -- weapons
    def _attack(self, u, v, ev, ammo=None, mult=1.0, extra=False):
        bow = u.hero and u.ranged
        if bow:
            ammo = ammo if ammo and self.ammo.get(ammo, 0) > 0 else 'arrow' if self.ammo.get('arrow', 0) > 0 else 'poison' if self.ammo.get('poison', 0) > 0 else None
            if ammo:
                self.ammo[ammo] -= 1
            else:
                mult *= .4
        else:
            ammo = None                 # a blade never carries the poison of the arrows
            if self.behind(u):
                mult *= MELEE_BACK
        ev.append(dict(t='attack', u=u, v=v, shot=bool(u.ranged and (ammo or not u.hero)), ammo=ammo))
        rng = self.rng
        if rng.random() < MISS:
            ev.append(dict(t='miss', u=v))
            return
        crit = rng.random() < self.crit(u)
        p = u.eff('atk') * mult * (1.3 if u.hero and u.hero.cls == 'barbarian' and u.hp < u.maxhp * .5 else 1)
        n = self._hit(u, v, p, 'phys', 2.0 if crit else 1.0)
        n += self._burn(u, v, n)
        took = self._damage(v, n, 'phys', ev, crit)
        if u.wfx.get('leech'):
            self._heal(u, took * u.wfx['leech'] / 100, ev)
        self._thorns(u, v, took, ev)
        if v.alive:
            pr = v.res.get('poison', 1)
            if (ammo == 'poison' or u.wfx.get('venom') and rng.random() < R.ON_HIT['venom']) and pr > 0:
                self._effect(v, 'poison', max(1, n * TIP[0] * pr), TIP[1], ev, 'Poisoned')
            if u.wfx.get('ice') and rng.random() < R.ON_HIT['ice'] and not v.boss:
                self._effect(v, 'ini-', .22, 2, ev, 'Slowed')
            self._daze(v, n, ev)
        if bow and ammo and not extra and u.hero.cls == 'ranger' and rng.random() < .25:
            t = v if v.alive else (rng.choice(self.reach(u)) if self.reach(u) else None)
            if t and (self.ammo.get(ammo, 0) > 0):
                self._attack(u, t, ev, ammo, extra=True)

    # -- magic
    def spell_power(self, u, sid):
        return u.eff('pow') * R.spell_mult(sid, *self.skill(u, sid))

    def skill(self, u, sid):
        """Rank of the spell and class of whoever casts it."""
        return (u.hero.spells.get(sid, 1), u.hero.cls) if u.hero else (1, None)

    def cost(self, u, sid):
        return int(round(R.SPELLS[sid]['cost'] * (1 - min(50, u.wfx.get('spcost', 0)) / 100)))      # the same at every rank

    def targets(self, u, sid):
        """'foe', 'ally', 'dead' or None when the spell needs no target."""
        k = R.SPELLS[sid]['kind']
        return 'foe' if k in ('dmg', 'hold') else 'ally' if k in ('heal', 'buff', 'regen') else 'dead' if k == 'revive' else None

    def can_cast(self, u, sid):
        if u.sp < self.cost(u, sid):
            return False
        if R.SPELLS[sid]['kind'] == 'revive':
            return bool(self.fallen())
        return True

    def _strike(self, u, v, s, P, ev, mult=1.0):
        el = s['el']
        if not u.alive:                             # one of its bolts came back and was the last
            return
        if v.mirror and v.side != u.side and self.rng.random() < v.mirror:
            ev.append(dict(t='mirror', u=v, to=u, el=el))
            v = u
        p = P * s['m'] * mult * (1 + u.wfx.get('spdmg', 0) / 100)
        if s.get('var'):
            p *= self.rng.uniform(1 - s['var'], 1 + s['var'])
        c = self.crit(u, True)
        crit = c and self.rng.random() < c
        n, took = self._hit(u, v, p, el, 2.0 if crit else 1.0, .85), 0
        if n > 0:
            took = self._damage(v, n, el, ev, bool(crit))
        else:
            ev.append(dict(t='immune', u=v))
        if s.get('drain') and took and v is not u:
            self._heal(u, took * s['drain'], ev)
        if v.alive:
            if s.get('poison') and v.res.get('poison', 1) > 0:
                self._effect(v, 'poison', self.venom(u, v, s), s['poison'][1], ev, 'Poisoned')
            if s.get('slow'):
                self._effect(v, 'ini-', s['slow'][0] * (.5 if v.boss else 1), s['slow'][1], ev, 'Slowed')
            if s['kind'] in ('dmg', 'chain') and el != 'poison' and v is not u:        # neither poison, nor what is returned by thorns, nor what falls on everybody at once
                self._daze(v, n, ev)

    def _spell(self, u, sid, v, ev):
        s, P = R.SPELLS[sid], self.spell_power(u, sid)
        u.sp = max(0, u.sp - self.cost(u, sid))
        k, mine, foes = s['kind'], self.lots(self.side(u.side)), self.lots(self.side(1 - u.side))
        area = foes if k in ('all', 'chain', 'curseall') else mine if k in ('healall', 'buffall', 'regenall', 'cleanse') else [v] if v else []
        ev.append(dict(t='cast', u=u, spell=sid, vs=list(area), el=s.get('el')))
        if k == 'dmg':
            self._strike(u, v, s, P, ev)
        elif k == 'all':
            for q in foes:
                self._strike(u, q, s, P, ev)
        elif k == 'chain':
            for _i in range(s['n']):
                a = self.lots(self.side(1 - u.side))
                if a:
                    self._strike(u, self.rng.choice(a), s, P, ev)
        elif k in ('heal', 'healall'):
            for q in ([v] if k == 'heal' else mine):
                self._heal(q, self.mend(u, s) * self.rng.uniform(1 - CURE, 1 + CURE), ev)
                if s.get('cleanse'):
                    self._cleanse(q, ev)
        elif k in ('regen', 'regenall'):
            for q in ([v] if k == 'regen' else mine):
                self._effect(q, 'regen', max(1, self.mend(u, s)), s['turns'], ev, 'Regenerating')
        elif k in ('buff', 'buffall'):
            for q in ([v] if k == 'buff' else mine):
                self._effect(q, s['stat'] + '+', R.spell_effect(sid, *self.skill(u, sid)), s['turns'], ev, dict(atk='Attack up', dfn='Defense up', ini='Faster')[s['stat']])
        elif k == 'curseall':
            for q in foes:
                self._effect(q, s['stat'] + '-', R.spell_effect(sid, *self.skill(u, sid)) * (R.CURSE_BOSS if q.boss else 1), s['turns'], ev, dict(atk='Attack down', dfn='Defense down', ini='Slower')[s['stat']])
        elif k == 'hold':
            if v.boss or v.dazed or self.rng.random() > R.spell_effect(sid, *self.skill(u, sid)):
                ev.append(dict(t='resist', u=v))
            else:
                self._stun(v, s['turns'], ev, 'Held')
        elif k == 'cleanse':
            for q in mine:
                self._cleanse(q, ev)
        elif k == 'revive':
            self._revive(v, R.spell_effect(sid, *self.skill(u, sid)), ev)
        elif k == 'summon':
            self._summon(u, s['what'], P, ev)

    def _cleanse(self, u, ev):
        bad, was = [k for k in u.fx if k in ('poison', 'stun') or k.endswith('-')], u.delay()
        for k in bad:
            del u.fx[k]
        self._pace(u, was)
        if bad:
            ev.append(dict(t='fx', u=u, fx='cleanse', text='Cleansed'))

    def _revive(self, v, frac, ev):
        if v.alive or not v.hero or v.raised:
            return
        v.raised = True
        v.hp, v.fx, v.time = max(1, int(v.maxhp * frac)), {}, self.clock + v.delay()
        ev.append(dict(t='revive', u=v, hp=v.hp))

    def _summon(self, u, what, P, ev):
        for q in self.units:
            if q.summoner is u and q.alive:
                q.hp = 0
                ev.append(dict(t='leave', u=q))
        t = R.summon_stats(what, P)
        q = enemy_unit(what, t['lv'], u.side)
        q.maxhp = q.hp = int(t['hp'])
        q.atk, q.dfn, q.ini = t['atk'], t['dfn'], t['ini']
        q.pow, q.reg = q.atk, q.maxhp * R.ENEMIES[what].get('regen', 0)
        q.summoner, q.row, q.boss, q.who = u, 1 if q.ranged else 0, False, f'{what} of {u.who}'
        q.time = self.clock + q.delay() * .7
        self.units.append(q)
        ev.append(dict(t='summon', u=q, by=u))

    # -- items
    def _item(self, u, pid, v, ev):
        p = R.POTIONS[pid]
        self.potions[pid] = self.potions.get(pid, 0) - 1
        if self.potions[pid] <= 0:
            self.potions.pop(pid, None)
        ev.append(dict(t='item', u=u, v=v, item=pid))
        k = p['kind']
        if k in ('heal', 'full'):
            self._heal(v, p['v'] if k == 'heal' else v.maxhp, ev)
        if k in ('mana', 'full'):
            n = int(min(v.maxsp - v.sp, p['v'] if k == 'mana' else v.maxsp))
            v.sp += n
            ev.append(dict(t='sp', u=v, n=n))
        if k == 'cure' and 'poison' in v.fx:
            del v.fx['poison']
            ev.append(dict(t='fx', u=v, fx='cleanse', text='Cured'))
        if k == 'buff':
            self._effect(v, p['stat'] + '+', p['v'], p['turns'], ev, dict(atk='Attack up', dfn='Defense up', ini='Faster')[p['stat']])
            if p['stat'] == 'atk':
                v.fx['pow+'] = [p['v'], p['turns'] + (v is self.acting)]
        if k == 'revive':
            self._revive(v, p['v'], ev)

    def item_targets(self, pid):
        return 'dead' if R.POTIONS[pid]['kind'] == 'revive' else 'ally'

    # -- special attacks of enemies and summoned creatures
    def _move(self, u, m, v, ev):
        k, el = m['k'], m.get('el', 'phys')
        foes = self.lots(self.side(1 - u.side))
        area = foes if k == 'all' else self.lots(self.front(1 - u.side)) if k == 'front' else [v] if v else []
        ev.append(dict(t='move', u=u, v=v, name=m['name'], k=k, el=el, vs=list(area), shot=u.ranged and k == 'attack'))
        if k in ('attack', 'all', 'front', 'multi'):
            for q in (area if k != 'multi' else [None] * m['n']):
                if q is None:
                    a = self.lots(self.reach(u))
                    if not a:
                        break
                    q = self.rng.choice(a)
                if not q.alive:
                    continue
                n = self._hit(u, q, u.eff('atk') * m['m'], el, 1.0, 1.0 if el == 'phys' else .9)
                took = self._damage(q, n, el, ev) if n else 0
                if m.get('drain'):
                    self._heal(u, took * m['drain'] * (.5 if u.boss else 1), ev)
                if k != 'all':
                    self._thorns(u, q, took, ev)
                if q.alive:
                    if m.get('poison') and q.res.get('poison', 1) > 0:
                        p = u.eff('atk')
                        self._effect(q, 'poison', max(1, p * p / (p + q.eff('dfn')) * m['poison'][0]), m['poison'][1], ev, 'Poisoned')
                    if m.get('slow'):
                        self._effect(q, 'ini-', *m['slow'], ev, 'Slowed')
                    if k != 'all' and el != 'poison':
                        self._daze(q, n, ev, m.get('stun', 0))
        elif k == 'curse':
            for q in foes:
                self._effect(q, m['stat'] + '-', m['v'], m['turns'], ev, dict(atk='Attack down', dfn='Defense down')[m['stat']])
                if m['stat'] == 'atk' and q.alive:
                    q.fx['pow-'] = [m['v'], m['turns']]
        elif k == 'rally':
            for q in self.side(u.side):
                self._effect(q, m['stat'] + '+', m['v'], m['turns'], ev, 'Attack up')
        elif k == 'healally':
            self._heal(v, u.eff('atk') * m['m'], ev)

    def _calls(self, ev):
        """Bosses call for help twice, at two thirds and at one third of their health."""
        for u in list(self.units):
            if u.side == 1 and u.alive and u.key and R.ENEMIES[u.key].get('call'):
                step = 1 if u.hp < u.maxhp * .66 else 0
                step = 2 if u.hp < u.maxhp * .33 else step
                if step > u.called:
                    u.called = step
                    what, n, *own = R.ENEMIES[u.key]['call']    # who comes, how many each time and, when they are not like the rest of their kind, their numbers
                    for _i in range(n):
                        if len(self.side(1)) >= 5:
                            break
                        q = enemy_unit(what, max(1, u.level - 2), 1, own=own[0] if own else None)
                        q.time, q.tag = self.clock + q.delay() * self.rng.uniform(.6, 1.1), len([x for x in self.units if x.key == what]) + 1
                        q.who = f'foe {what} {q.tag}'
                        self.units.append(q)
                        ev.append(dict(t='summon', u=q, by=u))

    # -- enemy minds
    def think(self, u):
        """Action of an enemy or of a summoned creature."""
        rng, foes = self.rng, self.side(1 - u.side)
        e = R.ENEMIES[u.key]
        c = e.get('charge') if not u.summoner else None
        if c:
            if u.charge:
                u.charge = None
                return ('move', c, None)
            if u.turns % c['every'] == 0:
                u.charge = c
                return ('say', c['say'])
        for m in rng.sample(u.moves, len(u.moves)):
            if rng.random() >= m['w']:
                continue
            k = m['k']
            if k in ('attack', 'multi'):
                v = self._prey(u, u.eff('atk') * m['m'])
                if v and v.res.get(m.get('el', 'phys'), 1) > .15:
                    return ('move', m, v)
            elif k in ('all', 'front'):
                if len(foes) > 1:
                    return ('move', m, None)
            elif k == 'healally':
                hurt = [q for q in self.side(u.side) if q.hp < q.maxhp * .6 and not q.boss]
                if hurt:
                    return ('move', m, min(hurt, key=lambda q: q.hp / q.maxhp))
            elif k == 'curse':
                if not any(m['stat'] + '-' in q.fx for q in foes):
                    return ('move', m, None)
            elif k == 'rally':
                if not any('atk+' in q.fx for q in self.side(u.side)):
                    return ('move', m, None)
        return ('attack', self._prey(u, u.eff('atk')))

    def _prey(self, u, power):
        a = self.lots(self.side(1 - u.side) if u.boss and self.rng.random() < REACH else self.reach(u))
        if not a:
            return None
        w, sly = [], 1.0 if u.boss else .35       # masters go for the wounded and finish what they began, the rest strike more or less at anybody
        for v in a:
            n = power * power / (power + v.eff('dfn'))
            q = .75 + sly * (1 - v.hp / v.maxhp) + min(1.2, n / max(1, v.hp)) * .9 * sly
            if n >= v.hp:
                q += 2.2 * sly ** 1.5
            if v.pow > v.atk and u.ranged:
                q += .5
            if v.summoner:
                q *= .7
            w.append(q ** (2.0 if u.boss else 1.6))
        return self.rng.choices(a, w)[0]

    def do_think(self, u):
        a = self.think(u)
        if a[0] == 'say':
            u.dazed = False
            self._end(u)
            return [dict(t='say', u=u, text=a[1])]
        return self.act(u, a)

    # -- heroes on their own (quick combat and tests)
    def auto(self, u, potions=True):
        h, foes, mine = u.hero, self.side(1), [q for q in self.side(0)]
        P = lambda k: self.spell_power(u, k)
        can = [k for k in h.spells if self.can_cast(u, k)]
        dead = self.fallen()
        big = self.boss is not None and self.boss.alive
        # who may fall to the next blow of a master, and would not with some more health
        def weak(q):
            f = q.hp / q.maxhp
            if big and not q.summoner and f < .8:
                n = self._blow(q, foes) * 1.05
                if q.hp <= n < q.maxhp * .92:
                    f = min(f, .30)
            return f
        low = min(mine, key=weak)
        hurt = sum(1 for q in mine if q.hp < q.maxhp * .62)
        warn = any(q.charge for q in foes)
        if dead and potions and 'phoenix' in self.potions:
            return ('item', 'phoenix', dead[0])
        if dead and 'resurrect' in can and low.hp > low.maxhp * .3:
            return ('spell', 'resurrect', max(dead, key=lambda q: q.maxsp))
        if hurt >= 2 or warn and hurt:
            for k in ('divine', 'massheal'):
                if k in can and (k != 'divine' or hurt >= 3 or low.hp < low.maxhp * .4):
                    return ('spell', k, None)
        drink = next((k for k in ('heal4', 'heal3', 'heal2', 'heal1') if k in self.potions), 'elixir' if 'elixir' in self.potions else None) if potions and not low.summoner else None
        gulp = R.POTIONS[drink]['v'] or low.maxhp if drink else 0
        cure = self.mend(u, R.SPELLS['heal']) if 'heal' in can else 0
        if weak(low) < .48 and low.hp < low.maxhp * .8 and cure > max(low.maxhp * .2, gulp * .7):
            return ('spell', 'heal', low)
        if weak(low) < .34 and low.hp < low.maxhp * .75 and max(gulp, cure) > low.maxhp * .1:
            return ('item', drink, low) if gulp > cure else ('spell', 'heal', low)
        if u.pow > u.atk and u.sp < max(9, u.maxsp * .15) and potions and (big or len(foes) > 2):
            for k in ('mana4', 'mana3', 'mana2', 'mana1'):
                if k in self.potions and R.POTIONS[k]['v'] > u.maxsp * .12:
                    return ('item', k, u)
        need = sum(q.hp for q in foes)
        worth = need > sum(q.eff('atk') for q in mine) * 1.1
        if worth and not any(q.summoner is u and q.alive for q in self.units):
            for k in ('dragon', 'phoenix', 'skeletonking', 'golem', 'wraith', 'troll', 'archer', 'spider', 'skeleton', 'wolf'):
                if k in can and P(k) / R.CALL > R.S(u.level) * .5:
                    return ('spell', k, None)
        if big or need > 5 * sum(q.eff('atk') for q in mine):
            rich = lambda k: k in can and (self.cost(u, k) < u.sp * .45 or u.pow < u.atk)     # magic does not come back in a fight: it is not all for this
            for k, tag in (('timewarp', 'ini+'), ('bless', 'atk+'), ('ward', 'dfn+')):
                if rich(k) and sum(1 for q in mine if tag in q.fx) < len(mine) / 2 and self.rng.random() < .7:
                    return ('spell', k, None)
            for k, tag in (('curse', 'atk-'), ('slow', 'ini-')):
                if rich(k) and not any(tag in q.fx for q in foes) and self.rng.random() < .5:
                    return ('spell', k, None)
            if rich('haste') and self.rng.random() < .5:
                q = max((q for q in mine if q.hero and 'ini+' not in q.fx), key=lambda q: max(q.atk, q.pow), default=None)
                if q:
                    return ('spell', 'haste', q)
        best, act = 0, None
        reach = self.reach(u)
        for v in reach:
            n = self.blow(u, v)
            s = self._value(n, v)
            if s > best:
                am = 'poison' if u.ranged and self.ammo.get('poison', 0) > 0 and v.res.get('poison', 1) > 0 and v.hp > n * 2 and 'poison' not in v.fx else 'arrow'
                best, act = s, ('attack', v, am)
        saving = 1.0 if big or len(foes) >= 3 or need > 3 * sum(q.eff('atk') for q in mine) else 1.45
        for k in can:
            s = R.SPELLS[k]
            if s['kind'] not in ('dmg', 'all', 'chain'):
                continue
            tot, tv, bv = 0, None, 0
            for v in foes:
                p = P(k) * s['m'] * (1 + u.wfx.get('spdmg', 0) / 100)
                n = p * p / (p + v.eff('dfn') * .85) * v.res.get(s['el'], 1) * self.wrath(u, v)
                if s.get('poison') and v.res.get('poison', 1) > 0 and 'poison' not in v.fx:
                    n += self.venom(u, v, s) * .7 * min(3, s['poison'][1])        # it is slow: many fall before it ends
                q = self._value(n, v)
                tot += q
                if q > bv:
                    bv, tv = q, v
            val = bv if s['kind'] == 'dmg' else tot if s['kind'] == 'all' else tot / len(foes) * s['n'] * .9
            if s['kind'] == 'dmg' and s.get('drain') and u.hp < u.maxhp * .7:
                val *= 1.3
            val /= saving * (1 + .25 * self.cost(u, k) / max(8, u.maxsp * .25))
            if val > best:
                best, act = val, ('spell', k, tv if s['kind'] == 'dmg' else None)
        return act or ('attack', self.rng.choice(reach), 'arrow')

    def _blow(self, q, foes):
        """The hardest blow that this hero can expect from one enemy now."""
        out, first = 0, self.front(q.side)
        for v in foes:
            if not v.ranged and q not in first and not v.charge:
                continue
            m = v.charge['m'] if v.charge else max([1.0] + [m['m'] for m in v.moves if m['k'] in ('attack', 'front', 'all')])
            p, el = v.eff('atk') * m, v.charge.get('el', 'phys') if v.charge else 'phys'
            out = max(out, p * p / (p + q.eff('dfn')) * q.res.get(el, 1))
        return out

    def _value(self, n, v):
        n = min(n, v.hp * 1.05)
        k = n / v.hp
        return n * (1.0 + .9 * (k >= 1) + .35 * k) * (1.15 if v.ranged else 1) * (v.eff('atk') / v.maxhp) ** .25

    def run(self, potions=True, limit=600, settle=True):
        """Fights to the end without drawing."""
        n = 0
        while not self.over and n < limit:
            n += 1
            u, _ = self.start_turn()
            if u is None:
                continue
            self.act(u, self.auto(u, potions)) if u.hero else self.do_think(u)
        self.turns = n
        if settle:
            self.settle()
        return self.won

    def settle(self):
        """Copies health and spell points back to the heroes."""
        for u in self.units:
            if u.hero:
                u.hero.hp, u.hero.sp = float(max(0, u.hp)), float(max(0, u.sp))


def usual(make, n=15):
    """Quick combat has neither good nor bad luck: it is fought n times in the head, and the one in the middle, from the worst to the best, is what happens.
    make(k): a copy of the fight with the dice number k. Returns that number."""
    out = []
    for k in range(n):
        b = make(k)
        won = b.run(settle=False)
        out.append((won, sum(u.hp / u.maxhp for u in b.units if u.hero) if won else -sum(u.hp / u.maxhp for u in b.side(1)), k))
    return sorted(out)[n // 2][2]
