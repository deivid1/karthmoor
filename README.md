# Karthmoor: The Last Flame (classic RPG game)

A turn-based fantasy RPG with a party of four heroes, in the spirit of the classics of the 80s and 90s. Explore a map that reveals itself as you walk, hunt for treasure and sets of equipment, and face a dragon that is very hard to beat.

![Title screen: four heroes in front of a red dragon](docs/title.jpg)

| Turn-based combat | The map appears as you explore |
|---|---|
| ![The wizard casts a fireball on a band of goblins and an orc](docs/combat.jpg) | ![The party on the map, near a mine and a magic tower](docs/map.jpg) |
| **Dungeons with their own maps** | **Know your enemies before you attack** |
| ![The party inside a mine, with ogres, giant spiders and chests around](docs/dungeon.jpg) | ![A band of five skeletons, with their levels and how dangerous they look](docs/encounter.jpg) |
| **Equipment sets that grow stronger with every piece** | **Choose four heroes among eight classes** |
| ![The equipment page, showing a piece of the Wolfpelt Set](docs/equipment.jpg) | ![The page to choose the party](docs/party.jpg) |

## How to play

- **Windows:** download the repository (*Code → Download ZIP*), unzip it and open `PLAY_WINDOWS.bat`. Nothing to install. It has not been tested on a real Windows computer yet.
- **Linux:** you need Python 3 with pygame (`sudo apt install python3-pygame`). Open `PLAY_LINUX.sh`.

| Key | |
|---|---|
| Arrows, WASD or click | walk |
| Tab | the whole map, as far as you have seen it |
| F5 | save, anywhere except in combat |
| F9 | load |
| F11 | full screen or window |
| Esc | back, or open the menu, also in a fight |

## What is in it

- 8 classes to build your party, balanced so that none is better than the others in the long run, 38 spells and 16 equipment sets.
- 8 lands, 15 dungeons and 84 kinds of enemies, 23 of them bosses with a name of their own.
- Initiative decides who acts and how often. Four commands: attack, spell, item and wait. A heavy blow can stun.
- Magic is scarce. Ten creatures can be summoned, up to a dragon, a phoenix or the Skeleton King.
- Shops change everything they sell every week, and tell how many days are left to save for it.
- Locked chests with traps: the harder the lock, the better the treasure and the worse the explosion.
- Loading a game does not change what a chest, a night or a quick fight will bring, nor when the next ambush comes. Only who comes in it, and the fights you play yourself, are different every time.
- Hard on purpose: saving, trying, losing and looking for another enemy is part of the game. Tuned with hundreds of simulated adventures: a party that goes straight from boss to boss beats more or less one of them in ten tries, and the last one is the strongest of all. Gaining levels on the roads, whole sets and legendary items change that. A single number changes the difficulty: `HARD`, in `game/rules.py`. For a gentler start, *Options → Cheat* gives the whole party 10 levels when a new game begins.

Made with Python and pygame. The drawings, the music and the sounds were created for this game.

## License

You may download and play the game, read its code and share copies of it, as long as they are free, unchanged and credit this repository. Selling it or publishing modified versions is not allowed: [CC BY-NC-ND 4.0](LICENSE).

Some parts belong to others and keep their own licenses:

- Fonts: Almendra, Macondo and Uncial Antiqua ([OFL 1.1](third-party-licenses/OFL-1.1.txt)); P052, by URW++ ([AGPL 3.0](third-party-licenses/AGPL-3.0.txt), with an exception for documents).
- The `windows` folder contains Python 3.12 ([PSF license](windows/python/LICENSE.txt)) and [pygame 2.6.1](https://github.com/pygame/pygame) ([LGPL 2.1](third-party-licenses/LGPL-2.1.txt)) with its libraries (SDL2 and others).
