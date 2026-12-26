"""Numbers of the game: classes, levels, spells, items, sets, enemies, loot and prices. No drawing here."""
import math
import random

STATS = ['hp', 'atk', 'dfn', 'ini', 'reg', 'int', 'pow']
STAT_NAME = dict(hp='Health', atk='Attack', dfn='Defense', ini='Initiative', reg='Regeneration', int='Intelligence', pow='Spell Power')
STAT_HELP = dict(hp='Maximum hit points.', atk='Damage with weapons, near or far.', dfn='Protects from weapons and from magic.',
                 ini='Acts sooner and more often.', reg='Health recovered with every turn and every step.',
                 int='More spell points, and they come back faster.', pow='Stronger spells, healing and summoned creatures.')
POINT = dict(hp=14, atk=3.5, dfn=7, ini=.4, reg=3, int=4, pow=4, lock=1)     # what a point gives, in the seven attributes or in the skill with locks; every class learns some of them better or worse
POINT_NAME = dict(STAT_NAME, lock='Open locks')
POINT_HELP = dict(STAT_HELP, lock='Chance in percent to open a chest. Hard locks lower it.')
POINTS_PER_LEVEL = 3


def S(level):
    """Growth of every number in the game with the level (1 at level 1, about 15 at level 40)."""
    return 1 + .37 * (level - 1)


CLASSES = {
    'knight': dict(name='Knight', hero='Roland', base=dict(hp=64, atk=12, dfn=14, ini=8, reg=1, int=2, pow=2), grow=dict(hp=7, atk=2.2, dfn=3, ini=.4, reg=.13, int=.25, pow=.5),
                   weapons=('sword', 'axe', 'mace'), armor=2, shield=True, every=3, lock=(17, .5), sp=(10, .3), point=dict(hp=15, atk=3.6, dfn=8, ini=.5, reg=4), school='holy', gift='Bulwark: takes 10% less damage.', text='The wall in front of everyone else.', start=('sword', 'bless')),
    'paladin': dict(name='Paladin', hero='Aldric', base=dict(hp=60, atk=12, dfn=12, ini=8, reg=1, int=5, pow=6), grow=dict(hp=9, atk=3, dfn=3, ini=.38, reg=.13, int=.55, pow=1.6),
                    weapons=('sword', 'mace'), armor=2, shield=True, every=3, lock=(13, .5), sp=(12, .35), point=dict(hp=15, atk=3.6, dfn=8, ini=.5, reg=4), school='holy', gift='Holy wrath: hits the undead 30% harder.', text='Steel and prayer in one saddle.', start=('mace', 'heal')),
    'barbarian': dict(name='Barbarian', hero='Brenna', base=dict(hp=66, atk=13, dfn=8, ini=10, reg=2, int=1, pow=1), grow=dict(hp=9, atk=3.2, dfn=1.6, ini=.45, reg=.21, int=.15, pow=.4),
                      weapons=('axe', 'mace', 'sword'), armor=2, shield=True, every=3, lock=(11, .5), sp=(10, .3), point=dict(hp=15, atk=3.6, dfn=8, ini=.5, reg=4), school='nature', gift='Fury: 30% more attack below half health.', text='Hits first, bleeds later.', start=('axe', 'stoneskin')),
    'ranger': dict(name='Ranger', hero='Lyra', base=dict(hp=56, atk=15, dfn=9, ini=13, reg=1, int=3, pow=4), grow=dict(hp=8, atk=4, dfn=1.8, ini=.55, reg=.14, int=.35, pow=.8),
                   weapons=('bow', 'dagger', 'sword'), armor=1, shield=False, every=3, lock=(20, 1), sp=(10, .3), point=dict(hp=7, dfn=6), school='nature', gift='Twin shot: 1 in 4 shots looses a second arrow.', text='Kills from where nobody was looking, and knows a herb for every wound.', start=('bow', 'regrowth')),
    'rogue': dict(name='Thief', hero='Shade', base=dict(hp=48, atk=11, dfn=8, ini=15, reg=1, int=2, pow=3), grow=dict(hp=5, atk=1.8, dfn=1.9, ini=.65, reg=.12, int=.3, pow=.7),
                  weapons=('dagger', 'sword', 'bow'), armor=1, shield=False, every=3, lock=(25, 2), sp=(10, .3), point=dict(hp=7, dfn=5), school='dark', gift='Backstab: 1 in 4 hits deals double damage. Opens locks.', text='Every lock is a question with an answer.', start=('dagger', 'venom')),
    'mage': dict(name='Wizard', hero='Merek', base=dict(hp=43, atk=6, dfn=6, ini=10, reg=1, int=9, pow=13), grow=dict(hp=5, atk=1, dfn=1.3, ini=.4, reg=.04, int=1.1, pow=2.1),
                 weapons=('staff', 'dagger'), armor=0, shield=False, every=1, lock=(15, .5), sp=(17, .42), point=dict(hp=4, atk=2.5, dfn=3, int=8, pow=6.5), school='arcane', gift='A new spell every level. Arcane spells have 20% more power.', text='Frail as paper, and just as fond of fire.', start=('staff', 'firebolt')),
    'cleric': dict(name='Cleric', hero='Elia', base=dict(hp=46, atk=9, dfn=10, ini=9, reg=1, int=8, pow=9), grow=dict(hp=6, atk=1.8, dfn=2.6, ini=.4, reg=.15, int=1.0, pow=1.9),
                   weapons=('mace', 'staff'), armor=2, shield=True, every=2, lock=(13, .5), sp=(17, .42), point=dict(hp=6, atk=3, dfn=4, ini=.5, int=6, pow=4.5), school='holy', gift='A new spell every second level. Holy spells have 20% more power.', text='The reason the others are still walking.', start=('mace', 'heal')),
    'necro': dict(name='Necromancer', hero='Vesper', base=dict(hp=43, atk=7, dfn=7, ini=10, reg=1, int=9, pow=11), grow=dict(hp=5, atk=1.2, dfn=1.4, ini=.4, reg=.06, int=1.1, pow=2),
                  weapons=('staff', 'dagger'), armor=0, shield=False, every=1, lock=(19, .5), sp=(17, .42), point=dict(hp=4, atk=2.5, dfn=3, int=8, pow=6.5), school='dark', gift='A new spell every level. Dark spells and every summoned creature have 20% more power.', text='Never travels alone. Not for long.', start=('staff', 'skeleton')),
}

# ------------------------------------------------------------------------------------------------ spells
# poison: share of the power that it takes every turn, turns, and what it always takes, which grows with the level of whoever casts it: so it is worth something in any hands
# kind: dmg, all (every enemy), chain, heal, healall, buff, buffall, curse (one enemy), curseall, regen, regenall, cleanse, revive, summon


def point(cls, k):
    """What a point spent in this attribute gives to a hero of this class."""
    return CLASSES[cls].get('point', {}).get(k, POINT[k])


def per_level(cls, k):
    """What every level gives to a hero of this class, in words."""
    q = CLASSES[cls]['lock'][1] if k == 'lock' else CLASSES[cls]['grow'][k]
    return f'+{q:.0f} per level' if q >= 4 else f'+{q:g} per level'


TIER_LEVEL = {1: 1, 2: 4, 3: 8, 4: 13, 5: 18, 6: 24, 7: 30}


def _sp(name, tier, cost, kind, school, text, **k):
    return dict(name=name, tier=tier, cost=cost, kind=kind, school=school, text=text, rare=k.pop('rare', False), **k)


SPELLS = {
    'firebolt': _sp('Firebolt', 1, 6, 'dmg', 'arcane', 'Fire damage to one enemy.', el='fire', m=1.6),
    'iceshard': _sp('Ice Shard', 1, 6, 'dmg', 'arcane', 'Ice damage to one enemy and slows it (bosses only half).', el='ice', m=1.35, slow=(.25, 2)),
    'heal': _sp('Heal', 1, 9, 'heal', 'holy', 'Heals one ally.', m=1.5, flat=8),
    'stoneskin': _sp('Stone Skin', 1, 6, 'buff', 'nature', 'One ally gains {v}% defense for 4 turns.', stat='dfn', v=.40, turns=4),
    'venom': _sp('Venom', 1, 6, 'dmg', 'dark', 'Poisons one enemy for 5 turns.', el='poison', m=.7, poison=(.42, 5, 2.0)),
    'wolf': _sp('Summon Wolf', 1, 10, 'summon', 'nature', 'Calls a wolf to fight beside you.', what='wolf'),
    'lightning': _sp('Lightning', 2, 9, 'dmg', 'arcane', 'Strikes one enemy. Wild and unpredictable.', el='bolt', m=2.2, var=.4),
    'smite': _sp('Holy Smite', 2, 8, 'dmg', 'holy', 'Holy damage to one enemy. Burns the undead.', el='holy', m=1.6),
    'bless': _sp('Bless', 2, 10, 'buffall', 'holy', 'The whole party gains {v}% attack for 4 turns.', stat='atk', v=.25, turns=4),
    'curse': _sp('Curse', 2, 10, 'curseall', 'dark', 'All enemies lose {v}% attack for 3 turns (bosses {b}%).', stat='atk', v=.20, turns=3),
    'regrowth': _sp('Regrowth', 2, 8, 'regen', 'nature', 'One ally heals every turn for 5 turns.', m=.45, turns=5),
    'cleanse': _sp('Cleanse', 2, 6, 'cleanse', 'holy', 'Removes poison and curses from the whole party.'),
    'skeleton': _sp('Raise Skeleton', 2, 13, 'summon', 'dark', 'A dead soldier rises to serve you.', what='skeleton'),
    'fireball': _sp('Fireball', 3, 16, 'all', 'arcane', 'Fire damage to every enemy.', el='fire', m=1.15),
    'drain': _sp('Life Drain', 3, 13, 'dmg', 'dark', 'Dark damage to one enemy. Heals you for 40% of it.', el='dark', m=1.6, drain=.4, rare=True),
    'haste': _sp('Haste', 3, 12, 'buff', 'arcane', 'One ally acts {v}% more often for 5 turns.', stat='ini', v=.50, turns=5),
    'slow': _sp('Slow', 3, 13, 'curseall', 'arcane', 'All enemies act {v}% less often for 3 turns (bosses {b}%).', stat='ini', v=.25, turns=3),
    'massheal': _sp('Mass Heal', 3, 26, 'healall', 'holy', 'Heals the whole party.', m=.54, flat=5),
    'spider': _sp('Summon Spider', 3, 18, 'summon', 'nature', 'Calls a spider with a poisoned bite.', what='venomspider'),
    'archer': _sp('Raise Archer', 3, 18, 'summon', 'dark', 'A dead archer shoots from behind your lines.', what='skeletonarcher'),
    'blizzard': _sp('Blizzard', 4, 22, 'all', 'arcane', 'Ice damage to every enemy and slows them (bosses only half).', el='ice', m=1.2, slow=(.20, 2)),
    'chain': _sp('Chain Lightning', 4, 22, 'chain', 'arcane', 'Four bolts strike enemies at random.', el='bolt', m=1.35, n=4, rare=True),
    'ward': _sp('Stone Ward', 4, 18, 'buffall', 'nature', 'The whole party gains {v}% defense for 4 turns.', stat='dfn', v=.30, turns=4),
    'hold': _sp('Hold', 4, 15, 'hold', 'arcane', '{v}% chance that one enemy loses its next 2 turns. Bosses are immune.', v=.8, turns=2),
    'troll': _sp('Summon Troll', 4, 27, 'summon', 'nature', 'Calls a troll. It heals as it fights.', what='troll'),
    'resurrect': _sp('Resurrection', 4, 36, 'revive', 'holy', 'Brings a fallen ally back with {v}% health, only while the fight lasts.', v=.40),
    'plague': _sp('Plague', 5, 24, 'all', 'dark', 'Poisons every enemy for 5 turns.', el='poison', m=.45, poison=(.36, 5, 1.7)),
    'circle': _sp('Circle of Life', 5, 27, 'regenall', 'nature', 'The whole party heals every turn for 4 turns.', m=.28, turns=4, rare=True),
    'golem': _sp('Summon Golem', 5, 34, 'summon', 'arcane', 'A giant of stone, slow and very tough, fights for you.', what='golem'),
    'wraith': _sp('Call Wraith', 5, 32, 'summon', 'dark', 'It drains the life of your enemies from afar.', what='wraith'),
    'meteor': _sp('Meteor Storm', 6, 38, 'all', 'arcane', 'Heavy fire damage to every enemy.', el='fire', m=1.75),
    'disintegrate': _sp('Disintegrate', 6, 36, 'dmg', 'arcane', 'Terrible dark damage to one enemy.', el='dark', m=3.7, rare=True),
    'timewarp': _sp('Time Warp', 6, 36, 'buffall', 'arcane', 'The whole party acts {v}% more often for 4 turns.', stat='ini', v=.35, turns=4, rare=True),
    'skeletonking': _sp('Call Skeleton King', 6, 46, 'summon', 'dark', 'A dead king fights for you, and sometimes strikes twice.', what='skeletonking'),
    'divine': _sp('Divine Light', 7, 50, 'healall', 'holy', 'Heals the whole party greatly and removes poison and curses.', m=1.1, flat=15, cleanse=True),
    'judgement': _sp('Judgement', 7, 44, 'all', 'holy', 'Holy damage to every enemy. Burns the undead.', el='holy', m=1.75, rare=True),
    'phoenix': _sp('Call Phoenix', 7, 58, 'summon', 'holy', 'It rains fire from above, and comes back once from its ashes.', what='phoenix', rare=True),
    'dragon': _sp('Summon Dragon', 7, 64, 'summon', 'arcane', 'The greatest of all summons: a red dragon, claws and fire.', what='reddragon', rare=True),
}
for _k, _s in SPELLS.items():
    _s['id'] = _k
MAX_RANK = 5
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V']
SCHOOL_NAME = dict(arcane='Arcane', holy='Holy', dark='Dark', nature='Nature')
ELEMENT = dict(phys='weapons', fire='fire', ice='ice', bolt='lightning', poison='poison', holy='holy', dark='dark')


CURSE_BOSS = .6      # share of a curse that falls on a master
ON_HIT = dict(venom=.50, ice=.45)       # how often a weapon that poisons or freezes does it


def rank_adds(sid):
    """What every rank after the first one adds to a spell. Nothing when there is nothing to improve: then it has only one rank."""
    return dict(cleanse=0, buff=.08, buffall=.08, curseall=.08, revive=.12, hold=.06).get(SPELLS[sid]['kind'], .18)


def max_rank(sid):
    return MAX_RANK if rank_adds(sid) else 1


def mastery(cls, sid):
    """Everybody is better with the spells of the own school, and necromancers with any summoned creature."""
    s = SPELLS[sid]
    return 1.2 if rank_adds(sid) and (CLASSES[cls]['school'] == s['school'] or cls == 'necro' and s['kind'] == 'summon') else 1.0


def spell_mult(sid, rank=1, cls=None):
    return (1 + rank_adds(sid) * (rank - 1)) * (mastery(cls, sid) if cls else 1.0)


def spell_effect(sid, rank=1, cls=None):
    """Size of a blessing, a curse or a resurrection, or the chance of holding an enemy."""
    return min(1.0, SPELLS[sid]['v'] * spell_mult(sid, rank, cls))


def rank_text(sid):
    """What a higher rank is good for."""
    k = SPELLS[sid]['kind']
    n = f'{rank_adds(sid):.0%}'
    return 'It has only one rank.' if max_rank(sid) == 1 else 'Every rank: ' + (f'{n} more health.' if k == 'revive' else '5% more chance.' if k == 'hold' else f'{n} stronger.' if k in ('buff', 'buffall', 'curseall') else f'{n} more power.')


def spell_text(sid, rank=1, cls=None):
    """What a spell does, with the numbers of whoever casts it."""
    s = SPELLS[sid]
    v = spell_effect(sid, rank, cls) if 'v' in s else 0
    return s['text'].format(v=round(v * 100), b=round(v * CURSE_BOSS * 100))


# ------------------------------------------------------------------------------------------------ items
SLOTS = ['weapon', 'shield', 'helm', 'armor', 'gloves', 'boots', 'amulet', 'ring']
SLOT_NAME = dict(weapon='Weapon', shield='Shield', helm='Helm', armor='Armor', gloves='Gloves', boots='Boots', amulet='Amulet', ring='Ring')
RARITY = ['common', 'fine', 'rare', 'epic', 'set', 'legendary']
RARITY_NAME = dict(common='Common', fine='Fine', rare='Rare', epic='Epic', set='Set item', legendary='Legendary')
RARITY_COLOR = dict(common=(236, 228, 208), fine=(140, 214, 120), rare=(120, 176, 255), epic=(214, 140, 255), set=(110, 236, 190), legendary=(255, 176, 70))
RARITY_MAIN = dict(common=1.0, fine=1.12, rare=1.26, epic=1.42, set=1.46, legendary=1.95)
LEGEND = 2.0        # size of what a legendary thing adds; there are one or two in a whole game, with luck
RARITY_PRICE = dict(common=2, fine=7, rare=40, epic=105, set=90, legendary=200)      # a rare sword costs what some fifty fights give
RARITY_SELL = dict(common=12, fine=28, rare=70, epic=140, set=170, legendary=300)
KIND_ARMOR = ['cloth', 'light', 'heavy']
WEAPON = {  # attack, spell power, intelligence, initiative, name by quality of the smith (low level to high level)
    'sword': (1.0, 0, 0, 0, ['Short Sword', 'Longsword', 'Broadsword', 'Knight Sword', 'Runed Sword', 'Greatblade']),
    'axe': (1.13, 0, 0, -.5, ['Hatchet', 'Battle Axe', 'War Axe', 'Bearded Axe', 'Executioner Axe', 'Royal Axe']),
    'mace': (1.03, .12, 0, 0, ['Club', 'Mace', 'Flanged Mace', 'Morning Star', 'War Hammer', 'Sunhammer']),
    'dagger': (.84, 0, 0, 1.0, ['Knife', 'Dagger', 'Stiletto', 'Kris', 'Assassin Blade', 'Voidfang']),
    'staff': (.45, .57, .30, 0, ['Walking Staff', 'Oak Staff', 'Runed Staff', 'Crystal Staff', 'Archmage Staff', 'Staff of Ages']),
    'bow': (1.0, 0, 0, .4, ['Short Bow', 'Hunting Bow', 'Longbow', 'Composite Bow', 'War Bow', 'Dragonbone Bow']),
}
ARMOR = {  # defense weight; names by kind
    'armor': (4.2, dict(cloth=['Robe', 'Woven Robe', 'Silk Robe', 'Runed Robe', 'Archmage Robe'], light=['Leather Jerkin', 'Studded Leather', 'Hunter Coat', 'Shadow Coat', 'Wyvern Coat'], heavy=['Chain Shirt', 'Scale Mail', 'Breastplate', 'Full Plate', 'Royal Plate'])),
    'helm': (2.1, dict(cloth=['Hood', 'Wool Cowl', 'Silk Cowl', 'Runed Circlet', 'Archmage Circlet'], light=['Leather Cap', 'Studded Cap', 'Hunter Hood', 'Shadow Hood', 'Wyvern Hood'], heavy=['Iron Cap', 'Bascinet', 'Great Helm', 'Winged Helm', 'Royal Helm'])),
    'gloves': (1.5, dict(cloth=['Wraps', 'Wool Gloves', 'Silk Gloves', 'Runed Gloves', 'Archmage Gloves'], light=['Leather Gloves', 'Studded Gloves', 'Hunter Gloves', 'Shadow Gloves', 'Wyvern Gloves'], heavy=['Chain Gloves', 'Iron Gauntlets', 'Steel Gauntlets', 'Plate Gauntlets', 'Royal Gauntlets'])),
    'boots': (1.5, dict(cloth=['Sandals', 'Soft Shoes', 'Silk Shoes', 'Runed Shoes', 'Archmage Shoes'], light=['Leather Boots', 'Studded Boots', 'Hunter Boots', 'Shadow Boots', 'Wyvern Boots'], heavy=['Iron Boots', 'Chain Boots', 'Steel Greaves', 'Plate Greaves', 'Royal Greaves'])),
    'shield': (3.0, dict(heavy=['Wooden Shield', 'Round Shield', 'Kite Shield', 'Tower Shield', 'Royal Shield'])),
}
KIND_DEF = dict(cloth=.55, light=.78, heavy=1.0)
AFFIX = {  # stat: (size at level 1, prefixes, suffixes)
    'hp': (5.5, ['Sturdy', 'Stalwart', 'Undying'], ['of the Bear', 'of Life', 'of the Mammoth']), 'atk': (1.5, ['Keen', 'Savage', 'Merciless'], ['of Wounding', 'of Wrath', 'of the Slayer']),
    'dfn': (1.6, ['Hardened', 'Guarded', 'Adamant'], ['of the Turtle', 'of the Wall', 'of the Keep']), 'ini': (1.2, ['Quick', 'Swift', 'Blinding'], ['of the Hare', 'of the Fox', 'of the Wind']),
    'reg': (.55, ['Mending', 'Healing', 'Renewing'], ['of Mending', 'of the Troll', 'of the Hydra']), 'int': (1.15, ['Wise', 'Learned', 'Omniscient'], ['of the Mind', 'of the Sage', 'of the Archive']),
    'pow': (1.6, ['Glowing', 'Arcane', 'Eldritch'], ['of Embers', 'of Sorcery', 'of the Spellweaver']),
}
FX_NAME = dict(fire='burns: +{0}% fire damage', ice=f'freezes: {ON_HIT["ice"]:.0%} chance to slow the target, never bosses', venom=f'{ON_HIT["venom"]:.0%} chance to poison with every hit', leech='drains {0}% of the damage as health', crit='+{0}% chance of double damage',
               lock='+{0}% to open locks', resfire='{0}% less fire damage', respoison='immune to poison', spdmg='+{0}% power of harmful spells', heal='+{0}% power of healing spells', thorns='returns {0}% of melee damage', spcost='spells cost {0}% less')
FX_WEAPON = [('fire', 18, 'Flaming', 'of Flame'), ('ice', 1, 'Frozen', 'of Frost'), ('venom', 1, 'Venomous', 'of Venom'), ('leech', 9, 'Vampiric', 'of the Leech'), ('crit', 10, 'Deadly', 'of Precision')]
FX_STAFF = [('spdmg', 10, 'Devastating', 'of Devastation'), ('heal', 12, 'Blessed', 'of the Saint'), ('spcost', 9, 'Tireless', 'of Patience')]      # nobody hits with a staff
FX_OTHER = [('lock', 8, 'Nimble', 'of Lockpicking'), ('resfire', 25, 'Fireproof', 'of the Salamander'), ('respoison', 1, 'Pure', 'of Purity'), ('spdmg', 8, 'Burning', 'of Devastation'), ('heal', 12, 'Blessed', 'of the Saint'), ('thorns', 15, 'Thorned', 'of Thorns')]
LEGENDS = [  # name, slot, kind, stats (x affix size), effects, minimum level, line
    ('Widowmaker', 'weapon', 'axe', dict(atk=1.6, hp=2, ini=1), dict(leech=14), 6, 'It never needed a sharpening stone.'), ("Wyrmtooth Dagger", 'weapon', 'dagger', dict(atk=1.4, ini=2, hp=2), dict(venom=1, crit=16), 5, 'Pulled from a jaw that was still biting.'),
    ('Frostbrand', 'weapon', 'sword', dict(atk=1.6, dfn=1.6, hp=2, ini=1.2), dict(ice=1, crit=8), 12, 'Snow does not melt on it.'), ('Emberheart', 'weapon', 'sword', dict(atk=1.8, reg=1.5, hp=2.4, ini=1), dict(fire=35), 20, 'Warm to the touch, even now.'),
    ('Dawnhammer', 'weapon', 'mace', dict(atk=1.3, pow=1.6, hp=2.2, ini=1), dict(heal=25), 12, 'The dead turn their faces from it.'), ('Stormcaller', 'weapon', 'staff', dict(pow=1.8, int=1.4, hp=1.3, ini=.8), dict(spdmg=18), 14, 'It hums before the weather does.'),
    ('The Quiet Reed', 'weapon', 'staff', dict(pow=1.4, int=2.4, hp=1.5, ini=1), dict(spcost=20), 8, 'Its last owner has not spoken since.'), ("Widow's Kiss", 'weapon', 'bow', dict(atk=1.6, ini=1.8, hp=2), dict(venom=1), 10, 'Strung with spider silk.'),
    ('Farsong', 'weapon', 'bow', dict(atk=2.0, ini=1.6, hp=2), dict(crit=18), 24, 'You hear it after you are hit.'), ('Oathkeeper', 'shield', 'heavy', dict(dfn=2, hp=2.4), dict(thorns=30), 10, 'Whoever breaks the oath, breaks on it.'),
    ('The Taken Crown', 'helm', 'cloth', dict(pow=1.6, int=1.6, hp=2, ini=1.4), dict(spdmg=10), 5, 'It was not given. It was taken off.'), ('Heart of the Mountain', 'amulet', '', dict(hp=2.6, reg=2), dict(resfire=30), 16, 'It beats. Slowly.'),
    ('Ring of the Second Dawn', 'ring', '', dict(int=1.2, reg=2.6, hp=2.4, ini=1.4), dict(heal=20), 18, 'Morning came twice that day.'), ('Fingers of the Magpie', 'gloves', 'light', dict(ini=2, atk=1, hp=1.8), dict(lock=25), 6, 'They twitch near silver.'),
    ('Boots of the Long Road', 'boots', 'light', dict(ini=2.6, hp=1.6), dict(respoison=1), 9, 'The soles are still new.'), ('Kingsbane', 'weapon', 'sword', dict(atk=2.2, ini=1.4, hp=2), dict(leech=12, crit=12), 32, 'Three crowns. One blade.'),
]
TROPHIES = dict(    # one of a kind: what the master of each landmark guards, by land. Rings and amulets, so anybody can wear them
    vale=("Morgrave's Broken Oath", 'ring', dict(dfn=1.6, hp=1.8), dict(thorns=20), 9, 'It gets tighter when you lie.'),
    greywood=("The Miser's Lucky Coin", 'amulet', dict(ini=1.6, hp=1.6), dict(lock=25), 14, 'It always lands on the same side. Never yours.'),
    mire=('The Drowned Bell', 'amulet', dict(int=2.0, pow=1.5), dict(spcost=15), 19, 'Hold it to your ear. Somebody is still ringing it.'),
    sands=('Coil of Sithra', 'ring', dict(atk=1.9, ini=1.8), dict(venom=1, respoison=1), 24, 'You put it on the other finger, did you not?'),
    empire=('The Ninth Seal', 'ring', dict(hp=2.4, dfn=1.8, reg=1.2), dict(resfire=25), 29, 'The order it carries is four hundred years old, and still valid.'),
    teeth=("Eirik's Wedding Ring", 'ring', dict(pow=2.0, int=1.8), dict(spdmg=15, spcost=10), 34, 'It is still cold on the inside.'),
    ash=("Karrox's Last Breath", 'amulet', dict(atk=1.8, pow=1.8, hp=1.0), dict(leech=8, crit=8), 39, 'It breathes out. It has never breathed in.'),
    maw=("Pyrrha's Ember", 'amulet', dict(hp=1.8, atk=1.6, pow=1.6, ini=1.2), dict(fire=25, resfire=40, spdmg=12), 41, 'A gift from her father. It is looking for him.'))
SETS = {  # each: what every worn piece adds (percent), full: extra with all of them. shop: sold by smiths; the others are only found
    # -- sold in shops
    'militia': dict(name='Militia Set', kind='heavy', lv=(1, 10), shop=True, pieces=dict(helm='Militia Cap', armor='Militia Mail', boots='Militia Boots', shield='Militia Shield'), stats=('hp', 'dfn'),
                    each=dict(hp=2), full=dict(hp=6, dfn=10), text='Issued once. Mended forty times.'),
    'apprentice': dict(name="Apprentice's Set", kind='cloth', lv=(1, 10), shop=True, pieces=dict(helm='Apprentice Hood', armor='Apprentice Robe', gloves='Apprentice Gloves', ring='Apprentice Ring'), stats=('int', 'pow'),
                       each=dict(int=3), full=dict(pow=10, spcost=8), text='There is a name sewn inside. It has been crossed out.'),
    'dwarven': dict(name='Dwarven Set', kind='heavy', lv=(8, 24), shop=True, wkind='axe', pieces=dict(weapon='Dwarven Axe', helm='Dwarven Helm', armor='Dwarven Mail', gloves='Dwarven Fists', boots='Dwarven Boots', shield='Dwarven Shield'), stats=('dfn', 'hp'),
                    each=dict(dfn=2, hp=1), full=dict(dfn=12, hp=10, thorns=15), text='Every rivet has a name, and every name has a song.'),
    'elven': dict(name='Elven Set', kind='light', lv=(8, 24), shop=True, wkind='bow', pieces=dict(weapon='Elven Bow', helm='Elven Hood', armor='Elven Cloak', gloves='Elven Bracers', boots='Elven Boots'), stats=('atk', 'ini'),
                  each=dict(ini=3), full=dict(ini=10, atk=10, crit=10), text='It weighs less than the reason for wearing it.'),
    'magus': dict(name='Regalia of the Magi', kind='cloth', lv=(10, 28), shop=True, pieces=dict(helm='Magus Turban', armor='Magus Robe', gloves='Magus Wraps', boots='Magus Slippers', amulet='Magus Lens'), stats=('int', 'pow'),
                  each=dict(int=3), full=dict(int=10, pow=10, spcost=12), text='Do not look through the lens at night.'),
    # -- only in chests or on enemies
    'wolf': dict(name='Wolfpelt Set', kind='light', lv=(3, 14), pieces=dict(helm='Wolfpelt Hood', armor='Wolfpelt Coat', gloves='Wolfclaw Gloves', boots='Wolfstep Boots'), stats=('atk', 'ini'),
                 each=dict(atk=2, ini=2), full=dict(atk=12, hp=18, ini=8, crit=12, leech=6), text='Hunt as one, or not at all.'),
    'barrow': dict(name="Barrow King's Regalia", kind='cloth', lv=(3, 16), pieces=dict(helm='Barrow Crown', armor='Grave Robe', amulet='Barrow Amulet', ring='Signet of the Barrow'), stats=('pow', 'int'),
                   each=dict(pow=3, hp=3), full=dict(int=10, pow=12, hp=32, dfn=30, ini=10, spdmg=12), text='What is buried is only waiting.'),
    'captain': dict(name="The Drowned Captain's Garb", kind='light', lv=(9, 24), pieces=dict(helm="Captain's Hat", armor="Captain's Coat", gloves="Captain's Cuffs", boots="Captain's Boots", ring="Captain's Signet"), stats=('hp', 'atk'),
                    each=dict(hp=3), full=dict(atk=14, hp=12, ini=8, lock=20, respoison=1), text='The sea gave everything back, except the captain.'),
    'sentinel': dict(name="Sentinel's Plate", kind='heavy', lv=(9, 24), pieces=dict(helm='Sentinel Helm', armor='Sentinel Breastplate', gloves='Sentinel Gauntlets', boots='Sentinel Greaves', shield='Sentinel Shield'), stats=('dfn', 'hp'),
                     each=dict(dfn=3), full=dict(dfn=16, hp=18, thorns=25, reg=60), text='He stood here for a hundred winters.'),
    'sun': dict(name='Vestments of the Sun King', kind='cloth', lv=(16, 30), pieces=dict(helm='Sun Mask', armor='Sun Vestment', amulet='Eye of Ahkmat', ring='Scarab Ring'), stats=('pow', 'hp'),
                each=dict(pow=3, hp=2), full=dict(pow=14, hp=18, heal=30, resfire=30, reg=80), text='It is always warm, as if somebody had just taken it off.'),
    'storm': dict(name='Regalia of Storms', kind='cloth', lv=(14, 32), pieces=dict(helm='Storm Circlet', armor='Storm Robe', gloves='Storm Gloves', boots='Storm Shoes', amulet='Eye of the Storm'), stats=('pow', 'int'),
                  each=dict(hp=3, pow=2), full=dict(pow=14, hp=30, dfn=30, ini=20, spdmg=22, spcost=15), text='Hold your breath. Count to three.'),
    'night': dict(name='Nightshade Set', kind='light', lv=(15, 32), pieces=dict(helm='Nightshade Hood', armor='Nightshade Coat', gloves='Nightshade Gloves', boots='Nightshade Boots', ring='Nightshade Ring'), stats=('atk', 'ini'),
                  each=dict(atk=2, ini=2), full=dict(atk=14, hp=22, ini=14, crit=22, venom=1, lock=15), text='The last thing you see is nothing.'),
    'saint': dict(name="Saint's Vestments", kind='heavy', lv=(15, 32), pieces=dict(helm="Saint's Helm", armor="Saint's Mail", gloves="Saint's Gauntlets", boots="Saint's Greaves", amulet="Saint's Tear"), stats=('pow', 'hp'),
                  each=dict(hp=2, int=2, pow=2), full=dict(pow=14, hp=14, ini=8, heal=35, reg=100, spcost=15), text='She forgave everyone but herself.'),
    'titan': dict(name='Titan Set', kind='heavy', lv=(20, 38), pieces=dict(helm='Titan Horns', armor='Titan Harness', gloves='Titan Fists', boots='Titan Stompers', ring='Titan Band'), stats=('atk', 'hp'),
                  each=dict(hp=3, atk=2), full=dict(atk=20, hp=14, ini=10, reg=60, leech=8), text='Made for hands twice the size of yours.'),
    'ashlord': dict(name="Ashlord's Harness", kind='heavy', lv=(27, 45), wkind='sword', pieces=dict(weapon="Ashlord's Blade", helm="Ashlord's Horns", armor="Ashlord's Harness", gloves="Ashlord's Talons", boots="Ashlord's Spurs"), stats=('atk', 'dfn'),
                    each=dict(atk=3, hp=2), full=dict(atk=20, hp=18, dfn=10, fire=35, leech=10, resfire=40), text='It was made for one battle. The battle is not over.'),
    'dragon': dict(name='Dragon Set', kind='scale', lv=(26, 45), pieces=dict(helm='Dragon Helm', armor='Dragon Scales', gloves='Dragon Claws', boots='Dragon Talons', amulet='Dragon Heart', ring='Dragon Eye'), stats=('hp', 'dfn'), extra=True,
                   each=dict(hp=3, atk=3, pow=3, dfn=2), full=dict(hp=15, atk=18, pow=18, dfn=12, ini=12, resfire=40, fire=25), text='Six pieces. One of them still beats.'),
}
OWNED = {}      # set -> pieces that the party already has; chests and enemies tend to complete them


POTIONS = {
    'heal1': dict(name='Minor Healing Potion', kind='heal', v=40, price=25, lv=1, color=(226, 60, 50), text='Restores 40 health.'), 'heal2': dict(name='Healing Potion', kind='heal', v=110, price=70, lv=6, color=(226, 60, 50), text='Restores 110 health.'),
    'heal3': dict(name='Greater Healing Potion', kind='heal', v=250, price=165, lv=15, color=(240, 70, 60), text='Restores 250 health.'), 'heal4': dict(name='Supreme Healing Potion', kind='heal', v=520, price=360, lv=26, color=(255, 90, 70), text='Restores 520 health.'),
    'mana1': dict(name='Minor Mana Potion', kind='mana', v=12, price=50, lv=1, color=(70, 120, 226), text='Restores 12 spell points.'), 'mana2': dict(name='Mana Potion', kind='mana', v=24, price=150, lv=6, color=(70, 120, 226), text='Restores 24 spell points.'),
    'mana3': dict(name='Greater Mana Potion', kind='mana', v=40, price=360, lv=15, color=(80, 140, 240), text='Restores 40 spell points.'), 'mana4': dict(name='Supreme Mana Potion', kind='mana', v=60, price=750, lv=26, color=(100, 160, 255), text='Restores 60 spell points.'),
    'antidote': dict(name='Antidote', kind='cure', v=0, price=22, lv=1, color=(120, 206, 90), text='Cures poison.'), 'might': dict(name='Potion of Might', kind='buff', stat='atk', v=.35, turns=6, price=70, lv=3, color=(240, 140, 50), text='35% more attack and spell power for 6 turns.'),
    'stone': dict(name='Potion of Stone', kind='buff', stat='dfn', v=.40, turns=6, price=70, lv=3, color=(170, 160, 146), text='40% more defense for 6 turns.'), 'speed': dict(name='Potion of Speed', kind='buff', stat='ini', v=.40, turns=4, price=90, lv=5, color=(250, 226, 90), text='Acts 40% more often for 4 turns.'),
    'elixir': dict(name='Elixir', kind='full', v=0, price=900, lv=99, color=(214, 140, 255), text='Restores all health and spell points.'), 'phoenix': dict(name='Phoenix Feather', kind='revive', v=.5, price=2400, lv=99, color=(255, 150, 50), text='Brings a fallen hero back with half health.'),
}
AMMO = {'arrow': dict(name='Arrows', price=1.0, text='A bow without them is a stick.'), 'poison': dict(name='Poisoned Arrows', price=3.5, text='Each hit poisons the target.')}
MAX_AMMO = 120


def affix_size(stat, lv):
    base = AFFIX[stat][0]
    return base * (1 + .055 * (lv - 1)) if stat == 'ini' else base * S(lv) ** (.92 if stat == 'reg' else 1)


_uid = [0]


def new_uid():
    _uid[0] += 1
    return _uid[0]


def _quality(names, lv, top=40):
    return names[min(len(names) - 1, int((lv - 1) / top * len(names)))]


OWN = .9        # how often a find is just what the hero it was meant for wears. Each find is meant for one of the four, whoever it is: all of them find as much


def suits(cls, slot, kind):
    """Whether this is what a hero of this class wears. Not the same as can_use: a knight can put on a robe too, but nobody would look for a knight to give it to."""
    c = CLASSES[cls]
    if slot == 'weapon':
        return kind in c['weapons']
    if slot == 'shield':
        return c['shield']
    return slot not in ARMOR or kind not in KIND_ARMOR or KIND_ARMOR.index(kind) == c['armor']


def make_item(lv, rarity=None, slot=None, kind=None, rng=random, luck=0.0, want=None, shop=False):
    """Random piece of equipment of the given level. want: the class of the hero it is meant for."""
    lv = max(1, int(lv))
    if rarity is None:
        rarity = roll_rarity(rng, luck)
    if want and rng.random() >= OWN:
        want = None
    if rarity == 'legendary':
        pool = [l for l in LEGENDS if l[5] <= lv + 2 and (slot is None or l[1] == slot)]
        if want:
            pool = [l for l in pool if suits(want, l[1], l[2])] or pool
        if pool:
            n, sl, kd, st, fx, _, line = rng.choice(pool)
            it = _base(max(lv, _), sl, kd, rarity)
            for s, m in st.items():
                it['stats'][s] = it['stats'].get(s, 0) + affix_size(s, it['lv']) * m * LEGEND
            it.update(name=n, fx=dict(fx), text=line)
            return _finish(it)
        rarity = 'epic'
    if rarity == 'set':
        q = pick_set(rng, lv, slot, shop, want)
        if q:
            return make_set_item(*q, lv)
        rarity = 'epic' if not shop else 'rare'
    if slot is None:
        slot = rng.choices(SLOTS, [30, 10 if not want or CLASSES[want]['shield'] else 0, 11, 14, 9, 9, 8, 9])[0]
    if slot in ('amulet', 'ring') and rarity == 'common':
        rarity = 'fine'
    if kind is None:
        if slot == 'weapon':
            a = CLASSES[want]['weapons'] if want else list(WEAPON)
            kind = rng.choice([a[0], *a] if want else a)            # the first one is the favourite
        elif slot == 'shield':
            kind = 'heavy'
        elif slot in ARMOR:
            kind = KIND_ARMOR[CLASSES[want]['armor']] if want else rng.choice(KIND_ARMOR)
        else:
            kind = ''
    it = _base(lv, slot, kind, rarity)
    n = dict(common=0, fine=1, rare=2, epic=3)[rarity] + (1 if slot in ('amulet', 'ring') else 0)
    names, power = [], dict(common=1, fine=1.0, rare=1.12, epic=1.28)[rarity]
    pool = {'weapon': dict(sword='atk atk hp ini dfn reg', axe='atk atk hp hp reg', mace='atk hp pow int dfn', dagger='atk ini ini hp', staff='pow pow int int hp reg', bow='atk atk ini ini hp')[kind].split() if slot == 'weapon' else [],
            'other': dict(cloth='pow int int hp dfn reg pow', light='atk ini hp dfn reg atk', heavy='hp dfn atk reg hp int')}
    choices = pool['weapon'] if slot == 'weapon' else pool['other'].get(kind, '').split() or list(STATS)
    fxs = FX_STAFF if kind == 'staff' else FX_WEAPON if slot == 'weapon' else FX_OTHER
    for _i in range(n):
        if rarity in ('rare', 'epic') and not it['fx'] and rng.random() < (.30 if rarity == 'rare' else .55):
            f = rng.choice(fxs)
            it['fx'][f[0]] = f[1] if f[1] == 1 else int(round(f[1] * rng.uniform(.8, 1.25) * power))
            names.append((f[2], f[3]))
            continue
        s = rng.choice(choices)
        while names and s in it['aff'] and len(set(choices)) > len(it['aff']):
            s = rng.choice(choices)
        v = affix_size(s, lv) * power * rng.uniform(.85, 1.2) * (1.25 if slot in ('amulet', 'ring') else 1)
        it['aff'][s] = 1
        it['stats'][s] = it['stats'].get(s, 0) + v
        q = AFFIX[s]
        t = 0 if lv < 12 else 1 if lv < 26 else 2
        names.append((q[1][t], q[2][t]))
    base = it['name']
    if names:
        base = names[0][0] + ' ' + base if len(names) == 1 and rng.random() < .5 or len(names) > 1 else base + ' ' + names[0][1]
        if len(names) > 1:
            base += ' ' + names[1][1]
    it['name'] = base
    return _finish(it)


def make_trophy(land):
    n, slot, st, fx, lv, line = TROPHIES[land]
    it = _base(lv, slot, '', 'legendary')
    for s, m in st.items():
        it['stats'][s] = it['stats'].get(s, 0) + affix_size(s, lv) * m * 1.35
    it.update(name=n, fx=dict(fx), text=line)
    return _finish(it)


def _base(lv, slot, kind, rarity, main=None):
    it = dict(id=new_uid(), slot=slot, kind=kind, lv=lv, rarity=rarity, stats={}, fx={}, aff={}, set=None, text='')
    m = (main or RARITY_MAIN[rarity]) * S(lv)
    if slot == 'weapon':
        a, p, i, n, names = WEAPON[kind]
        it['stats']['atk'] = 6.2 * a * m
        if p:
            it['stats']['pow'] = 6.2 * p * m
        if i:
            it['stats']['int'] = 6.2 * i * m
        if n:
            it['stats']['ini'] = n * 1.6 * (1 + .05 * lv)
        it['name'] = _quality(names, lv)
    elif slot in ARMOR:
        w, names = ARMOR[slot]
        it['stats']['dfn'] = w * KIND_DEF.get(kind, 1) * m
        if kind in ('cloth', 'scale'):
            it['stats']['int'] = w * .22 * m
        it['name'] = _quality(names.get(kind) or names['heavy'], lv)
    else:
        it['name'] = SLOT_NAME[slot] if slot == 'ring' else 'Amulet'
    return it


def _finish(it):
    it.pop('aff', None)
    it['stats'] = {s: (int(round(v)) or (1 if v > 0 else -1)) for s, v in it['stats'].items() if abs(v) > .05}
    it['price'] = item_price(it)
    return it


def set_bonus(key, n):
    """Percentages and effects with n pieces on."""
    q = SETS[key]
    b = {s: v * n for s, v in q['each'].items()}
    if n >= len(q['pieces']):
        for s, v in q['full'].items():
            b[s] = b.get(s, 0) + v
    return b


def pick_set(rng, lv, slot=None, shop=False, want=None):
    """A set for this level that suits whoever it is meant for, better one that the party has already begun, and a piece that is still missing."""
    pool = [k for k, q in SETS.items() if q['lv'][0] <= lv <= q['lv'][1] and bool(q.get('shop')) == shop and (slot is None or slot in q['pieces'])]
    if want:
        pool = [k for k in pool if suits(want, 'armor', SETS[k]['kind'])] or pool
    if not pool:
        return None
    k = rng.choices(pool, [1 + (3 if 0 < len(OWNED.get(q, ())) < len(SETS[q]['pieces']) else 0) for q in pool])[0]
    a = [s for s in SETS[k]['pieces'] if s not in OWNED.get(k, ())]
    return k, slot or (rng.choice(a) if a and rng.random() < .8 else rng.choice(list(SETS[k]['pieces'])))


def make_set_item(key, slot, lv):
    q = SETS[key]
    lv = max(q['lv'][0], min(q['lv'][1], lv))
    it = _base(lv, slot, q['kind'] if slot in ARMOR else q.get('wkind', '') if slot == 'weapon' else '', 'set', 1.30 if q.get('shop') else None)
    if q.get('extra') and slot in ARMOR:
        it['stats']['dfn'] = ARMOR[slot][0] * RARITY_MAIN['set'] * S(lv) * .92
    if slot == 'shield':
        it['kind'] = 'heavy'
    for s in q['stats']:
        it['stats'][s] = it['stats'].get(s, 0) + affix_size(s, lv) * 1.4
    if slot in ('amulet', 'ring'):
        for s in ('atk', 'pow') if key == 'dragon' else q['stats'][:1]:
            it['stats'][s] = it['stats'].get(s, 0) + affix_size(s, lv) * .9
    it.update(name=q['pieces'][slot], set=key, text=q['text'])
    return _finish(it)


def roll_rarity(rng=random, luck=0.0):
    """luck 0: ordinary enemy; 1: strong enemy or good chest; 2.5: boss."""
    w = [58 / (1 + luck * 1.6), 28, 10.5 * (1 + luck * 1.3), 2.0 * (1 + luck * 1.6), .7 * (1 + luck * 1.4), .04 * (1 + luck * 2.5)]
    return rng.choices(RARITY, w)[0]


PRICE = 95
SLOT_PRICE = dict(weapon=1.6, armor=1.5, shield=1.1, helm=.9, gloves=.75, boots=.75, amulet=1.0, ring=1.0)


def item_price(it):
    return int(round(PRICE * SLOT_PRICE[it['slot']] * S(it['lv']) * (20 if it['set'] and SETS[it['set']].get('shop') else RARITY_PRICE[it['rarity']]) / 5.0)) * 5


def sell_price(it):
    return max(1, int(SLOT_PRICE[it['slot']] * S(it['lv']) * thrift(it['lv']) * RARITY_SELL[it['rarity']]))


def can_use(cls, it):
    c = CLASSES[cls]
    if it['slot'] == 'weapon':
        return it['kind'] in c['weapons']
    if it['slot'] == 'shield':
        return c['shield']
    if it['slot'] in ARMOR:
        return it['kind'] not in KIND_ARMOR or KIND_ARMOR.index(it['kind']) <= c['armor']
    return True


# ------------------------------------------------------------------------------------------------ heroes
class Hero:
    def __init__(self, cls, name=None):
        c = CLASSES[cls]
        self.cls, self.name, self.level, self.xp = cls, name or c['hero'], 1, 0
        self.pts = {s: 0 for s in POINT}
        self.spells = {c['start'][1]: 1}
        self.gear = {s: None for s in SLOTS}
        self.free, self.picks = 0, 0          # unspent points and spell choices
        self.gear['weapon'] = _finish(_base(1, 'weapon', c['start'][0], 'common'))
        self.gear['armor'] = _finish(_base(1, 'armor', KIND_ARMOR[c['armor']], 'common'))
        self._cache = None
        self.hp, self.sp = float(self.maxhp), float(self.maxsp)

    # -- numbers
    def base(self, s):
        c = CLASSES[self.cls]
        return c['base'][s] + c['grow'][s] * (self.level - 1) + self.pts[s] * point(self.cls, s)

    def set_count(self):
        n = {}
        for it in self.gear.values():
            if it and it['set']:
                n[it['set']] = n.get(it['set'], 0) + 1
        return n

    def totals(self):
        if self._cache is None:
            st, fx, pc = {s: self.base(s) for s in STATS}, {}, {}
            for it in self.gear.values():
                if it:
                    for s, v in it['stats'].items():
                        st[s] += v
                    for f, v in it['fx'].items():
                        fx[f] = max(fx.get(f, 0), v) if v == 1 else fx.get(f, 0) + v
            for k, n in self.set_count().items():
                for s, v in set_bonus(k, n).items():
                    if s in st:
                        pc[s] = pc.get(s, 0) + v
                    else:
                        fx[s] = max(fx.get(s, 0), v) if v == 1 else fx.get(s, 0) + v
            for s, v in pc.items():
                st[s] *= 1 + v / 100
            self._cache = ({s: max(0, v) for s, v in st.items()}, fx)
        return self._cache

    def changed(self):
        self._cache = None
        self.hp, self.sp = min(self.hp, self.maxhp), min(self.sp, self.maxsp)

    def stat(self, s):
        return self.totals()[0][s]

    def fx(self, f):
        return self.totals()[1].get(f, 0)

    @property
    def maxhp(self):
        return int(round(self.stat('hp')))

    @property
    def maxsp(self):
        a, b = CLASSES[self.cls]['sp']
        return int(round(a + self.stat('int') * b))

    @property
    def alive(self):
        return self.hp > 0

    @property
    def weapon_kind(self):
        w = self.gear['weapon']
        return w['kind'] if w else 'fist'

    @property
    def ranged(self):
        return self.weapon_kind == 'bow'

    def lock(self):
        """Skill with locks: the chance, in percent, to open an ordinary chest."""
        a, b = CLASSES[self.cls]['lock']
        return a + b * (self.level - 1) + self.pts['lock'] * POINT['lock'] + self.fx('lock')

    # -- levels
    def add_xp(self, n):
        """Returns how many levels were gained."""
        up = 0
        self.xp += int(n)
        while self.xp >= xp_need(self.level):
            self.xp -= xp_need(self.level)
            self.level += 1
            up += 1
            self.free += POINTS_PER_LEVEL
            if (self.level - 1) % CLASSES[self.cls]['every'] == 0:
                self.picks += 1
            self._cache = None
        if up:
            self.changed()
            if self.alive:
                self.hp, self.sp = min(self.maxhp, self.hp + self.maxhp * .5), min(self.maxsp, self.sp + self.maxsp * .5)
        return up

    def learnable(self):
        """Spells that can be chosen now: new ones, or a higher rank of a known one."""
        out = []
        for k, s in SPELLS.items():
            r = self.spells.get(k, 0)
            if r >= max_rank(k) or self.level < TIER_LEVEL[s['tier']] or (s['rare'] and not r):
                continue
            if r and self.level < TIER_LEVEL[s['tier']] + r * 3:
                continue
            out.append(k)
        return out

    def equip(self, it, bag):
        """Moves an item from the bag to its slot; whatever it replaces goes to the bag."""
        bag.remove(it)
        old = self.gear[it['slot']]
        if old:
            bag.append(old)
        self.gear[it['slot']] = it
        if it['slot'] == 'weapon' and it['kind'] in ('bow', 'staff') and self.gear['shield']:
            bag.append(self.gear['shield'])
            self.gear['shield'] = None
        if it['slot'] == 'shield' and self.weapon_kind in ('bow', 'staff'):
            bag.append(self.gear['weapon'])
            self.gear['weapon'] = None
        self.changed()

    def unequip(self, slot, bag):
        if self.gear[slot]:
            bag.append(self.gear[slot])
            self.gear[slot] = None
            self.changed()

    def trial(self, it):
        """Totals as if the item were worn, without wearing it."""
        gear, cache = self.gear, self._cache
        self.gear = dict(gear)
        self.gear[it['slot']] = it
        if it['slot'] == 'weapon' and it['kind'] in ('bow', 'staff'):
            self.gear['shield'] = None
        if it['slot'] == 'shield' and self.weapon_kind in ('bow', 'staff'):
            self.gear['weapon'] = None
        self._cache = None
        t = self.totals()
        self.gear, self._cache = gear, cache
        return t

    def worth(self, totals=None):
        """One number for how good the equipment is for this hero: how long it stands, how often it acts and how hard it hits."""
        st, fx = totals or self.totals()
        k, f = S(self.level), lambda q: fx.get(q, 0)
        caster = self.cls in ('mage', 'necro', 'cleric')
        p = st['pow'] * 1.6 + st['atk'] * .1 if caster else st['atk'] + st['pow'] * .15
        hit = p * p / (p + 14 * k) * (1 + f('crit') / (200 if caster else 100)) * (1 + f('spdmg') / (100 if caster else 900))
        if not caster:
            hit *= (1 + f('fire') / 120) * (1.2 if f('venom') else 1) * (1.05 if f('ice') else 1)
        stand = (st['hp'] + st['reg'] * 7 + hit * f('leech') / 100 * (1 if caster else 7)) * (1 + st['dfn'] / (55 * k)) * (1 + f('thorns') / (900 if caster else 300)) * (1 + f('resfire') / 500) * (1.03 if f('respoison') else 1)
        magic = (20 + st['int'] * (1 + f('spcost') / 100)) * (1 + f('heal') / 200)
        return 100 * stand ** (.48 if caster else .55) * (20 + st['ini']) ** (.55 if caster else .5) * hit ** (.32 if caster else .27) * magic ** (.16 if caster else .02) * (1 + f('lock') * .0008)

    def power(self):
        """How strong the hero is for the eye of an enemy, wounds included."""
        if not self.alive:
            return 0
        off = max(self.stat('atk') / 13, self.stat('pow') / 11 * min(1, (self.sp + 6) / 22) * 1.05)
        return (self.maxhp / 60 * (.3 + .7 * self.hp / self.maxhp) * off * (self.stat('dfn') / 11) ** .8) ** (1 / 2.8)

    def gain(self, it):
        """How much this hero would win with an item, in percent: less than 0 when what it wears now is better, -100 when it is of no use."""
        if not can_use(self.cls, it):
            return -100
        w = self.gear['weapon']
        if it['slot'] == 'weapon' and w and (w['kind'] in ('bow', 'staff')) != (it['kind'] in ('bow', 'staff')):
            return -100
        if it['slot'] == 'shield' and w and w['kind'] in ('bow', 'staff'):
            return -100
        return (self.worth(self.trial(it)) / self.worth() - 1) * 100

    def better(self, it):
        """How much an item improves this hero, in percent (0 when it does not)."""
        return max(0, self.gain(it))

    def wear_best(self, bag):
        """Puts on whatever is better in the bag. Returns the names of the new things."""
        out = []
        for _i in range(24):
            q = max(bag, key=self.better, default=None)
            if q is None or self.better(q) < .4:
                break
            self.equip(q, bag)
            out.append(q['name'])
        return out

    # -- saving
    def dump(self):
        return dict(cls=self.cls, name=self.name, level=self.level, xp=self.xp, pts=self.pts, spells=self.spells, gear=self.gear, free=self.free, picks=self.picks, hp=self.hp, sp=self.sp)

    @classmethod
    def load(cls, d):
        h = cls(d['cls'], d['name'])
        h.level, h.xp, h.pts, h.spells, h.gear, h.free, h.picks = d['level'], d['xp'], d['pts'], d['spells'], d['gear'], d['free'], d['picks']
        for it in h.gear.values():
            if it:
                _uid[0] = max(_uid[0], it['id'])
        for k, r in list(h.spells.items()):         # ranks that were of no use, from an earlier version: they can be chosen again
            h.spells[k] = min(r, max_rank(k))
            h.picks += r - h.spells[k]
        h._cache = None
        h.hp, h.sp = d['hp'], d['sp']
        return h


XP_FIGHTS = (3.2, 9.5, 1.1, .3)


def xp_need(level):
    """Experience for the next level; there is no last level, but each one costs more than the one before."""
    f = XP_FIGHTS[0] + min(XP_FIGHTS[1], level * XP_FIGHTS[2]) + max(0, level - 30) * XP_FIGHTS[3]     # ordinary fights of this level
    return int(43 * S(level) * f)


# ------------------------------------------------------------------------------------------------ enemies
# hp, attack, defense, initiative (x the normal enemy of its level); row 0 front, 1 back; t: how much it counts when building a group
def _en(name, hp, atk, dfn, ini, row=0, t=1.0, **k):
    return dict(name=name, hp=hp, atk=atk, dfn=dfn, ini=ini, row=row, t=t, ranged=k.pop('ranged', False), moves=k.pop('moves', []), res=k.pop('res', {}), tags=k.pop('tags', ()), boss=k.pop('boss', False), **k)


UNDEAD = dict(poison=0, dark=.5, holy=1.6)
VENOMOUS = dict(poison=0)       # their own poison does nothing to them
POIS = dict(k='attack', name='Poisoned bite', m=.85, poison=(.30, 4), w=.45)
ENEMIES = {
    # beasts
    'wolf': _en('Wolf', .72, .92, .70, 1.35, t=.85), 'direwolf': _en('Dire Wolf', 1.05, 1.12, .85, 1.35, twice=0.25, t=1.25, moves=[dict(k='attack', name='Savage bite', m=1.5, w=.25)]),
    'winterwolf': _en('Winter Wolf', 1.0, 1.08, .85, 1.35, t=1.25, res=dict(ice=.3, fire=1.5), moves=[dict(k='all', name='Frost breath', m=.62, el='ice', slow=(.2, 2), w=.22)]),
    'emberhound': _en('Ember Hound', 1.0, 1.15, .85, 1.40, t=1.35, res=dict(fire=.1, ice=1.5), moves=[dict(k='all', name='Fire breath', m=.66, el='fire', w=.25)]),
    'spider': _en('Giant Spider', .85, .92, .80, 1.15, res=VENOMOUS, moves=[POIS]), 'venomspider': _en('Venom Spider', 1.0, 1.0, .85, 1.2, t=1.2, res=VENOMOUS, moves=[dict(POIS, poison=(.42, 5), w=.6)]),
    'serpent': _en('Marsh Serpent', .85, 1.05, .75, 1.3, res=VENOMOUS, moves=[dict(POIS, w=.55)]), 'cobra': _en('Sand Cobra', .9, 1.1, .8, 1.35, t=1.1, res=VENOMOUS, moves=[dict(POIS, poison=(.45, 5), w=.55)]),
    'scorpion': _en('Scorpion', 1.15, 1.02, 1.35, .95, t=1.25, res=VENOMOUS, moves=[dict(k='front', name='Both claws', m=.75, w=.2), dict(POIS, name='Sting', m=1.0, poison=(.45, 5), w=.4)]),
    # goblins, orcs and outlaws
    'goblin': _en('Goblin', .68, .85, .80, 1.15, t=.75), 'goblinarcher': _en('Goblin Archer', .52, .92, .62, 1.1, row=1, t=.8, ranged=True),
    'orc': _en('Orc', 1.2, 1.08, 1.0, .92, t=1.15, moves=[dict(k='front', name='Cleave', m=.9, w=.25)]), 'orcarcher': _en('Orc Archer', .85, 1.12, .8, .95, twice=0.2, row=1, t=1.1, ranged=True),
    'bandit': _en('Bandit', .92, 1.0, .85, 1.15, twice=0.2), 'banditarcher': _en('Bandit Archer', .7, 1.05, .7, 1.1, row=1, ranged=True), 'nomad': _en('Desert Raider', 1.0, 1.05, .9, 1.25, twice=0.25, t=1.1), 'nomadarcher': _en('Desert Archer', .78, 1.1, .75, 1.2, row=1, t=1.1, ranged=True, moves=[dict(k='attack', name='Poisoned arrow', m=.85, poison=(.35, 4), w=.35)]),
    'ashmage': _en('Ash Sorcerer', .75, 1.0, .7, 1.0, row=1, t=1.2, ranged=True, moves=[dict(k='attack', name='Firebolt', m=1.35, el='fire', w=.5), dict(k='healally', name='Warmth of embers', m=1.1, w=.3)]),
    'witch': _en('Mire Witch', .8, 1.0, .7, 1.05, row=1, t=1.25, ranged=True, moves=[dict(k='attack', name='Venom', m=.7, el='poison', poison=(.5, 5), w=.35), dict(k='curse', name='Hex', stat='atk', v=.25, turns=3, w=.25), dict(k='healally', name='Mending', m=1.1, w=.25)]),
    'blackknight': _en('Black Knight', 1.45, 1.2, 1.4, .9, twice=0.25, t=1.6, moves=[dict(k='attack', name='Crushing blow', m=1.6, w=.25)]),
    # undead
    'skeleton': _en('Skeleton', .85, .95, 1.0, .95, res=UNDEAD, tags=('undead',)), 'skeletonarcher': _en('Skeleton Archer', .62, 1.0, .75, 1.0, row=1, ranged=True, res=UNDEAD, tags=('undead',)),
    'frostbones': _en('Frozen Dead', 1.0, 1.02, 1.1, .95, t=1.1, res=dict(UNDEAD, ice=.2, fire=1.5), tags=('undead',), moves=[dict(k='attack', name='Chilling cut', m=1.0, el='ice', slow=(.25, 2), w=.4)]),
    'legion': _en('Fallen Legionary', 1.1, 1.05, 1.3, .95, twice=0.2, t=1.2, res=UNDEAD, tags=('undead',)), 'legionarcher': _en('Fallen Archer', .8, 1.12, .9, 1.0, twice=0.2, row=1, t=1.15, ranged=True, res=UNDEAD, tags=('undead',)),
    'ghoul': _en('Ghoul', 1.0, 1.0, .75, 1.15, twice=0.25, res=UNDEAD, tags=('undead',), moves=[dict(k='attack', name='Rotten claws', m=.9, poison=(.32, 4), w=.35)]), 'drownedghoul': _en('Drowned Dead', 1.15, 1.02, .85, 1.0, t=1.1, res=dict(UNDEAD, bolt=1.5), tags=('undead',), moves=[dict(k='attack', name='Drag under', m=1.2, slow=(.25, 2), w=.3)]),
    'mummy': _en('Mummy', 1.45, 1.05, 1.1, .75, t=1.3, res=dict(UNDEAD, fire=1.6), tags=('undead',), moves=[dict(k='attack', name='Tomb rot', m=.9, poison=(.40, 5), w=.35)]),
    'wight': _en('Barrow Wight', 1.2, 1.1, 1.05, .95, t=1.35, res=UNDEAD, tags=('undead',), moves=[dict(k='attack', name='Life drain', m=1.1, el='dark', drain=.8, w=.35)]),
    'wraith': _en('Wraith', .85, 1.12, 1.1, 1.2, row=1, t=1.35, ranged=True, res=dict(UNDEAD, phys=.65), tags=('undead',), moves=[dict(k='attack', name='Cold touch', m=1.15, el='dark', drain=.6, w=.45)]),
    'reaper': _en('Reaper', 1.3, 1.35, 1.0, 1.15, t=1.8, res=dict(UNDEAD, phys=.75), tags=('undead',), moves=[dict(k='all', name='Harvest', m=.75, el='dark', w=.3)]),
    # brutes and stones
    'ogre': _en('Ogre', 1.9, 1.32, .9, .72, t=1.8, moves=[dict(k='front', name='Wide swing', m=.85, w=.2), dict(k='attack', name='Skull crusher', m=1.5, stun=.35, w=.25)]), 'troll': _en('Troll', 1.75, 1.2, .9, .85, twice=0.3, t=1.8, regen=.045, res=dict(fire=1.5)),
    'frosttroll': _en('Frost Troll', 1.85, 1.22, .95, .85, twice=0.3, t=1.85, regen=.045, res=dict(ice=.2, fire=1.6)), 'golem': _en('Stone Golem', 1.8, 1.15, 1.9, .62, t=1.8, res=dict(poison=0, bolt=1.4, phys=.85), tags=('stone',), moves=[dict(k='attack', name='Ground slam', m=1.3, stun=.3, w=.3)]),
    'sandgolem': _en('Sand Golem', 1.75, 1.18, 1.7, .68, t=1.8, res=dict(poison=0, ice=1.4, phys=.85), tags=('stone',), moves=[dict(k='all', name='Sandstorm', m=.6, slow=(.2, 2), w=.3)]), 'icegolem': _en('Ice Golem', 1.8, 1.2, 1.7, .68, t=1.85, res=dict(poison=0, ice=0, fire=1.6), tags=('stone',), moves=[dict(k='attack', name='Ice fist', m=1.3, el='ice', slow=(.3, 2), w=.35)]),
    'magmagolem': _en('Magma Golem', 1.8, 1.28, 1.7, .70, t=1.95, res=dict(poison=0, fire=0, ice=1.6), tags=('stone',), moves=[dict(k='all', name='Eruption', m=.72, el='fire', w=.3)]),
    'gargoyle': _en('Gargoyle', 1.2, 1.12, 1.55, 1.1, twice=0.3, t=1.45, res=dict(poison=0, bolt=1.3), tags=('stone',)), 'firegiant': _en('Fire Giant', 1.4, 1.3, 1.1, 1.15, twice=0.3, t=1.75, res=dict(fire=.3, ice=1.6), moves=[dict(k='attack', name='Burning axe', m=1.3, el='fire', w=.3)]),
    'skeletonking': _en('Skeleton King', 1.4, 1.3, 1.1, 1.15, twice=0.3, t=1.75, res=UNDEAD, tags=('undead',), moves=[dict(k='attack', name='Royal verdict', m=1.3, el='dark', w=.3)]),
    'fire': _en('Fire Elemental', 1.1, 1.25, .8, 1.25, t=1.5, res=dict(fire=0, poison=0, ice=1.7, phys=.75), moves=[dict(k='all', name='Fire storm', m=.72, el='fire', w=.4)]),
    'drake': _en('Lizard Warrior', 1.15, 1.08, 1.1, 1.05, twice=0.2, t=1.2, res=dict(poison=.4)), 'drakespear': _en('Lizard Lancer', 1.0, 1.15, .95, 1.1, t=1.2, res=dict(poison=.4), moves=[dict(k='attack', name='Impale', m=1.45, w=.25)]),
    'reddrake': _en('Dragonman', 1.25, 1.18, 1.15, 1.1, twice=0.25, t=1.4, res=dict(fire=.3, ice=1.3), tags=('dragon',)), 'redspear': _en('Dragonman Lancer', 1.1, 1.25, 1.0, 1.15, t=1.4, res=dict(fire=.3, ice=1.3), tags=('dragon',), moves=[dict(k='attack', name='Impale', m=1.45, w=.25)]),
    'phoenix': _en('Phoenix', 1.6, 1.3, 1.0, 1.3, row=1, t=2.6, big=True, ranged=True, rebirth=.5, reborn='The phoenix rises from its ashes!', res=dict(fire=0, ice=1.4), moves=[dict(k='all', name='Rain of fire', m=.7, el='fire', w=.35), dict(k='attack', name='Burning feathers', m=1.2, el='fire', w=.4)]),
    'whelp': _en('Young Dragon', 2.3, 1.35, 1.25, 1.0, t=2.6, big=True, res=dict(fire=.2, ice=1.3), tags=('dragon',), moves=[dict(k='all', name='Fire breath', m=.85, el='fire', w=.35)]),
    'greendragon': _en('Green Dragon', 2.5, 1.35, 1.3, 1.0, t=2.8, big=True, res=dict(poison=0), tags=('dragon',), moves=[dict(k='all', name='Poison breath', m=.55, el='poison', poison=(.35, 4), w=.35)]),
    # casters and archers for every land
    'goblinmage': _en('Goblin Shaman', .62, 1.0, .65, 1.05, row=1, t=1.0, ranged=True, moves=[dict(k='attack', name='Witch fire', m=1.25, el='fire', w=.38), dict(k='healally', name='Swamp medicine', m=.9, w=.25)]),
    'skelmage': _en('Skeleton Mage', .70, 1.02, .75, 1.0, row=1, t=1.15, ranged=True, res=UNDEAD, tags=('undead',), moves=[dict(k='attack', name='Dark bolt', m=1.3, el='dark', w=.45), dict(k='curse', name='Grave dust', stat='atk', v=.2, turns=3, w=.18)]),
    'orcmage': _en('Orc Shaman', .85, 1.02, .75, .95, row=1, t=1.25, ranged=True, moves=[dict(k='attack', name='Lightning', m=1.4, el='bolt', w=.4), dict(k='rally', name='Blood song', stat='atk', v=.2, turns=3, w=.2)]),
    'sorcerer': _en('Desert Sorcerer', .75, 1.05, .7, 1.15, row=1, t=1.3, ranged=True, moves=[dict(k='attack', name='Burning glass', m=1.35, el='fire', w=.36), dict(k='all', name='Sandstorm', m=.5, slow=(.2, 2), w=.2)]),
    'legionmage': _en('Fallen Magister', .85, 1.08, .85, 1.05, row=1, t=1.35, ranged=True, res=UNDEAD, tags=('undead',), moves=[dict(k='all', name='Fireball', m=.6, el='fire', w=.28), dict(k='curse', name='Broken oath', stat='dfn', v=.22, turns=3, w=.18)]),
    'icewitch': _en('Frost Witch', .85, 1.08, .8, 1.15, row=1, t=1.4, ranged=True, res=dict(ice=.2, fire=1.4), moves=[dict(k='attack', name='Ice spear', m=1.35, el='ice', slow=(.25, 2), w=.35), dict(k='all', name='Blizzard', m=.55, el='ice', slow=(.2, 2), w=.22), dict(k='healally', name='Winter sleep', m=1.0, w=.15)]),
    'frostarcher': _en('Frozen Archer', .8, 1.1, .9, 1.0, row=1, t=1.15, ranged=True, res=dict(UNDEAD, ice=.2, fire=1.5), tags=('undead',), moves=[dict(k='attack', name='Frozen arrow', m=1.0, el='ice', slow=(.25, 2), w=.35)]),
    'flamepriest': _en('Flame Priest', .9, 1.15, .85, 1.1, row=1, t=1.45, ranged=True, res=dict(fire=.2), moves=[dict(k='all', name='Rain of embers', m=.62, el='fire', w=.28), dict(k='healally', name='Kindling', m=1.1, w=.2), dict(k='rally', name='Litany of fire', stat='atk', v=.2, turns=3, w=.14)]),
    'salamander': _en('Salamander', .65, 1.05, .75, 1.4, row=1, t=1.0, ranged=True, res=dict(fire=.2, ice=1.6), moves=[dict(k='attack', name='Fire spit', m=1.15, el='fire', w=.5)]),
    'minoguard': _en('Minotaur', 1.75, 1.3, 1.1, 1.0, t=1.9, art='minotaur', scale=.64, moves=[dict(k='attack', name='Gore', m=1.5, w=.25), dict(k='front', name='Charge', m=.8, w=.2)]),
    # dragons
    'reddragon': _en('Red Dragon', 2.7, 1.42, 1.3, 1.05, t=3.0, big=True, res=dict(fire=.1, ice=1.35), tags=('dragon',), moves=[dict(k='all', name='Fire breath', m=.85, el='fire', w=.35)]),
    'shadowdragon': _en('Shadow Dragon', 2.6, 1.42, 1.3, 1.15, t=3.0, big=True, res=dict(dark=.2, holy=1.4), tags=('dragon',), moves=[dict(k='all', name='Shadow breath', m=.8, el='dark', w=.35)]),
    'frostdragon': _en('Frost Wyrm', 2.6, 1.36, 1.3, 1.0, t=2.9, big=True, res=dict(ice=.1, fire=1.4), tags=('dragon',), moves=[dict(k='all', name='Frozen breath', m=.75, el='ice', slow=(.2, 2), w=.35)]),
    'bonedragon': _en('Bone Dragon', 2.4, 1.38, 1.2, .95, t=2.8, big=True, res=UNDEAD, tags=('undead', 'dragon'), moves=[dict(k='all', name='Grave breath', m=.62, el='dark', poison=(.25, 3), w=.35)]),
    # bosses
    'barrowking': _en('The Barrow King', 6.4, 1.30, 1.15, 1.25, twice=1, boss=True, big=True, res=dict(UNDEAD, dark=.2), tags=('undead',), moves=[dict(k='attack', name='Life drain', m=1.25, el='dark', drain=.8, w=.3), dict(k='all', name='Grave chill', m=.62, el='ice', w=.22)], call=('skeleton', 2)),
    'ogreking': _en('Gorm the Ogre King', 6.0, 1.42, .95, 1.05, twice=1, boss=True, art='ogre', big=True, moves=[dict(k='all', name='Falling rocks', m=.5, w=.2), dict(k='attack', name='Skull crusher', m=1.6, stun=.4, w=.3), dict(k='front', name='Sweep', m=.85, w=.25)], call=('goblinarcher', 2)),
    'spiderqueen': _en('Ashkara, Spider Queen', 6.4, 1.25, 1.1, 1.4, twice=1, boss=True, big=True, res=dict(poison=0, fire=1.4), moves=[dict(k='attack', name='Queen\'s bite', m=1.2, poison=(.55, 5), w=.35), dict(k='all', name='Web', m=.35, slow=(.3, 2), w=.25)], call=('spider', 2)),
    'warlord': _en('Warlord Gash', 6.6, 1.38, 1.2, 1.15, twice=1, boss=True, big=True, moves=[dict(k='all', name='Rain of arrows', m=.5, w=.22), dict(k='attack', name='Execution', m=1.7, w=.28), dict(k='rally', name='War cry', stat='atk', v=.25, turns=3, w=.2)], call=('orcarcher', 2)),
    'hydra': _en('The Mire Hydra', 8.4, 1.18, 1.1, 1.6, boss=True, big=True, regen=.012, res=dict(poison=0, fire=1.4), tags=('dragon',), moves=[dict(k='multi', name='Many jaws', m=.72, n=3, w=.4), dict(k='all', name='Poison breath', m=.5, el='poison', poison=(.36, 4), w=.25)]),
    'witchmother': _en('Mother Sedge', 5.8, 1.28, .95, 1.35, twice=0.7, boss=True, art='witch', scale=1.5, ranged=True, res=dict(poison=0), moves=[dict(k='attack', name='Venom', m=.8, el='poison', poison=(.6, 5), w=.3), dict(k='curse', name='Hex', stat='atk', v=.3, turns=3, w=.2), dict(k='all', name='Black rain', m=.7, el='dark', w=.25)], call=('drownedghoul', 2)),
    'sunking': _en('Ahkmat, the Sun King', 7.8, 1.34, 1.3, 1.25, twice=1, boss=True, big=True, res=dict(UNDEAD, fire=.2, ice=1.3), tags=('undead',), moves=[dict(k='all', name='Burning sun', m=.85, el='fire', w=.28), dict(k='attack', name='Judgement', m=1.55, w=.3)], call=('mummy', 2)),
    'emperor': _en('The Emperor Scorpion', 7.4, 1.38, 1.6, 1.15, twice=1, boss=True, big=True, res=dict(poison=0), moves=[dict(k='all', name='The ground opens', m=.5, w=.2), dict(k='attack', name='Great sting', m=1.25, poison=(.6, 5), w=.35), dict(k='front', name='Claws', m=.9, w=.3)]),
    'lich': _en('Malgrath the Lich', 7.4, 1.38, 1.15, 1.5, twice=0.7, boss=True, big=True, ranged=True, res=dict(UNDEAD, ice=.4), tags=('undead',), moves=[dict(k='all', name='Death wave', m=.85, el='dark', w=.3), dict(k='attack', name='Life drain', m=1.3, el='dark', drain=.9, w=.28), dict(k='curse', name='Wither', stat='dfn', v=.3, turns=3, w=.18)], call=('legion', 2)),
    'minotaur': _en('Asterion, the Minotaur', 8.0, 1.5, 1.15, 1.2, twice=1, boss=True, big=True, moves=[dict(k='all', name='Stamping hooves', m=.5, w=.22), dict(k='attack', name='Great axe', m=1.6, w=.3), dict(k='front', name='Charge', m=1.0, stun=.3, w=.25)]),
    'bluedragon': _en('Skarn, the Blue Dragon', 9.2, 1.36, 1.35, 1.35, twice=1, boss=True, big=True, res=dict(ice=0, bolt=.3, fire=1.4), tags=('dragon',), moves=[dict(k='front', name='Claws', m=1.05, w=.3)], charge=dict(k='all', name='Frozen breath', m=1.65, el='ice', slow=(.3, 2), say='Skarn draws a long, cold breath...', every=5)),
    'frostgiant': _en('Hrungar the Frost Giant', 8.6, 1.5, 1.2, 1.05, twice=1, boss=True, big=True, res=dict(ice=.1, fire=1.4), moves=[dict(k='all', name='Avalanche', m=.6, el='ice', w=.2), dict(k='attack', name='Glacier axe', m=1.55, el='ice', slow=(.3, 2), w=.3), dict(k='front', name='Sweep', m=.95, w=.28)], call=('winterwolf', 2)),
    'ghostking': _en('Aldemar, the Ghost King', 9.4, 1.45, 1.3, 1.45, twice=1, boss=True, big=True, res=dict(poison=0, fire=0, dark=.4, holy=1.4), tags=('undead',), moves=[dict(k='attack', name='Burning blade', m=1.5, el='fire', w=.3), dict(k='curse', name='Terror', stat='atk', v=.3, turns=3, w=.15)], charge=dict(k='all', name='Rain of fire', m=1.6, el='fire', say='Aldemar raises his sword. The ashes begin to glow...', every=5), call=('emberhound', 2)),
    'blackdragon': _en('Nyx, the Black Dragon', 9.6, 1.42, 1.35, 1.4, twice=1, boss=True, big=True, res=dict(dark=0, poison=.3, holy=1.4), tags=('dragon',), moves=[dict(k='front', name='Claws', m=1.05, w=.28), dict(k='curse', name='Dread gaze', stat='dfn', v=.3, turns=3, w=.15)], charge=dict(k='all', name='Shadow breath', m=1.65, el='dark', say='Nyx opens her jaws, and the light bends...', every=5)),
    # masters of the landmarks: always the same ones, with their people around them
    'morgrave': _en('Sir Morgrave, the Oathbreaker', 5.4, 1.30, 1.40, 1.05, twice=1, boss=True, big=True, line='He swore to hold this gate. He never said for whom.', moves=[dict(k='all', name='Storm of steel', m=.5, w=.2), dict(k='attack', name='Executioner\'s blow', m=1.6, w=.28), dict(k='rally', name='Black oath', stat='atk', v=.22, turns=3, w=.18)], call=('bandit', 1)),
    'mossback': _en('Mossback the Miser', 7.0, 1.36, 1.0, .90, twice=1, boss=True, big=True, regen=.012, line='He cannot count, but he always knows when something is missing.', res=dict(fire=1.5), moves=[dict(k='all', name='A fistful of coins', m=.45, w=.2), dict(k='attack', name='Tree trunk', m=1.5, stun=.35, w=.28), dict(k='front', name='Sweep', m=.9, w=.28)], call=('goblin', 1)),
    'corvin': _en('Abbot Corvin, the Drowned', 6.0, 1.32, 1.05, 1.25, twice=0.7, boss=True, big=True, ranged=True, line='He is still saying the evening prayer. The water answers.', res=dict(UNDEAD, bolt=1.5), tags=('undead',), moves=[dict(k='all', name='Black water', m=.72, el='dark', slow=(.2, 2), w=.26), dict(k='attack', name='Drowning', m=1.3, el='dark', drain=.8, w=.28), dict(k='healally', name='Evening prayer', m=1.3, w=.2)], call=('drownedghoul', 1)),
    'sithra': _en('Sithra, Queen of the Oasis', 6.6, 1.42, 1.10, 1.50, twice=1, boss=True, big=True, line='The palms are moving. There is no wind.', res=dict(poison=0, ice=1.4), moves=[dict(k='attack', name='Royal bite', m=1.25, poison=(.5, 5), w=.28), dict(k='front', name='Lash of the tail', m=1.0, w=.24), dict(k='all', name='Spitting venom', m=.55, el='poison', poison=(.36, 4), w=.18), dict(k='curse', name='Dance of the hood', stat='dfn', v=.3, turns=3, w=.12)], call=('cobra', 1)),
    'sentry': _en('The Ninth Sentry', 7.4, 1.46, 1.90, .85, twice=1, boss=True, big=True, line='"HALT. THE PASSWORD." Nobody has known it for four hundred years.', res=dict(poison=0, bolt=1.4, phys=.85), tags=('stone',), moves=[dict(k='attack', name='Fist of stone', m=1.6, w=.26), dict(k='front', name='Ground slam', m=.95, stun=.3, w=.26)], charge=dict(k='all', name='Wrong answer', m=1.4, say='"THE PASSWORD." The Ninth Sentry raises both fists...', every=6), call=('gargoyle', 1)),
    'eirik': _en('Eirik, the Winter Groom', 6.8, 1.36, 1.15, 1.40, twice=0.7, boss=True, big=True, ranged=True, line='The table is laid for two. One chair has been empty for a century.', res=dict(UNDEAD, ice=0, fire=1.5), tags=('undead',), moves=[dict(k='all', name='White veil', m=.74, el='ice', slow=(.25, 2), w=.27), dict(k='attack', name='Cold kiss', m=1.35, el='ice', drain=.8, w=.28), dict(k='healally', name='A toast to the guests', m=1.2, w=.16)], call=('frostbones', 1)),
    'karrox': _en('Karrox, the Unburied', 7.6, 1.42, 1.20, 1.20, twice=1, boss=True, big=True, line='The bones pull themselves together, slowly, like an old man getting up.', res=UNDEAD, tags=('undead', 'dragon'), moves=[dict(k='front', name='Claws', m=1.05, w=.28), dict(k='all', name='Grave breath', m=.68, el='dark', poison=(.30, 4), w=.25)], rebirth=.35, reborn='The bones get up again.'),
    'pyrrha': _en('Pyrrha, Daughter of Vorax', 10.0, 1.48, 1.35, 1.50, twice=1, boss=True, big=True, line='She has her father\'s eyes, and none of his patience.', res=dict(fire=.1, ice=1.35), tags=('dragon',), moves=[dict(k='front', name='Tail sweep', m=1.0, w=.25), dict(k='attack', name='Jaws', m=1.55, w=.28)], charge=dict(k='all', name='Her father\'s fire', m=1.7, el='fire', say='Pyrrha laughs, and her throat begins to glow...', every=5), call=('redspear', 1)),
    'vorax': _en('Vorax, the Last Flame', 14.5, 1.49, 1.376, 1.5625, twice=1, boss=True, big=True, final=True, res=dict(fire=0, ice=1.25, poison=.4, dark=.7), tags=('dragon',), moves=[dict(k='front', name='Tail sweep', m=1.05, stun=.25, w=.25), dict(k='attack', name='Jaws', m=1.7, w=.28), dict(k='all', name='Wing storm', m=.55, slow=(.3, 2), w=.15)], charge=dict(k='all', name='The Last Flame', m=1.95, el='fire', say='Vorax breathes in. The whole mountain goes dark...', every=5), call=('reddrake', 2, dict(hp=6000, atk=800, dfn=190, ini=30)), mirror=.25, rebirth=.45, line='His scales shine like mirrors. Some spells come back.'),
}
for _k, _e in ENEMIES.items():
    _e.setdefault('art', _k)


# Difficulty of the whole game, tuned by playing it hundreds of times without drawing
TOUGH = [(1, 3.05), (2, 3.05), (4, 2.53), (6, 2.59), (9, 4.14), (12, 4.95), (17, 5.91), (22, 6.74), (27, 7.75), (32, 8.37), (38, 9.78), (45, 12.88), (60, 20.7)]
TOUGH_BOSS = dict(ogreking=5.91, barrowking=4.6, warlord=3.92, spiderqueen=5.41, witchmother=5.75, hydra=7.39, emperor=8.34, sunking=5.39, minotaur=7.77, lich=4.66, frostgiant=6.42, bluedragon=6.01,
                  blackdragon=6.15, ghostking=4.74, vorax=2.66, morgrave=3.23, mossback=4.38, corvin=3.94, sithra=3.81, sentry=4.13, eirik=4.44, karrox=3.59, pyrrha=3.15)
# How strong a party has to be (Hero.power, all of them together) to beat each master half of the times. Only to warn the player: no fight uses it
RIVAL = dict(ogreking=29, barrowking=29, warlord=52, spiderqueen=51, witchmother=75, hydra=88, emperor=116, sunking=91, minotaur=116, lich=107, frostgiant=135, bluedragon=146,
             blackdragon=158, ghostking=149, vorax=222, morgrave=32, mossback=55, corvin=70, sithra=104, sentry=127, eirik=139, karrox=168, pyrrha=196)


HARD = 1.0      # one number for the whole game: more is harder
NIGHT_RISK = .80    # how often a camp under the open sky is attacked
NIGHT, DAYLIGHT = 1.55, 1.3      # and how many times stronger those enemies are than the ones on the road (their health x their attack), when the camp is made in the dark and by day
CHEAT = 10      # levels that the party gains when a new game begins, if the cheat of the options is on


def toughness(key, lv):
    return HARD * _tough(key, lv)


def _tough(key, lv):
    if key in TOUGH_BOSS:
        return TOUGH_BOSS[key]
    a = TOUGH[0]
    for b in TOUGH:
        if lv <= b[0]:
            return a[1] + (b[1] - a[1]) * (lv - a[0]) / max(1, b[0] - a[0])
        a = b
    return a[1]


SUMMON = 1.3, 1.25     # health and attack of the creatures that heroes call
CALL = 36              # spell power that calls a creature of level 1; twice as much, one twice as strong
MASTER = .72, 2.0   # the masters are alone against four: they act much more often, with weaker blows


def tidy(n):
    """A rounder number, for the enemies: 6,172 is 6,200, 263 is 260 and 1,132 is 1,150."""
    if n < 20:
        return n
    d = str(int(n))
    step = 10 ** (len(d) - 2) * (.5 if d[0] == '1' else 1)
    return int(round(n / step) * step)


def enemy_stats(key, lv):
    e, s = ENEMIES[key], S(lv)
    m, (blow, pace) = toughness(key, lv), MASTER if e['boss'] else (1, 1)
    q = dict(hp=int(41 * e['hp'] * s * m), atk=15.5 * e['atk'] * s * m ** .55 * blow, dfn=11.5 * e['dfn'] * s, ini=9.5 * e['ini'] * (1 + .055 * (lv - 1)) * pace)
    return {k: tidy(n) for k, n in q.items()}


def summon_stats(key, P):
    """A creature that a hero calls: the same kind, but not as hard as those who live out there. Its strength comes only from the spell power P of the hero."""
    e, s = ENEMIES[key], max(1, P / CALL)
    return dict(lv=max(1, int(round(1 + (s - 1) / .37))), hp=41 * e['hp'] * s * SUMMON[0], atk=15.5 * e['atk'] * s * SUMMON[1], dfn=11.5 * e['dfn'] * s, ini=9.5 * e['ini'] * (1 + .15 * (s - 1)))


def threat(foes):
    """How strong a group looks: how many they are, their kind and their level."""
    return sum((8 if ENEMIES[k]['boss'] else ENEMIES[k]['t']) ** .9 * S(l) * toughness(k, l) for k, l in foes)


def enemy_xp(key, lv):
    """Depends only on the enemy: the same for a party of any level."""
    e = ENEMIES[key]
    return 10 * S(lv) * (7.5 if e['boss'] else e['t'])


GOLD = 23


def thrift(lv):
    """From the second land on, enemies carry less gold than their level asks for, and the smiths pay less for what is brought to them. Without this the money would pile up."""
    return 1 - .5 * max(0, min(1, (lv - 8) / 17))


def enemy_gold(key, lv, rng=random):
    e = ENEMIES[key]
    if 'undead' in e['tags'] or e['t'] >= 1:
        m = 1.0
    else:
        m = .8
    return int(GOLD * S(lv) * thrift(lv) * (10 if e['boss'] else e['t'] ** .8) * m * rng.uniform(.6, 1.4))


# ------------------------------------------------------------------------------------------------ loot and prices
def chest_gold(lv, rng=random):
    return int(100 * S(lv) * rng.uniform(.5, 1.5))


def heal_price(h):
    """Price of restoring one hero completely; a resurrection costs ten times a full heal."""
    return int(math.ceil(100 * S(h.level) * max(0, 1 - h.hp / h.maxhp)))


def mana_price(h):
    return int(math.ceil(80 * S(h.level) * max(0, 1 - h.sp / h.maxsp)))


def revive_price(h):
    return int(round(1000 * S(h.level) / 10)) * 10


def inn_price(level):
    return int(round(55 * S(level) / 5)) * 5


def spell_price(sid, rank=1):
    s = SPELLS[sid]
    return int(round(260 * S(TIER_LEVEL[s['tier']] + 1) * (4.2 if s['rare'] else 1.7) * (1 + .5 * (rank - 1)) / 10)) * 10


def potion_for(kind, lv):
    t = 1 if lv < 7 else 2 if lv < 16 else 3 if lv < 27 else 4
    return kind + str(t)


def random_potion(lv, rng=random):
    k = rng.choices(['heal', 'mana', 'antidote', 'might', 'stone', 'speed', 'elixir', 'phoenix'], [38, 24, 5, 4, 4, 4, 1.6, 1.0])[0]
    return potion_for(k, lv) if k in ('heal', 'mana') else k


def spoils(foes):
    """Quality of the loot of a group, from the level of the enemies, their kind and how many they are: 0 poor ... 2.5 a treasure."""
    p = sum(ENEMIES[k]['t'] * (2.2 if ENEMIES[k]['boss'] else 1) for k, _ in foes)
    lv = sum(l for _, l in foes) / len(foes)
    return max(0.0, min(2.5, (p - 3.0) / 2.6 + .02 * lv))


def group_loot(foes, rng=random, party=(), luck=0.0):
    """What a defeated group leaves: gold, items, potions, arrows. foes: list of (key, level)."""
    gold = sum(enemy_gold(k, l, rng) for k, l in foes)
    items, pots, ammo = [], {}, {}
    want = lambda: rng.choice(party) if party else None
    for k, l in foes:
        e = ENEMIES[k]
        if e['boss']:
            fin = 2 if e.get('final') else 0
            items.append(make_item(l + 1, rng.choices(['epic', 'set', 'legendary'], [69, 27, 4])[0], rng=rng, want=want()))
            items.append(make_item(l + 1, rng.choices(['rare', 'epic', 'set'], [68, 25, 7])[0], rng=rng, want=want()))
            pots[random_potion(l, rng)] = 1
            for _i in range(fin):
                items.append(make_item(l + 2, 'legendary', rng=rng))
        else:
            if rng.random() < .08 + .07 * e['t']:
                items.append(make_item(max(1, l + rng.randint(-1, 1)), rng=rng, luck=max(0, e['t'] - 1) * .6 + luck * .6, want=want()))
            if rng.random() < .065:
                q = random_potion(l, rng)
                pots[q] = pots.get(q, 0) + 1
            if k.endswith('archer') and rng.random() < .5:
                ammo['arrow'] = ammo.get('arrow', 0) + rng.randint(3, 8)
    if rng.random() < .34 * luck:
        items.append(make_item(max(l for _, l in foes), rng=rng, luck=luck, want=want()))
    return dict(gold=gold, items=items, potions=pots, ammo=ammo)


CHEST_LUCK = 1.3, .64      # luck of what the simplest chest holds, and what every step in the difficulty of its lock adds


def chest_loot(lv, hard=1, rng=random, party=()):
    """What a chest holds. hard: how hard its lock is, 0 ... 4. The harder the lock, the better the treasure."""
    want = rng.choice(party) if party else None
    luck = CHEST_LUCK[0] + CHEST_LUCK[1] * hard
    out = dict(gold=chest_gold(lv, rng), items=[], potions={}, ammo={})
    out['items'].append(make_item(lv + rng.randint(0, 2), rng=rng, luck=luck, want=want))
    if rng.random() < .18 + luck * .1:
        out['items'].append(make_item(lv + rng.randint(0, 2), rng=rng, luck=luck + .5, want=want))
    for _i in range(rng.choice([0, 1, 1, 2])):
        q = random_potion(lv, rng)
        out['potions'][q] = out['potions'].get(q, 0) + 1
    if rng.random() < .3:
        out['ammo'][rng.choice(['arrow', 'arrow', 'poison'])] = rng.randint(8, 20)
    return out


def lock_ease(c):
    """What the lock of a chest adds to the skill of the hands that try it, or takes from it: simple near the start, harder in far lands, in dungeons and next to strong enemies."""
    return int(round(24 - .7 * (c['lv'] - 1) - 6 * c['hard']))


def lock_chance(hero, c):
    return max(5, min(100, int(hero.lock()) + lock_ease(c)))


KEEPERS = 5     # a chest that is more levels than these above the party has guardians of its own level, who wake up when it is touched


def trap_damage(c, luck=1.25):
    """What the trap of a chest takes from each hero, more the harder the lock and the higher its level. luck: .75 ... 1.25, the worst that can happen."""
    return int(23 * S(c['lv']) * (.6 + .2 * c['hard']) * luck)
