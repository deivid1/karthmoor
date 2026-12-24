"""The lands of Karthmoor: regions, who lives where, dungeons and their masters, and how groups of enemies are formed."""
import random

import rules as R

REGIONS = [
    dict(id='vale', name='The Vale of Karthmoor', lv=(1, 5), bands=[['wolf'], ['goblin', 'goblin', 'goblinarcher', 'goblinmage', 'wolf'], ['bandit', 'bandit', 'banditarcher'], ['spider'], ['skeleton', 'skeleton', 'skeletonarcher', 'skelmage']], scene='meadow', text='Green hills, old graves, and roads nobody guards anymore.'),
    dict(id='greywood', name='Greywood', lv=(6, 10), bands=[['orc', 'orc', 'orcarcher', 'orcmage', 'direwolf'], ['ogre', 'goblin', 'goblinarcher', 'goblinmage'], ['direwolf', 'wolf'], ['venomspider', 'spider'], ['bandit', 'bandit', 'banditarcher', 'blackknight'], ['greendragon']], scene='forest', text='The trees stand close here, as if they were listening.'),
    dict(id='mire', name='The Drowned Mire', lv=(11, 15), bands=[['ghoul', 'drownedghoul', 'skelmage'], ['drake', 'drakespear', 'serpent', 'witch'], ['troll', 'witch', 'ghoul'], ['serpent', 'drownedghoul'], ['greendragon', 'drake', 'drakespear']], scene='swamp', text='Whatever sinks here does not stay down.'),
    dict(id='sands', name='The Sunken Sands', lv=(16, 20), bands=[['nomad', 'nomad', 'nomadarcher', 'sorcerer'], ['mummy', 'sandgolem', 'sorcerer', 'skeletonarcher'], ['scorpion', 'cobra'], ['cobra', 'nomad', 'nomadarcher']], scene='desert', text='The wind uncovers a different city every year.'),
    dict(id='empire', name='The Old Empire', lv=(21, 25), bands=[['legion', 'legion', 'legionarcher', 'legionmage'], ['wight', 'wraith', 'blackknight', 'skelmage'], ['gargoyle', 'golem', 'legionmage'], ['minoguard', 'gargoyle'], ['bonedragon', 'legion', 'legionarcher']], scene='ruins', text='The legions still march. Nobody told them it was over.'),
    dict(id='teeth', name='The Broken Teeth', lv=(26, 30), bands=[['winterwolf', 'icewitch'], ['frostbones', 'frostbones', 'frostarcher', 'icewitch'], ['frosttroll', 'icegolem', 'icewitch'], ['wraith', 'frostbones', 'frostarcher'], ['frostdragon', 'winterwolf']], scene='snow', text='Cold enough to hear.'),
    dict(id='ash', name='The Ashen Marches', lv=(31, 35), bands=[['firegiant', 'emberhound', 'salamander', 'ashmage'], ['ashmage', 'blackknight', 'reaper', 'flamepriest'], ['magmagolem', 'salamander', 'emberhound'], ['bonedragon', 'shadowdragon', 'reaper'], ['firegiant', 'flamepriest', 'salamander']], scene='ash', text='It has been snowing for ten years. It is not snow.'),
    dict(id='maw', name='The Dragonmaw', lv=(36, 40), bands=[['reddrake', 'redspear', 'flamepriest', 'whelp'], ['reddragon', 'shadowdragon', 'bonedragon', 'whelp'], ['fire', 'magmagolem', 'salamander'], ['firegiant', 'emberhound', 'flamepriest', 'salamander'], ['reddragon', 'reddrake', 'redspear', 'flamepriest']], scene='volcano', text='Everything here has been burned at least once.'),
]
DUNGEONS = {  # region index, master, look, battle scene, extra inhabitants, level of the place
    'barrow': dict(r=0, name='Barrowdown', boss='barrowking', theme='crypt', scene='crypt', bands=[['skeleton', 'skeletonarcher', 'skelmage', 'ghoul'], ['ghoul', 'wight', 'skelmage']], lv=(4, 6), rune=1, text='A round hill with a door in it.'),
    'mine': dict(r=0, name='The Old Mine', boss='ogreking', theme='mine', scene='cave', bands=[['goblin', 'goblinarcher', 'goblinmage', 'ogre'], ['spider']], lv=(3, 5), text='The rails go down. The carts never came back up.'),
    'hollow': dict(r=1, name='Webwood Hollow', boss='spiderqueen', theme='web', scene='web', bands=[['spider', 'venomspider'], ['ghoul', 'venomspider', 'skelmage']], lv=(8, 10), rune=1, text='The silk is as thick as rope.'),
    'hold': dict(r=1, name='Gash Hold', boss='warlord', theme='hold', scene='hold', bands=[['orc', 'orcarcher', 'orcmage', 'direwolf'], ['ogre', 'orc', 'orcarcher', 'orcmage']], lv=(8, 11), text='Drums. They stop when you come closer.'),
    'temple': dict(r=2, name='The Sunken Temple', boss='hydra', theme='temple', scene='temple', bands=[['drake', 'drakespear', 'serpent', 'witch'], ['drownedghoul', 'serpent', 'skelmage']], lv=(13, 15), rune=1, text='Something with many throats is breathing below.'),
    'sedge': dict(r=2, name='The House of Sedge', boss='witchmother', theme='witch', scene='sedge', bands=[['witch', 'ghoul', 'drownedghoul'], ['troll', 'witch']], lv=(12, 15), text='Smoke from the chimney. There is no chimney.'),
    'sun': dict(r=3, name='Tomb of the Sun King', boss='sunking', theme='tomb', scene='tomb', bands=[['mummy', 'sorcerer', 'sandgolem', 'skeletonarcher'], ['cobra', 'scorpion', 'mummy']], lv=(18, 20), rune=1, text='Gold paint, and the smell of old lamps.'),
    'pit': dict(r=3, name='The Scorpion Pit', boss='emperor', theme='sandcave', scene='sandcave', bands=[['scorpion', 'cobra'], ['nomad', 'nomadarcher', 'sorcerer', 'scorpion']], lv=(17, 20), text='The sand is moving.'),
    'catacomb': dict(r=4, name='Imperial Catacombs', boss='lich', theme='marble', scene='crypt', bands=[['legion', 'legionarcher', 'legionmage'], ['wight', 'wraith', 'blackknight', 'skelmage'], ['bonedragon', 'legion', 'legionmage']], lv=(23, 25), rune=1, text='Ten thousand names on the walls. One of them is being rewritten.'),
    'maze': dict(r=4, name='The Labyrinth', boss='minotaur', theme='maze', scene='hold', bands=[['minoguard', 'gargoyle', 'golem'], ['blackknight', 'legion', 'legionarcher', 'legionmage'], ['minoguard', 'legionarcher']], lv=(22, 25), text='You can hear hooves. Always one wall away.'),
    'frost': dict(r=5, name="Skarn's Lair", boss='bluedragon', theme='ice', scene='ice', bands=[['frostbones', 'frostarcher', 'icewitch'], ['icegolem', 'winterwolf', 'icewitch'], ['frostdragon', 'frosttroll']], lv=(28, 30), rune=1, text='The ice is blue all the way down.'),
    'hall': dict(r=5, name="Hrungar's Hall", boss='frostgiant', theme='icehold', scene='ice', bands=[['frosttroll', 'winterwolf', 'icewitch'], ['icegolem', 'wraith', 'frostarcher', 'frostbones']], lv=(27, 30), text='The door handle is above your head.'),
    'fane': dict(r=6, name='The Fane of Ash', boss='ghostking', theme='ember', scene='ember', bands=[['firegiant', 'ashmage', 'emberhound', 'salamander'], ['magmagolem', 'salamander', 'flamepriest'], ['ashmage', 'flamepriest', 'firegiant']], lv=(33, 35), rune=1, text='The king still holds court. Nobody has told him about the fire.'),
    'night': dict(r=6, name='The Nightless Deep', boss='blackdragon', theme='shadow', scene='ember', bands=[['reaper', 'wraith', 'ashmage'], ['blackknight', 'wraith', 'skelmage'], ['shadowdragon', 'bonedragon', 'reaper']], lv=(32, 35), text='Your torch gives light. The dark gives it back.'),
    'maw': dict(r=7, name='The Heart of the Dragonmaw', boss='vorax', theme='volcano', scene='crater', bands=[['reddrake', 'redspear', 'flamepriest', 'whelp'], ['fire', 'magmagolem', 'salamander'], ['reddragon', 'shadowdragon', 'bonedragon', 'whelp'], ['firegiant', 'flamepriest', 'emberhound']], lv=(38, 41), final=True, text='Seven runes. One door. Whatever is behind it already knows your names.'),
}
RUNES = [k for k, d in DUNGEONS.items() if d.get('rune')]


def build_group(bands, lv, budget, rng=random, spread=1):
    """List of (enemy, level) of one family whose combined threat is close to the budget; at most 4 in front and 3 behind."""
    T = lambda k: R.ENEMIES[k]['t']
    fit = [b for b in bands if min(T(k) for k in b) <= budget + .4]
    band = rng.choice(fit or bands)
    dragons = sum(1 for k in set(band) if T(k) >= 2.5) > 1
    out, f, b, left = [], 0, 0, budget
    for _i in range(60):
        heavy = sum(1 for q, _ in out if T(q) >= 1.5)
        c = [k for k in band if T(k) <= left + .35 and (f < (3 if heavy else 4) if R.ENEMIES[k]['row'] == 0 else b < 3)]
        if not c or len(out) >= 7:
            break
        k = rng.choice(c)
        if T(k) >= 2 and not dragons and any(T(q) >= 2 for q, _ in out):
            left -= .3
            continue
        out.append((k, max(1, lv + rng.randint(-spread, spread) if lv > 1 else 1)))
        left -= T(k)
        f, b = f + (R.ENEMIES[k]['row'] == 0), b + (R.ENEMIES[k]['row'] == 1)
        if left < .45:
            break
    if not out:
        out = [(min(band, key=T), lv)]
    front = [k for k in band if R.ENEMIES[k]['row'] == 0]
    if front and not any(R.ENEMIES[k]['row'] == 0 for k, _ in out):
        out[0] = (min(front, key=T), out[0][1])
    return out


def leader(g):
    """The creature that stands on the map for the whole group."""
    return max(g, key=lambda e: R.ENEMIES[e[0]]['t'] * (1 + .04 * e[1]) + (.2 if R.ENEMIES[e[0]]['row'] == 0 else 0))


def budget(lv, hard=0.0):
    """Threat of an ordinary group for a party of four at this level. hard .. 0 normal, 1 guards."""
    return min(4.4, 1.9 + lv * .34) * (1 + .32 * hard)


# ------------------------------------------------------------------------------------------------ places on the map
INNS = ['The Crooked Lantern', "The Woodcutter's Rest", 'The Stilted Heron', 'The Last Well', 'The Broken Eagle', 'The Warm Stone', 'The Cinder Cup', 'The Final Hearth']
ARMS = ["Hobb's Forge", 'The Iron Stag', 'Mudfoot Blades', 'The Copper Scimitar', "The Legion's Leftovers", 'Coldhammer', 'The Black Anvil', "Dragonbane's Bench"]
MAGIC = ['The Blue Candle', 'The Hollow Oak', "Old Wen's Stilts", 'The Glass Scarab', 'The Unread Library', 'The Frozen Bell', 'The Red Lens', 'The Last Page']
INN_TEXT = ['The fire is low, the stew is hot, and nobody asks where you are going.', 'Antlers over the door. The beds smell of pine.', 'The floor creaks above black water. The door has four locks.', 'Water costs more than wine here.',
            'A legion banner hangs behind the bar. The keeper says it hums at night.', 'The whole house is built around one hot stone.', 'They sweep the ash off the doorstep every hour.', 'One candle in every window. Nobody ever comes back for the second night.']
LANDMARK = ('castle', 'ruin', 'oasis', 'bones')
LAIR = dict(        # the landmark of each land: name, line, who is inside (always the same) and what they guard in rules.TROPHIES
    vale=dict(name='Karth Keep', scene='hold', text='The gate is open. Whoever opened it is still inside.', foes=[('morgrave', 8), ('bandit', 7), ('banditarcher', 7)]),
    greywood=dict(name="The Miser's Tower", scene='crypt', text='Somebody has been hiding things under the stones.', foes=[('mossback', 13), ('goblinarcher', 12), ('goblinmage', 12)]),
    mire=dict(name='The Sunken Abbey', scene='temple', pic='ruin_mire', text='A bell rings under the water, always a little late.', foes=[('corvin', 18), ('drownedghoul', 17), ('drownedghoul', 17)]),
    sands=dict(name='The Silent Oasis', scene='desert', text='Too quiet. Even the frogs have stopped.', foes=[('sithra', 23), ('cobra', 22), ('cobra', 22)]),
    empire=dict(name='The Ninth Watchtower', scene='tomb', pic='ruin_empire', text='The legion left long ago. One of them never got the order.', foes=[('sentry', 28), ('gargoyle', 27), ('legionmage', 27)]),
    teeth=dict(name='The Bridal Tower', scene='ice', pic='ruin_teeth', text='There is a light in the window. It gives no warmth.', foes=[('eirik', 33), ('frostbones', 32), ('frostbones', 32)]),
    ash=dict(name='The Old Dragon', scene='ash', text='These bones were lying differently yesterday.', foes=[('karrox', 38), ('reaper', 37), ('ashmage', 37)]),
    maw=dict(name="The Mother's Ribs", scene='volcano', pic='bones_maw', text='Vorax never buried her. Somebody keeps watch.', foes=[('pyrrha', 40), ('redspear', 39), ('flamepriest', 39)]))


def lair(p):
    """What there is to know about a landmark of the map."""
    return LAIR[REGIONS[p['r']]['id']]


STORY = ['Ten years ago a dragon woke under the mountain, and the sky turned to ash.', 'Men called him Vorax, the Last Flame. Seven kings marched against him. The Dragonmaw closed behind them, and seven runes sealed the door.',
         'The runes are scattered now, each one in the hands of something that will not give it back.', 'Find the seven. Open the door. Put out the fire.']
ENDING = ['The last flame goes out without a sound.', 'For a while there is only the dark, and four people breathing.', 'Then, far above, through the crack in the mountain, something falls on your faces. It is cold. It is clean. It is snow.',
          'They will tell this story for a hundred years, and they will get most of it wrong. But every spring, when the hills of Karthmoor turn green again, somebody will remember your names.']
