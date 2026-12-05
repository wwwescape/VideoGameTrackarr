# Toys-to-Life catalog — amiibo, Skylanders, Disney Infinity, LEGO Dimensions

Every Toys-to-Life item VideoGameTrackarr tracks. There are four lines, each seeded from its own CSV in `docs/data/toys_to_life/` into the `toys_to_life_items` table:

| Line | CSV | Seed migration |
|---|---|---|
| LEGO Dimensions | `LEGO_Dimensions_Packs.csv` | `c8e2a4f6b0d1` (`d4f6a8c0e2b3` moved add-on state) |
| Disney Infinity | `Disney_Infinity.csv` | `5f5d71c8bc27` |
| amiibo | `Amiibo.csv`, plus `Amiibo_Games.csv` (the games each amiibo works with) | `a7c3e9f1b5d2` |
| Skylanders | `Skylanders.csv` | `c9e1a3b5d7f0` |

After editing a CSV, reload it with `python -m scripts.import_toys_to_life` (add `--line <slug>` for one line). Rows are upserted by line and set number, and only the catalog columns are written, so your copies, ratings, notes and tags stay. The lines themselves (their games and each game's IGDB IDs) are listed in `backend/app/services/toys_to_life_lines.py`.

**Set numbers.** LEGO Dimensions uses LEGO's own set numbers. The other lines use `<prefix><game or kind><type letter><number>` with no dashes: `DI2F001` (Disney Infinity 2.0, Figure), `AMF0001` (amiibo Figure), `SL1S001` (Skylanders: Spyro's Adventure, Skylander). A pack's address is its set number, then its name, so the set number must never contain a dash, and it never changes once set.

**On a game's page.** A game of LEGO Dimensions, Disney Infinity or Skylanders shows its own toys in a Toys to Life section instead of IGDB's add-ons for them. That includes any of IGDB's other entries for the game, such as a 3DS version or SuperChargers Racing. Starter packs are per platform, so only those for the platforms you own the game on appear there; the line's own page lists them all. amiibo work with many games instead, so a game lists the amiibo that work with it, and each amiibo lists its games and what it does in each. IGDB lists many packs as add-ons. A game row whose IGDB ID matches a pack's is hidden from every add-on list (a game's Addons and Missing Addons, and the add-ons on Collection, Series and Platform pages) but not deleted, and importing or resyncing a game skips those add-ons.

**Moving from add-on tracking.** Each line's seed migration, and restoring a backup older than format 5, moves what you tracked on IGDB's add-on rows for its packs onto the packs. Each add-on copy becomes a copy of the pack, owned or wishlisted as it was and with its price. The copy's other details (platform, format, date, case, condition, whereabouts, ...) and notes become the new copy's notes. The add-on copy is then removed; one with ROM files stays. The add-on's rating (if the pack has none), notes and tags move too. Owning or wishlisting a line's game on a platform gives that platform's starter pack a copy the same way, unless the pack already has copies. Where a platform has a starter pack and a Portal Owners Pack, only the starter pack gets one.

**Images** are resolved when a page is read, from `backend/static/toys-to-life/<line>/<set number>-<name>.png`. The name is lowercased, every run of non-alphanumeric characters becomes one hyphen, and leading and trailing hyphens are trimmed (e.g. `71203-portal-2-level-pack.png`). To add one, drop a correctly named file in and commit; no code or database change is needed. **Image present** below reflects that folder when this doc was generated. Skylanders has no images yet: every item shows "No image" until a permitted source turns up.

**Trademarks.** LEGO and LEGO Dimensions are trademarks of the LEGO Group, Disney Infinity and its characters are trademarks of Disney, amiibo is a trademark of Nintendo, and Skylanders and its characters are trademarks of Activision Publishing, Inc. VideoGameTrackarr is not affiliated with or endorsed by any of them.

## Contents

- [Summary](#summary)
- **[amiibo (932)](#amiibo-932)**
  - [8-bit Mario (2)](#8-bit-mario-2)
  - [Animal Crossing (525)](#animal-crossing-525)
  - [BoxBoy! (1)](#boxboy-1)
  - [Chibi-Robo! (1)](#chibi-robo-1)
  - [Diablo (1)](#diablo-1)
  - [Donkey Kong (1)](#donkey-kong-1)
  - [Fire Emblem (4)](#fire-emblem-4)
  - [Kirby (4)](#kirby-4)
  - [Kirby Air Riders (2)](#kirby-air-riders-2)
  - [Mario Sports Superstars (90)](#mario-sports-superstars-90)
  - [Mega Man (1)](#mega-man-1)
  - [Metroid (7)](#metroid-7)
  - [Monster Hunter (9)](#monster-hunter-9)
  - [Monster Hunter Rise (6)](#monster-hunter-rise-6)
  - [My Mario Wooden Blocks (4)](#my-mario-wooden-blocks-4)
  - [Others (2)](#others-2)
  - [Pikmin (1)](#pikmin-1)
  - [Pokémon (2)](#pokémon-2)
  - [Power Pros (6)](#power-pros-6)
  - [Shovel Knight (5)](#shovel-knight-5)
  - [Skylanders (2)](#skylanders-2)
  - [Splatoon (26)](#splatoon-26)
  - [Street Fighter 6 (63)](#street-fighter-6-63)
  - [Super Mario Bros. (22)](#super-mario-bros-22)
  - [Super Nintendo World (9)](#super-nintendo-world-9)
  - [Super Smash Bros. (96)](#super-smash-bros-96)
  - [The Legend of Zelda (26)](#the-legend-of-zelda-26)
  - [Xenoblade Chronicles 3 (2)](#xenoblade-chronicles-3-2)
  - [Yoshi's Woolly World (5)](#yoshis-woolly-world-5)
  - [Yu-Gi-Oh! (7)](#yu-gi-oh-7)
- **[Skylanders (663)](#skylanders-663)**
  - [Skylanders: Spyro's Adventure (84)](#skylanders-spyros-adventure-84)
  - [Skylanders: Giants (104)](#skylanders-giants-104)
  - [Skylanders: Swap Force (111)](#skylanders-swap-force-111)
  - [Skylanders: Trap Team (166)](#skylanders-trap-team-166)
  - [Skylanders: SuperChargers (95)](#skylanders-superchargers-95)
  - [Skylanders: Imaginators (103)](#skylanders-imaginators-103)
- **[Disney Infinity (368)](#disney-infinity-368)**
  - [Disney Infinity (119)](#disney-infinity-119)
  - [Disney Infinity: 2.0 (140)](#disney-infinity-20-140)
  - [Disney Infinity 3.0 (109)](#disney-infinity-30-109)
- **[LEGO Dimensions (67)](#lego-dimensions-67)**

## Summary

| Line | Items | By type | Images present |
|---|---|---|---|
| amiibo | 932 | Card: 674, Figure: 240, Band: 9, Yarn: 5, Block: 4 | 932 |
| Skylanders | 663 | Skylander: 208, Trap: 60, Starter Pack: 54, Sensei: 50, Magic Item: 42, SuperCharger: 38, Vehicle: 36, Swapper: 30, Creation Crystal: 29, Trap Master: 28, Mini: 27, LightCore: 21, Adventure Pack: 16, Giant: 15, Battle Pack: 5, Trophy: 4 | 0 |
| Disney Infinity | 368 | Power Disc (Hexagonal): 123, Figure: 106, Power Disc (Round): 55, Starter Pack: 24, Play Set: 12, Play Set Pack: 10, Crystal Figure: 8, Power Disc Pack: 7, Toy Box Game: 7, Light FX Figure: 7, Toy Box Pack: 5, Figure Pack: 3, Exclusive / Promo: 1 | 319 |
| LEGO Dimensions | 67 | Fun Pack: 38, Level Pack: 10, Team Pack: 9, Starter Pack: 5, Story Pack: 3, Polybag / Promo: 2 | 67 |

Generated 2026-12-05 from the CSVs.

## amiibo (932)

### 8-bit Mario (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0056 | 8-Bit Mario Classic Color | Figure | Super Mario | `00000000-02380602` | `AMF0056-8-bit-mario-classic-color.png` | ✓ |
| AMF0057 | 8-Bit Mario Modern Color | Figure | Super Mario | `00000000-02390602` | `AMF0057-8-bit-mario-modern-color.png` | ✓ |

### Animal Crossing (525)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0001 | Isabelle | Card | Animal Crossing | `01810001-00440502` | `AMC0001-isabelle.png` | ✓ |
| AMC0002 | DJ KK | Card | Animal Crossing | `01820101-00460502` | `AMC0002-dj-kk.png` | ✓ |
| AMC0003 | Tom Nook | Card | Animal Crossing | `01830001-00450502` | `AMC0003-tom-nook.png` | ✓ |
| AMC0004 | Timmy | Card | Animal Crossing | `01850001-004B0502` | `AMC0004-timmy.png` | ✓ |
| AMC0005 | Sable | Card | Animal Crossing | `01870001-00470502` | `AMC0005-sable.png` | ✓ |
| AMC0006 | Digby | Card | Animal Crossing | `018C0001-004C0502` | `AMC0006-digby.png` | ✓ |
| AMC0007 | Resetti | Card | Animal Crossing | `018E0001-00490502` | `AMC0007-resetti.png` | ✓ |
| AMC0008 | Harriet | Card | Animal Crossing | `01910001-004E0502` | `AMC0008-harriet.png` | ✓ |
| AMC0009 | Kapp'n | Card | Animal Crossing | `01960001-00480502` | `AMC0009-kapp-n.png` | ✓ |
| AMC0010 | Joan | Card | Animal Crossing | `01A30001-004A0502` | `AMC0010-joan.png` | ✓ |
| AMC0011 | Pascal | Card | Animal Crossing | `01A40001-004D0502` | `AMC0011-pascal.png` | ✓ |
| AMC0012 | Saharah | Card | Animal Crossing | `01A60001-00500502` | `AMC0012-saharah.png` | ✓ |
| AMC0013 | Redd | Card | Animal Crossing | `01A80001-004F0502` | `AMC0013-redd.png` | ✓ |
| AMC0014 | Lyle | Card | Animal Crossing | `01AA0001-00530502` | `AMC0014-lyle.png` | ✓ |
| AMC0015 | Tortimer | Card | Animal Crossing | `01B00001-00520502` | `AMC0015-tortimer.png` | ✓ |
| AMC0016 | Luna | Card | Animal Crossing | `01B50001-00510502` | `AMC0016-luna.png` | ✓ |
| AMC0017 | Lottie | Card | Animal Crossing | `01C10001-00540502` | `AMC0017-lottie.png` | ✓ |
| AMC0018 | Cyrano | Card | Animal Crossing | `02000001-00A10502` | `AMC0018-cyrano.png` | ✓ |
| AMC0019 | Annalisa | Card | Animal Crossing | `02080001-00960502` | `AMC0019-annalisa.png` | ✓ |
| AMC0020 | Curt | Card | Animal Crossing | `02160001-00570502` | `AMC0020-curt.png` | ✓ |
| AMC0021 | Nate | Card | Animal Crossing | `02190001-007E0502` | `AMC0021-nate.png` | ✓ |
| AMC0022 | Tutu | Card | Animal Crossing | `021B0001-00800502` | `AMC0022-tutu.png` | ✓ |
| AMC0023 | Jitters | Card | Animal Crossing | `02310001-006A0502` | `AMC0023-jitters.png` | ✓ |
| AMC0024 | Midge | Card | Animal Crossing | `02350001-00840502` | `AMC0024-midge.png` | ✓ |
| AMC0025 | T-Bone | Card | Animal Crossing | `024F0001-00810502` | `AMC0025-t-bone.png` | ✓ |
| AMC0026 | Bob | Card | Animal Crossing | `025D0001-00550502` | `AMC0026-bob.png` | ✓ |
| AMC0027 | Kiki | Card | Animal Crossing | `02610001-00650502` | `AMC0027-kiki.png` | ✓ |
| AMC0028 | Punchy | Card | Animal Crossing | `02630001-00750502` | `AMC0028-punchy.png` | ✓ |
| AMC0029 | Kabuki | Card | Animal Crossing | `02660001-00680502` | `AMC0029-kabuki.png` | ✓ |
| AMC0030 | Monique | Card | Animal Crossing | `02680001-007D0502` | `AMC0030-monique.png` | ✓ |
| AMC0031 | Bluebear | Card | Animal Crossing | `027D0001-00630502` | `AMC0031-bluebear.png` | ✓ |
| AMC0032 | Pudge | Card | Animal Crossing | `02800001-00830502` | `AMC0032-pudge.png` | ✓ |
| AMC0033 | Cheri | Card | Animal Crossing | `02870001-005A0502` | `AMC0033-cheri.png` | ✓ |
| AMC0034 | Goose | Card | Animal Crossing | `02990001-00950502` | `AMC0034-goose.png` | ✓ |
| AMC0035 | Knox | Card | Animal Crossing | `02A40001-00720502` | `AMC0035-knox.png` | ✓ |
| AMC0036 | Patty | Card | Animal Crossing | `02B10001-00690502` | `AMC0036-patty.png` | ✓ |
| AMC0037 | Alli | Card | Animal Crossing | `02C40001-00670502` | `AMC0037-alli.png` | ✓ |
| AMC0038 | Fauna | Card | Animal Crossing | `02D60001-00560502` | `AMC0038-fauna.png` | ✓ |
| AMC0039 | Lopez | Card | Animal Crossing | `02DB0001-005E0502` | `AMC0039-lopez.png` | ✓ |
| AMC0040 | Diana | Card | Animal Crossing | `02DE0001-009C0502` | `AMC0040-diana.png` | ✓ |
| AMC0041 | Portia | Card | Animal Crossing | `02EF0001-00580502` | `AMC0041-portia.png` | ✓ |
| AMC0042 | Walker | Card | Animal Crossing | `02F00001-00A70502` | `AMC0042-walker.png` | ✓ |
| AMC0043 | Benjamin | Card | Animal Crossing | `02FA0001-00970502` | `AMC0043-benjamin.png` | ✓ |
| AMC0044 | Cherry | Card | Animal Crossing | `02FB0001-00900502` | `AMC0044-cherry.png` | ✓ |
| AMC0045 | Bill | Card | Animal Crossing | `03070001-00640502` | `AMC0045-bill.png` | ✓ |
| AMC0046 | Deena | Card | Animal Crossing | `030B0001-00790502` | `AMC0046-deena.png` | ✓ |
| AMC0047 | Molly | Card | Animal Crossing | `03170001-00A60502` | `AMC0047-molly.png` | ✓ |
| AMC0048 | Quillson | Card | Animal Crossing | `03180001-006C0502` | `AMC0048-quillson.png` | ✓ |
| AMC0049 | Opal | Card | Animal Crossing | `03230001-00760502` | `AMC0049-opal.png` | ✓ |
| AMC0050 | Axel | Card | Animal Crossing | `03290001-009D0502` | `AMC0050-axel.png` | ✓ |
| AMC0051 | Jeremiah | Card | Animal Crossing | `033F0001-008F0502` | `AMC0051-jeremiah.png` | ✓ |
| AMC0052 | Jambette | Card | Animal Crossing | `03450001-005F0502` | `AMC0052-jambette.png` | ✓ |
| AMC0053 | Gigi | Card | Animal Crossing | `03480001-006B0502` | `AMC0053-gigi.png` | ✓ |
| AMC0054 | Henry | Card | Animal Crossing | `034B0001-009F0502` | `AMC0054-henry.png` | ✓ |
| AMC0055 | Gruff | Card | Animal Crossing | `035A0001-00850502` | `AMC0055-gruff.png` | ✓ |
| AMC0056 | Al | Card | Animal Crossing | `03710001-005C0502` | `AMC0056-al.png` | ✓ |
| AMC0057 | Clay | Card | Animal Crossing | `03830001-009B0502` | `AMC0057-clay.png` | ✓ |
| AMC0058 | Flurry | Card | Animal Crossing | `03840001-00860502` | `AMC0058-flurry.png` | ✓ |
| AMC0059 | Bertha | Card | Animal Crossing | `03930001-00A00502` | `AMC0059-bertha.png` | ✓ |
| AMC0060 | Biff | Card | Animal Crossing | `03940001-00890502` | `AMC0060-biff.png` | ✓ |
| AMC0061 | Roscoe | Card | Animal Crossing | `03A80001-00910502` | `AMC0061-roscoe.png` | ✓ |
| AMC0062 | Winnie | Card | Animal Crossing | `03A90001-00710502` | `AMC0062-winnie.png` | ✓ |
| AMC0063 | Clyde | Card | Animal Crossing | `03AE0001-00870502` | `AMC0063-clyde.png` | ✓ |
| AMC0064 | Yuka | Card | Animal Crossing | `03BC0001-008A0502` | `AMC0064-yuka.png` | ✓ |
| AMC0065 | Eugene | Card | Animal Crossing | `03C60001-00930502` | `AMC0065-eugene.png` | ✓ |
| AMC0066 | Marcie | Card | Animal Crossing | `03DB0001-006D0502` | `AMC0066-marcie.png` | ✓ |
| AMC0067 | Lionel | Card | Animal Crossing | `03EE0001-008B0502` | `AMC0067-lionel.png` | ✓ |
| AMC0068 | Shari | Card | Animal Crossing | `04000001-006F0502` | `AMC0068-shari.png` | ✓ |
| AMC0069 | Deli | Card | Animal Crossing | `04010001-00660502` | `AMC0069-deli.png` | ✓ |
| AMC0070 | Limberg | Card | Animal Crossing | `040D0001-00780502` | `AMC0070-limberg.png` | ✓ |
| AMC0071 | Bella | Card | Animal Crossing | `040E0001-00880502` | `AMC0071-bella.png` | ✓ |
| AMC0072 | Samson | Card | Animal Crossing | `04100001-007F0502` | `AMC0072-samson.png` | ✓ |
| AMC0073 | Octavian | Card | Animal Crossing | `04290001-00700502` | `AMC0073-octavian.png` | ✓ |
| AMC0074 | Phil | Card | Animal Crossing | `043D0001-007C0502` | `AMC0074-phil.png` | ✓ |
| AMC0075 | Amelia | Card | Animal Crossing | `044C0001-008E0502` | `AMC0075-amelia.png` | ✓ |
| AMC0076 | Sterling | Card | Animal Crossing | `04520001-00730502` | `AMC0076-sterling.png` | ✓ |
| AMC0077 | Roald | Card | Animal Crossing | `04600001-00A50502` | `AMC0077-roald.png` | ✓ |
| AMC0078 | Puck | Card | Animal Crossing | `04650001-006E0502` | `AMC0078-puck.png` | ✓ |
| AMC0079 | Flo | Card | Animal Crossing | `046C0001-008C0502` | `AMC0079-flo.png` | ✓ |
| AMC0080 | Truffles | Card | Animal Crossing | `04790001-00920502` | `AMC0080-truffles.png` | ✓ |
| AMC0081 | Rasher | Card | Animal Crossing | `047A0001-00600502` | `AMC0081-rasher.png` | ✓ |
| AMC0082 | Cobb | Card | Animal Crossing | `04800001-008D0502` | `AMC0082-cobb.png` | ✓ |
| AMC0083 | Pancetti | Card | Animal Crossing | `04880001-00980502` | `AMC0083-pancetti.png` | ✓ |
| AMC0084 | Bunnie | Card | Animal Crossing | `04940001-009A0502` | `AMC0084-bunnie.png` | ✓ |
| AMC0085 | Snake | Card | Animal Crossing | `04970001-007A0502` | `AMC0085-snake.png` | ✓ |
| AMC0086 | Tiffany | Card | Animal Crossing | `049B0001-00610502` | `AMC0086-tiffany.png` | ✓ |
| AMC0087 | Bonbon | Card | Animal Crossing | `04A50001-00740502` | `AMC0087-bonbon.png` | ✓ |
| AMC0088 | Cole | Card | Animal Crossing | `04A60001-00A30502` | `AMC0088-cole.png` | ✓ |
| AMC0089 | Renée | Card | Animal Crossing | `04BA0001-005D0502` | `AMC0089-ren-e.png` | ✓ |
| AMC0090 | Eunice | Card | Animal Crossing | `04C70001-00940502` | `AMC0090-eunice.png` | ✓ |
| AMC0091 | Willow | Card | Animal Crossing | `04CC0001-00A40502` | `AMC0091-willow.png` | ✓ |
| AMC0092 | Muffy | Card | Animal Crossing | `04D10001-009E0502` | `AMC0092-muffy.png` | ✓ |
| AMC0093 | Peanut | Card | Animal Crossing | `04DD0001-00A20502` | `AMC0093-peanut.png` | ✓ |
| AMC0094 | Mint | Card | Animal Crossing | `04E60001-00820502` | `AMC0094-mint.png` | ✓ |
| AMC0095 | Poppy | Card | Animal Crossing | `04EC0001-00770502` | `AMC0095-poppy.png` | ✓ |
| AMC0096 | Sheldon | Card | Animal Crossing | `04ED0001-00620502` | `AMC0096-sheldon.png` | ✓ |
| AMC0097 | Bangle | Card | Animal Crossing | `04FD0001-007B0502` | `AMC0097-bangle.png` | ✓ |
| AMC0098 | Leonardo | Card | Animal Crossing | `04FE0001-00590502` | `AMC0098-leonardo.png` | ✓ |
| AMC0099 | Chief | Card | Animal Crossing | `050B0001-00990502` | `AMC0099-chief.png` | ✓ |
| AMC0100 | Kyle | Card | Animal Crossing | `05150001-005B0502` | `AMC0100-kyle.png` | ✓ |
| AMC0101 | Isabelle - Character Parfait | Card | Animal Crossing | `01810001-01D40502` | `AMC0101-isabelle-character-parfait.png` | ✓ |
| AMC0102 | Isabelle - Winter | Card | Animal Crossing | `01810101-00B40502` | `AMC0102-isabelle-winter.png` | ✓ |
| AMC0103 | K.K. Slider | Card | Animal Crossing | `01820001-00A80502` | `AMC0103-k-k-slider.png` | ✓ |
| AMC0104 | Tommy - Uniform | Card | Animal Crossing | `01860101-00AF0502` | `AMC0104-tommy-uniform.png` | ✓ |
| AMC0105 | Labelle | Card | Animal Crossing | `01890001-00AB0502` | `AMC0105-labelle.png` | ✓ |
| AMC0106 | Reese | Card | Animal Crossing | `018A0001-00A90502` | `AMC0106-reese.png` | ✓ |
| AMC0107 | Don Resetti | Card | Animal Crossing | `018F0001-00B30502` | `AMC0107-don-resetti.png` | ✓ |
| AMC0108 | Kicks | Card | Animal Crossing | `01940001-00AA0502` | `AMC0108-kicks.png` | ✓ |
| AMC0109 | Porter | Card | Animal Crossing | `01950001-00B00502` | `AMC0109-porter.png` | ✓ |
| AMC0110 | Leila | Card | Animal Crossing | `01980001-00B10502` | `AMC0110-leila.png` | ✓ |
| AMC0111 | Chip | Card | Animal Crossing | `019A0001-00B70502` | `AMC0111-chip.png` | ✓ |
| AMC0112 | Nat | Card | Animal Crossing | `019B0001-00B60502` | `AMC0112-nat.png` | ✓ |
| AMC0113 | Copper | Card | Animal Crossing | `019D0001-00AC0502` | `AMC0113-copper.png` | ✓ |
| AMC0114 | Booker | Card | Animal Crossing | `019E0001-00AD0502` | `AMC0114-booker.png` | ✓ |
| AMC0115 | Jack | Card | Animal Crossing | `01AD0001-00B80502` | `AMC0115-jack.png` | ✓ |
| AMC0116 | Shrunk | Card | Animal Crossing | `01B10001-00B20502` | `AMC0116-shrunk.png` | ✓ |
| AMC0117 | Blanca | Card | Animal Crossing | `01B30001-00B50502` | `AMC0117-blanca.png` | ✓ |
| AMC0118 | Katie | Card | Animal Crossing | `01B60001-00AE0502` | `AMC0118-katie.png` | ✓ |
| AMC0119 | Pango | Card | Animal Crossing | `02020001-01030502` | `AMC0119-pango.png` | ✓ |
| AMC0120 | Teddy | Card | Animal Crossing | `02140001-00E40502` | `AMC0120-teddy.png` | ✓ |
| AMC0121 | Groucho | Card | Animal Crossing | `021A0001-00DA0502` | `AMC0121-groucho.png` | ✓ |
| AMC0122 | Charlise | Card | Animal Crossing | `02200001-00FD0502` | `AMC0122-charlise.png` | ✓ |
| AMC0123 | Jay | Card | Animal Crossing | `022D0001-00F20502` | `AMC0123-jay.png` | ✓ |
| AMC0124 | Lucha | Card | Animal Crossing | `023C0001-00BD0502` | `AMC0124-lucha.png` | ✓ |
| AMC0125 | Peck | Card | Animal Crossing | `023E0001-00D10502` | `AMC0125-peck.png` | ✓ |
| AMC0126 | Coach | Card | Animal Crossing | `02510001-00C10502` | `AMC0126-coach.png` | ✓ |
| AMC0127 | Vic | Card | Animal Crossing | `02520001-00FE0502` | `AMC0127-vic.png` | ✓ |
| AMC0128 | Olivia | Card | Animal Crossing | `02600001-00D20502` | `AMC0128-olivia.png` | ✓ |
| AMC0129 | Kid Cat | Card | Animal Crossing | `02670001-01080502` | `AMC0129-kid-cat.png` | ✓ |
| AMC0130 | Kitty | Card | Animal Crossing | `026B0001-00E90502` | `AMC0130-kitty.png` | ✓ |
| AMC0131 | Tom | Card | Animal Crossing | `026C0001-00C30502` | `AMC0131-tom.png` | ✓ |
| AMC0132 | Felicity | Card | Animal Crossing | `026E0001-00BA0502` | `AMC0132-felicity.png` | ✓ |
| AMC0133 | Ankha | Card | Animal Crossing | `02700001-00FF0502` | `AMC0133-ankha.png` | ✓ |
| AMC0134 | Poncho | Card | Animal Crossing | `027F0001-00B90502` | `AMC0134-poncho.png` | ✓ |
| AMC0135 | Vladimir | Card | Animal Crossing | `02830001-00C70502` | `AMC0135-vladimir.png` | ✓ |
| AMC0136 | Pekoe | Card | Animal Crossing | `028B0001-00E30502` | `AMC0136-pekoe.png` | ✓ |
| AMC0137 | Benedict | Card | Animal Crossing | `029A0001-00EE0502` | `AMC0137-benedict.png` | ✓ |
| AMC0138 | Egbert | Card | Animal Crossing | `029B0001-00CB0502` | `AMC0138-egbert.png` | ✓ |
| AMC0139 | Tipper | Card | Animal Crossing | `02B20001-00C40502` | `AMC0139-tipper.png` | ✓ |
| AMC0140 | Alfonso | Card | Animal Crossing | `02C30001-00DC0502` | `AMC0140-alfonso.png` | ✓ |
| AMC0141 | Sly | Card | Animal Crossing | `02C90001-00CD0502` | `AMC0141-sly.png` | ✓ |
| AMC0142 | Zell | Card | Animal Crossing | `02D80001-00E20502` | `AMC0142-zell.png` | ✓ |
| AMC0143 | Fuchsia | Card | Animal Crossing | `02DC0001-00BE0502` | `AMC0143-fuchsia.png` | ✓ |
| AMC0144 | Beau | Card | Animal Crossing | `02DD0001-00EA0502` | `AMC0144-beau.png` | ✓ |
| AMC0145 | Butch | Card | Animal Crossing | `02EB0001-00DE0502` | `AMC0145-butch.png` | ✓ |
| AMC0146 | Cookie | Card | Animal Crossing | `02F20001-00CC0502` | `AMC0146-cookie.png` | ✓ |
| AMC0147 | Marcel | Card | Animal Crossing | `02F90001-01020502` | `AMC0147-marcel.png` | ✓ |
| AMC0148 | Pate | Card | Animal Crossing | `03090001-00C60502` | `AMC0148-pate.png` | ✓ |
| AMC0149 | Drake | Card | Animal Crossing | `03100001-00F80502` | `AMC0149-drake.png` | ✓ |
| AMC0150 | Scoot | Card | Animal Crossing | `03110001-00D60502` | `AMC0150-scoot.png` | ✓ |
| AMC0151 | Big Top | Card | Animal Crossing | `03250001-010A0502` | `AMC0151-big-top.png` | ✓ |
| AMC0152 | Tia | Card | Animal Crossing | `032D0001-00BC0502` | `AMC0152-tia.png` | ✓ |
| AMC0153 | Camofrog | Card | Animal Crossing | `033B0001-00FA0502` | `AMC0153-camofrog.png` | ✓ |
| AMC0154 | Drift | Card | Animal Crossing | `033C0001-01000502` | `AMC0154-drift.png` | ✓ |
| AMC0155 | Prince | Card | Animal Crossing | `03440001-00C50502` | `AMC0155-prince.png` | ✓ |
| AMC0156 | Nan | Card | Animal Crossing | `03570001-00EB0502` | `AMC0156-nan.png` | ✓ |
| AMC0157 | Kidd | Card | Animal Crossing | `035D0001-00C90502` | `AMC0157-kidd.png` | ✓ |
| AMC0158 | Cesar | Card | Animal Crossing | `03690001-00D30502` | `AMC0158-cesar.png` | ✓ |
| AMC0159 | Rocket | Card | Animal Crossing | `03720001-010B0502` | `AMC0159-rocket.png` | ✓ |
| AMC0160 | Rodney | Card | Animal Crossing | `03810001-00D50502` | `AMC0160-rodney.png` | ✓ |
| AMC0161 | Hamphrey | Card | Animal Crossing | `03850001-01060502` | `AMC0161-hamphrey.png` | ✓ |
| AMC0162 | Harry | Card | Animal Crossing | `03980001-00BF0502` | `AMC0162-harry.png` | ✓ |
| AMC0163 | Savannah | Card | Animal Crossing | `03A60001-00C80502` | `AMC0163-savannah.png` | ✓ |
| AMC0164 | Ed | Card | Animal Crossing | `03AA0001-00E60502` | `AMC0164-ed.png` | ✓ |
| AMC0165 | Julian | Card | Animal Crossing | `03B10001-00F00502` | `AMC0165-julian.png` | ✓ |
| AMC0166 | Alice | Card | Animal Crossing | `03BD0001-00F90502` | `AMC0166-alice.png` | ✓ |
| AMC0167 | Ozzie | Card | Animal Crossing | `03C10001-00BB0502` | `AMC0167-ozzie.png` | ✓ |
| AMC0168 | Kitt | Card | Animal Crossing | `03D10001-00C20502` | `AMC0168-kitt.png` | ✓ |
| AMC0169 | Mathilda | Card | Animal Crossing | `03D20001-00E50502` | `AMC0169-mathilda.png` | ✓ |
| AMC0170 | Bud | Card | Animal Crossing | `03E60001-00EC0502` | `AMC0170-bud.png` | ✓ |
| AMC0171 | Nana | Card | Animal Crossing | `03FA0001-00D00502` | `AMC0171-nana.png` | ✓ |
| AMC0172 | Flip | Card | Animal Crossing | `03FF0001-00F40502` | `AMC0172-flip.png` | ✓ |
| AMC0173 | Anicotti | Card | Animal Crossing | `04160001-00FB0502` | `AMC0173-anicotti.png` | ✓ |
| AMC0174 | Broccolo | Card | Animal Crossing | `04180001-00D80502` | `AMC0174-broccolo.png` | ✓ |
| AMC0175 | Moose | Card | Animal Crossing | `041A0001-00E00502` | `AMC0175-moose.png` | ✓ |
| AMC0176 | Bettina | Card | Animal Crossing | `041B0001-00F10502` | `AMC0176-bettina.png` | ✓ |
| AMC0177 | Gladys | Card | Animal Crossing | `04370001-01050502` | `AMC0177-gladys.png` | ✓ |
| AMC0178 | Phoebe | Card | Animal Crossing | `04400001-00CA0502` | `AMC0178-phoebe.png` | ✓ |
| AMC0179 | Avery | Card | Animal Crossing | `04500001-00CF0502` | `AMC0179-avery.png` | ✓ |
| AMC0180 | Keaton | Card | Animal Crossing | `04530001-01040502` | `AMC0180-keaton.png` | ✓ |
| AMC0181 | Hopper | Card | Animal Crossing | `04620001-00F60502` | `AMC0181-hopper.png` | ✓ |
| AMC0182 | Gwen | Card | Animal Crossing | `04640001-00C00502` | `AMC0182-gwen.png` | ✓ |
| AMC0183 | Sprinkle | Card | Animal Crossing | `046D0001-00F30502` | `AMC0183-sprinkle.png` | ✓ |
| AMC0184 | Hugh | Card | Animal Crossing | `047B0001-00F50502` | `AMC0184-hugh.png` | ✓ |
| AMC0185 | Chops | Card | Animal Crossing | `04860001-00FC0502` | `AMC0185-chops.png` | ✓ |
| AMC0186 | Agnes | Card | Animal Crossing | `04890001-00EF0502` | `AMC0186-agnes.png` | ✓ |
| AMC0187 | Coco | Card | Animal Crossing | `04960001-00D90502` | `AMC0187-coco.png` | ✓ |
| AMC0188 | Gabi | Card | Animal Crossing | `04990001-00DF0502` | `AMC0188-gabi.png` | ✓ |
| AMC0189 | Ruby | Card | Animal Crossing | `049D0001-00ED0502` | `AMC0189-ruby.png` | ✓ |
| AMC0190 | Carmen | Card | Animal Crossing | `04A40001-00D40502` | `AMC0190-carmen.png` | ✓ |
| AMC0191 | Rhonda | Card | Animal Crossing | `04B30001-00DD0502` | `AMC0191-rhonda.png` | ✓ |
| AMC0192 | Vesta | Card | Animal Crossing | `04C50001-01010502` | `AMC0192-vesta.png` | ✓ |
| AMC0193 | Wendy | Card | Animal Crossing | `04CE0001-00DB0502` | `AMC0193-wendy.png` | ✓ |
| AMC0194 | Timbra | Card | Animal Crossing | `04CF0001-00E10502` | `AMC0194-timbra.png` | ✓ |
| AMC0195 | Blaire | Card | Animal Crossing | `04DE0001-00CE0502` | `AMC0195-blaire.png` | ✓ |
| AMC0196 | Filbert | Card | Animal Crossing | `04DF0001-00E80502` | `AMC0196-filbert.png` | ✓ |
| AMC0197 | Pecan | Card | Animal Crossing | `04E00001-00F70502` | `AMC0197-pecan.png` | ✓ |
| AMC0198 | Agent S | Card | Animal Crossing | `04E20001-01090502` | `AMC0198-agent-s.png` | ✓ |
| AMC0199 | Bianca | Card | Animal Crossing | `05000001-00E70502` | `AMC0199-bianca.png` | ✓ |
| AMC0200 | Whitney | Card | Animal Crossing | `050E0001-00D70502` | `AMC0200-whitney.png` | ✓ |
| AMC0201 | Freya | Card | Animal Crossing | `05100001-01070502` | `AMC0201-freya.png` | ✓ |
| AMC0202 | Rosie - Amiibo Festival | Card | Animal Crossing | `025F0001-01D70502` | `AMC0202-rosie-amiibo-festival.png` | ✓ |
| AMC0203 | Stitches - Amiibo Festival | Card | Animal Crossing | `02820001-01D60502` | `AMC0203-stitches-amiibo-festival.png` | ✓ |
| AMC0204 | Goldie - Amiibo Festival | Card | Animal Crossing | `02EA0001-01D50502` | `AMC0204-goldie-amiibo-festival.png` | ✓ |
| AMC0205 | Isabelle - Kimono | Card | Animal Crossing | `01810201-011A0502` | `AMC0205-isabelle-kimono.png` | ✓ |
| AMC0206 | Tom Nook - Jacket | Card | Animal Crossing | `01830101-010E0502` | `AMC0206-tom-nook-jacket.png` | ✓ |
| AMC0207 | Timmy - Full Apron | Card | Animal Crossing | `01850201-01170502` | `AMC0207-timmy-full-apron.png` | ✓ |
| AMC0208 | Mabel | Card | Animal Crossing | `01880001-01120502` | `AMC0208-mabel.png` | ✓ |
| AMC0209 | Cyrus | Card | Animal Crossing | `018B0001-01150502` | `AMC0209-cyrus.png` | ✓ |
| AMC0210 | Digby - Raincoat | Card | Animal Crossing | `018C0101-01180502` | `AMC0210-digby-raincoat.png` | ✓ |
| AMC0211 | Rover | Card | Animal Crossing | `018D0001-010C0502` | `AMC0211-rover.png` | ✓ |
| AMC0212 | Don Resetti - Without Hat | Card | Animal Crossing | `018F0101-01190502` | `AMC0212-don-resetti-without-hat.png` | ✓ |
| AMC0213 | Blathers | Card | Animal Crossing | `01920001-010D0502` | `AMC0213-blathers.png` | ✓ |
| AMC0214 | Grams | Card | Animal Crossing | `01990001-01160502` | `AMC0214-grams.png` | ✓ |
| AMC0215 | Pete | Card | Animal Crossing | `019F0001-01110502` | `AMC0215-pete.png` | ✓ |
| AMC0216 | Pelly | Card | Animal Crossing | `01A00001-010F0502` | `AMC0216-pelly.png` | ✓ |
| AMC0217 | Phyllis | Card | Animal Crossing | `01A10001-01100502` | `AMC0217-phyllis.png` | ✓ |
| AMC0218 | Wendell | Card | Animal Crossing | `01A70001-01140502` | `AMC0218-wendell.png` | ✓ |
| AMC0219 | Franklin | Card | Animal Crossing | `01AE0001-011B0502` | `AMC0219-franklin.png` | ✓ |
| AMC0220 | Jingle | Card | Animal Crossing | `01AF0001-011C0502` | `AMC0220-jingle.png` | ✓ |
| AMC0221 | Leif | Card | Animal Crossing | `01B40001-01130502` | `AMC0221-leif.png` | ✓ |
| AMC0222 | Antonio | Card | Animal Crossing | `02010001-016A0502` | `AMC0222-antonio.png` | ✓ |
| AMC0223 | Paula | Card | Animal Crossing | `021E0001-01230502` | `AMC0223-paula.png` | ✓ |
| AMC0224 | Beardo | Card | Animal Crossing | `02210001-013C0502` | `AMC0224-beardo.png` | ✓ |
| AMC0225 | Klaus | Card | Animal Crossing | `02220001-01440502` | `AMC0225-klaus.png` | ✓ |
| AMC0226 | Anchovy | Card | Animal Crossing | `022F0001-011E0502` | `AMC0226-anchovy.png` | ✓ |
| AMC0227 | Sparro | Card | Animal Crossing | `023F0001-01660502` | `AMC0227-sparro.png` | ✓ |
| AMC0228 | Rodeo | Card | Animal Crossing | `024B0001-01260502` | `AMC0228-rodeo.png` | ✓ |
| AMC0229 | Mitzi | Card | Animal Crossing | `025E0001-01250502` | `AMC0229-mitzi.png` | ✓ |
| AMC0230 | Tangy | Card | Animal Crossing | `02620001-01370502` | `AMC0230-tangy.png` | ✓ |
| AMC0231 | Moe | Card | Animal Crossing | `02650001-01540502` | `AMC0231-moe.png` | ✓ |
| AMC0232 | Tabby | Card | Animal Crossing | `02690001-011F0502` | `AMC0232-tabby.png` | ✓ |
| AMC0233 | Stinky | Card | Animal Crossing | `026A0001-01460502` | `AMC0233-stinky.png` | ✓ |
| AMC0234 | Merry | Card | Animal Crossing | `026D0001-013F0502` | `AMC0234-merry.png` | ✓ |
| AMC0235 | Maple | Card | Animal Crossing | `027E0001-01690502` | `AMC0235-maple.png` | ✓ |
| AMC0236 | Kody | Card | Animal Crossing | `02810001-01200502` | `AMC0236-kody.png` | ✓ |
| AMC0237 | Chester | Card | Animal Crossing | `028C0001-013E0502` | `AMC0237-chester.png` | ✓ |
| AMC0238 | Ava | Card | Animal Crossing | `029E0001-013D0502` | `AMC0238-ava.png` | ✓ |
| AMC0239 | Ken | Card | Animal Crossing | `02A60001-01240502` | `AMC0239-ken.png` | ✓ |
| AMC0240 | Del | Card | Animal Crossing | `02C70001-01220502` | `AMC0240-del.png` | ✓ |
| AMC0241 | Drago | Card | Animal Crossing | `02CB0001-01360502` | `AMC0241-drago.png` | ✓ |
| AMC0242 | Bam | Card | Animal Crossing | `02D70001-01300502` | `AMC0242-bam.png` | ✓ |
| AMC0243 | Deirdre | Card | Animal Crossing | `02DA0001-01330502` | `AMC0243-deirdre.png` | ✓ |
| AMC0244 | Biskit | Card | Animal Crossing | `02ED0001-015A0502` | `AMC0244-biskit.png` | ✓ |
| AMC0245 | Daisy | Card | Animal Crossing | `02F10001-01450502` | `AMC0245-daisy.png` | ✓ |
| AMC0246 | Mac | Card | Animal Crossing | `02F80001-01380502` | `AMC0246-mac.png` | ✓ |
| AMC0247 | Joey | Card | Animal Crossing | `03080001-014D0502` | `AMC0247-joey.png` | ✓ |
| AMC0248 | Freckles | Card | Animal Crossing | `030E0001-012F0502` | `AMC0248-freckles.png` | ✓ |
| AMC0249 | Derwin | Card | Animal Crossing | `030F0001-016D0502` | `AMC0249-derwin.png` | ✓ |
| AMC0250 | Miranda | Card | Animal Crossing | `03130001-01210502` | `AMC0250-miranda.png` | ✓ |
| AMC0251 | Eloise | Card | Animal Crossing | `03260001-01390502` | `AMC0251-eloise.png` | ✓ |
| AMC0252 | Tucker | Card | Animal Crossing | `032C0001-01480502` | `AMC0252-tucker.png` | ✓ |
| AMC0253 | Lily | Card | Animal Crossing | `03380001-011D0502` | `AMC0253-lily.png` | ✓ |
| AMC0254 | Wart Jr. | Card | Animal Crossing | `033D0001-013A0502` | `AMC0254-wart-jr.png` | ✓ |
| AMC0255 | Cousteau | Card | Animal Crossing | `03420001-01280502` | `AMC0255-cousteau.png` | ✓ |
| AMC0256 | Diva | Card | Animal Crossing | `034A0001-01430502` | `AMC0256-diva.png` | ✓ |
| AMC0257 | Chevre | Card | Animal Crossing | `03560001-01350502` | `AMC0257-chevre.png` | ✓ |
| AMC0258 | Velma | Card | Animal Crossing | `035C0001-01290502` | `AMC0258-velma.png` | ✓ |
| AMC0259 | Violet | Card | Animal Crossing | `03700001-015D0502` | `AMC0259-violet.png` | ✓ |
| AMC0260 | Hans | Card | Animal Crossing | `03730001-01340502` | `AMC0260-hans.png` | ✓ |
| AMC0261 | Hamlet | Card | Animal Crossing | `037E0001-01560502` | `AMC0261-hamlet.png` | ✓ |
| AMC0262 | Soleil | Card | Animal Crossing | `03820001-016B0502` | `AMC0262-soleil.png` | ✓ |
| AMC0263 | Bubbles | Card | Animal Crossing | `03920001-01270502` | `AMC0263-bubbles.png` | ✓ |
| AMC0264 | Buck | Card | Animal Crossing | `03A40001-014F0502` | `AMC0264-buck.png` | ✓ |
| AMC0265 | Victoria | Card | Animal Crossing | `03A50001-015B0502` | `AMC0265-victoria.png` | ✓ |
| AMC0266 | Colton | Card | Animal Crossing | `03AF0001-012C0502` | `AMC0266-colton.png` | ✓ |
| AMC0267 | Canberra | Card | Animal Crossing | `03C40001-012B0502` | `AMC0267-canberra.png` | ✓ |
| AMC0268 | Lyman | Card | Animal Crossing | `03C50001-015C0502` | `AMC0268-lyman.png` | ✓ |
| AMC0269 | Astrid | Card | Animal Crossing | `03D60001-01570502` | `AMC0269-astrid.png` | ✓ |
| AMC0270 | Rooney | Card | Animal Crossing | `03DA0001-01510502` | `AMC0270-rooney.png` | ✓ |
| AMC0271 | Elvis | Card | Animal Crossing | `03E70001-012A0502` | `AMC0271-elvis.png` | ✓ |
| AMC0272 | Tammi | Card | Animal Crossing | `03FC0001-01470502` | `AMC0272-tammi.png` | ✓ |
| AMC0273 | Monty | Card | Animal Crossing | `03FD0001-01580502` | `AMC0273-monty.png` | ✓ |
| AMC0274 | Dora | Card | Animal Crossing | `040C0001-01590502` | `AMC0274-dora.png` | ✓ |
| AMC0275 | Bree | Card | Animal Crossing | `040F0001-01500502` | `AMC0275-bree.png` | ✓ |
| AMC0276 | Greta | Card | Animal Crossing | `041C0001-01410502` | `AMC0276-greta.png` | ✓ |
| AMC0277 | Chadder | Card | Animal Crossing | `041E0001-015F0502` | `AMC0277-chadder.png` | ✓ |
| AMC0278 | Marina | Card | Animal Crossing | `042A0001-012D0502` | `AMC0278-marina.png` | ✓ |
| AMC0279 | Blanche | Card | Animal Crossing | `043E0001-01490502` | `AMC0279-blanche.png` | ✓ |
| AMC0280 | Flora | Card | Animal Crossing | `043F0001-01550502` | `AMC0280-flora.png` | ✓ |
| AMC0281 | Apollo | Card | Animal Crossing | `044B0001-016C0502` | `AMC0281-apollo.png` | ✓ |
| AMC0282 | Frank | Card | Animal Crossing | `04510001-015E0502` | `AMC0282-frank.png` | ✓ |
| AMC0283 | Cube | Card | Animal Crossing | `04610001-01610502` | `AMC0283-cube.png` | ✓ |
| AMC0284 | Friga | Card | Animal Crossing | `04630001-01310502` | `AMC0284-friga.png` | ✓ |
| AMC0285 | Boomer | Card | Animal Crossing | `04690001-01640502` | `AMC0285-boomer.png` | ✓ |
| AMC0286 | Curly | Card | Animal Crossing | `04780001-01630502` | `AMC0286-curly.png` | ✓ |
| AMC0287 | Spork/Crackle | Card | Animal Crossing | `047D0001-012E0502` | `AMC0287-spork-crackle.png` | ✓ |
| AMC0288 | Gala | Card | Animal Crossing | `04850001-014C0502` | `AMC0288-gala.png` | ✓ |
| AMC0289 | Gaston | Card | Animal Crossing | `04980001-014A0502` | `AMC0289-gaston.png` | ✓ |
| AMC0290 | Pippy | Card | Animal Crossing | `049A0001-014E0502` | `AMC0290-pippy.png` | ✓ |
| AMC0291 | Genji | Card | Animal Crossing | `049C0001-01400502` | `AMC0291-genji.png` | ✓ |
| AMC0292 | Francine | Card | Animal Crossing | `04A00001-016E0502` | `AMC0292-francine.png` | ✓ |
| AMC0293 | Chrissy | Card | Animal Crossing | `04A10001-016F0502` | `AMC0293-chrissy.png` | ✓ |
| AMC0294 | Merengue | Card | Animal Crossing | `04B90001-01600502` | `AMC0294-merengue.png` | ✓ |
| AMC0295 | Baabara | Card | Animal Crossing | `04C60001-01670502` | `AMC0295-baabara.png` | ✓ |
| AMC0296 | Curlos | Card | Animal Crossing | `04CD0001-01520502` | `AMC0296-curlos.png` | ✓ |
| AMC0297 | Caroline | Card | Animal Crossing | `04E30001-01650502` | `AMC0297-caroline.png` | ✓ |
| AMC0298 | Ricky | Card | Animal Crossing | `04E70001-01320502` | `AMC0298-ricky.png` | ✓ |
| AMC0299 | Marshal | Card | Animal Crossing | `04EE0001-014B0502` | `AMC0299-marshal.png` | ✓ |
| AMC0300 | Hazel | Card | Animal Crossing | `04EF0001-013B0502` | `AMC0300-hazel.png` | ✓ |
| AMC0301 | Rolf | Card | Animal Crossing | `04FA0001-01680502` | `AMC0301-rolf.png` | ✓ |
| AMC0302 | Claudia | Card | Animal Crossing | `04FF0001-01620502` | `AMC0302-claudia.png` | ✓ |
| AMC0303 | Wolfgang | Card | Animal Crossing | `050D0001-01420502` | `AMC0303-wolfgang.png` | ✓ |
| AMC0304 | Skye | Card | Animal Crossing | `05140001-01530502` | `AMC0304-skye.png` | ✓ |
| AMC0305 | K. K. Slider - Pikopuri | Card | Animal Crossing | `01820001-01D80502` | `AMC0305-k-k-slider-pikopuri.png` | ✓ |
| AMC0307 | Isabelle - Dress | Card | Animal Crossing | `01810301-01700502` | `AMC0307-isabelle-dress.png` | ✓ |
| AMC0308 | Timmy - Suit | Card | Animal Crossing | `01850401-01790502` | `AMC0308-timmy-suit.png` | ✓ |
| AMC0309 | Tommy - Suit | Card | Animal Crossing | `01860301-01750502` | `AMC0309-tommy-suit.png` | ✓ |
| AMC0310 | Resetti - Without Hat | Card | Animal Crossing | `018E0101-01780502` | `AMC0310-resetti-without-hat.png` | ✓ |
| AMC0311 | Brewster | Card | Animal Crossing | `01900001-01710502` | `AMC0311-brewster.png` | ✓ |
| AMC0312 | Celeste | Card | Animal Crossing | `01930001-01740502` | `AMC0312-celeste.png` | ✓ |
| AMC0313 | Leilani | Card | Animal Crossing | `01970001-01770502` | `AMC0313-leilani.png` | ✓ |
| AMC0314 | Phineas | Card | Animal Crossing | `019C0001-01730502` | `AMC0314-phineas.png` | ✓ |
| AMC0315 | Gulliver | Card | Animal Crossing | `01A20001-017D0502` | `AMC0315-gulliver.png` | ✓ |
| AMC0316 | Katrina | Card | Animal Crossing | `01A50001-01720502` | `AMC0316-katrina.png` | ✓ |
| AMC0317 | Redd - Shirt | Card | Animal Crossing | `01A80101-017E0502` | `AMC0317-redd-shirt.png` | ✓ |
| AMC0318 | Gracie | Card | Animal Crossing | `01A90001-01760502` | `AMC0318-gracie.png` | ✓ |
| AMC0319 | Pave | Card | Animal Crossing | `01AB0001-017C0502` | `AMC0319-pave.png` | ✓ |
| AMC0320 | Zipper | Card | Animal Crossing | `01AC0001-017F0502` | `AMC0320-zipper.png` | ✓ |
| AMC0321 | Shrunk - Loud Jacket | Card | Animal Crossing | `01B10101-017B0502` | `AMC0321-shrunk-loud-jacket.png` | ✓ |
| AMC0322 | Lottie - Black Skirt And Bow | Card | Animal Crossing | `01C10101-017A0502` | `AMC0322-lottie-black-skirt-and-bow.png` | ✓ |
| AMC0323 | Anabelle | Card | Animal Crossing | `02030001-019A0502` | `AMC0323-anabelle.png` | ✓ |
| AMC0324 | Olaf | Card | Animal Crossing | `02090001-019F0502` | `AMC0324-olaf.png` | ✓ |
| AMC0325 | Pinky | Card | Animal Crossing | `02150001-01820502` | `AMC0325-pinky.png` | ✓ |
| AMC0326 | Chow | Card | Animal Crossing | `02170001-01B30502` | `AMC0326-chow.png` | ✓ |
| AMC0327 | Grizzly | Card | Animal Crossing | `021D0001-01CD0502` | `AMC0327-grizzly.png` | ✓ |
| AMC0328 | Robin | Card | Animal Crossing | `022E0001-01D30502` | `AMC0328-robin.png` | ✓ |
| AMC0329 | Twiggy | Card | Animal Crossing | `02300001-01D20502` | `AMC0329-twiggy.png` | ✓ |
| AMC0330 | Jacques | Card | Animal Crossing | `023D0001-01B50502` | `AMC0330-jacques.png` | ✓ |
| AMC0331 | Angus | Card | Animal Crossing | `024A0001-01D10502` | `AMC0331-angus.png` | ✓ |
| AMC0332 | Rosie | Card | Animal Crossing | `025F0001-01C50502` | `AMC0332-rosie.png` | ✓ |
| AMC0333 | Purrl | Card | Animal Crossing | `02640001-01AC0502` | `AMC0333-purrl.png` | ✓ |
| AMC0334 | Lolly | Card | Animal Crossing | `026F0001-01900502` | `AMC0334-lolly.png` | ✓ |
| AMC0335 | Rudy | Card | Animal Crossing | `02710001-019B0502` | `AMC0335-rudy.png` | ✓ |
| AMC0336 | Katt | Card | Animal Crossing | `02720001-01860502` | `AMC0336-katt.png` | ✓ |
| AMC0337 | Stitches | Card | Animal Crossing | `02820001-01810502` | `AMC0337-stitches.png` | ✓ |
| AMC0338 | Barold | Card | Animal Crossing | `028D0001-01BD0502` | `AMC0338-barold.png` | ✓ |
| AMC0339 | Tammy | Card | Animal Crossing | `028E0001-019E0502` | `AMC0339-tammy.png` | ✓ |
| AMC0340 | Becky | Card | Animal Crossing | `02A20001-01BA0502` | `AMC0340-becky.png` | ✓ |
| AMC0341 | Broffina | Card | Animal Crossing | `02A50001-018C0502` | `AMC0341-broffina.png` | ✓ |
| AMC0342 | Naomi | Card | Animal Crossing | `02B80001-019C0502` | `AMC0342-naomi.png` | ✓ |
| AMC0343 | Gayle | Card | Animal Crossing | `02CA0001-01CA0502` | `AMC0343-gayle.png` | ✓ |
| AMC0344 | Bruce | Card | Animal Crossing | `02D90001-01C80502` | `AMC0344-bruce.png` | ✓ |
| AMC0345 | Erik | Card | Animal Crossing | `02DF0001-01910502` | `AMC0345-erik.png` | ✓ |
| AMC0346 | Goldie | Card | Animal Crossing | `02EA0001-01800502` | `AMC0346-goldie.png` | ✓ |
| AMC0347 | Lucky | Card | Animal Crossing | `02EC0001-01C40502` | `AMC0347-lucky.png` | ✓ |
| AMC0348 | Bones | Card | Animal Crossing | `02EE0001-01990502` | `AMC0348-bones.png` | ✓ |
| AMC0349 | Shep | Card | Animal Crossing | `02FC0001-018F0502` | `AMC0349-shep.png` | ✓ |
| AMC0350 | Maelle | Card | Animal Crossing | `030A0001-01C70502` | `AMC0350-maelle.png` | ✓ |
| AMC0351 | Pompom | Card | Animal Crossing | `030C0001-01B80502` | `AMC0351-pompom.png` | ✓ |
| AMC0352 | Mallary | Card | Animal Crossing | `030D0001-01840502` | `AMC0352-mallary.png` | ✓ |
| AMC0353 | Gloria | Card | Animal Crossing | `03160001-01C00502` | `AMC0353-gloria.png` | ✓ |
| AMC0354 | Dizzy | Card | Animal Crossing | `03240001-01890502` | `AMC0354-dizzy.png` | ✓ |
| AMC0355 | Margie | Card | Animal Crossing | `03270001-01C30502` | `AMC0355-margie.png` | ✓ |
| AMC0356 | Ribbot | Card | Animal Crossing | `03390001-01B10502` | `AMC0356-ribbot.png` | ✓ |
| AMC0357 | Frobert | Card | Animal Crossing | `033A0001-01CC0502` | `AMC0357-frobert.png` | ✓ |
| AMC0358 | Puddles | Card | Animal Crossing | `033E0001-01A20502` | `AMC0358-puddles.png` | ✓ |
| AMC0359 | Croque | Card | Animal Crossing | `03490001-018D0502` | `AMC0359-croque.png` | ✓ |
| AMC0360 | Pashmina | Card | Animal Crossing | `035E0001-018E0502` | `AMC0360-pashmina.png` | ✓ |
| AMC0361 | Peewee | Card | Animal Crossing | `036A0001-019D0502` | `AMC0361-peewee.png` | ✓ |
| AMC0362 | Boone | Card | Animal Crossing | `036B0001-018B0502` | `AMC0362-boone.png` | ✓ |
| AMC0363 | Apple | Card | Animal Crossing | `037F0001-01AA0502` | `AMC0363-apple.png` | ✓ |
| AMC0364 | Graham | Card | Animal Crossing | `03800001-01870502` | `AMC0364-graham.png` | ✓ |
| AMC0365 | Rocco | Card | Animal Crossing | `03900001-01850502` | `AMC0365-rocco.png` | ✓ |
| AMC0366 | Hippeux | Card | Animal Crossing | `03990001-01C20502` | `AMC0366-hippeux.png` | ✓ |
| AMC0367 | Elmer | Card | Animal Crossing | `03A70001-01A10502` | `AMC0367-elmer.png` | ✓ |
| AMC0368 | Peaches | Card | Animal Crossing | `03AC0001-01880502` | `AMC0368-peaches.png` | ✓ |
| AMC0369 | Annalise | Card | Animal Crossing | `03AD0001-01B20502` | `AMC0369-annalise.png` | ✓ |
| AMC0370 | Papi | Card | Animal Crossing | `03B00001-01A90502` | `AMC0370-papi.png` | ✓ |
| AMC0371 | Melba | Card | Animal Crossing | `03BE0001-01980502` | `AMC0371-melba.png` | ✓ |
| AMC0372 | Sydney | Card | Animal Crossing | `03BF0001-01BC0502` | `AMC0372-sydney.png` | ✓ |
| AMC0373 | Sylvia | Card | Animal Crossing | `03D70001-01B40502` | `AMC0373-sylvia.png` | ✓ |
| AMC0374 | Walt | Card | Animal Crossing | `03D90001-01A50502` | `AMC0374-walt.png` | ✓ |
| AMC0375 | Mott | Card | Animal Crossing | `03EC0001-01830502` | `AMC0375-mott.png` | ✓ |
| AMC0376 | Rory | Card | Animal Crossing | `03ED0001-01A30502` | `AMC0376-rory.png` | ✓ |
| AMC0377 | Simon | Card | Animal Crossing | `03FB0001-01CF0502` | `AMC0377-simon.png` | ✓ |
| AMC0378 | Elise | Card | Animal Crossing | `03FE0001-01A40502` | `AMC0378-elise.png` | ✓ |
| AMC0379 | Rod | Card | Animal Crossing | `04110001-01AB0502` | `AMC0379-rod.png` | ✓ |
| AMC0380 | Rizzo | Card | Animal Crossing | `04150001-01BB0502` | `AMC0380-rizzo.png` | ✓ |
| AMC0381 | Penelope | Card | Animal Crossing | `041D0001-018A0502` | `AMC0381-penelope.png` | ✓ |
| AMC0382 | Zucker | Card | Animal Crossing | `042B0001-01AF0502` | `AMC0382-zucker.png` | ✓ |
| AMC0383 | Queenie | Card | Animal Crossing | `04360001-01940502` | `AMC0383-queenie.png` | ✓ |
| AMC0384 | Cranston | Card | Animal Crossing | `043C0001-01CB0502` | `AMC0384-cranston.png` | ✓ |
| AMC0385 | Pierce | Card | Animal Crossing | `044D0001-01930502` | `AMC0385-pierce.png` | ✓ |
| AMC0386 | Celia | Card | Animal Crossing | `04540001-01AE0502` | `AMC0386-celia.png` | ✓ |
| AMC0387 | Aurora | Card | Animal Crossing | `045F0001-01A80502` | `AMC0387-aurora.png` | ✓ |
| AMC0388 | Iggly | Card | Animal Crossing | `046A0001-01D00502` | `AMC0388-iggly.png` | ✓ |
| AMC0389 | Tex | Card | Animal Crossing | `046B0001-01970502` | `AMC0389-tex.png` | ✓ |
| AMC0390 | Lucy | Card | Animal Crossing | `047C0001-01A00502` | `AMC0390-lucy.png` | ✓ |
| AMC0391 | Peggy | Card | Animal Crossing | `04830001-01B00502` | `AMC0391-peggy.png` | ✓ |
| AMC0392 | Kevin | Card | Animal Crossing | `04870001-01BF0502` | `AMC0392-kevin.png` | ✓ |
| AMC0393 | Dotty | Card | Animal Crossing | `04950001-01920502` | `AMC0393-dotty.png` | ✓ |
| AMC0394 | Doc | Card | Animal Crossing | `049E0001-01B70502` | `AMC0394-doc.png` | ✓ |
| AMC0395 | OHare | Card | Animal Crossing | `04A30001-01C90502` | `AMC0395-ohare.png` | ✓ |
| AMC0396 | Mira | Card | Animal Crossing | `04A70001-01A60502` | `AMC0396-mira.png` | ✓ |
| AMC0397 | Tank | Card | Animal Crossing | `04B20001-01B90502` | `AMC0397-tank.png` | ✓ |
| AMC0398 | Frita | Card | Animal Crossing | `04D00001-01960502` | `AMC0398-frita.png` | ✓ |
| AMC0399 | Pietro | Card | Animal Crossing | `04D20001-01A70502` | `AMC0399-pietro.png` | ✓ |
| AMC0400 | Nibbles | Card | Animal Crossing | `04E10001-01BE0502` | `AMC0400-nibbles.png` | ✓ |
| AMC0401 | Sally | Card | Animal Crossing | `04E40001-01B60502` | `AMC0401-sally.png` | ✓ |
| AMC0402 | Static | Card | Animal Crossing | `04E50001-01AD0502` | `AMC0402-static.png` | ✓ |
| AMC0403 | Cally | Card | Animal Crossing | `04E80001-01CE0502` | `AMC0403-cally.png` | ✓ |
| AMC0404 | Rowan | Card | Animal Crossing | `04FB0001-01C60502` | `AMC0404-rowan.png` | ✓ |
| AMC0405 | Lobo | Card | Animal Crossing | `050C0001-01C10502` | `AMC0405-lobo.png` | ✓ |
| AMC0406 | Fang | Card | Animal Crossing | `05110001-01950502` | `AMC0406-fang.png` | ✓ |
| AMC0407 | Snooty | Card | Animal Crossing | `02060001-03120502` | `AMC0407-snooty.png` | ✓ |
| AMC0408 | Ursala | Card | Animal Crossing | `021C0001-02F70502` | `AMC0408-ursala.png` | ✓ |
| AMC0409 | Ike | Card | Animal Crossing | `021F0001-03170502` | `AMC0409-ike.png` | ✓ |
| AMC0410 | Piper | Card | Animal Crossing | `02320001-02EA0502` | `AMC0410-piper.png` | ✓ |
| AMC0411 | Admiral | Card | Animal Crossing | `02330001-03060502` | `AMC0411-admiral.png` | ✓ |
| AMC0412 | Jacob | Card | Animal Crossing | `02380001-02F80502` | `AMC0412-jacob.png` | ✓ |
| AMC0413 | Stu | Card | Animal Crossing | `024D0001-02F60502` | `AMC0413-stu.png` | ✓ |
| AMC0414 | Murphy | Card | Animal Crossing | `02840001-02FE0502` | `AMC0414-murphy.png` | ✓ |
| AMC0415 | Olive | Card | Animal Crossing | `02860001-03130502` | `AMC0415-olive.png` | ✓ |
| AMC0416 | June | Card | Animal Crossing | `028A0001-02E90502` | `AMC0416-june.png` | ✓ |
| AMC0417 | Marty | Card | Animal Crossing | `028F0101-031A0502` | `AMC0417-marty.png` | ✓ |
| AMC0418 | Plucky | Card | Animal Crossing | `02A30001-02FF0502` | `AMC0418-plucky.png` | ✓ |
| AMC0419 | Norma | Card | Animal Crossing | `02B70001-030F0502` | `AMC0419-norma.png` | ✓ |
| AMC0420 | Boots | Card | Animal Crossing | `02C50001-03080502` | `AMC0420-boots.png` | ✓ |
| AMC0421 | Chelsea | Card | Animal Crossing | `02E00101-031D0502` | `AMC0421-chelsea.png` | ✓ |
| AMC0422 | Maddie | Card | Animal Crossing | `02F30001-02F90502` | `AMC0422-maddie.png` | ✓ |
| AMC0423 | Bea | Card | Animal Crossing | `02F40001-03050502` | `AMC0423-bea.png` | ✓ |
| AMC0424 | Weber | Card | Animal Crossing | `03120001-03090502` | `AMC0424-weber.png` | ✓ |
| AMC0425 | Ketchup | Card | Animal Crossing | `03140001-02F40502` | `AMC0425-ketchup.png` | ✓ |
| AMC0426 | Paolo | Card | Animal Crossing | `03280001-02EB0502` | `AMC0426-paolo.png` | ✓ |
| AMC0427 | Ellie | Card | Animal Crossing | `032A0001-03070502` | `AMC0427-ellie.png` | ✓ |
| AMC0428 | Chai | Card | Animal Crossing | `032E0101-031C0502` | `AMC0428-chai.png` | ✓ |
| AMC0429 | Tad | Card | Animal Crossing | `03410001-030E0502` | `AMC0429-tad.png` | ✓ |
| AMC0430 | Huck | Card | Animal Crossing | `03430001-02EF0502` | `AMC0430-huck.png` | ✓ |
| AMC0431 | Raddle | Card | Animal Crossing | `03470001-03020502` | `AMC0431-raddle.png` | ✓ |
| AMC0432 | Billy | Card | Animal Crossing | `03580001-02FA0502` | `AMC0432-billy.png` | ✓ |
| AMC0433 | Louie | Card | Animal Crossing | `036D0001-03040502` | `AMC0433-louie.png` | ✓ |
| AMC0434 | Boyd | Card | Animal Crossing | `036E0001-02FB0502` | `AMC0434-boyd.png` | ✓ |
| AMC0435 | Rilla | Card | Animal Crossing | `03740101-03190502` | `AMC0435-rilla.png` | ✓ |
| AMC0436 | Bitty | Card | Animal Crossing | `03950001-02FC0502` | `AMC0436-bitty.png` | ✓ |
| AMC0437 | Cleo | Card | Animal Crossing | `03AB0001-03160502` | `AMC0437-cleo.png` | ✓ |
| AMC0438 | Gonzo | Card | Animal Crossing | `03C00001-03100502` | `AMC0438-gonzo.png` | ✓ |
| AMC0439 | Carrie | Card | Animal Crossing | `03D30001-02F30502` | `AMC0439-carrie.png` | ✓ |
| AMC0440 | Rex | Card | Animal Crossing | `03E80001-02F50502` | `AMC0440-rex.png` | ✓ |
| AMC0441 | Leopold | Card | Animal Crossing | `03EA0001-030B0502` | `AMC0441-leopold.png` | ✓ |
| AMC0442 | Candi | Card | Animal Crossing | `04140001-030A0502` | `AMC0442-candi.png` | ✓ |
| AMC0443 | Sandy | Card | Animal Crossing | `04380001-03000502` | `AMC0443-sandy.png` | ✓ |
| AMC0444 | Sprocket | Card | Animal Crossing | `04390001-03110502` | `AMC0444-sprocket.png` | ✓ |
| AMC0445 | Julia | Card | Animal Crossing | `043B0001-03030502` | `AMC0445-julia.png` | ✓ |
| AMC0446 | Buzz | Card | Animal Crossing | `044E0001-03150502` | `AMC0446-buzz.png` | ✓ |
| AMC0447 | Wade | Card | Animal Crossing | `04680001-02F20502` | `AMC0447-wade.png` | ✓ |
| AMC0448 | Boris | Card | Animal Crossing | `04810001-02F10502` | `AMC0448-boris.png` | ✓ |
| AMC0449 | Maggie | Card | Animal Crossing | `04820001-02FD0502` | `AMC0449-maggie.png` | ✓ |
| AMC0450 | Claude | Card | Animal Crossing | `049F0001-03010502` | `AMC0450-claude.png` | ✓ |
| AMC0451 | Hopkins | Card | Animal Crossing | `04A20001-02E80502` | `AMC0451-hopkins.png` | ✓ |
| AMC0452 | Toby | Card | Animal Crossing | `04A80101-031E0502` | `AMC0452-toby.png` | ✓ |
| AMC0453 | Spike | Card | Animal Crossing | `04B40001-030C0502` | `AMC0453-spike.png` | ✓ |
| AMC0454 | Hornsby | Card | Animal Crossing | `04B60001-02EC0502` | `AMC0454-hornsby.png` | ✓ |
| AMC0455 | Stella | Card | Animal Crossing | `04C80001-02ED0502` | `AMC0455-stella.png` | ✓ |
| AMC0456 | Cashmere | Card | Animal Crossing | `04C90001-030D0502` | `AMC0456-cashmere.png` | ✓ |
| AMC0457 | Étoile | Card | Animal Crossing | `04D30101-031B0502` | `AMC0457-toile.png` | ✓ |
| AMC0458 | Tasha | Card | Animal Crossing | `04EA0001-03180502` | `AMC0458-tasha.png` | ✓ |
| AMC0459 | Sylvana | Card | Animal Crossing | `04EB0001-02F00502` | `AMC0459-sylvana.png` | ✓ |
| AMC0460 | Tybalt | Card | Animal Crossing | `04FC0001-02EE0502` | `AMC0460-tybalt.png` | ✓ |
| AMC0461 | Dobie | Card | Animal Crossing | `050F0001-03140502` | `AMC0461-dobie.png` | ✓ |
| AMC0462 | Vivian | Card | Animal Crossing | `05130001-02E70502` | `AMC0462-vivian.png` | ✓ |
| AMC0567 | Timmy & Tommy | Card | Animal Crossing | `01840501-03A90502` | `AMC0567-timmy-tommy.png` | ✓ |
| AMC0568 | Isabelle (Series 5) | Card | Animal Crossing | `01810401-03AA0502` | `AMC0568-isabelle-series-5.png` | ✓ |
| AMC0569 | Isabelle - Sweater | Card | Animal Crossing | `01810501-03BF0502` | `AMC0569-isabelle-sweater.png` | ✓ |
| AMC0570 | K.K. Slider (Series 5) | Card | Animal Crossing | `01820001-03B20502` | `AMC0570-k-k-slider-series-5.png` | ✓ |
| AMC0571 | Tom Nook (Series 5) | Card | Animal Crossing | `01830201-03A80502` | `AMC0571-tom-nook-series-5.png` | ✓ |
| AMC0572 | Tom Nook - Coat | Card | Animal Crossing | `01830301-03BE0502` | `AMC0572-tom-nook-coat.png` | ✓ |
| AMC0573 | Sable (Series 5) | Card | Animal Crossing | `01870001-03B00502` | `AMC0573-sable-series-5.png` | ✓ |
| AMC0574 | Mabel (Series 5) | Card | Animal Crossing | `01880001-03AF0502` | `AMC0574-mabel-series-5.png` | ✓ |
| AMC0575 | Label | Card | Animal Crossing | `01890101-03B10502` | `AMC0575-label.png` | ✓ |
| AMC0576 | Blathers (Series 5) | Card | Animal Crossing | `01920001-03AD0502` | `AMC0576-blathers-series-5.png` | ✓ |
| AMC0577 | Celeste (Series 5) | Card | Animal Crossing | `01930001-03AE0502` | `AMC0577-celeste-series-5.png` | ✓ |
| AMC0578 | Kicks (Series 5) | Card | Animal Crossing | `01940001-03B60502` | `AMC0578-kicks-series-5.png` | ✓ |
| AMC0579 | Gulliver (Series 5) | Card | Animal Crossing | `01A20001-03B90502` | `AMC0579-gulliver-series-5.png` | ✓ |
| AMC0580 | Saharah (Series 5) | Card | Animal Crossing | `01A60001-03B70502` | `AMC0580-saharah-series-5.png` | ✓ |
| AMC0581 | Lottie - Island | Card | Animal Crossing | `01C10201-03BB0502` | `AMC0581-lottie-island.png` | ✓ |
| AMC0582 | Orville | Card | Animal Crossing | `0A000001-03AB0502` | `AMC0582-orville.png` | ✓ |
| AMC0583 | Wilbur | Card | Animal Crossing | `0A010001-03AC0502` | `AMC0583-wilbur.png` | ✓ |
| AMC0584 | C.J. | Card | Animal Crossing | `0A020001-03B30502` | `AMC0584-c-j.png` | ✓ |
| AMC0585 | Flick | Card | Animal Crossing | `0A030001-03B40502` | `AMC0585-flick.png` | ✓ |
| AMC0586 | Daisy Mae | Card | Animal Crossing | `0A040001-03B50502` | `AMC0586-daisy-mae.png` | ✓ |
| AMC0587 | Harvey | Card | Animal Crossing | `0A050001-03B80502` | `AMC0587-harvey.png` | ✓ |
| AMC0588 | Wisp | Card | Animal Crossing | `0A060001-03BA0502` | `AMC0588-wisp.png` | ✓ |
| AMC0589 | Niko | Card | Animal Crossing | `0A070001-03BC0502` | `AMC0589-niko.png` | ✓ |
| AMC0590 | Wardell | Card | Animal Crossing | `0A080001-03BD0502` | `AMC0590-wardell.png` | ✓ |
| AMC0591 | Sherb | Card | Animal Crossing | `0A090001-03C00502` | `AMC0591-sherb.png` | ✓ |
| AMC0592 | Megan | Card | Animal Crossing | `0A0A0001-03C10502` | `AMC0592-megan.png` | ✓ |
| AMC0593 | Dom | Card | Animal Crossing | `0A0B0001-03C20502` | `AMC0593-dom.png` | ✓ |
| AMC0594 | Audie | Card | Animal Crossing | `0A0C0001-03C30502` | `AMC0594-audie.png` | ✓ |
| AMC0595 | Cyd | Card | Animal Crossing | `0A0D0001-03C40502` | `AMC0595-cyd.png` | ✓ |
| AMC0596 | Judy | Card | Animal Crossing | `0A0E0001-03C50502` | `AMC0596-judy.png` | ✓ |
| AMC0597 | Raymond | Card | Animal Crossing | `0A0F0001-03C60502` | `AMC0597-raymond.png` | ✓ |
| AMC0598 | Reneigh | Card | Animal Crossing | `0A100001-03C70502` | `AMC0598-reneigh.png` | ✓ |
| AMC0599 | Sasha | Card | Animal Crossing | `0A110001-03C80502` | `AMC0599-sasha.png` | ✓ |
| AMC0600 | Ione | Card | Animal Crossing | `0A120001-03C90502` | `AMC0600-ione.png` | ✓ |
| AMC0601 | Tiansheng | Card | Animal Crossing | `0A130001-03CA0502` | `AMC0601-tiansheng.png` | ✓ |
| AMC0602 | Shino | Card | Animal Crossing | `0A140001-03CB0502` | `AMC0602-shino.png` | ✓ |
| AMC0603 | Marlo | Card | Animal Crossing | `0A150001-03CC0502` | `AMC0603-marlo.png` | ✓ |
| AMC0604 | Petri | Card | Animal Crossing | `0A160001-03CD0502` | `AMC0604-petri.png` | ✓ |
| AMC0605 | Cephalobot | Card | Animal Crossing | `0A170001-03CE0502` | `AMC0605-cephalobot.png` | ✓ |
| AMC0606 | Quinn | Card | Animal Crossing | `0A180001-03CF0502` | `AMC0606-quinn.png` | ✓ |
| AMC0607 | Chabwick | Card | Animal Crossing | `0A190001-03D00502` | `AMC0607-chabwick.png` | ✓ |
| AMC0608 | Zoe | Card | Animal Crossing | `0A1A0001-03D10502` | `AMC0608-zoe.png` | ✓ |
| AMC0609 | Ace | Card | Animal Crossing | `0A1B0001-03D20502` | `AMC0609-ace.png` | ✓ |
| AMC0610 | Rio | Card | Animal Crossing | `0A1C0001-03D30502` | `AMC0610-rio.png` | ✓ |
| AMC0611 | Frett | Card | Animal Crossing | `0A1D0001-03D40502` | `AMC0611-frett.png` | ✓ |
| AMC0612 | Azalea | Card | Animal Crossing | `0A1E0001-03D50502` | `AMC0612-azalea.png` | ✓ |
| AMC0613 | Roswell | Card | Animal Crossing | `0A1F0001-03D60502` | `AMC0613-roswell.png` | ✓ |
| AMC0614 | Faith | Card | Animal Crossing | `0A200001-03D70502` | `AMC0614-faith.png` | ✓ |
| AMF0070 | Isabelle - Winter Outfit | Figure | Animal Crossing | `01810100-023F0502` | `AMF0070-isabelle-winter-outfit.png` | ✓ |
| AMF0071 | K. K. Slider | Figure | Animal Crossing | `01820000-02400502` | `AMF0071-k-k-slider.png` | ✓ |
| AMF0072 | Tom Nook | Figure | Animal Crossing | `01830000-02420502` | `AMF0072-tom-nook.png` | ✓ |
| AMF0073 | Mabel | Figure | Animal Crossing | `01880000-02410502` | `AMF0073-mabel.png` | ✓ |
| AMF0074 | Reese | Figure | Animal Crossing | `018A0000-02450502` | `AMF0074-reese.png` | ✓ |
| AMF0075 | Cyrus | Figure | Animal Crossing | `018B0000-02460502` | `AMF0075-cyrus.png` | ✓ |
| AMF0076 | Digby | Figure | Animal Crossing | `018C0000-02430502` | `AMF0076-digby.png` | ✓ |
| AMF0077 | Lottie | Figure | Animal Crossing | `01C10000-02440502` | `AMF0077-lottie.png` | ✓ |
| AMF0079 | Resetti | Figure | Animal Crossing | `018E0000-02490502` | `AMF0079-resetti.png` | ✓ |
| AMF0080 | Blathers | Figure | Animal Crossing | `01920000-02470502` | `AMF0080-blathers.png` | ✓ |
| AMF0081 | Celeste | Figure | Animal Crossing | `01930000-02480502` | `AMF0081-celeste.png` | ✓ |
| AMF0082 | Kicks | Figure | Animal Crossing | `01940000-024A0502` | `AMF0082-kicks.png` | ✓ |
| AMF0086 | Isabelle - Summer Outfit | Figure | Animal Crossing | `01810000-024B0502` | `AMF0086-isabelle-summer-outfit.png` | ✓ |
| AMF0087 | Timmy & Tommy | Figure | Animal Crossing | `01840000-024D0502` | `AMF0087-timmy-tommy.png` | ✓ |
| AMF0088 | Rover | Figure | Animal Crossing | `018D0000-024C0502` | `AMF0088-rover.png` | ✓ |
| AMF0089 | Kapp'n | Figure | Animal Crossing | `01960000-024E0502` | `AMF0089-kapp-n.png` | ✓ |

### BoxBoy! (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0118 | Qbby | Figure | BoxBoy! | `1F400000-035E1002` | `AMF0118-qbby.png` | ✓ |

### Chibi-Robo! (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0066 | Chibi Robo | Figure | Chibi-Robo! | `22C00000-003A0202` | `AMF0066-chibi-robo.png` | ✓ |

### Diablo (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0163 | Loot Goblin | Figure | Diablo | `38C00000-03911602` | `AMF0163-loot-goblin.png` | ✓ |

### Donkey Kong (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0235 | Donkey Kong & Pauline | Figure | Super Mario | `00080100-042F1A02` | `AMF0235-donkey-kong-pauline.png` | ✓ |

### Fire Emblem (4)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0124 | Alm | Figure | Fire Emblem | `21060000-03601202` | `AMF0124-alm.png` | ✓ |
| AMF0125 | Celica | Figure | Fire Emblem | `21070000-03611202` | `AMF0125-celica.png` | ✓ |
| AMF0141 | Chrom | Figure | Fire Emblem | `21080000-036F1202` | `AMF0141-chrom.png` | ✓ |
| AMF0142 | Tiki | Figure | Fire Emblem | `21090000-03701202` | `AMF0142-tiki.png` | ✓ |

### Kirby (4)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0092 | Kirby | Figure | Kirby | `1F000000-02540C02` | `AMF0092-kirby.png` | ✓ |
| AMF0093 | Meta Knight | Figure | Kirby | `1F010000-02550C02` | `AMF0093-meta-knight.png` | ✓ |
| AMF0094 | King Dedede | Figure | Kirby | `1F020000-02560C02` | `AMF0094-king-dedede.png` | ✓ |
| AMF0095 | Waddle Dee | Figure | Kirby | `1F030000-02570C02` | `AMF0095-waddle-dee.png` | ✓ |

### Kirby Air Riders (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0238 | Kirby | Figure | Kirby | `1F000000-04C41E03` | `AMF0238-kirby.png` | ✓ |
| AMF0239 | Bandana Waddle Dee | Figure | Kirby | `1F030100-04C91E03` | `AMF0239-bandana-waddle-dee.png` | ✓ |

### Mario Sports Superstars (90)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0463 | Mario - Soccer | Card | Mario Sports Superstars | `09C00101-02690E02` | `AMC0463-mario-soccer.png` | ✓ |
| AMC0464 | Mario - Baseball | Card | Mario Sports Superstars | `09C00201-026A0E02` | `AMC0464-mario-baseball.png` | ✓ |
| AMC0465 | Mario - Tennis | Card | Mario Sports Superstars | `09C00301-026B0E02` | `AMC0465-mario-tennis.png` | ✓ |
| AMC0466 | Mario - Golf | Card | Mario Sports Superstars | `09C00401-026C0E02` | `AMC0466-mario-golf.png` | ✓ |
| AMC0467 | Mario - Horse Racing | Card | Mario Sports Superstars | `09C00501-026D0E02` | `AMC0467-mario-horse-racing.png` | ✓ |
| AMC0468 | Luigi - Soccer | Card | Mario Sports Superstars | `09C10101-026E0E02` | `AMC0468-luigi-soccer.png` | ✓ |
| AMC0469 | Luigi - Baseball | Card | Mario Sports Superstars | `09C10201-026F0E02` | `AMC0469-luigi-baseball.png` | ✓ |
| AMC0470 | Luigi - Tennis | Card | Mario Sports Superstars | `09C10301-02700E02` | `AMC0470-luigi-tennis.png` | ✓ |
| AMC0471 | Luigi - Golf | Card | Mario Sports Superstars | `09C10401-02710E02` | `AMC0471-luigi-golf.png` | ✓ |
| AMC0472 | Luigi - Horse Racing | Card | Mario Sports Superstars | `09C10501-02720E02` | `AMC0472-luigi-horse-racing.png` | ✓ |
| AMC0473 | Peach - Soccer | Card | Mario Sports Superstars | `09C20101-02730E02` | `AMC0473-peach-soccer.png` | ✓ |
| AMC0474 | Peach - Baseball | Card | Mario Sports Superstars | `09C20201-02740E02` | `AMC0474-peach-baseball.png` | ✓ |
| AMC0475 | Peach - Tennis | Card | Mario Sports Superstars | `09C20301-02750E02` | `AMC0475-peach-tennis.png` | ✓ |
| AMC0476 | Peach - Golf | Card | Mario Sports Superstars | `09C20401-02760E02` | `AMC0476-peach-golf.png` | ✓ |
| AMC0477 | Peach - Horse Racing | Card | Mario Sports Superstars | `09C20501-02770E02` | `AMC0477-peach-horse-racing.png` | ✓ |
| AMC0478 | Daisy - Soccer | Card | Mario Sports Superstars | `09C30101-02780E02` | `AMC0478-daisy-soccer.png` | ✓ |
| AMC0479 | Daisy - Baseball | Card | Mario Sports Superstars | `09C30201-02790E02` | `AMC0479-daisy-baseball.png` | ✓ |
| AMC0480 | Daisy - Tennis | Card | Mario Sports Superstars | `09C30301-027A0E02` | `AMC0480-daisy-tennis.png` | ✓ |
| AMC0481 | Daisy - Golf | Card | Mario Sports Superstars | `09C30401-027B0E02` | `AMC0481-daisy-golf.png` | ✓ |
| AMC0482 | Daisy - Horse Racing | Card | Mario Sports Superstars | `09C30501-027C0E02` | `AMC0482-daisy-horse-racing.png` | ✓ |
| AMC0483 | Yoshi - Soccer | Card | Mario Sports Superstars | `09C40101-027D0E02` | `AMC0483-yoshi-soccer.png` | ✓ |
| AMC0484 | Yoshi - Baseball | Card | Mario Sports Superstars | `09C40201-027E0E02` | `AMC0484-yoshi-baseball.png` | ✓ |
| AMC0485 | Yoshi - Tennis | Card | Mario Sports Superstars | `09C40301-027F0E02` | `AMC0485-yoshi-tennis.png` | ✓ |
| AMC0486 | Yoshi - Golf | Card | Mario Sports Superstars | `09C40401-02800E02` | `AMC0486-yoshi-golf.png` | ✓ |
| AMC0487 | Yoshi - Horse Racing | Card | Mario Sports Superstars | `09C40501-02810E02` | `AMC0487-yoshi-horse-racing.png` | ✓ |
| AMC0488 | Wario - Soccer | Card | Mario Sports Superstars | `09C50101-02820E02` | `AMC0488-wario-soccer.png` | ✓ |
| AMC0489 | Wario - Baseball | Card | Mario Sports Superstars | `09C50201-02830E02` | `AMC0489-wario-baseball.png` | ✓ |
| AMC0490 | Wario - Tennis | Card | Mario Sports Superstars | `09C50301-02840E02` | `AMC0490-wario-tennis.png` | ✓ |
| AMC0491 | Wario - Golf | Card | Mario Sports Superstars | `09C50401-02850E02` | `AMC0491-wario-golf.png` | ✓ |
| AMC0492 | Wario - Horse Racing | Card | Mario Sports Superstars | `09C50501-02860E02` | `AMC0492-wario-horse-racing.png` | ✓ |
| AMC0493 | Waluigi - Soccer | Card | Mario Sports Superstars | `09C60101-02870E02` | `AMC0493-waluigi-soccer.png` | ✓ |
| AMC0494 | Waluigi - Baseball | Card | Mario Sports Superstars | `09C60201-02880E02` | `AMC0494-waluigi-baseball.png` | ✓ |
| AMC0495 | Waluigi - Tennis | Card | Mario Sports Superstars | `09C60301-02890E02` | `AMC0495-waluigi-tennis.png` | ✓ |
| AMC0496 | Waluigi - Golf | Card | Mario Sports Superstars | `09C60401-028A0E02` | `AMC0496-waluigi-golf.png` | ✓ |
| AMC0497 | Waluigi - Horse Racing | Card | Mario Sports Superstars | `09C60501-028B0E02` | `AMC0497-waluigi-horse-racing.png` | ✓ |
| AMC0498 | Donkey Kong - Soccer | Card | Mario Sports Superstars | `09C70101-028C0E02` | `AMC0498-donkey-kong-soccer.png` | ✓ |
| AMC0499 | Donkey Kong - Baseball | Card | Mario Sports Superstars | `09C70201-028D0E02` | `AMC0499-donkey-kong-baseball.png` | ✓ |
| AMC0500 | Donkey Kong - Tennis | Card | Mario Sports Superstars | `09C70301-028E0E02` | `AMC0500-donkey-kong-tennis.png` | ✓ |
| AMC0501 | Donkey Kong - Golf | Card | Mario Sports Superstars | `09C70401-028F0E02` | `AMC0501-donkey-kong-golf.png` | ✓ |
| AMC0502 | Donkey Kong - Horse Racing | Card | Mario Sports Superstars | `09C70501-02900E02` | `AMC0502-donkey-kong-horse-racing.png` | ✓ |
| AMC0503 | Diddy Kong - Soccer | Card | Mario Sports Superstars | `09C80101-02910E02` | `AMC0503-diddy-kong-soccer.png` | ✓ |
| AMC0504 | Diddy Kong - Baseball | Card | Mario Sports Superstars | `09C80201-02920E02` | `AMC0504-diddy-kong-baseball.png` | ✓ |
| AMC0505 | Diddy Kong - Tennis | Card | Mario Sports Superstars | `09C80301-02930E02` | `AMC0505-diddy-kong-tennis.png` | ✓ |
| AMC0506 | Diddy Kong - Golf | Card | Mario Sports Superstars | `09C80401-02940E02` | `AMC0506-diddy-kong-golf.png` | ✓ |
| AMC0507 | Diddy Kong - Horse Racing | Card | Mario Sports Superstars | `09C80501-02950E02` | `AMC0507-diddy-kong-horse-racing.png` | ✓ |
| AMC0508 | Bowser - Soccer | Card | Mario Sports Superstars | `09C90101-02960E02` | `AMC0508-bowser-soccer.png` | ✓ |
| AMC0509 | Bowser - Baseball | Card | Mario Sports Superstars | `09C90201-02970E02` | `AMC0509-bowser-baseball.png` | ✓ |
| AMC0510 | Bowser - Tennis | Card | Mario Sports Superstars | `09C90301-02980E02` | `AMC0510-bowser-tennis.png` | ✓ |
| AMC0511 | Bowser - Golf | Card | Mario Sports Superstars | `09C90401-02990E02` | `AMC0511-bowser-golf.png` | ✓ |
| AMC0512 | Bowser - Horse Racing | Card | Mario Sports Superstars | `09C90501-029A0E02` | `AMC0512-bowser-horse-racing.png` | ✓ |
| AMC0513 | Bowser Jr. - Soccer | Card | Mario Sports Superstars | `09CA0101-029B0E02` | `AMC0513-bowser-jr-soccer.png` | ✓ |
| AMC0514 | Bowser Jr. - Baseball | Card | Mario Sports Superstars | `09CA0201-029C0E02` | `AMC0514-bowser-jr-baseball.png` | ✓ |
| AMC0515 | Bowser Jr. - Tennis | Card | Mario Sports Superstars | `09CA0301-029D0E02` | `AMC0515-bowser-jr-tennis.png` | ✓ |
| AMC0516 | Bowser Jr. - Golf | Card | Mario Sports Superstars | `09CA0401-029E0E02` | `AMC0516-bowser-jr-golf.png` | ✓ |
| AMC0517 | Bowser Jr. - Horse Racing | Card | Mario Sports Superstars | `09CA0501-029F0E02` | `AMC0517-bowser-jr-horse-racing.png` | ✓ |
| AMC0518 | Boo - Soccer | Card | Mario Sports Superstars | `09CB0101-02A00E02` | `AMC0518-boo-soccer.png` | ✓ |
| AMC0519 | Boo - Baseball | Card | Mario Sports Superstars | `09CB0201-02A10E02` | `AMC0519-boo-baseball.png` | ✓ |
| AMC0520 | Boo - Tennis | Card | Mario Sports Superstars | `09CB0301-02A20E02` | `AMC0520-boo-tennis.png` | ✓ |
| AMC0521 | Boo - Golf | Card | Mario Sports Superstars | `09CB0401-02A30E02` | `AMC0521-boo-golf.png` | ✓ |
| AMC0522 | Boo - Horse Racing | Card | Mario Sports Superstars | `09CB0501-02A40E02` | `AMC0522-boo-horse-racing.png` | ✓ |
| AMC0523 | Baby Mario - Soccer | Card | Mario Sports Superstars | `09CC0101-02A50E02` | `AMC0523-baby-mario-soccer.png` | ✓ |
| AMC0524 | Baby Mario - Baseball | Card | Mario Sports Superstars | `09CC0201-02A60E02` | `AMC0524-baby-mario-baseball.png` | ✓ |
| AMC0525 | Baby Mario - Tennis | Card | Mario Sports Superstars | `09CC0301-02A70E02` | `AMC0525-baby-mario-tennis.png` | ✓ |
| AMC0526 | Baby Mario - Golf | Card | Mario Sports Superstars | `09CC0401-02A80E02` | `AMC0526-baby-mario-golf.png` | ✓ |
| AMC0527 | Baby Mario - Horse Racing | Card | Mario Sports Superstars | `09CC0501-02A90E02` | `AMC0527-baby-mario-horse-racing.png` | ✓ |
| AMC0528 | Baby Luigi - Soccer | Card | Mario Sports Superstars | `09CD0101-02AA0E02` | `AMC0528-baby-luigi-soccer.png` | ✓ |
| AMC0529 | Baby Luigi - Baseball | Card | Mario Sports Superstars | `09CD0201-02AB0E02` | `AMC0529-baby-luigi-baseball.png` | ✓ |
| AMC0530 | Baby Luigi - Tennis | Card | Mario Sports Superstars | `09CD0301-02AC0E02` | `AMC0530-baby-luigi-tennis.png` | ✓ |
| AMC0531 | Baby Luigi - Golf | Card | Mario Sports Superstars | `09CD0401-02AD0E02` | `AMC0531-baby-luigi-golf.png` | ✓ |
| AMC0532 | Baby Luigi - Horse Racing | Card | Mario Sports Superstars | `09CD0501-02AE0E02` | `AMC0532-baby-luigi-horse-racing.png` | ✓ |
| AMC0533 | Birdo - Soccer | Card | Mario Sports Superstars | `09CE0101-02AF0E02` | `AMC0533-birdo-soccer.png` | ✓ |
| AMC0534 | Birdo - Baseball | Card | Mario Sports Superstars | `09CE0201-02B00E02` | `AMC0534-birdo-baseball.png` | ✓ |
| AMC0535 | Birdo - Tennis | Card | Mario Sports Superstars | `09CE0301-02B10E02` | `AMC0535-birdo-tennis.png` | ✓ |
| AMC0536 | Birdo - Golf | Card | Mario Sports Superstars | `09CE0401-02B20E02` | `AMC0536-birdo-golf.png` | ✓ |
| AMC0537 | Birdo - Horse Racing | Card | Mario Sports Superstars | `09CE0501-02B30E02` | `AMC0537-birdo-horse-racing.png` | ✓ |
| AMC0538 | Rosalina - Soccer | Card | Mario Sports Superstars | `09CF0101-02B40E02` | `AMC0538-rosalina-soccer.png` | ✓ |
| AMC0539 | Rosalina - Baseball | Card | Mario Sports Superstars | `09CF0201-02B50E02` | `AMC0539-rosalina-baseball.png` | ✓ |
| AMC0540 | Rosalina - Tennis | Card | Mario Sports Superstars | `09CF0301-02B60E02` | `AMC0540-rosalina-tennis.png` | ✓ |
| AMC0541 | Rosalina - Golf | Card | Mario Sports Superstars | `09CF0401-02B70E02` | `AMC0541-rosalina-golf.png` | ✓ |
| AMC0542 | Rosalina - Horse Racing | Card | Mario Sports Superstars | `09CF0501-02B80E02` | `AMC0542-rosalina-horse-racing.png` | ✓ |
| AMC0543 | Metal Mario - Soccer | Card | Mario Sports Superstars | `09D00101-02B90E02` | `AMC0543-metal-mario-soccer.png` | ✓ |
| AMC0544 | Metal Mario - Baseball | Card | Mario Sports Superstars | `09D00201-02BA0E02` | `AMC0544-metal-mario-baseball.png` | ✓ |
| AMC0545 | Metal Mario - Tennis | Card | Mario Sports Superstars | `09D00301-02BB0E02` | `AMC0545-metal-mario-tennis.png` | ✓ |
| AMC0546 | Metal Mario - Golf | Card | Mario Sports Superstars | `09D00401-02BC0E02` | `AMC0546-metal-mario-golf.png` | ✓ |
| AMC0547 | Metal Mario - Horse Racing | Card | Mario Sports Superstars | `09D00501-02BD0E02` | `AMC0547-metal-mario-horse-racing.png` | ✓ |
| AMC0548 | Pink Gold Peach - Soccer | Card | Mario Sports Superstars | `09D10101-02BE0E02` | `AMC0548-pink-gold-peach-soccer.png` | ✓ |
| AMC0549 | Pink Gold Peach - Baseball | Card | Mario Sports Superstars | `09D10201-02BF0E02` | `AMC0549-pink-gold-peach-baseball.png` | ✓ |
| AMC0550 | Pink Gold Peach - Tennis | Card | Mario Sports Superstars | `09D10301-02C00E02` | `AMC0550-pink-gold-peach-tennis.png` | ✓ |
| AMC0551 | Pink Gold Peach - Golf | Card | Mario Sports Superstars | `09D10401-02C10E02` | `AMC0551-pink-gold-peach-golf.png` | ✓ |
| AMC0552 | Pink Gold Peach - Horse Racing | Card | Mario Sports Superstars | `09D10501-02C20E02` | `AMC0552-pink-gold-peach-horse-racing.png` | ✓ |

### Mega Man (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0155 | Mega Man | Figure | Mega Man | `34800000-03791502` | `AMF0155-mega-man.png` | ✓ |

### Metroid (7)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0139 | Samus Aran | Figure | Metroid | `05C00000-03651302` | `AMF0139-samus-aran.png` | ✓ |
| AMF0140 | Metroid | Figure | Metroid | `05C10000-03661302` | `AMF0140-metroid.png` | ✓ |
| AMF0200 | Samus - Metroid Dread | Figure | Metroid | `05C00000-04121302` | `AMF0200-samus-metroid-dread.png` | ✓ |
| AMF0201 | E.M.M.I. | Figure | Metroid | `05C40000-04131302` | `AMF0201-e-m-m-i.png` | ✓ |
| AMF0236 | Samus & Vi-O-La | Figure | Metroid | `05C00000-043A1302` | `AMF0236-samus-vi-o-la.png` | ✓ |
| AMF0237 | Samus | Figure | Metroid | `05C00000-043B1302` | `AMF0237-samus.png` | ✓ |
| AMF0240 | Sylux | Figure | Metroid | `05C50000-043C1302` | `AMF0240-sylux.png` | ✓ |

### Monster Hunter (9)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0105 | One-Eyed Rathalos and Rider - Male | Figure | Monster Hunter | `35000100-02E10F02` | `AMF0105-one-eyed-rathalos-and-rider-male.png` | ✓ |
| AMF0106 | One-Eyed Rathalos and Rider - Female | Figure | Monster Hunter | `35000200-02E20F02` | `AMF0106-one-eyed-rathalos-and-rider-female.png` | ✓ |
| AMF0107 | Nabiru | Figure | Monster Hunter | `35010000-02E30F02` | `AMF0107-nabiru.png` | ✓ |
| AMF0115 | Rathian and Cheval | Figure | Monster Hunter | `35020100-02E40F02` | `AMF0115-rathian-and-cheval.png` | ✓ |
| AMF0116 | Barioth and Ayuria | Figure | Monster Hunter | `35030100-02E50F02` | `AMF0116-barioth-and-ayuria.png` | ✓ |
| AMF0117 | Qurupeco and Dan | Figure | Monster Hunter | `35040100-02E60F02` | `AMF0117-qurupeco-and-dan.png` | ✓ |
| AMF0196 | Razewing Ratha | Figure | Monster Hunter | `35050000-040C0F02` | `AMF0196-razewing-ratha.png` | ✓ |
| AMF0197 | Ena | Figure | Monster Hunter | `35060000-040D0F02` | `AMF0197-ena.png` | ✓ |
| AMF0198 | Tsukino | Figure | Monster Hunter | `35070000-040E0F02` | `AMF0198-tsukino.png` | ✓ |

### Monster Hunter Rise (6)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0191 | Magnamalo | Figure | Monster Hunter | `35080000-040F1802` | `AMF0191-magnamalo.png` | ✓ |
| AMF0192 | Palico | Figure | Monster Hunter | `35090000-04101802` | `AMF0192-palico.png` | ✓ |
| AMF0193 | Palamute | Figure | Monster Hunter | `350A0000-04111802` | `AMF0193-palamute.png` | ✓ |
| AMF0203 | Palico (Sunbreak) | Figure | Monster Hunter | `35090100-042B1802` | `AMF0203-palico-sunbreak.png` | ✓ |
| AMF0204 | Palamute (Sunbreak) | Figure | Monster Hunter | `350A0100-042C1802` | `AMF0204-palamute-sunbreak.png` | ✓ |
| AMF0205 | Malzeno | Figure | Monster Hunter | `350B0000-042D1802` | `AMF0205-malzeno.png` | ✓ |

### My Mario Wooden Blocks (4)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMK0001 | Mario - My Mario Wooden Blocks | Block | Super Mario | `00000004-043F1C02` | `AMK0001-mario-my-mario-wooden-blocks.png` | ✓ |
| AMK0002 | Luigi - My Mario Wooden Blocks | Block | Super Mario | `00010004-04401C02` | `AMK0002-luigi-my-mario-wooden-blocks.png` | ✓ |
| AMK0003 | Peach - My Mario Wooden Blocks | Block | Super Mario | `00020004-04411C02` | `AMK0003-peach-my-mario-wooden-blocks.png` | ✓ |
| AMK0004 | Yoshi - My Mario Wooden Blocks | Block | Super Mario | `00030004-04421C02` | `AMK0004-yoshi-my-mario-wooden-blocks.png` | ✓ |

### Others (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0553 | Super Mario Cereal | Card | Super Mario | `37400001-03741402` | `AMC0553-super-mario-cereal.png` | ✓ |
| AMF0156 | Solaire of Astora | Figure | Dark Souls | `33800000-03781402` | `AMF0156-solaire-of-astora.png` | ✓ |

### Pikmin (1)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0129 | Pikmin | Figure | Pikmin | `06420000-035F1102` | `AMF0129-pikmin.png` | ✓ |

### Pokémon (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0306 | Shadow Mewtwo | Card | Pokémon | `1D000001-025C0D02` | `AMC0306-shadow-mewtwo.png` | ✓ |
| AMF0152 | Detective Pikachu | Figure | Pokémon | `1D010000-03750D02` | `AMF0152-detective-pikachu.png` | ✓ |

### Power Pros (6)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0554 | Pawapuro | Card | Power Pros | `38000001-03931702` | `AMC0554-pawapuro.png` | ✓ |
| AMC0555 | Ikari | Card | Power Pros | `38010001-03941702` | `AMC0555-ikari.png` | ✓ |
| AMC0556 | Yabe | Card | Power Pros | `38020001-03951702` | `AMC0556-yabe.png` | ✓ |
| AMC0557 | Hayakawa | Card | Power Pros | `38030001-03961702` | `AMC0557-hayakawa.png` | ✓ |
| AMC0558 | Ganda | Card | Power Pros | `38040001-03971702` | `AMC0558-ganda.png` | ✓ |
| AMC0559 | Daijobu | Card | Power Pros | `38050001-03981702` | `AMC0559-daijobu.png` | ✓ |

### Shovel Knight (5)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0078 | Shovel Knight | Figure | Shovel Knight | `35C00000-02500A02` | `AMF0078-shovel-knight.png` | ✓ |
| AMF0180 | Shovel Knight - Gold Edition | Figure | Shovel Knight | `35C00000-03920A02` | `AMF0180-shovel-knight-gold-edition.png` | ✓ |
| AMF0181 | Plague Knight | Figure | Shovel Knight | `35C10000-036C0A02` | `AMF0181-plague-knight.png` | ✓ |
| AMF0182 | Specter Knight | Figure | Shovel Knight | `35C20000-036D0A02` | `AMF0182-specter-knight.png` | ✓ |
| AMF0183 | King Knight | Figure | Shovel Knight | `35C30000-036E0A02` | `AMF0183-king-knight.png` | ✓ |

### Skylanders (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0061 | Hammer Slam Bowser | Figure | Super Mario | `0005FF00-023A0702` | `AMF0061-hammer-slam-bowser.png` | ✓ |
| AMF0062 | Turbo Charge Donkey Kong | Figure | Super Mario | `0008FF00-023B0702` | `AMF0062-turbo-charge-donkey-kong.png` | ✓ |

### Splatoon (26)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0045 | Inkling Girl | Figure | Splatoon | `08000100-003E0402` | `AMF0045-inkling-girl.png` | ✓ |
| AMF0046 | Inkling Boy | Figure | Splatoon | `08000200-003F0402` | `AMF0046-inkling-boy.png` | ✓ |
| AMF0047 | Inkling Squid | Figure | Splatoon | `08000300-00400402` | `AMF0047-inkling-squid.png` | ✓ |
| AMF0096 | Inkling Girl - Lime Green | Figure | Splatoon | `08000100-025F0402` | `AMF0096-inkling-girl-lime-green.png` | ✓ |
| AMF0097 | Inkling Boy - Purple | Figure | Splatoon | `08000200-02600402` | `AMF0097-inkling-boy-purple.png` | ✓ |
| AMF0098 | Inkling Squid - Orange | Figure | Splatoon | `08000300-02610402` | `AMF0098-inkling-squid-orange.png` | ✓ |
| AMF0099 | Callie | Figure | Splatoon | `08010000-025D0402` | `AMF0099-callie.png` | ✓ |
| AMF0100 | Marie | Figure | Splatoon | `08020000-025E0402` | `AMF0100-marie.png` | ✓ |
| AMF0130 | Inkling Girl - Neon Pink | Figure | Splatoon | `08000100-03690402` | `AMF0130-inkling-girl-neon-pink.png` | ✓ |
| AMF0131 | Inkling Boy - Neon Green | Figure | Splatoon | `08000200-036A0402` | `AMF0131-inkling-boy-neon-green.png` | ✓ |
| AMF0132 | Inkling Squid - Neon Purple | Figure | Splatoon | `08000300-036B0402` | `AMF0132-inkling-squid-neon-purple.png` | ✓ |
| AMF0153 | Pearl | Figure | Splatoon | `08030000-03760402` | `AMF0153-pearl.png` | ✓ |
| AMF0154 | Marina | Figure | Splatoon | `08040000-03770402` | `AMF0154-marina.png` | ✓ |
| AMF0157 | Octoling Girl | Figure | Splatoon | `08050100-038E0402` | `AMF0157-octoling-girl.png` | ✓ |
| AMF0158 | Octoling Boy | Figure | Splatoon | `08050200-038F0402` | `AMF0158-octoling-boy.png` | ✓ |
| AMF0159 | Octoling Octopus | Figure | Splatoon | `08050300-03900402` | `AMF0159-octoling-octopus.png` | ✓ |
| AMF0208 | Inkling - Yellow | Figure | Splatoon | `08000100-04150402` | `AMF0208-inkling-yellow.png` | ✓ |
| AMF0209 | Octoling - Blue | Figure | Splatoon | `08050200-041B0402` | `AMF0209-octoling-blue.png` | ✓ |
| AMF0210 | Smallfry | Figure | Splatoon | `08060100-041C0402` | `AMF0210-smallfry.png` | ✓ |
| AMF0218 | Shiver | Figure | Splatoon | `08070000-04330402` | `AMF0218-shiver.png` | ✓ |
| AMF0219 | Frye | Figure | Splatoon | `08080000-04340402` | `AMF0219-frye.png` | ✓ |
| AMF0220 | Big Man | Figure | Splatoon | `08090000-04350402` | `AMF0220-big-man.png` | ✓ |
| AMF0224 | Callie - Alterna | Figure | Splatoon | `08010000-04360402` | `AMF0224-callie-alterna.png` | ✓ |
| AMF0225 | Marie - Alterna | Figure | Splatoon | `08020000-04370402` | `AMF0225-marie-alterna.png` | ✓ |
| AMF0226 | Pearl - Side Order | Figure | Splatoon | `08030000-04380402` | `AMF0226-pearl-side-order.png` | ✓ |
| AMF0227 | Marina - Side Order | Figure | Splatoon | `08040000-04390402` | `AMF0227-marina-side-order.png` | ✓ |

### Street Fighter 6 (63)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0615 | Ryu (Series 1) | Card | Street Fighter | `34C00001-04A81D02` | `AMC0615-ryu-series-1.png` | ✓ |
| AMC0616 | Ken (Series 1) | Card | Street Fighter | `34C10001-04A91D02` | `AMC0616-ken-series-1.png` | ✓ |
| AMC0617 | Luke (Series 1) | Card | Street Fighter | `34C20001-04AB1D02` | `AMC0617-luke-series-1.png` | ✓ |
| AMC0618 | Jamie (Series 1) | Card | Street Fighter | `34C30001-04AD1D02` | `AMC0618-jamie-series-1.png` | ✓ |
| AMC0619 | Kimberly (Series 1) | Card | Street Fighter | `34C40001-04AF1D02` | `AMC0619-kimberly-series-1.png` | ✓ |
| AMC0620 | Chun-Li (Series 1) | Card | Street Fighter | `34C50001-04B01D02` | `AMC0620-chun-li-series-1.png` | ✓ |
| AMC0621 | Guile (Series 1) | Card | Street Fighter | `34C60001-04B11D02` | `AMC0621-guile-series-1.png` | ✓ |
| AMC0622 | Juri (Series 1) | Card | Street Fighter | `34C70001-04B21D02` | `AMC0622-juri-series-1.png` | ✓ |
| AMC0623 | Blanka (Series 1) | Card | Street Fighter | `34C80001-04B31D02` | `AMC0623-blanka-series-1.png` | ✓ |
| AMC0624 | Dhalsim (Series 1) | Card | Street Fighter | `34C90001-04B41D02` | `AMC0624-dhalsim-series-1.png` | ✓ |
| AMC0625 | E. Honda (Series 1) | Card | Street Fighter | `34CA0001-04B51D02` | `AMC0625-e-honda-series-1.png` | ✓ |
| AMC0626 | Dee Jay (Series 1) | Card | Street Fighter | `34CB0001-04B61D02` | `AMC0626-dee-jay-series-1.png` | ✓ |
| AMC0627 | Manon (Series 1) | Card | Street Fighter | `34CC0001-04B71D02` | `AMC0627-manon-series-1.png` | ✓ |
| AMC0628 | Marisa (Series 1) | Card | Street Fighter | `34CD0001-04B81D02` | `AMC0628-marisa-series-1.png` | ✓ |
| AMC0629 | JP (Series 1) | Card | Street Fighter | `34CE0001-04B91D02` | `AMC0629-jp-series-1.png` | ✓ |
| AMC0630 | Zangief (Series 1) | Card | Street Fighter | `34CF0001-04BA1D02` | `AMC0630-zangief-series-1.png` | ✓ |
| AMC0631 | Lily (Series 1) | Card | Street Fighter | `34D00001-04BB1D02` | `AMC0631-lily-series-1.png` | ✓ |
| AMC0632 | Cammy (Series 1) | Card | Street Fighter | `34D10001-04BC1D02` | `AMC0632-cammy-series-1.png` | ✓ |
| AMC0633 | Rashid (Series 1) | Card | Street Fighter | `34D20001-04BD1D02` | `AMC0633-rashid-series-1.png` | ✓ |
| AMC0634 | A.K.I (Series 1) | Card | Street Fighter | `34D30001-04BE1D02` | `AMC0634-a-k-i-series-1.png` | ✓ |
| AMC0635 | Ed (Series 1) | Card | Street Fighter | `34D40001-04BF1D02` | `AMC0635-ed-series-1.png` | ✓ |
| AMC0636 | Akuma (Series 1) | Card | Street Fighter | `34D50001-04C01D02` | `AMC0636-akuma-series-1.png` | ✓ |
| AMC0637 | Ryu (Series 2) | Card | Street Fighter | `34C00001-04CB1D02` | `AMC0637-ryu-series-2.png` | ✓ |
| AMC0638 | Ken (Series 2) | Card | Street Fighter | `34C10001-04CC1D02` | `AMC0638-ken-series-2.png` | ✓ |
| AMC0639 | Luke (Series 2) | Card | Street Fighter | `34C20001-04CD1D02` | `AMC0639-luke-series-2.png` | ✓ |
| AMC0640 | Jamie (Series 2) | Card | Street Fighter | `34C30001-04CE1D02` | `AMC0640-jamie-series-2.png` | ✓ |
| AMC0641 | Kimberly (Series 2) | Card | Street Fighter | `34C40001-04CF1D02` | `AMC0641-kimberly-series-2.png` | ✓ |
| AMC0642 | Chun-Li (Series 2) | Card | Street Fighter | `34C50001-04D01D02` | `AMC0642-chun-li-series-2.png` | ✓ |
| AMC0643 | Guile (Series 2) | Card | Street Fighter | `34C60001-04D11D02` | `AMC0643-guile-series-2.png` | ✓ |
| AMC0644 | Juri (Series 2) | Card | Street Fighter | `34C70001-04D21D02` | `AMC0644-juri-series-2.png` | ✓ |
| AMC0645 | Blanka (Series 2) | Card | Street Fighter | `34C80001-04D31D02` | `AMC0645-blanka-series-2.png` | ✓ |
| AMC0646 | Dhalsim (Series 2) | Card | Street Fighter | `34C90001-04D41D02` | `AMC0646-dhalsim-series-2.png` | ✓ |
| AMC0647 | E. Honda (Series 2) | Card | Street Fighter | `34CA0001-04D51D02` | `AMC0647-e-honda-series-2.png` | ✓ |
| AMC0648 | Dee Jay (Series 2) | Card | Street Fighter | `34CB0001-04D61D02` | `AMC0648-dee-jay-series-2.png` | ✓ |
| AMC0649 | Manon (Series 2) | Card | Street Fighter | `34CC0001-04D71D02` | `AMC0649-manon-series-2.png` | ✓ |
| AMC0650 | Marisa (Series 2) | Card | Street Fighter | `34CD0001-04D81D02` | `AMC0650-marisa-series-2.png` | ✓ |
| AMC0651 | JP (Series 2) | Card | Street Fighter | `34CE0001-04D91D02` | `AMC0651-jp-series-2.png` | ✓ |
| AMC0652 | Zangief (Series 2) | Card | Street Fighter | `34CF0001-04DA1D02` | `AMC0652-zangief-series-2.png` | ✓ |
| AMC0653 | Lily (Series 2) | Card | Street Fighter | `34D00001-04DB1D02` | `AMC0653-lily-series-2.png` | ✓ |
| AMC0654 | Cammy (Series 2) | Card | Street Fighter | `34D10001-04DC1D02` | `AMC0654-cammy-series-2.png` | ✓ |
| AMC0655 | Rashid (Series 2) | Card | Street Fighter | `34D20001-04DD1D02` | `AMC0655-rashid-series-2.png` | ✓ |
| AMC0656 | A.K.I (Series 2) | Card | Street Fighter | `34D30001-04DE1D02` | `AMC0656-a-k-i-series-2.png` | ✓ |
| AMC0657 | Ed (Series 2) | Card | Street Fighter | `34D40001-04DF1D02` | `AMC0657-ed-series-2.png` | ✓ |
| AMC0658 | Akuma (Series 2) | Card | Street Fighter | `34D50001-04E01D02` | `AMC0658-akuma-series-2.png` | ✓ |
| AMC0659 | M. Bison (Series 2, Card 1) | Card | Street Fighter | `34D60001-04E11D02` | `AMC0659-m-bison-series-2-card-1.png` | ✓ |
| AMC0660 | M. Bison (Series 2, Card 2) | Card | Street Fighter | `34D60001-04EB1D02` | `AMC0660-m-bison-series-2-card-2.png` | ✓ |
| AMC0661 | Elena (Series 2, Card 1) | Card | Street Fighter | `34D80001-04E31D02` | `AMC0661-elena-series-2-card-1.png` | ✓ |
| AMC0662 | Elena (Series 2, Card 2) | Card | Street Fighter | `34D80001-04EC1D02` | `AMC0662-elena-series-2-card-2.png` | ✓ |
| AMC0663 | Sagat (Series 2, Card 1) | Card | Street Fighter | `34D90001-04E41D02` | `AMC0663-sagat-series-2-card-1.png` | ✓ |
| AMC0664 | Sagat (Series 2, Card 2) | Card | Street Fighter | `34D90001-04ED1D02` | `AMC0664-sagat-series-2-card-2.png` | ✓ |
| AMC0665 | C. Viper (Series 2, Card 1) | Card | Street Fighter | `34DA0001-04E51D02` | `AMC0665-c-viper-series-2-card-1.png` | ✓ |
| AMC0666 | C. Viper (Series 2, Card 2) | Card | Street Fighter | `34DA0001-04EE1D02` | `AMC0666-c-viper-series-2-card-2.png` | ✓ |
| AMC0667 | Alex (Series 2, Card 1) | Card | Street Fighter | `34DB0001-04E61D02` | `AMC0667-alex-series-2-card-1.png` | ✓ |
| AMC0668 | Alex (Series 2, Card 2) | Card | Street Fighter | `34DB0001-04EF1D02` | `AMC0668-alex-series-2-card-2.png` | ✓ |
| AMC0669 | Ingrid (Series 2, Card 1) | Card | Street Fighter | `34DC0001-04E71D02` | `AMC0669-ingrid-series-2-card-1.png` | ✓ |
| AMC0670 | Ingrid (Series 2, Card 2) | Card | Street Fighter | `34DC0001-04F01D02` | `AMC0670-ingrid-series-2-card-2.png` | ✓ |
| AMC0671 | Terry (Series 2, Card 1) | Card | Fatal Fury | `3C800001-04E81D02` | `AMC0671-terry-series-2-card-1.png` | ✓ |
| AMC0672 | Terry (Series 2, Card 2) | Card | Fatal Fury | `3C800001-04F11D02` | `AMC0672-terry-series-2-card-2.png` | ✓ |
| AMC0673 | Mai (Series 2, Card 1) | Card | Fatal Fury | `3C810001-04F21D02` | `AMC0673-mai-series-2-card-1.png` | ✓ |
| AMC0674 | Mai (Series 2, Card 2) | Card | Fatal Fury | `3C810001-04F31D02` | `AMC0674-mai-series-2-card-2.png` | ✓ |
| AMF0232 | Luke | Figure | Street Fighter | `34C20000-04AA1D02` | `AMF0232-luke.png` | ✓ |
| AMF0233 | Jamie | Figure | Street Fighter | `34C30000-04AC1D02` | `AMF0233-jamie.png` | ✓ |
| AMF0234 | Kimberly | Figure | Street Fighter | `34C40000-04AE1D02` | `AMF0234-kimberly.png` | ✓ |

### Super Mario Bros. (22)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0030 | Mario | Figure | Super Mario | `00000000-00340102` | `AMF0030-mario.png` | ✓ |
| AMF0031 | Luigi | Figure | Super Mario | `00010000-00350102` | `AMF0031-luigi.png` | ✓ |
| AMF0032 | Peach | Figure | Super Mario | `00020000-00360102` | `AMF0032-peach.png` | ✓ |
| AMF0033 | Yoshi | Figure | Super Mario | `00030000-00370102` | `AMF0033-yoshi.png` | ✓ |
| AMF0034 | Bowser | Figure | Super Mario | `00050000-00390102` | `AMF0034-bowser.png` | ✓ |
| AMF0035 | Toad | Figure | Super Mario | `000A0000-00380102` | `AMF0035-toad.png` | ✓ |
| AMF0036 | Mario - Gold Edition | Figure | Super Mario | `00000000-003C0102` | `AMF0036-mario-gold-edition.png` | ✓ |
| AMF0048 | Mario - Silver Edition | Figure | Super Mario | `00000000-003D0102` | `AMF0048-mario-silver-edition.png` | ✓ |
| AMF0101 | Rosalina | Figure | Super Mario | `00040000-02620102` | `AMF0101-rosalina.png` | ✓ |
| AMF0102 | Wario | Figure | Super Mario | `00070000-02630102` | `AMF0102-wario.png` | ✓ |
| AMF0103 | Donkey Kong | Figure | Super Mario | `00080000-02640102` | `AMF0103-donkey-kong.png` | ✓ |
| AMF0104 | Boo | Figure | Super Mario | `00170000-02680102` | `AMF0104-boo.png` | ✓ |
| AMF0108 | Diddy Kong | Figure | Super Mario | `00090000-02650102` | `AMF0108-diddy-kong.png` | ✓ |
| AMF0109 | Daisy | Figure | Super Mario | `00130000-02660102` | `AMF0109-daisy.png` | ✓ |
| AMF0110 | Waluigi | Figure | Super Mario | `00140000-02670102` | `AMF0110-waluigi.png` | ✓ |
| AMF0143 | Goomba | Figure | Super Mario | `00150000-03670102` | `AMF0143-goomba.png` | ✓ |
| AMF0144 | Koopa Troopa | Figure | Super Mario | `00230000-03680102` | `AMF0144-koopa-troopa.png` | ✓ |
| AMF0145 | Mario - Wedding | Figure | Super Mario | `00000000-03710102` | `AMF0145-mario-wedding.png` | ✓ |
| AMF0146 | Peach - Wedding | Figure | Super Mario | `00020000-03720102` | `AMF0146-peach-wedding.png` | ✓ |
| AMF0147 | Bowser - Wedding | Figure | Super Mario | `00050000-03730102` | `AMF0147-bowser-wedding.png` | ✓ |
| AMF0188 | Mario - Cat | Figure | Super Mario | `00000300-03A60102` | `AMF0188-mario-cat.png` | ✓ |
| AMF0189 | Peach - Cat | Figure | Super Mario | `00020100-03A70102` | `AMF0189-peach-cat.png` | ✓ |

### Super Nintendo World (9)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMB0001 | Mario - Power Up Band | Band | Super Mario | `00000003-039BFF02` | `AMB0001-mario-power-up-band.png` | ✓ |
| AMB0002 | Luigi - Power Up Band | Band | Super Mario | `00010003-039CFF02` | `AMB0002-luigi-power-up-band.png` | ✓ |
| AMB0003 | Peach - Power Up Band | Band | Super Mario | `00020003-039DFF02` | `AMB0003-peach-power-up-band.png` | ✓ |
| AMB0004 | Yoshi - Power Up Band | Band | Super Mario | `00030003-039FFF02` | `AMB0004-yoshi-power-up-band.png` | ✓ |
| AMB0005 | Toad - Power Up Band | Band | Super Mario | `000A0003-03A0FF02` | `AMB0005-toad-power-up-band.png` | ✓ |
| AMB0006 | Daisy - Power Up Band | Band | Super Mario | `00130003-039EFF02` | `AMB0006-daisy-power-up-band.png` | ✓ |
| AMB0007 | Golden - Power Up Band | Band | Super Mario | `00000003-0430FF02` | `AMB0007-golden-power-up-band.png` | ✓ |
| AMB0008 | Donkey Kong - Power Up Band | Band | Super Mario | `00080003-0431FF02` | `AMB0008-donkey-kong-power-up-band.png` | ✓ |
| AMB0009 | Diddy Kong - Power Up Band | Band | Super Mario | `00090003-0432FF02` | `AMB0009-diddy-kong-power-up-band.png` | ✓ |

### Super Smash Bros. (96)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0001 | Mario | Figure | Super Mario | `00000000-00000002` | `AMF0001-mario.png` | ✓ |
| AMF0002 | Peach | Figure | Super Mario | `00020000-00010002` | `AMF0002-peach.png` | ✓ |
| AMF0003 | Yoshi | Figure | Super Mario | `00030000-00020002` | `AMF0003-yoshi.png` | ✓ |
| AMF0004 | Donkey Kong | Figure | Super Mario | `00080000-00030002` | `AMF0004-donkey-kong.png` | ✓ |
| AMF0005 | Link | Figure | The Legend of Zelda | `01000000-00040002` | `AMF0005-link.png` | ✓ |
| AMF0006 | Villager | Figure | Animal Crossing | `01800000-00080002` | `AMF0006-villager.png` | ✓ |
| AMF0007 | Fox | Figure | Star Fox | `05800000-00050002` | `AMF0007-fox.png` | ✓ |
| AMF0008 | Samus | Figure | Metroid | `05C00000-00060002` | `AMF0008-samus.png` | ✓ |
| AMF0009 | Wii Fit Trainer | Figure | Wii Fit | `07000000-00070002` | `AMF0009-wii-fit-trainer.png` | ✓ |
| AMF0010 | Pikachu | Figure | Pokémon | `19190000-00090002` | `AMF0010-pikachu.png` | ✓ |
| AMF0011 | Kirby | Figure | Kirby | `1F000000-000A0002` | `AMF0011-kirby.png` | ✓ |
| AMF0012 | Marth | Figure | Fire Emblem | `21000000-000B0002` | `AMF0012-marth.png` | ✓ |
| AMF0013 | Luigi | Figure | Super Mario | `00010000-000C0002` | `AMF0013-luigi.png` | ✓ |
| AMF0014 | Diddy Kong | Figure | Super Mario | `00090000-000D0002` | `AMF0014-diddy-kong.png` | ✓ |
| AMF0015 | Zelda | Figure | The Legend of Zelda | `01010000-000E0002` | `AMF0015-zelda.png` | ✓ |
| AMF0016 | Captain Falcon | Figure | F-Zero | `06000000-00120002` | `AMF0016-captain-falcon.png` | ✓ |
| AMF0017 | Little Mac | Figure | Punch-Out!! | `06C00000-000F0002` | `AMF0017-little-mac.png` | ✓ |
| AMF0018 | Pit | Figure | Kid Icarus | `07400000-00100002` | `AMF0018-pit.png` | ✓ |
| AMF0019 | Rosalina & Luma | Figure | Super Mario | `00040100-00130002` | `AMF0019-rosalina-luma.png` | ✓ |
| AMF0020 | Bowser | Figure | Super Mario | `00050000-00140002` | `AMF0020-bowser.png` | ✓ |
| AMF0021 | Toon Link | Figure | The Legend of Zelda | `01000100-00160002` | `AMF0021-toon-link.png` | ✓ |
| AMF0022 | Sheik | Figure | The Legend of Zelda | `01010100-00170002` | `AMF0022-sheik.png` | ✓ |
| AMF0023 | Lucario | Figure | Pokémon | `1AC00000-00110002` | `AMF0023-lucario.png` | ✓ |
| AMF0024 | Meta Knight | Figure | Kirby | `1F010000-00270002` | `AMF0024-meta-knight.png` | ✓ |
| AMF0025 | King Dedede | Figure | Kirby | `1F020000-00280002` | `AMF0025-king-dedede.png` | ✓ |
| AMF0026 | Ike | Figure | Fire Emblem | `21010000-00180002` | `AMF0026-ike.png` | ✓ |
| AMF0027 | Shulk | Figure | Xenoblade Chronicles | `22400000-002B0002` | `AMF0027-shulk.png` | ✓ |
| AMF0028 | Sonic | Figure | Sonic the Hedgehog | `32000000-00300002` | `AMF0028-sonic.png` | ✓ |
| AMF0029 | Mega Man | Figure | Mega Man | `34800000-00310002` | `AMF0029-mega-man.png` | ✓ |
| AMF0037 | Wario | Figure | Super Mario | `00070000-001A0002` | `AMF0037-wario.png` | ✓ |
| AMF0038 | Charizard | Figure | Pokémon | `19060000-00240002` | `AMF0038-charizard.png` | ✓ |
| AMF0039 | Lucina | Figure | Fire Emblem | `21020000-00290002` | `AMF0039-lucina.png` | ✓ |
| AMF0040 | Robin | Figure | Fire Emblem | `21030000-002A0002` | `AMF0040-robin.png` | ✓ |
| AMF0041 | Ness | Figure | EarthBound | `22800000-002C0002` | `AMF0041-ness.png` | ✓ |
| AMF0042 | Pac-Man | Figure | Pac-Man | `33400000-00320002` | `AMF0042-pac-man.png` | ✓ |
| AMF0043 | Jigglypuff | Figure | Pokémon | `19270000-00260002` | `AMF0043-jigglypuff.png` | ✓ |
| AMF0044 | Greninja | Figure | Pokémon | `1B920000-00250002` | `AMF0044-greninja.png` | ✓ |
| AMF0049 | Ganondorf | Figure | The Legend of Zelda | `01020100-001B0002` | `AMF0049-ganondorf.png` | ✓ |
| AMF0050 | Zero Suit Samus | Figure | Metroid | `05C00100-001D0002` | `AMF0050-zero-suit-samus.png` | ✓ |
| AMF0051 | Dark Pit | Figure | Kid Icarus | `07410000-00200002` | `AMF0051-dark-pit.png` | ✓ |
| AMF0052 | Palutena | Figure | Kid Icarus | `07420000-001F0002` | `AMF0052-palutena.png` | ✓ |
| AMF0053 | Dr. Mario | Figure | Super Mario | `00000100-00190002` | `AMF0053-dr-mario.png` | ✓ |
| AMF0054 | Bowser Jr. | Figure | Super Mario | `00060000-00150002` | `AMF0054-bowser-jr.png` | ✓ |
| AMF0055 | Olimar | Figure | Pikmin | `06400100-001E0002` | `AMF0055-olimar.png` | ✓ |
| AMF0058 | Mii Brawler | Figure | Mii | `07C00000-00210002` | `AMF0058-mii-brawler.png` | ✓ |
| AMF0059 | Mii Swordfighter | Figure | Mii | `07C00100-00220002` | `AMF0059-mii-swordfighter.png` | ✓ |
| AMF0060 | Mii Gunner | Figure | Mii | `07C00200-00230002` | `AMF0060-mii-gunner.png` | ✓ |
| AMF0063 | Mr. Game & Watch | Figure | Classic Nintendo | `07800000-002D0002` | `AMF0063-mr-game-watch.png` | ✓ |
| AMF0064 | R.O.B. - NES | Figure | Classic Nintendo | `07810000-00330002` | `AMF0064-r-o-b-nes.png` | ✓ |
| AMF0065 | Duck Hunt | Figure | Classic Nintendo | `07820000-002F0002` | `AMF0065-duck-hunt.png` | ✓ |
| AMF0067 | Mewtwo | Figure | Pokémon | `19960000-023D0002` | `AMF0067-mewtwo.png` | ✓ |
| AMF0068 | R.O.B. - Famicom | Figure | Classic Nintendo | `07810000-002E0002` | `AMF0068-r-o-b-famicom.png` | ✓ |
| AMF0069 | Falco | Figure | Star Fox | `05810000-001C0002` | `AMF0069-falco.png` | ✓ |
| AMF0083 | Lucas | Figure | EarthBound | `22810000-02510002` | `AMF0083-lucas.png` | ✓ |
| AMF0084 | Mega Man - Gold Edition | Figure | Mega Man | `34800000-02580002` | `AMF0084-mega-man-gold-edition.png` | ✓ |
| AMF0090 | Roy | Figure | Fire Emblem | `21040000-02520002` | `AMF0090-roy.png` | ✓ |
| AMF0091 | Ryu | Figure | Street Fighter | `34C00000-02530002` | `AMF0091-ryu.png` | ✓ |
| AMF0133 | Corrin | Figure | Fire Emblem | `21050000-025A0002` | `AMF0133-corrin.png` | ✓ |
| AMF0134 | Corrin - Player 2 | Figure | Fire Emblem | `21050100-03630002` | `AMF0134-corrin-player-2.png` | ✓ |
| AMF0135 | Bayonetta | Figure | Bayonetta | `32400000-025B0002` | `AMF0135-bayonetta.png` | ✓ |
| AMF0136 | Bayonetta - Player 2 | Figure | Bayonetta | `32400100-03640002` | `AMF0136-bayonetta-player-2.png` | ✓ |
| AMF0137 | Cloud | Figure | Final Fantasy | `36000000-02590002` | `AMF0137-cloud.png` | ✓ |
| AMF0138 | Cloud - Player 2 | Figure | Final Fantasy | `36000100-03620002` | `AMF0138-cloud-player-2.png` | ✓ |
| AMF0160 | Wolf | Figure | Star Fox | `05840000-037E0002` | `AMF0160-wolf.png` | ✓ |
| AMF0161 | Ridley | Figure | Metroid | `05C20000-037F0002` | `AMF0161-ridley.png` | ✓ |
| AMF0162 | Inkling | Figure | Splatoon | `08000100-03820002` | `AMF0162-inkling.png` | ✓ |
| AMF0164 | Piranha Plant | Figure | Super Mario | `00240000-038D0002` | `AMF0164-piranha-plant.png` | ✓ |
| AMF0165 | King K. Rool | Figure | Donkey Kong | `00C00000-037B0002` | `AMF0165-king-k-rool.png` | ✓ |
| AMF0166 | Ice Climbers | Figure | Classic Nintendo | `078F0000-03810002` | `AMF0166-ice-climbers.png` | ✓ |
| AMF0167 | Daisy | Figure | Super Mario | `00130000-037A0002` | `AMF0167-daisy.png` | ✓ |
| AMF0168 | Young Link | Figure | The Legend of Zelda | `01000000-037C0002` | `AMF0168-young-link.png` | ✓ |
| AMF0169 | Ken | Figure | Street Fighter | `34C10000-03890002` | `AMF0169-ken.png` | ✓ |
| AMF0170 | Isabelle | Figure | Animal Crossing | `01810000-037D0002` | `AMF0170-isabelle.png` | ✓ |
| AMF0171 | Pichu | Figure | Pokémon | `19AC0000-03850002` | `AMF0171-pichu.png` | ✓ |
| AMF0172 | Pokemon Trainer | Figure | Pokémon | `1D400000-03870002` | `AMF0172-pokemon-trainer.png` | ✓ |
| AMF0174 | Ivysaur | Figure | Pokémon | `19020000-03830002` | `AMF0174-ivysaur.png` | ✓ |
| AMF0175 | Squirtle | Figure | Pokémon | `19070000-03840002` | `AMF0175-squirtle.png` | ✓ |
| AMF0176 | Snake | Figure | Metal Gear Solid | `37800000-038A0002` | `AMF0176-snake.png` | ✓ |
| AMF0177 | Incineroar | Figure | Pokémon | `1BD70000-03860002` | `AMF0177-incineroar.png` | ✓ |
| AMF0178 | Chrom | Figure | Fire Emblem | `21080000-03880002` | `AMF0178-chrom.png` | ✓ |
| AMF0179 | Simon | Figure | Castlevania | `37C00000-038B0002` | `AMF0179-simon.png` | ✓ |
| AMF0184 | Dark Samus | Figure | Metroid | `05C30000-03800002` | `AMF0184-dark-samus.png` | ✓ |
| AMF0185 | Richter | Figure | Castlevania | `37C10000-038C0002` | `AMF0185-richter.png` | ✓ |
| AMF0186 | Hero | Figure | Dragon Quest | `36400000-03A20002` | `AMF0186-hero.png` | ✓ |
| AMF0187 | Joker | Figure | Persona | `3A000000-03A10002` | `AMF0187-joker.png` | ✓ |
| AMF0190 | Byleth | Figure | Fire Emblem | `210B0000-03A50002` | `AMF0190-byleth.png` | ✓ |
| AMF0194 | Banjo & Kazooie | Figure | Banjo-Kazooie | `3B400000-03A30002` | `AMF0194-banjo-kazooie.png` | ✓ |
| AMF0195 | Terry | Figure | Fatal Fury | `3C800000-03A40002` | `AMF0195-terry.png` | ✓ |
| AMF0202 | Min Min | Figure | ARMS | `0A400000-041D0002` | `AMF0202-min-min.png` | ✓ |
| AMF0206 | Steve | Figure | Minecraft | `3DC00000-04220002` | `AMF0206-steve.png` | ✓ |
| AMF0207 | Alex | Figure | Minecraft | `3DC10000-04230002` | `AMF0207-alex.png` | ✓ |
| AMF0211 | Kazuya | Figure | Tekken | `33C00000-04200002` | `AMF0211-kazuya.png` | ✓ |
| AMF0212 | Sephiroth | Figure | Final Fantasy | `36010000-04210002` | `AMF0212-sephiroth.png` | ✓ |
| AMF0214 | Pyra | Figure | Xenoblade Chronicles | `22410000-041E0002` | `AMF0214-pyra.png` | ✓ |
| AMF0215 | Mythra | Figure | Xenoblade Chronicles | `22420000-041F0002` | `AMF0215-mythra.png` | ✓ |
| AMF0223 | Sora | Figure | Kingdom Hearts | `3F000000-042E0002` | `AMF0223-sora.png` | ✓ |

### The Legend of Zelda (26)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0085 | Midna & Wolf Link | Figure | The Legend of Zelda | `01030000-024F0902` | `AMF0085-midna-wolf-link.png` | ✓ |
| AMF0111 | Link - Ocarina of Time | Figure | The Legend of Zelda | `01000000-034B0902` | `AMF0111-link-ocarina-of-time.png` | ✓ |
| AMF0112 | 8-Bit Link | Figure | The Legend of Zelda | `01000000-034F0902` | `AMF0112-8-bit-link.png` | ✓ |
| AMF0113 | Toon Link - The Wind Waker | Figure | The Legend of Zelda | `01000100-03500902` | `AMF0113-toon-link-the-wind-waker.png` | ✓ |
| AMF0114 | Toon Zelda - The Wind Waker | Figure | The Legend of Zelda | `01010000-03520902` | `AMF0114-toon-zelda-the-wind-waker.png` | ✓ |
| AMF0119 | Link - Archer | Figure | The Legend of Zelda | `01000000-03530902` | `AMF0119-link-archer.png` | ✓ |
| AMF0120 | Link - Rider | Figure | The Legend of Zelda | `01000000-03540902` | `AMF0120-link-rider.png` | ✓ |
| AMF0121 | Zelda | Figure | The Legend of Zelda | `01010000-03560902` | `AMF0121-zelda.png` | ✓ |
| AMF0122 | Guardian | Figure | The Legend of Zelda | `01400000-03550902` | `AMF0122-guardian.png` | ✓ |
| AMF0123 | Bokoblin | Figure | The Legend of Zelda | `01410000-035C0902` | `AMF0123-bokoblin.png` | ✓ |
| AMF0126 | Link - Majora's Mask | Figure | The Legend of Zelda | `01000000-034C0902` | `AMF0126-link-majora-s-mask.png` | ✓ |
| AMF0127 | Link - Twilight Princess | Figure | The Legend of Zelda | `01000000-034D0902` | `AMF0127-link-twilight-princess.png` | ✓ |
| AMF0128 | Link - Skyward Sword | Figure | The Legend of Zelda | `01000000-034E0902` | `AMF0128-link-skyward-sword.png` | ✓ |
| AMF0148 | Daruk | Figure | The Legend of Zelda | `01050000-03580902` | `AMF0148-daruk.png` | ✓ |
| AMF0149 | Urbosa | Figure | The Legend of Zelda | `01060000-03590902` | `AMF0149-urbosa.png` | ✓ |
| AMF0150 | Mipha | Figure | The Legend of Zelda | `01070000-035A0902` | `AMF0150-mipha.png` | ✓ |
| AMF0151 | Revali | Figure | The Legend of Zelda | `01080000-035B0902` | `AMF0151-revali.png` | ✓ |
| AMF0173 | Link - Link's Awakening | Figure | The Legend of Zelda | `01000000-03990902` | `AMF0173-link-link-s-awakening.png` | ✓ |
| AMF0199 | Zelda & Loftwing | Figure | The Legend of Zelda | `01010300-04140902` | `AMF0199-zelda-loftwing.png` | ✓ |
| AMF0213 | Link - Tears of the Kingdom | Figure | The Legend of Zelda | `01000000-04180902` | `AMF0213-link-tears-of-the-kingdom.png` | ✓ |
| AMF0216 | Zelda - Tears of the Kingdom | Figure | The Legend of Zelda | `01010000-04190902` | `AMF0216-zelda-tears-of-the-kingdom.png` | ✓ |
| AMF0217 | Ganondorf - Tears of the Kingdom | Figure | The Legend of Zelda | `01020100-041A0902` | `AMF0217-ganondorf-tears-of-the-kingdom.png` | ✓ |
| AMF0228 | Riju | Figure | The Legend of Zelda | `01090000-04A30902` | `AMF0228-riju.png` | ✓ |
| AMF0229 | Sidon | Figure | The Legend of Zelda | `010A0000-04A40902` | `AMF0229-sidon.png` | ✓ |
| AMF0230 | Tulin | Figure | The Legend of Zelda | `010B0000-04A50902` | `AMF0230-tulin.png` | ✓ |
| AMF0231 | Yunobo | Figure | The Legend of Zelda | `010C0000-04A60902` | `AMF0231-yunobo.png` | ✓ |

### Xenoblade Chronicles 3 (2)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMF0221 | Noah | Figure | Xenoblade Chronicles | `22430000-043D1B02` | `AMF0221-noah.png` | ✓ |
| AMF0222 | Mio | Figure | Xenoblade Chronicles | `22440000-043E1B02` | `AMF0222-mio.png` | ✓ |

### Yoshi's Woolly World (5)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMY0001 | Green Yarn Yoshi | Yarn | Super Mario | `00030102-00410302` | `AMY0001-green-yarn-yoshi.png` | ✓ |
| AMY0002 | Pink Yarn Yoshi | Yarn | Super Mario | `00030102-00420302` | `AMY0002-pink-yarn-yoshi.png` | ✓ |
| AMY0003 | Light Blue Yarn Yoshi | Yarn | Super Mario | `00030102-00430302` | `AMY0003-light-blue-yarn-yoshi.png` | ✓ |
| AMY0004 | Mega Yarn Yoshi | Yarn | Super Mario | `00030102-023E0302` | `AMY0004-mega-yarn-yoshi.png` | ✓ |
| AMY0005 | Poochy | Yarn | Yoshi's Woolly World | `00800102-035D0302` | `AMY0005-poochy.png` | ✓ |

### Yu-Gi-Oh! (7)

| Set number | Name | Type | Game series | amiibo ID | Image filename | Image present |
|---|---|---|---|---|---|---|
| AMC0560 | Yuga Ohdo | Card | Yu-Gi-Oh! | `38400001-04241902` | `AMC0560-yuga-ohdo.png` | ✓ |
| AMC0561 | Tatsuhisa “Luke” Kamijō | Card | Yu-Gi-Oh! | `38410001-04251902` | `AMC0561-tatsuhisa-luke-kamij.png` | ✓ |
| AMC0562 | Gakuto Sōgetsu | Card | Yu-Gi-Oh! | `38420001-04261902` | `AMC0562-gakuto-s-getsu.png` | ✓ |
| AMC0563 | Romin Kirishima | Card | Yu-Gi-Oh! | `38430001-04271902` | `AMC0563-romin-kirishima.png` | ✓ |
| AMC0564 | Roa Kirishima | Card | Yu-Gi-Oh! | `38440001-04281902` | `AMC0564-roa-kirishima.png` | ✓ |
| AMC0565 | Nail Saionji | Card | Yu-Gi-Oh! | `38450001-04291902` | `AMC0565-nail-saionji.png` | ✓ |
| AMC0566 | Asana Mutsuba | Card | Yu-Gi-Oh! | `38460001-042A1902` | `AMC0566-asana-mutsuba.png` | ✓ |

## Skylanders (663)

### Skylanders: Spyro's Adventure (84)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL1A001 | Darklight Crypt Adventure Pack | Adventure Pack | — | — | — | — | `SL1A001-darklight-crypt-adventure-pack.png` | — |
| SL1A002 | Dragon's Peak Adventure Pack | Adventure Pack | — | — | — | — | `SL1A002-dragon-s-peak-adventure-pack.png` | — |
| SL1A003 | Empire of Ice Adventure Pack | Adventure Pack | — | — | — | — | `SL1A003-empire-of-ice-adventure-pack.png` | — |
| SL1A004 | Pirate Seas Adventure Pack | Adventure Pack | — | — | — | — | `SL1A004-pirate-seas-adventure-pack.png` | — |
| SL1I001 | Anvil Rain | Magic Item | — | — | `200:0000` | — | `SL1I001-anvil-rain.png` | — |
| SL1I002 | Darklight Crypt | Magic Item | — | — | `303:0000` | — | `SL1I002-darklight-crypt.png` | — |
| SL1I003 | Dragon's Peak | Magic Item | — | — | `300:0000` | — | `SL1I003-dragon-s-peak.png` | — |
| SL1I004 | Empire of Ice | Magic Item | — | — | `301:0000` | — | `SL1I004-empire-of-ice.png` | — |
| SL1I005 | Ghost Pirate Swords | Magic Item | — | — | `203:0000` | — | `SL1I005-ghost-pirate-swords.png` | — |
| SL1I006 | Healing Elixir | Magic Item | — | — | `202:0000` | — | `SL1I006-healing-elixir.png` | — |
| SL1I007 | Hidden Treasure | Magic Item | — | — | `201:0000` | — | `SL1I007-hidden-treasure.png` | — |
| SL1I008 | Pirate Seas | Magic Item | — | — | `302:0000` | — | `SL1I008-pirate-seas.png` | — |
| SL1I009 | Sky-Iron Shield | Magic Item | — | — | `205:0000` | — | `SL1I009-sky-iron-shield.png` | — |
| SL1I010 | Sparx the Dragonfly | Magic Item | — | — | `207:0000` | — | `SL1I010-sparx-the-dragonfly.png` | — |
| SL1I011 | Time Twister Hourglass | Magic Item | — | — | `204:0000` | — | `SL1I011-time-twister-hourglass.png` | — |
| SL1I012 | Volcanic Vault | Magic Item | — | — | `304:0000` | — | `SL1I012-volcanic-vault.png` | — |
| SL1I013 | Winged Boots | Magic Item | — | — | `206:0000` | — | `SL1I013-winged-boots.png` | — |
| SL1K001 | Skylanders: Spyro's Adventure Starter Pack: Wii | Starter Pack | — | — | — | Wii | `SL1K001-skylanders-spyro-s-adventure-starter-pack-wii.png` | — |
| SL1K002 | Skylanders: Spyro's Adventure Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL1K002-skylanders-spyro-s-adventure-starter-pack-playstation-3.png` | — |
| SL1K003 | Skylanders: Spyro's Adventure Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL1K003-skylanders-spyro-s-adventure-starter-pack-xbox-360.png` | — |
| SL1K004 | Skylanders: Spyro's Adventure Starter Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL1K004-skylanders-spyro-s-adventure-starter-pack-nintendo-3ds.png` | — |
| SL1K005 | Skylanders: Spyro's Adventure Starter Pack: PC | Starter Pack | — | — | — | PC | `SL1K005-skylanders-spyro-s-adventure-starter-pack-pc.png` | — |
| SL1N001 | Gill Runt (Sidekick) | Mini | Water | Sidekick | `514:0000` | — | `SL1N001-gill-runt-sidekick.png` | — |
| SL1N002 | Terrabite (Sidekick) | Mini | Earth | Sidekick | `505:0000` | — | `SL1N002-terrabite-sidekick.png` | — |
| SL1N003 | Trigger Snappy (Sidekick) | Mini | Tech | Sidekick | `519:0000` | — | `SL1N003-trigger-snappy-sidekick.png` | — |
| SL1N004 | Whisper Elf (Sidekick) | Mini | Life | Sidekick | `526:0000` | — | `SL1N004-whisper-elf-sidekick.png` | — |
| SL1S001 | Bash | Skylander | Earth | — | `4:0000` | — | `SL1S001-bash.png` | — |
| SL1S002 | Legendary Bash | Skylander | Earth | Legendary | `404:0000` | — | `SL1S002-legendary-bash.png` | — |
| SL1S003 | Translucent Blue Bash | Skylander | Earth | Translucent Blue | `4:0000` | — | `SL1S003-translucent-blue-bash.png` | — |
| SL1S004 | Boomer | Skylander | Tech | — | `22:0000` | — | `SL1S004-boomer.png` | — |
| SL1S005 | Silver Boomer | Skylander | Tech | Silver | `22:0000` | — | `SL1S005-silver-boomer.png` | — |
| SL1S006 | Camo | Skylander | Life | — | `24:0000` | — | `SL1S006-camo.png` | — |
| SL1S007 | Translucent Red Camo | Skylander | Life | Translucent Red | `24:0000` | — | `SL1S007-translucent-red-camo.png` | — |
| SL1S008 | Chop Chop | Skylander | Undead | — | `30:0000` | — | `SL1S008-chop-chop.png` | — |
| SL1S009 | Legendary Chop Chop | Skylander | Undead | Legendary | `430:0000` | — | `SL1S009-legendary-chop-chop.png` | — |
| SL1S010 | Gold Chop Chop | Skylander | Undead | Gold | `30:0000` | — | `SL1S010-gold-chop-chop.png` | — |
| SL1S011 | Cynder | Skylander | Undead | — | `32:0000` | — | `SL1S011-cynder.png` | — |
| SL1S012 | Crystal Cynder | Skylander | Undead | Crystal | `32:0000` | — | `SL1S012-crystal-cynder.png` | — |
| SL1S013 | Metallic Purple Cynder | Skylander | Undead | Metallic Purple | `32:0000` | — | `SL1S013-metallic-purple-cynder.png` | — |
| SL1S014 | Dino-Rang | Skylander | Earth | — | `6:0000` | — | `SL1S014-dino-rang.png` | — |
| SL1S015 | Silver Dino-Rang | Skylander | Earth | Silver | `6:0000` | — | `SL1S015-silver-dino-rang.png` | — |
| SL1S016 | Double Trouble | Skylander | Magic | — | `18:0000` | — | `SL1S016-double-trouble.png` | — |
| SL1S017 | Drill Sergeant | Skylander | Tech | — | `21:0000` | — | `SL1S017-drill-sergeant.png` | — |
| SL1S018 | Gold Drill Sergeant | Skylander | Tech | Gold | `21:0000` | — | `SL1S018-gold-drill-sergeant.png` | — |
| SL1S019 | Translucent Red Drill Sergeant | Skylander | Tech | Translucent Red | `21:0000` | — | `SL1S019-translucent-red-drill-sergeant.png` | — |
| SL1S020 | Drobot | Skylander | Tech | — | `20:0000` | — | `SL1S020-drobot.png` | — |
| SL1S021 | Eruptor | Skylander | Fire | — | `9:0000` | — | `SL1S021-eruptor.png` | — |
| SL1S022 | Silver Eruptor | Skylander | Fire | Silver | `9:0000` | — | `SL1S022-silver-eruptor.png` | — |
| SL1S023 | Flameslinger | Skylander | Fire | — | `11:0000` | — | `SL1S023-flameslinger.png` | — |
| SL1S024 | Gold Flameslinger | Skylander | Fire | Gold | `11:0000` | — | `SL1S024-gold-flameslinger.png` | — |
| SL1S025 | Ghost Roaster | Skylander | Undead | — | `31:0000` | — | `SL1S025-ghost-roaster.png` | — |
| SL1S026 | Gill Grunt | Skylander | Water | — | `14:0000` | — | `SL1S026-gill-grunt.png` | — |
| SL1S027 | Green Armor Gill Grunt | Skylander | Water | Green Armor | `14:0000` | — | `SL1S027-green-armor-gill-grunt.png` | — |
| SL1S028 | Hex | Skylander | Undead | — | `29:0000` | — | `SL1S028-hex.png` | — |
| SL1S029 | Pearl Hex | Skylander | Undead | Pearl | `29:0000` | — | `SL1S029-pearl-hex.png` | — |
| SL1S030 | Ignitor | Skylander | Fire | — | `10:0000` | — | `SL1S030-ignitor.png` | — |
| SL1S031 | Lightning Rod | Skylander | Air | — | `3:0000` | — | `SL1S031-lightning-rod.png` | — |
| SL1S032 | Prism Break | Skylander | Earth | — | `7:0000` | — | `SL1S032-prism-break.png` | — |
| SL1S033 | Slam Bam | Skylander | Water | — | `15:0000` | — | `SL1S033-slam-bam.png` | — |
| SL1S034 | Sonic Boom | Skylander | Air | — | `1:0000` | — | `SL1S034-sonic-boom.png` | — |
| SL1S035 | Spyro | Skylander | Magic | — | `16:0000` | — | `SL1S035-spyro.png` | — |
| SL1S036 | Dark Spyro | Skylander | Magic | Dark | `28:0000` | — | `SL1S036-dark-spyro.png` | — |
| SL1S037 | Legendary Spyro | Skylander | Magic | Legendary | `416:0000` | — | `SL1S037-legendary-spyro.png` | — |
| SL1S038 | Chrome Spyro | Skylander | Magic | Chrome | `16:0000` | — | `SL1S038-chrome-spyro.png` | — |
| SL1S039 | Stealth Elf | Skylander | Life | — | `26:0000` | — | `SL1S039-stealth-elf.png` | — |
| SL1S040 | Crystal Stealth Elf | Skylander | Life | Crystal | `26:0000` | — | `SL1S040-crystal-stealth-elf.png` | — |
| SL1S041 | Stump Smash | Skylander | Life | — | `27:0000` | — | `SL1S041-stump-smash.png` | — |
| SL1S042 | Flocked Stump Smash | Skylander | Life | Flocked | `27:0000` | — | `SL1S042-flocked-stump-smash.png` | — |
| SL1S043 | Sunburn | Skylander | Fire | — | `8:0000` | — | `SL1S043-sunburn.png` | — |
| SL1S044 | Terrafin | Skylander | Earth | — | `5:0000` | — | `SL1S044-terrafin.png` | — |
| SL1S045 | Trigger Happy | Skylander | Tech | — | `19:0000` | — | `SL1S045-trigger-happy.png` | — |
| SL1S046 | Legendary Trigger Happy | Skylander | Tech | Legendary | `419:0000` | — | `SL1S046-legendary-trigger-happy.png` | — |
| SL1S047 | Voodood | Skylander | Magic | — | `17:0000` | — | `SL1S047-voodood.png` | — |
| SL1S048 | Warnado | Skylander | Air | — | `2:0000` | — | `SL1S048-warnado.png` | — |
| SL1S049 | Glow-in-the-Dark Warnado | Skylander | Air | Glow-in-the-Dark | `2:0000` | — | `SL1S049-glow-in-the-dark-warnado.png` | — |
| SL1S050 | Wham-Shell | Skylander | Water | — | `13:0000` | — | `SL1S050-wham-shell.png` | — |
| SL1S051 | Crystal Wham-Shell | Skylander | Water | Crystal | `13:0000` | — | `SL1S051-crystal-wham-shell.png` | — |
| SL1S052 | Whirlwind | Skylander | Air | — | `0:0000` | — | `SL1S052-whirlwind.png` | — |
| SL1S053 | Crystal Whirlwind | Skylander | Air | Crystal | `0:0000` | — | `SL1S053-crystal-whirlwind.png` | — |
| SL1S054 | Wrecking Ball | Skylander | Magic | — | `23:0000` | — | `SL1S054-wrecking-ball.png` | — |
| SL1S055 | Glow-in-the-Dark Wrecking Ball | Skylander | Magic | Glow-in-the-Dark | `23:0000` | — | `SL1S055-glow-in-the-dark-wrecking-ball.png` | — |
| SL1S056 | Zap | Skylander | Water | — | `12:0000` | — | `SL1S056-zap.png` | — |
| SL1S057 | Glow-in-the-Dark Zap | Skylander | Water | Glow-in-the-Dark | `12:0000` | — | `SL1S057-glow-in-the-dark-zap.png` | — |
| SL1S058 | Zook | Skylander | Life | — | `25:0000` | — | `SL1S058-zook.png` | — |

### Skylanders: Giants (104)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL2B001 | Dragonfire Cannon Battle Pack | Battle Pack | — | — | — | — | `SL2B001-dragonfire-cannon-battle-pack.png` | — |
| SL2B002 | Golden Dragonfire Cannon Battle Pack | Battle Pack | — | — | — | — | `SL2B002-golden-dragonfire-cannon-battle-pack.png` | — |
| SL2B003 | Scorpion Striker Battle Pack | Battle Pack | — | — | — | — | `SL2B003-scorpion-striker-battle-pack.png` | — |
| SL2G001 | Bouncer | Giant | Tech | — | `110:1206` | — | `SL2G001-bouncer.png` | — |
| SL2G002 | Legendary Bouncer | Giant | Tech | Legendary | `110:1603` | — | `SL2G002-legendary-bouncer.png` | — |
| SL2G003 | Crusher | Giant | Earth | — | `102:1206` | — | `SL2G003-crusher.png` | — |
| SL2G004 | Granite Crusher | Giant | Earth | Granite | `102:1602` | — | `SL2G004-granite-crusher.png` | — |
| SL2G005 | Eye-Brawl | Giant | Undead | — | `114:1206` | — | `SL2G005-eye-brawl.png` | — |
| SL2G006 | Iridescent Eye-Brawl | Giant | Undead | Iridescent | `114:1214` | — | `SL2G006-iridescent-eye-brawl.png` | — |
| SL2G007 | Pumpkin Eye-Brawl | Giant | Undead | Pumpkin | `114:1215` | — | `SL2G007-pumpkin-eye-brawl.png` | — |
| SL2G008 | Hot Head | Giant | Fire | — | `104:1206` | — | `SL2G008-hot-head.png` | — |
| SL2G009 | Sparkle Hot Head | Giant | Fire | Sparkle | `104:1213` | — | `SL2G009-sparkle-hot-head.png` | — |
| SL2G010 | Ninjini | Giant | Magic | — | `109:1206` | — | `SL2G010-ninjini.png` | — |
| SL2G011 | Scarlet Ninjini | Giant | Magic | Scarlet | `109:1602` | — | `SL2G011-scarlet-ninjini.png` | — |
| SL2G012 | Swarm | Giant | Air | — | `101:1206` | — | `SL2G012-swarm.png` | — |
| SL2G013 | Thumpback | Giant | Water | — | `107:1206` | — | `SL2G013-thumpback.png` | — |
| SL2G014 | Tree Rex | Giant | Life | — | `112:1206` | — | `SL2G014-tree-rex.png` | — |
| SL2G015 | Gnarly Tree Rex | Giant | Life | Gnarly | `112:1602` | — | `SL2G015-gnarly-tree-rex.png` | — |
| SL2I001 | Dragonfire Cannon | Magic Item | — | — | `208:1206` | — | `SL2I001-dragonfire-cannon.png` | — |
| SL2I002 | Golden Dragonfire Cannon | Magic Item | — | — | `208:1602` | — | `SL2I002-golden-dragonfire-cannon.png` | — |
| SL2I003 | Platinum Treasure Chest | Magic Item | — | Platinum | `201:0002` | — | `SL2I003-platinum-treasure-chest.png` | — |
| SL2I004 | Scorpion Striker | Magic Item | — | — | `209:1206` | — | `SL2I004-scorpion-striker.png` | — |
| SL2K001 | Skylanders: Giants Starter Pack: Wii | Starter Pack | — | — | — | Wii | `SL2K001-skylanders-giants-starter-pack-wii.png` | — |
| SL2K002 | Skylanders: Giants Starter Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL2K002-skylanders-giants-starter-pack-wii-u.png` | — |
| SL2K003 | Skylanders: Giants Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL2K003-skylanders-giants-starter-pack-playstation-3.png` | — |
| SL2K004 | Skylanders: Giants Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL2K004-skylanders-giants-starter-pack-xbox-360.png` | — |
| SL2K005 | Skylanders: Giants Starter Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL2K005-skylanders-giants-starter-pack-nintendo-3ds.png` | — |
| SL2K006 | Skylanders: Giants Portal Owners Pack: Wii | Starter Pack | — | — | — | Wii | `SL2K006-skylanders-giants-portal-owners-pack-wii.png` | — |
| SL2K007 | Skylanders: Giants Portal Owners Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL2K007-skylanders-giants-portal-owners-pack-playstation-3.png` | — |
| SL2K008 | Skylanders: Giants Portal Owners Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL2K008-skylanders-giants-portal-owners-pack-xbox-360.png` | — |
| SL2K009 | Skylanders: Giants Portal Owners Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL2K009-skylanders-giants-portal-owners-pack-nintendo-3ds.png` | — |
| SL2L001 | LightCore Chill | LightCore | Water | — | `106:1206` | — | `SL2L001-lightcore-chill.png` | — |
| SL2L002 | Legendary Chill | LightCore | Water | Legendary | `106:1603` | — | `SL2L002-legendary-chill.png` | — |
| SL2L003 | LightCore Drobot | LightCore | Tech | — | `20:1206` | — | `SL2L003-lightcore-drobot.png` | — |
| SL2L004 | LightCore Eruptor | LightCore | Fire | — | `9:1206` | — | `SL2L004-lightcore-eruptor.png` | — |
| SL2L005 | LightCore Hex | LightCore | Undead | — | `29:1206` | — | `SL2L005-lightcore-hex.png` | — |
| SL2L006 | LightCore Jet-Vac | LightCore | Air | — | `100:1206` | — | `SL2L006-lightcore-jet-vac.png` | — |
| SL2L007 | LightCore Pop Fizz | LightCore | Magic | — | `108:1206` | — | `SL2L007-lightcore-pop-fizz.png` | — |
| SL2L008 | LightCore Prism Break | LightCore | Earth | — | `7:1206` | — | `SL2L008-lightcore-prism-break.png` | — |
| SL2L009 | Snow Flocked Prism Break | LightCore | Earth | Snow Flocked | `7:1214` | — | `SL2L009-snow-flocked-prism-break.png` | — |
| SL2L010 | LightCore Shroomboom | LightCore | Life | — | `113:1206` | — | `SL2L010-lightcore-shroomboom.png` | — |
| SL2N001 | Barkley (Sidekick) | Mini | Life | Sidekick | `540:1000` | — | `SL2N001-barkley-sidekick.png` | — |
| SL2N002 | Eye-Small (Sidekick) | Mini | Undead | Sidekick | `543:1000` | — | `SL2N002-eye-small-sidekick.png` | — |
| SL2N003 | Mini-Jini (Sidekick) | Mini | Magic | Sidekick | `542:1000` | — | `SL2N003-mini-jini-sidekick.png` | — |
| SL2N004 | Thumpling (Sidekick) | Mini | Water | Sidekick | `541:1000` | — | `SL2N004-thumpling-sidekick.png` | — |
| SL2S001 | Bash (Series 2) | Skylander | Earth | Series 2 | `4:1801` | — | `SL2S001-bash-series-2.png` | — |
| SL2S002 | Chill | Skylander | Water | — | `106:1000` | — | `SL2S002-chill.png` | — |
| SL2S003 | Chop Chop (Series 2) | Skylander | Undead | Series 2 | `30:1801` | — | `SL2S003-chop-chop-series-2.png` | — |
| SL2S004 | Metallic Blue Chop Chop | Skylander | Undead | Metallic Blue | `30:1804` | — | `SL2S004-metallic-blue-chop-chop.png` | — |
| SL2S005 | Cynder (Series 2) | Skylander | Undead | Series 2 | `32:1801` | — | `SL2S005-cynder-series-2.png` | — |
| SL2S006 | Glow-in-the-Dark Cynder | Skylander | Undead | Glow-in-the-Dark | `32:1811` | — | `SL2S006-glow-in-the-dark-cynder.png` | — |
| SL2S007 | Double Trouble (Series 2) | Skylander | Magic | Series 2 | `18:1801` | — | `SL2S007-double-trouble-series-2.png` | — |
| SL2S008 | Royal Double Trouble | Skylander | Magic | Royal | `18:1C02` | — | `SL2S008-royal-double-trouble.png` | — |
| SL2S009 | Drill Sergeant (Series 2) | Skylander | Tech | Series 2 | `21:1801` | — | `SL2S009-drill-sergeant-series-2.png` | — |
| SL2S010 | Drobot (Series 2) | Skylander | Tech | Series 2 | `20:1801` | — | `SL2S010-drobot-series-2.png` | — |
| SL2S011 | Eruptor (Series 2) | Skylander | Fire | Series 2 | `9:1801` | — | `SL2S011-eruptor-series-2.png` | — |
| SL2S012 | Snow Flocked Eruptor | Skylander | Fire | Snow Flocked | `9:1814` | — | `SL2S012-snow-flocked-eruptor.png` | — |
| SL2S013 | Flameslinger (Series 2) | Skylander | Fire | Series 2 | `11:1801` | — | `SL2S013-flameslinger-series-2.png` | — |
| SL2S014 | Golden Flameslinger | Skylander | Fire | Golden | `11:1802` | — | `SL2S014-golden-flameslinger.png` | — |
| SL2S015 | Flashwing | Skylander | Earth | — | `103:1000` | — | `SL2S015-flashwing.png` | — |
| SL2S016 | Jade Flashwing | Skylander | Earth | Jade | `103:1402` | — | `SL2S016-jade-flashwing.png` | — |
| SL2S017 | Fright Rider | Skylander | Undead | — | `115:1000` | — | `SL2S017-fright-rider.png` | — |
| SL2S018 | Glow-in-the-Dark Fright Rider | Skylander | Undead | Glow-in-the-Dark | `115:1011` | — | `SL2S018-glow-in-the-dark-fright-rider.png` | — |
| SL2S019 | Halloween Fright Rider | Skylander | Undead | Halloween | `115:1015` | — | `SL2S019-halloween-fright-rider.png` | — |
| SL2S020 | Gill Grunt (Series 2) | Skylander | Water | Series 2 | `14:1801` | — | `SL2S020-gill-grunt-series-2.png` | — |
| SL2S021 | Color-Shift Gill Grunt | Skylander | Water | Color-Shift | `14:1817` | — | `SL2S021-color-shift-gill-grunt.png` | — |
| SL2S022 | Hex (Series 2) | Skylander | Undead | Series 2 | `29:1801` | — | `SL2S022-hex-series-2.png` | — |
| SL2S023 | Hot Dog | Skylander | Fire | — | `105:1000` | — | `SL2S023-hot-dog.png` | — |
| SL2S024 | Bronze Hot Dog | Skylander | Fire | Bronze | `105:1015` | — | `SL2S024-bronze-hot-dog.png` | — |
| SL2S025 | Molten Hot Dog | Skylander | Fire | Molten | `105:1402` | — | `SL2S025-molten-hot-dog.png` | — |
| SL2S026 | Ignitor (Series 2) | Skylander | Fire | Series 2 | `10:1801` | — | `SL2S026-ignitor-series-2.png` | — |
| SL2S027 | Legendary Ignitor | Skylander | Fire | Legendary | `10:1C03` | — | `SL2S027-legendary-ignitor.png` | — |
| SL2S028 | Jet-Vac | Skylander | Air | — | `100:1000` | — | `SL2S028-jet-vac.png` | — |
| SL2S029 | Legendary Jet-Vac | Skylander | Air | Legendary | `100:1403` | — | `SL2S029-legendary-jet-vac.png` | — |
| SL2S030 | Lightning Rod (Series 2) | Skylander | Air | Series 2 | `3:1801` | — | `SL2S030-lightning-rod-series-2.png` | — |
| SL2S031 | Iridescent Lightning Rod | Skylander | Air | Iridescent | `3:1814` | — | `SL2S031-iridescent-lightning-rod.png` | — |
| SL2S032 | Pop Fizz | Skylander | Magic | — | `108:1000` | — | `SL2S032-pop-fizz.png` | — |
| SL2S033 | Punch Pop Fizz | Skylander | Magic | Punch | `108:1402` | — | `SL2S033-punch-pop-fizz.png` | — |
| SL2S034 | Prism Break (Series 2) | Skylander | Earth | Series 2 | `7:1801` | — | `SL2S034-prism-break-series-2.png` | — |
| SL2S035 | Employee Edition Prism Break | Skylander | Earth | Employee Edition | — | — | `SL2S035-employee-edition-prism-break.png` | — |
| SL2S036 | Shroomboom | Skylander | Life | — | `113:1000` | — | `SL2S036-shroomboom.png` | — |
| SL2S037 | Color-Shift Shroomboom | Skylander | Life | Color-Shift | `113:1017` | — | `SL2S037-color-shift-shroomboom.png` | — |
| SL2S038 | Slam Bam (Series 2) | Skylander | Water | Series 2 | `15:1801` | — | `SL2S038-slam-bam-series-2.png` | — |
| SL2S039 | Legendary Slam Bam | Skylander | Water | Legendary | `15:1C03` | — | `SL2S039-legendary-slam-bam.png` | — |
| SL2S040 | Sonic Boom (Series 2) | Skylander | Air | Series 2 | `1:1801` | — | `SL2S040-sonic-boom-series-2.png` | — |
| SL2S041 | Glow-in-the-Dark Sonic Boom | Skylander | Air | Glow-in-the-Dark | `1:1811` | — | `SL2S041-glow-in-the-dark-sonic-boom.png` | — |
| SL2S042 | Sparkle Sonic Boom | Skylander | Air | Sparkle | `1:1813` | — | `SL2S042-sparkle-sonic-boom.png` | — |
| SL2S043 | Sprocket | Skylander | Tech | — | `111:1000` | — | `SL2S043-sprocket.png` | — |
| SL2S044 | Sparkle Sprocket | Skylander | Tech | Sparkle | `111:1013` | — | `SL2S044-sparkle-sprocket.png` | — |
| SL2S045 | Spyro (Series 2) | Skylander | Magic | Series 2 | `16:1801` | — | `SL2S045-spyro-series-2.png` | — |
| SL2S046 | Stealth Elf (Series 2) | Skylander | Life | Series 2 | `26:1801` | — | `SL2S046-stealth-elf-series-2.png` | — |
| SL2S047 | Legendary Stealth Elf | Skylander | Life | Legendary | `26:1C03` | — | `SL2S047-legendary-stealth-elf.png` | — |
| SL2S048 | Stump Smash (Series 2) | Skylander | Life | Series 2 | `27:1801` | — | `SL2S048-stump-smash-series-2.png` | — |
| SL2S049 | Snow Flocked Stump Smash | Skylander | Life | Snow Flocked | `27:1814` | — | `SL2S049-snow-flocked-stump-smash.png` | — |
| SL2S050 | Terrafin (Series 2) | Skylander | Earth | Series 2 | `5:1801` | — | `SL2S050-terrafin-series-2.png` | — |
| SL2S051 | Trigger Happy (Series 2) | Skylander | Tech | Series 2 | `19:1801` | — | `SL2S051-trigger-happy-series-2.png` | — |
| SL2S052 | Whirlwind (Series 2) | Skylander | Air | Series 2 | `0:1801` | — | `SL2S052-whirlwind-series-2.png` | — |
| SL2S053 | Stone Whirlwind | Skylander | Air | Stone | `0:1812` | — | `SL2S053-stone-whirlwind.png` | — |
| SL2S054 | Polar Whirlwind | Skylander | Air | Polar | `0:1C02` | — | `SL2S054-polar-whirlwind.png` | — |
| SL2S055 | Wrecking Ball (Series 2) | Skylander | Magic | Series 2 | `23:1801` | — | `SL2S055-wrecking-ball-series-2.png` | — |
| SL2S056 | Iridescent Wrecking Ball | Skylander | Magic | Iridescent | `23:1814` | — | `SL2S056-iridescent-wrecking-ball.png` | — |
| SL2S057 | Zap (Series 2) | Skylander | Water | Series 2 | `12:1801` | — | `SL2S057-zap-series-2.png` | — |
| SL2S058 | Zook (Series 2) | Skylander | Life | Series 2 | `25:1801` | — | `SL2S058-zook-series-2.png` | — |
| SL2S059 | Stone Zook | Skylander | Life | Stone | `25:1812` | — | `SL2S059-stone-zook.png` | — |

### Skylanders: Swap Force (111)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL3A001 | Sheep Wreck Island Adventure Pack | Adventure Pack | — | — | — | — | `SL3A001-sheep-wreck-island-adventure-pack.png` | — |
| SL3A002 | Tower of Time Adventure Pack | Adventure Pack | — | — | — | — | `SL3A002-tower-of-time-adventure-pack.png` | — |
| SL3B001 | Arkeyan Crossbow Battle Pack | Battle Pack | — | — | — | — | `SL3B001-arkeyan-crossbow-battle-pack.png` | — |
| SL3B002 | Fiery Forge Battle Pack | Battle Pack | — | — | — | — | `SL3B002-fiery-forge-battle-pack.png` | — |
| SL3I001 | Arkeyan Crossbow | Magic Item | — | — | `3303:2206` | — | `SL3I001-arkeyan-crossbow.png` | — |
| SL3I002 | Battle Hammer | Magic Item | — | — | `3200:2000` | — | `SL3I002-battle-hammer.png` | — |
| SL3I003 | Fiery Forge | Magic Item | — | — | `3302:2206` | — | `SL3I003-fiery-forge.png` | — |
| SL3I004 | Groove Machine | Magic Item | — | — | `3203:2000` | — | `SL3I004-groove-machine.png` | — |
| SL3I005 | Platinum Sheep | Magic Item | — | — | `3202:2000` | — | `SL3I005-platinum-sheep.png` | — |
| SL3I006 | Sheep Wreck Island | Magic Item | — | — | `3300:2000` | — | `SL3I006-sheep-wreck-island.png` | — |
| SL3I007 | Sky Diamond | Magic Item | — | — | `3201:2000` | — | `SL3I007-sky-diamond.png` | — |
| SL3I008 | Tower of Time | Magic Item | — | — | `3301:2000` | — | `SL3I008-tower-of-time.png` | — |
| SL3I009 | UFO Hat | Magic Item | — | — | `3204:2000` | — | `SL3I009-ufo-hat.png` | — |
| SL3K001 | Skylanders: Swap Force Starter Pack: Wii | Starter Pack | — | — | — | Wii | `SL3K001-skylanders-swap-force-starter-pack-wii.png` | — |
| SL3K002 | Skylanders: Swap Force Starter Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL3K002-skylanders-swap-force-starter-pack-wii-u.png` | — |
| SL3K003 | Skylanders: Swap Force Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL3K003-skylanders-swap-force-starter-pack-playstation-3.png` | — |
| SL3K004 | Skylanders: Swap Force Starter Pack: PlayStation 4 | Starter Pack | — | — | — | PlayStation 4 | `SL3K004-skylanders-swap-force-starter-pack-playstation-4.png` | — |
| SL3K005 | Skylanders: Swap Force Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL3K005-skylanders-swap-force-starter-pack-xbox-360.png` | — |
| SL3K006 | Skylanders: Swap Force Starter Pack: Xbox One | Starter Pack | — | — | — | Xbox One | `SL3K006-skylanders-swap-force-starter-pack-xbox-one.png` | — |
| SL3K007 | Skylanders: Swap Force Starter Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL3K007-skylanders-swap-force-starter-pack-nintendo-3ds.png` | — |
| SL3K008 | Skylanders: Swap Force Dark Edition Starter Pack | Starter Pack | — | — | — | — | `SL3K008-skylanders-swap-force-dark-edition-starter-pack.png` | — |
| SL3L001 | LightCore Bumble Blast | LightCore | Life | — | `3006:2206` | — | `SL3L001-lightcore-bumble-blast.png` | — |
| SL3L002 | LightCore Countdown | LightCore | Tech | — | `3010:2206` | — | `SL3L002-lightcore-countdown.png` | — |
| SL3L003 | LightCore Flashwing | LightCore | Earth | — | `103:2206` | — | `SL3L003-lightcore-flashwing.png` | — |
| SL3L004 | LightCore Grim Creeper | LightCore | Undead | — | `3013:2206` | — | `SL3L004-lightcore-grim-creeper.png` | — |
| SL3L005 | Legendary Grim Creeper | LightCore | Undead | Legendary | `3013:2603` | — | `SL3L005-legendary-grim-creeper.png` | — |
| SL3L006 | LightCore Smolderdash | LightCore | Fire | — | `3005:2206` | — | `SL3L006-lightcore-smolderdash.png` | — |
| SL3L007 | LightCore Snowderdash | LightCore | Fire | — | `3005:2219` | — | `SL3L007-lightcore-snowderdash.png` | — |
| SL3L008 | LightCore Star Strike | LightCore | Magic | — | `3009:2206` | — | `SL3L008-lightcore-star-strike.png` | — |
| SL3L009 | Enchanted Star Strike | LightCore | Magic | Enchanted | `3009:2602` | — | `SL3L009-enchanted-star-strike.png` | — |
| SL3L010 | LightCore Warnado | LightCore | Air | — | `2:2206` | — | `SL3L010-lightcore-warnado.png` | — |
| SL3L011 | LightCore Wham-Shell | LightCore | Water | — | `13:2206` | — | `SL3L011-lightcore-wham-shell.png` | — |
| SL3S001 | Bumble Blast | Skylander | Life | — | `3006:2000` | — | `SL3S001-bumble-blast.png` | — |
| SL3S002 | Jolly Bumble Blast | Skylander | Life | Jolly | `3006:2402` | — | `SL3S002-jolly-bumble-blast.png` | — |
| SL3S003 | Thorn Horn Camo | Skylander | Life | Thorn Horn | `24:2805` | — | `SL3S003-thorn-horn-camo.png` | — |
| SL3S004 | Blizzard Chill | Skylander | Water | Blizzard | `106:2805` | — | `SL3S004-blizzard-chill.png` | — |
| SL3S005 | Twin Blade Chop Chop | Skylander | Undead | Twin Blade | `30:2805` | — | `SL3S005-twin-blade-chop-chop.png` | — |
| SL3S006 | Translucent Green Chop Chop | Skylander | Undead | Translucent Green Twin Blade | `30:2816` | — | `SL3S006-translucent-green-chop-chop.png` | — |
| SL3S007 | Countdown | Skylander | Tech | — | `3010:2000` | — | `SL3S007-countdown.png` | — |
| SL3S008 | Kickoff Countdown | Skylander | Tech | Kickoff | `3010:2402` | — | `SL3S008-kickoff-countdown.png` | — |
| SL3S009 | Phantom Cynder | Skylander | Undead | Phantom | `32:2805` | — | `SL3S009-phantom-cynder.png` | — |
| SL3S010 | Dune Bug | Skylander | Magic | — | `3008:2000` | — | `SL3S010-dune-bug.png` | — |
| SL3S011 | Metallic Red Dune Bug | Skylander | Magic | Metallic Red | `3008:2004` | — | `SL3S011-metallic-red-dune-bug.png` | — |
| SL3S012 | Lava Barf Eruptor | Skylander | Fire | Lava Barf | `9:2805` | — | `SL3S012-lava-barf-eruptor.png` | — |
| SL3S013 | Volcanic Eruptor | Skylander | Fire | Volcanic Lava Barf | `9:2C02` | — | `SL3S013-volcanic-eruptor.png` | — |
| SL3S014 | Fryno | Skylander | Fire | — | `3004:2000` | — | `SL3S014-fryno.png` | — |
| SL3S015 | Anchors Away Gill Grunt | Skylander | Water | Anchors Away | `14:2805` | — | `SL3S015-anchors-away-gill-grunt.png` | — |
| SL3S016 | Grim Creeper | Skylander | Undead | — | `3013:2000` | — | `SL3S016-grim-creeper.png` | — |
| SL3S017 | Fire Bone Hot Dog | Skylander | Fire | Fire Bone | `105:2805` | — | `SL3S017-fire-bone-hot-dog.png` | — |
| SL3S018 | Red Flame Frito-Lay Fire Bone Hot Dog | Skylander | Fire | Red Flame Frito-Lay Fire Bone | `105:281A` | — | `SL3S018-red-flame-frito-lay-fire-bone-hot-dog.png` | — |
| SL3S019 | Green Flame Frito-Lay Fire Bone Hot Dog | Skylander | Fire | Green Flame Frito-Lay Fire Bone | `105:281B` | — | `SL3S019-green-flame-frito-lay-fire-bone-hot-dog.png` | — |
| SL3S020 | Purple Flame Frito-Lay Fire Bone Hot Dog | Skylander | Fire | Purple Flame Frito-Lay Fire Bone | `105:281C` | — | `SL3S020-purple-flame-frito-lay-fire-bone-hot-dog.png` | — |
| SL3S021 | Turbo Jet-Vac | Skylander | Air | Turbo | `100:2805` | — | `SL3S021-turbo-jet-vac.png` | — |
| SL3S022 | Super Gulp Pop Fizz | Skylander | Magic | Super Gulp | `108:2805` | — | `SL3S022-super-gulp-pop-fizz.png` | — |
| SL3S023 | Pop Thorn | Skylander | Air | — | `3001:2000` | — | `SL3S023-pop-thorn.png` | — |
| SL3S024 | Hyper Beam Prism Break | Skylander | Earth | Hyper Beam | `7:2805` | — | `SL3S024-hyper-beam-prism-break.png` | — |
| SL3S025 | Punk Shock | Skylander | Water | — | `3015:2000` | — | `SL3S025-punk-shock.png` | — |
| SL3S026 | Rip Tide | Skylander | Water | — | `3014:2000` | — | `SL3S026-rip-tide.png` | — |
| SL3S027 | Translucent Green Rip Tide | Skylander | Water | Translucent Green | `3014:2016` | — | `SL3S027-translucent-green-rip-tide.png` | — |
| SL3S028 | Roller Brawl | Skylander | Undead | — | `3012:2000` | — | `SL3S028-roller-brawl.png` | — |
| SL3S029 | Scorp | Skylander | Earth | — | `3003:2000` | — | `SL3S029-scorp.png` | — |
| SL3S030 | Translucent Green Scorp | Skylander | Earth | Translucent Green | `3003:2016` | — | `SL3S030-translucent-green-scorp.png` | — |
| SL3S031 | Scratch | Skylander | Air | — | `3000:2000` | — | `SL3S031-scratch.png` | — |
| SL3S032 | Slobber Tooth | Skylander | Earth | — | `3002:2000` | — | `SL3S032-slobber-tooth.png` | — |
| SL3S033 | Dark Slobber Tooth | Skylander | Earth | Dark | `3002:2402` | — | `SL3S033-dark-slobber-tooth.png` | — |
| SL3S034 | Smolderdash | Skylander | Fire | — | `3005:2000` | — | `SL3S034-smolderdash.png` | — |
| SL3S035 | Heavy Duty Sprocket | Skylander | Tech | Heavy Duty | `111:2805` | — | `SL3S035-heavy-duty-sprocket.png` | — |
| SL3S036 | Heavy Metal Sprocket | Skylander | Tech | Heavy Metal Heavy Duty | `111:2819` | — | `SL3S036-heavy-metal-sprocket.png` | — |
| SL3S037 | Mega Ram Spyro | Skylander | Magic | Mega Ram | `16:2805` | — | `SL3S037-mega-ram-spyro.png` | — |
| SL3S038 | Dark Mega Ram Spyro | Skylander | Magic | Dark Mega Ram | `16:2C02` | — | `SL3S038-dark-mega-ram-spyro.png` | — |
| SL3S039 | Star Strike | Skylander | Magic | — | `3009:2000` | — | `SL3S039-star-strike.png` | — |
| SL3S040 | Ninja Stealth Elf | Skylander | Life | Ninja | `26:2805` | — | `SL3S040-ninja-stealth-elf.png` | — |
| SL3S041 | Dark Stealth Elf | Skylander | Life | Dark Ninja | `26:2C02` | — | `SL3S041-dark-stealth-elf.png` | — |
| SL3S042 | Knockout Terrafin | Skylander | Earth | Knockout | `5:2805` | — | `SL3S042-knockout-terrafin.png` | — |
| SL3S043 | Big Bang Trigger Happy | Skylander | Tech | Big Bang | `19:2805` | — | `SL3S043-big-bang-trigger-happy.png` | — |
| SL3S044 | Springtime Trigger Happy | Skylander | Tech | Springtime | `19:2C02` | — | `SL3S044-springtime-trigger-happy.png` | — |
| SL3S045 | Horn Blast Whirlwind | Skylander | Air | Horn Blast | `0:2805` | — | `SL3S045-horn-blast-whirlwind.png` | — |
| SL3S046 | Wind-Up | Skylander | Tech | — | `3011:2000` | — | `SL3S046-wind-up.png` | — |
| SL3S047 | Gear Head Vicarious Visions Wind-Up | Skylander | Tech | Gear Head Vicarious Visions | `3011:2404` | — | `SL3S047-gear-head-vicarious-visions-wind-up.png` | — |
| SL3S048 | Zoo Lou | Skylander | Life | — | `3007:2000` | — | `SL3S048-zoo-lou.png` | — |
| SL3S049 | Legendary Zoo Lou | Skylander | Life | Legendary | `3007:2403` | — | `SL3S049-legendary-zoo-lou.png` | — |
| SL3W001 | Blast Zone | Swapper | Fire | — | `2004:2000 / 1004:2000` | — | `SL3W001-blast-zone.png` | — |
| SL3W002 | Dark Blast Zone | Swapper | Fire | Dark | `2004:2402 / 1004:2402` | — | `SL3W002-dark-blast-zone.png` | — |
| SL3W003 | Boom Jet | Swapper | Air | — | `2000:2000 / 1000:2000` | — | `SL3W003-boom-jet.png` | — |
| SL3W004 | Doom Stone | Swapper | Earth | — | `2003:2000 / 1003:2000` | — | `SL3W004-doom-stone.png` | — |
| SL3W005 | Gold/Copper Doom Stone | Swapper | Earth | Gold/Copper | `2003:2016 / 1003:2016` | — | `SL3W005-gold-copper-doom-stone.png` | — |
| SL3W006 | Fire Kraken | Swapper | Fire | — | `2005:2000 / 1005:2000` | — | `SL3W006-fire-kraken.png` | — |
| SL3W007 | Chrome Gold Fire Kraken | Swapper | Fire | Chrome Gold | `2005:2004 / 1005:2004` | — | `SL3W007-chrome-gold-fire-kraken.png` | — |
| SL3W008 | Jade Fire Kraken | Swapper | Fire | Jade | `2005:2402 / 1005:2402` | — | `SL3W008-jade-fire-kraken.png` | — |
| SL3W009 | Free Ranger | Swapper | Air | — | `2001:2000 / 1001:2000` | — | `SL3W009-free-ranger.png` | — |
| SL3W010 | Legendary Free Ranger | Swapper | Air | Legendary | `2001:2403 / 1001:2403` | — | `SL3W010-legendary-free-ranger.png` | — |
| SL3W011 | Freeze Blade | Swapper | Water | — | `2014:2000 / 1014:2000` | — | `SL3W011-freeze-blade.png` | — |
| SL3W012 | Nitro Freeze Blade | Swapper | Water | Nitro | `2014:2402 / 1014:2402` | — | `SL3W012-nitro-freeze-blade.png` | — |
| SL3W013 | Grilla Drilla | Swapper | Life | — | `2007:2000 / 1007:2000` | — | `SL3W013-grilla-drilla.png` | — |
| SL3W014 | Hoot Loop | Swapper | Magic | — | `2008:2000 / 1008:2000` | — | `SL3W014-hoot-loop.png` | — |
| SL3W015 | Enchanted Hoot Loop | Swapper | Magic | Enchanted | `2008:2402 / 1008:2402` | — | `SL3W015-enchanted-hoot-loop.png` | — |
| SL3W016 | Magna Charge | Swapper | Tech | — | `2010:2000 / 1010:2000` | — | `SL3W016-magna-charge.png` | — |
| SL3W017 | Nitro Magna Charge | Swapper | Tech | Nitro | `2010:2402 / 1010:2402` | — | `SL3W017-nitro-magna-charge.png` | — |
| SL3W018 | Night Shift | Swapper | Undead | — | `2012:2000 / 1012:2000` | — | `SL3W018-night-shift.png` | — |
| SL3W019 | Legendary Night Shift | Swapper | Undead | Legendary | `2012:2403 / 1012:2403` | — | `SL3W019-legendary-night-shift.png` | — |
| SL3W020 | Rattle Shake | Swapper | Undead | — | `2013:2000 / 1013:2000` | — | `SL3W020-rattle-shake.png` | — |
| SL3W021 | Quickdraw Rattle Shake | Swapper | Undead | Quickdraw | `2013:2402 / 1013:2402` | — | `SL3W021-quickdraw-rattle-shake.png` | — |
| SL3W022 | Rubble Rouser | Swapper | Earth | — | `2002:2000 / 1002:2000` | — | `SL3W022-rubble-rouser.png` | — |
| SL3W023 | Spy Rise | Swapper | Tech | — | `2011:2000 / 1011:2000` | — | `SL3W023-spy-rise.png` | — |
| SL3W024 | Stink Bomb | Swapper | Life | — | `2006:2000 / 1006:2000` | — | `SL3W024-stink-bomb.png` | — |
| SL3W025 | Silver/Gold Stink Bomb | Swapper | Life | Silver/Gold | `2006:2016 / 1006:2016` | — | `SL3W025-silver-gold-stink-bomb.png` | — |
| SL3W026 | Trap Shadow | Swapper | Magic | — | `2009:2000 / 1009:2000` | — | `SL3W026-trap-shadow.png` | — |
| SL3W027 | Copper/Silver Trap Shadow | Swapper | Magic | Copper/Silver | `2009:2016 / 1009:2016` | — | `SL3W027-copper-silver-trap-shadow.png` | — |
| SL3W028 | Wash Buckler | Swapper | Water | — | `2015:2000 / 1015:2000` | — | `SL3W028-wash-buckler.png` | — |
| SL3W029 | Color-Shift Wash Buckler | Swapper | Water | Color-Shift | `2015:2018 / 1015:2018` | — | `SL3W029-color-shift-wash-buckler.png` | — |
| SL3W030 | Dark Wash Buckler | Swapper | Water | Dark | `2015:2402 / 1015:2402` | — | `SL3W030-dark-wash-buckler.png` | — |

### Skylanders: Trap Team (166)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL4A001 | Legendary Nightmare Express Adventure Pack | Adventure Pack | — | — | — | — | `SL4A001-legendary-nightmare-express-adventure-pack.png` | — |
| SL4A002 | Midnight Museum Expansion Pack | Adventure Pack | — | — | — | — | `SL4A002-midnight-museum-expansion-pack.png` | — |
| SL4A003 | Mirror of Mystery Adventure Pack | Adventure Pack | — | — | — | — | `SL4A003-mirror-of-mystery-adventure-pack.png` | — |
| SL4A004 | Nightmare Express Adventure Pack | Adventure Pack | — | — | — | — | `SL4A004-nightmare-express-adventure-pack.png` | — |
| SL4A005 | Sunscraper Spire Expansion Pack | Adventure Pack | — | — | — | — | `SL4A005-sunscraper-spire-expansion-pack.png` | — |
| SL4I001 | Hand of Fate | Magic Item | — | — | `230:3000` | — | `SL4I001-hand-of-fate.png` | — |
| SL4I002 | Legendary Hand of Fate | Magic Item | — | Legendary | `230:3403` | — | `SL4I002-legendary-hand-of-fate.png` | — |
| SL4I003 | Midnight Museum | Magic Item | — | — | `308:3206` | — | `SL4I003-midnight-museum.png` | — |
| SL4I004 | Mirror of Mystery | Magic Item | — | — | `305:3000` | — | `SL4I004-mirror-of-mystery.png` | — |
| SL4I005 | Nightmare Express | Magic Item | — | — | `306:3000` | — | `SL4I005-nightmare-express.png` | — |
| SL4I006 | Piggy Bank | Magic Item | — | — | `231:3000` | — | `SL4I006-piggy-bank.png` | — |
| SL4I007 | Rocket Ram | Magic Item | — | — | `232:3000` | — | `SL4I007-rocket-ram.png` | — |
| SL4I008 | Sunscraper Spire | Magic Item | — | — | `307:3206` | — | `SL4I008-sunscraper-spire.png` | — |
| SL4I009 | Tiki Speaky | Magic Item | — | — | `233:3000` | — | `SL4I009-tiki-speaky.png` | — |
| SL4K001 | Skylanders: Trap Team Starter Pack: Wii | Starter Pack | — | — | — | Wii | `SL4K001-skylanders-trap-team-starter-pack-wii.png` | — |
| SL4K002 | Skylanders: Trap Team Starter Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL4K002-skylanders-trap-team-starter-pack-wii-u.png` | — |
| SL4K003 | Skylanders: Trap Team Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL4K003-skylanders-trap-team-starter-pack-playstation-3.png` | — |
| SL4K004 | Skylanders: Trap Team Starter Pack: PlayStation 4 | Starter Pack | — | — | — | PlayStation 4 | `SL4K004-skylanders-trap-team-starter-pack-playstation-4.png` | — |
| SL4K005 | Skylanders: Trap Team Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL4K005-skylanders-trap-team-starter-pack-xbox-360.png` | — |
| SL4K006 | Skylanders: Trap Team Starter Pack: Xbox One | Starter Pack | — | — | — | Xbox One | `SL4K006-skylanders-trap-team-starter-pack-xbox-one.png` | — |
| SL4K007 | Skylanders: Trap Team Starter Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL4K007-skylanders-trap-team-starter-pack-nintendo-3ds.png` | — |
| SL4K008 | Skylanders: Trap Team Starter Pack: iOS | Starter Pack | — | — | — | iOS | `SL4K008-skylanders-trap-team-starter-pack-ios.png` | — |
| SL4K009 | Skylanders: Trap Team Dark Edition Starter Pack | Starter Pack | — | — | — | — | `SL4K009-skylanders-trap-team-dark-edition-starter-pack.png` | — |
| SL4M001 | Blastermind | Trap Master | Magic | — | `466:3000` | — | `SL4M001-blastermind.png` | — |
| SL4M002 | Bushwhack | Trap Master | Life | — | `474:3000` | — | `SL4M002-bushwhack.png` | — |
| SL4M003 | Legendary Bushwhack | Trap Master | Life | Legendary | `474:3403` | — | `SL4M003-legendary-bushwhack.png` | — |
| SL4M004 | Enigma | Trap Master | Magic | — | `467:3000` | — | `SL4M004-enigma.png` | — |
| SL4M005 | Gearshift | Trap Master | Tech | — | `471:3000` | — | `SL4M005-gearshift.png` | — |
| SL4M006 | Gusto | Trap Master | Air | — | `450:3000` | — | `SL4M006-gusto.png` | — |
| SL4M007 | Head Rush | Trap Master | Earth | — | `455:3000` | — | `SL4M007-head-rush.png` | — |
| SL4M008 | Nitro Head Rush | Trap Master | Earth | Nitro | `455:3402` | — | `SL4M008-nitro-head-rush.png` | — |
| SL4M009 | Jawbreaker | Trap Master | Tech | — | `470:3000` | — | `SL4M009-jawbreaker.png` | — |
| SL4M010 | Legendary Jawbreaker | Trap Master | Tech | Legendary | `470:3403` | — | `SL4M010-legendary-jawbreaker.png` | — |
| SL4M011 | Ka-Boom | Trap Master | Fire | — | `459:3000` | — | `SL4M011-ka-boom.png` | — |
| SL4M012 | Knight Light | Trap Master | Light | — | `482:3000` | — | `SL4M012-knight-light.png` | — |
| SL4M013 | Knight Mare | Trap Master | Dark | — | `484:3000` | — | `SL4M013-knight-mare.png` | — |
| SL4M014 | Krypt King | Trap Master | Undead | — | `478:3000` | — | `SL4M014-krypt-king.png` | — |
| SL4M015 | Nitro Krypt King | Trap Master | Undead | Nitro | `478:3402` | — | `SL4M015-nitro-krypt-king.png` | — |
| SL4M016 | Lob-Star | Trap Master | Water | — | `463:3000` | — | `SL4M016-lob-star.png` | — |
| SL4M017 | Winterfest Lob-Star | Trap Master | Water | Winterfest | `463:3402` | — | `SL4M017-winterfest-lob-star.png` | — |
| SL4M018 | Short Cut | Trap Master | Undead | — | `479:3000` | — | `SL4M018-short-cut.png` | — |
| SL4M019 | Crystal Short Cut | Trap Master | Undead | Crystal | `479:301D` | — | `SL4M019-crystal-short-cut.png` | — |
| SL4M020 | Snap Shot | Trap Master | Water | — | `462:3000` | — | `SL4M020-snap-shot.png` | — |
| SL4M021 | Dark Snap Shot | Trap Master | Water | Dark | `462:3402` | — | `SL4M021-dark-snap-shot.png` | — |
| SL4M022 | Thunderbolt | Trap Master | Air | — | `451:3000` | — | `SL4M022-thunderbolt.png` | — |
| SL4M023 | Crystal Thunderbolt | Trap Master | Air | Crystal | `451:301D` | — | `SL4M023-crystal-thunderbolt.png` | — |
| SL4M024 | Tuff Luck | Trap Master | Life | — | `475:3000` | — | `SL4M024-tuff-luck.png` | — |
| SL4M025 | Crystal Tuff Luck | Trap Master | Life | Crystal | `475:301D` | — | `SL4M025-crystal-tuff-luck.png` | — |
| SL4M026 | Wallop | Trap Master | Earth | — | `454:3000` | — | `SL4M026-wallop.png` | — |
| SL4M027 | Wildfire | Trap Master | Fire | — | `458:3000` | — | `SL4M027-wildfire.png` | — |
| SL4M028 | Dark Wildfire | Trap Master | Fire | Dark | `458:3402` | — | `SL4M028-dark-wildfire.png` | — |
| SL4N001 | Barkley | Mini | Life | — | `540:3000` | — | `SL4N001-barkley.png` | — |
| SL4N002 | Gnarly Barkley | Mini | Life | Gnarly | `540:3402` | — | `SL4N002-gnarly-barkley.png` | — |
| SL4N003 | Bop | Mini | Earth | — | `502:3000` | — | `SL4N003-bop.png` | — |
| SL4N004 | Breeze | Mini | Air | — | `506:3000` | — | `SL4N004-breeze.png` | — |
| SL4N005 | Drobit | Mini | Tech | — | `510:3000` | — | `SL4N005-drobit.png` | — |
| SL4N006 | Eye-Small | Mini | Undead | — | `543:3000` | — | `SL4N006-eye-small.png` | — |
| SL4N007 | Gill Runt | Mini | Water | — | `514:3000` | — | `SL4N007-gill-runt.png` | — |
| SL4N008 | Hijinx | Mini | Undead | — | `504:3000` | — | `SL4N008-hijinx.png` | — |
| SL4N009 | Mini-Jini | Mini | Magic | — | `542:3000` | — | `SL4N009-mini-jini.png` | — |
| SL4N010 | Pet-Vac | Mini | Air | — | `508:3000` | — | `SL4N010-pet-vac.png` | — |
| SL4N011 | Power Punch Pet-Vac | Mini | Air | Power Punch | `508:3402` | — | `SL4N011-power-punch-pet-vac.png` | — |
| SL4N012 | Small Fry | Mini | Fire | — | `509:3000` | — | `SL4N012-small-fry.png` | — |
| SL4N013 | Spry | Mini | Magic | — | `503:3000` | — | `SL4N013-spry.png` | — |
| SL4N014 | Terrabite | Mini | Earth | — | `505:3000` | — | `SL4N014-terrabite.png` | — |
| SL4N015 | Thumpling | Mini | Water | — | `541:3000` | — | `SL4N015-thumpling.png` | — |
| SL4N016 | Trigger Snappy | Mini | Tech | — | `519:3000` | — | `SL4N016-trigger-snappy.png` | — |
| SL4N017 | Weeruptor | Mini | Fire | — | `507:3000` | — | `SL4N017-weeruptor.png` | — |
| SL4N018 | Eggsellent Weeruptor | Mini | Fire | Eggsellent | `507:3402` | — | `SL4N018-eggsellent-weeruptor.png` | — |
| SL4N019 | Whisper Elf | Mini | Life | — | `526:3000` | — | `SL4N019-whisper-elf.png` | — |
| SL4S001 | Bat Spin | Skylander | Undead | — | `480:3000` | — | `SL4S001-bat-spin.png` | — |
| SL4S002 | Blackout | Skylander | Dark | — | `485:3000` | — | `SL4S002-blackout.png` | — |
| SL4S003 | Blades | Skylander | Air | — | `453:3000` | — | `SL4S003-blades.png` | — |
| SL4S004 | Legendary Blades | Skylander | Air | Legendary | `453:3403` | — | `SL4S004-legendary-blades.png` | — |
| SL4S005 | Eon's Elite Chop Chop | Skylander | Undead | Eon's Elite | `30:3810` | — | `SL4S005-eon-s-elite-chop-chop.png` | — |
| SL4S006 | Chopper | Skylander | Tech | — | `472:3000` | — | `SL4S006-chopper.png` | — |
| SL4S007 | Cobra Cadabra | Skylander | Magic | — | `469:3000` | — | `SL4S007-cobra-cadabra.png` | — |
| SL4S008 | King Cobra Cadabra | Skylander | Magic | King | `469:3402` | — | `SL4S008-king-cobra-cadabra.png` | — |
| SL4S009 | Déjà Vu | Skylander | Magic | — | `468:3000` | — | `SL4S009-d-j-vu.png` | — |
| SL4S010 | Legendary Déjà Vu | Skylander | Magic | Legendary | `468:3403` | — | `SL4S010-legendary-d-j-vu.png` | — |
| SL4S011 | Echo | Skylander | Water | — | `465:3000` | — | `SL4S011-echo.png` | — |
| SL4S012 | Eon's Elite Eruptor | Skylander | Fire | Eon's Elite | `9:3810` | — | `SL4S012-eon-s-elite-eruptor.png` | — |
| SL4S013 | Fist Bump | Skylander | Earth | — | `456:3000` | — | `SL4S013-fist-bump.png` | — |
| SL4S014 | Fling Kong | Skylander | Air | — | `452:3000` | — | `SL4S014-fling-kong.png` | — |
| SL4S015 | Flip Wreck | Skylander | Water | — | `464:3000` | — | `SL4S015-flip-wreck.png` | — |
| SL4S016 | Food Fight | Skylander | Life | — | `476:3000` | — | `SL4S016-food-fight.png` | — |
| SL4S017 | Dark Food Fight | Skylander | Life | Dark | `476:3402` | — | `SL4S017-dark-food-fight.png` | — |
| SL4S018 | Hog Wild Fryno | Skylander | Fire | Hog Wild | `3004:3801` | — | `SL4S018-hog-wild-fryno.png` | — |
| SL4S019 | Funny Bone | Skylander | Undead | — | `481:3000` | — | `SL4S019-funny-bone.png` | — |
| SL4S020 | Tidal Wave Gill Grunt | Skylander | Water | Tidal Wave | `14:3809` | — | `SL4S020-tidal-wave-gill-grunt.png` | — |
| SL4S021 | Eon's Elite Gill Grunt | Skylander | Water | Eon's Elite | `14:3810` | — | `SL4S021-eon-s-elite-gill-grunt.png` | — |
| SL4S022 | High Five | Skylander | Life | — | `477:3000` | — | `SL4S022-high-five.png` | — |
| SL4S023 | Full Blast Jet-Vac | Skylander | Air | Full Blast | `100:3805` | — | `SL4S023-full-blast-jet-vac.png` | — |
| SL4S024 | Fizzy Frenzy Pop Fizz | Skylander | Magic | Fizzy Frenzy | `108:3805` | — | `SL4S024-fizzy-frenzy-pop-fizz.png` | — |
| SL4S025 | Love Potion Pop Fizz | Skylander | Magic | Love Potion Fizzy Frenzy | `108:3C02` | — | `SL4S025-love-potion-pop-fizz.png` | — |
| SL4S026 | Rocky Roll | Skylander | Earth | — | `457:3000` | — | `SL4S026-rocky-roll.png` | — |
| SL4S027 | Sure Shot Shroomboom | Skylander | Life | Sure Shot | `113:3801` | — | `SL4S027-sure-shot-shroomboom.png` | — |
| SL4S028 | Spotlight | Skylander | Light | — | `483:3000` | — | `SL4S028-spotlight.png` | — |
| SL4S029 | Eon's Elite Spyro | Skylander | Magic | Eon's Elite | `16:3810` | — | `SL4S029-eon-s-elite-spyro.png` | — |
| SL4S030 | Eon's Elite Stealth Elf | Skylander | Life | Eon's Elite | `26:3810` | — | `SL4S030-eon-s-elite-stealth-elf.png` | — |
| SL4S031 | Eon's Elite Terrafin | Skylander | Earth | Eon's Elite | `5:3810` | — | `SL4S031-eon-s-elite-terrafin.png` | — |
| SL4S032 | Torch | Skylander | Fire | — | `461:3000` | — | `SL4S032-torch.png` | — |
| SL4S033 | Trail Blazer | Skylander | Fire | — | `460:3000` | — | `SL4S033-trail-blazer.png` | — |
| SL4S034 | Tread Head | Skylander | Tech | — | `473:3000` | — | `SL4S034-tread-head.png` | — |
| SL4S035 | Eon's Elite Trigger Happy | Skylander | Tech | Eon's Elite | `19:3810` | — | `SL4S035-eon-s-elite-trigger-happy.png` | — |
| SL4S036 | Eon's Elite Whirlwind | Skylander | Air | Eon's Elite | `0:3810` | — | `SL4S036-eon-s-elite-whirlwind.png` | — |
| SL4T001 | Tempest Timer (Air Hourglass) | Trap | Air | — | `212:300E` | — | `SL4T001-tempest-timer-air-hourglass.png` | — |
| SL4T002 | Drafty Decanter (Air Jughead) | Trap | Air | — | `212:3006` | — | `SL4T002-drafty-decanter-air-jughead.png` | — |
| SL4T003 | Storm Warning (Air Screamer) | Trap | Air | — | `212:3011` | — | `SL4T003-storm-warning-air-screamer.png` | — |
| SL4T004 | Cloudy Cobra (Air Snake) | Trap | Air | — | `212:3010` | — | `SL4T004-cloudy-cobra-air-snake.png` | — |
| SL4T005 | Cyclone Sabre (Air Sword) | Trap | Air | — | `212:3018` | — | `SL4T005-cyclone-sabre-air-sword.png` | — |
| SL4T006 | Breezy Bird (Air Toucan) | Trap | Air | — | `212:3003` | — | `SL4T006-breezy-bird-air-toucan.png` | — |
| SL4T007 | Ghastly Grimace (Dark Handstand) | Trap | Dark | — | `218:301A` | — | `SL4T007-ghastly-grimace-dark-handstand.png` | — |
| SL4T008 | Shadow Spider (Dark Spider) | Trap | Dark | — | `218:3014` | — | `SL4T008-shadow-spider-dark-spider.png` | — |
| SL4T009 | Dark Dagger (Dark Sword) | Trap | Dark | — | `218:3018` | — | `SL4T009-dark-dagger-dark-sword.png` | — |
| SL4T010 | Slag Hammer (Earth Hammer) | Trap | Earth | — | `216:300A` | — | `SL4T010-slag-hammer-earth-hammer.png` | — |
| SL4T011 | Rubble Trouble (Earth Handstand) | Trap | Earth | — | `216:301A` | — | `SL4T011-rubble-trouble-earth-handstand.png` | — |
| SL4T012 | Easter Rubble Trouble (Earth Handstand) | Trap | Earth | Easter | — | — | `SL4T012-easter-rubble-trouble-earth-handstand.png` | — |
| SL4T013 | Dust of Time (Earth Hourglass) | Trap | Earth | — | `216:300E` | — | `SL4T013-dust-of-time-earth-hourglass.png` | — |
| SL4T014 | Banded Boulder (Earth Orb) | Trap | Earth | — | `216:3004` | — | `SL4T014-banded-boulder-earth-orb.png` | — |
| SL4T015 | Spinning Sandstorm (Earth Totem) | Trap | Earth | — | `216:3012` | — | `SL4T015-spinning-sandstorm-earth-totem.png` | — |
| SL4T016 | Rock Hawk (Earth Toucan) | Trap | Earth | — | `216:3003` | — | `SL4T016-rock-hawk-earth-toucan.png` | — |
| SL4T017 | Spark Spear (Fire Captain's Hat) | Trap | Fire | — | `215:3017` | — | `SL4T017-spark-spear-fire-captain-s-hat.png` | — |
| SL4T018 | Fire Flower (Fire Scepter) | Trap | Fire | — | `215:3009` | — | `SL4T018-fire-flower-fire-scepter.png` | — |
| SL4T019 | Scorching Stopper (Fire Screamer) | Trap | Fire | — | `215:3011` | — | `SL4T019-scorching-stopper-fire-screamer.png` | — |
| SL4T020 | Eternal Flame (Fire Torch) | Trap | Fire | — | `215:3005` | — | `SL4T020-eternal-flame-fire-torch.png` | — |
| SL4T021 | Searing Spinner (Fire Totem) | Trap | Fire | — | `215:3012` | — | `SL4T021-searing-spinner-fire-totem.png` | — |
| SL4T022 | Blazing Belch (Fire Yawn) | Trap | Fire | — | `215:301B` | — | `SL4T022-blazing-belch-fire-yawn.png` | — |
| SL4T023 | The Kaos Trap | Trap | Kaos | — | `220:301E` | — | `SL4T023-the-kaos-trap.png` | — |
| SL4T024 | Ultimate Kaos Trap | Trap | Kaos | Ultimate | `220:351F` | — | `SL4T024-ultimate-kaos-trap.png` | — |
| SL4T025 | Weed Whacker (Life Hammer) | Trap | Life | — | `217:300A` | — | `SL4T025-weed-whacker-life-hammer.png` | — |
| SL4T026 | Seed Serpent (Life Snake) | Trap | Life | — | `217:3010` | — | `SL4T026-seed-serpent-life-snake.png` | — |
| SL4T027 | Jade Blade (Life Sword) | Trap | Life | — | `217:3018` | — | `SL4T027-jade-blade-life-sword.png` | — |
| SL4T028 | Emerald Energy (Life Torch) | Trap | Life | — | `217:3005` | — | `SL4T028-emerald-energy-life-torch.png` | — |
| SL4T029 | Oak Eagle (Life Toucan) | Trap | Life | — | `217:3001` | — | `SL4T029-oak-eagle-life-toucan.png` | — |
| SL4T030 | Shrub Shrieker (Life Yawn) | Trap | Life | — | `217:301B` | — | `SL4T030-shrub-shrieker-life-yawn.png` | — |
| SL4T031 | Heavenly Hawk (Light Owl) | Trap | Light | — | `219:300F` | — | `SL4T031-heavenly-hawk-light-owl.png` | — |
| SL4T032 | Shining Ship (Light Rocket) | Trap | Light | — | `219:3015` | — | `SL4T032-shining-ship-light-rocket.png` | — |
| SL4T033 | Beam Scream (Light Yawn) | Trap | Light | — | `219:301B` | — | `SL4T033-beam-scream-light-yawn.png` | — |
| SL4T034 | Axe of Illusion (Magic Axe) | Trap | Magic | — | `210:300B` | — | `SL4T034-axe-of-illusion-magic-axe.png` | — |
| SL4T035 | Arcane Hourglass (Magic Hourglass) | Trap | Magic | — | `210:300E` | — | `SL4T035-arcane-hourglass-magic-hourglass.png` | — |
| SL4T036 | Biter's Bane (Magic Log Holder) | Trap | Magic | — | `210:3002` | — | `SL4T036-biter-s-bane-magic-log-holder.png` | — |
| SL4T037 | Rune Rocket (Magic Rocket) | Trap | Magic | — | `210:3015` | — | `SL4T037-rune-rocket-magic-rocket.png` | — |
| SL4T038 | Sorcerous Skull (Magic Skull) | Trap | Magic | — | `210:3008` | — | `SL4T038-sorcerous-skull-magic-skull.png` | — |
| SL4T039 | Spell Slapper (Magic Totem) | Trap | Magic | — | `210:3012` | — | `SL4T039-spell-slapper-magic-totem.png` | — |
| SL4T040 | Automatic Angel (Tech Angel) | Trap | Tech | — | `214:3007` | — | `SL4T040-automatic-angel-tech-angel.png` | — |
| SL4T041 | Makers Mana (Tech Flying Helmet) | Trap | Tech | — | `214:3016` | — | `SL4T041-makers-mana-tech-flying-helmet.png` | — |
| SL4T042 | Grabbing Gadget (Tech Hand) | Trap | Tech | — | `214:300C` | — | `SL4T042-grabbing-gadget-tech-hand.png` | — |
| SL4T043 | Topsy Techy (Tech Handstand) | Trap | Tech | — | `214:301A` | — | `SL4T043-topsy-techy-tech-handstand.png` | — |
| SL4T044 | Factory Flower (Tech Scepter) | Trap | Tech | — | `214:3009` | — | `SL4T044-factory-flower-tech-scepter.png` | — |
| SL4T045 | Tech Totem (Tech Tiki) | Trap | Tech | — | `214:3001` | — | `SL4T045-tech-totem-tech-tiki.png` | — |
| SL4T046 | Haunted Hatchet (Undead Axe) | Trap | Undead | — | `213:300B` | — | `SL4T046-haunted-hatchet-undead-axe.png` | — |
| SL4T047 | Dream Piercer (Undead Captain's Hat) | Trap | Undead | — | `213:3017` | — | `SL4T047-dream-piercer-undead-captain-s-hat.png` | — |
| SL4T048 | Grim Gripper (Undead Hand) | Trap | Undead | — | `213:300C` | — | `SL4T048-grim-gripper-undead-hand.png` | — |
| SL4T049 | Spirit Sphere (Undead Orb) | Trap | Undead | — | `213:3004` | — | `SL4T049-spirit-sphere-undead-orb.png` | — |
| SL4T050 | Legendary Spirit Sphere (Undead Orb) | Trap | Undead | Legendary | `213:3404` | — | `SL4T050-legendary-spirit-sphere-undead-orb.png` | — |
| SL4T051 | Spectral Skull (Undead Skull) | Trap | Undead | — | `213:3008` | — | `SL4T051-spectral-skull-undead-skull.png` | — |
| SL4T052 | Legendary Spectral Skull (Undead Skull) | Trap | Undead | Legendary | `213:3408` | — | `SL4T052-legendary-spectral-skull-undead-skull.png` | — |
| SL4T053 | Spooky Snake (Undead Snake) | Trap | Undead | — | `213:3010` | — | `SL4T053-spooky-snake-undead-snake.png` | — |
| SL4T054 | Soaking Staff (Water Angel) | Trap | Water | — | `211:3007` | — | `SL4T054-soaking-staff-water-angel.png` | — |
| SL4T055 | Aqua Axe (Water Axe) | Trap | Water | — | `211:300B` | — | `SL4T055-aqua-axe-water-axe.png` | — |
| SL4T056 | Frost Helm (Water Flying Helmet) | Trap | Water | — | `211:3016` | — | `SL4T056-frost-helm-water-flying-helmet.png` | — |
| SL4T057 | Flood Flask (Water Jughead) | Trap | Water | — | `211:3006` | — | `SL4T057-flood-flask-water-jughead.png` | — |
| SL4T058 | Legendary Flood Flask (Water Jughead) | Trap | Water | Legendary | `211:3406` | — | `SL4T058-legendary-flood-flask-water-jughead.png` | — |
| SL4T059 | Wet Walter (Water Log Holder) | Trap | Water | — | `211:3002` | — | `SL4T059-wet-walter-water-log-holder.png` | — |
| SL4T060 | Tidal Tiki (Water Tiki) | Trap | Water | — | `211:3001` | — | `SL4T060-tidal-tiki-water-tiki.png` | — |

### Skylanders: SuperChargers (95)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL5C001 | Astroblast | SuperCharger | Tech | — | `3426:4100` | — | `SL5C001-astroblast.png` | — |
| SL5C002 | Legendary Astroblast | SuperCharger | Light | Legendary | `3426:4503` | — | `SL5C002-legendary-astroblast.png` | — |
| SL5C003 | Hammer Slam Bowser | SuperCharger | Fire | Hammer Slam | `3424:4100` | — | `SL5C003-hammer-slam-bowser.png` | — |
| SL5C004 | Dark Hammer Slam Bowser | SuperCharger | Fire | Dark Hammer Slam | `3424:4502` | — | `SL5C004-dark-hammer-slam-bowser.png` | — |
| SL5C005 | Dive-Clops | SuperCharger | Water | — | `3425:4100` | — | `SL5C005-dive-clops.png` | — |
| SL5C006 | Missile-Tow Dive-Clops | SuperCharger | Water | Missile-Tow | `3425:450E` | — | `SL5C006-missile-tow-dive-clops.png` | — |
| SL5C007 | Turbo Charge Donkey Kong | SuperCharger | Life | Turbo Charge | `3423:4100` | — | `SL5C007-turbo-charge-donkey-kong.png` | — |
| SL5C008 | Dark Turbo Charge Donkey Kong | SuperCharger | Life | Dark Turbo Charge | `3423:4502` | — | `SL5C008-dark-turbo-charge-donkey-kong.png` | — |
| SL5C009 | Lava Lance Eruptor | SuperCharger | Fire | Lava Lance | `3421:4100` | — | `SL5C009-lava-lance-eruptor.png` | — |
| SL5C010 | Patina Lava Lance Eruptor | SuperCharger | Fire | Patina Lava Lance | `3421:411E` | — | `SL5C010-patina-lava-lance-eruptor.png` | — |
| SL5C011 | Fiesta | SuperCharger | Undead | — | `3400:4100` | — | `SL5C011-fiesta.png` | — |
| SL5C012 | Frightful Fiesta | SuperCharger | Undead | Frightful | `3400:4515` | — | `SL5C012-frightful-fiesta.png` | — |
| SL5C013 | Deep Dive Gill Grunt | SuperCharger | Water | Deep Dive | `3422:4100` | — | `SL5C013-deep-dive-gill-grunt.png` | — |
| SL5C014 | High Volt | SuperCharger | Tech | — | `3401:4100` | — | `SL5C014-high-volt.png` | — |
| SL5C015 | Patina High Volt | SuperCharger | Tech | Patina | `3401:411E` | — | `SL5C015-patina-high-volt.png` | — |
| SL5C016 | Hurricane Jet-Vac | SuperCharger | Air | Hurricane | `3413:4100` | — | `SL5C016-hurricane-jet-vac.png` | — |
| SL5C017 | Legendary Hurricane Jet-Vac | SuperCharger | Air | Legendary Hurricane | `3413:4503` | — | `SL5C017-legendary-hurricane-jet-vac.png` | — |
| SL5C018 | Nightfall | SuperCharger | Dark | — | `3427:4100` | — | `SL5C018-nightfall.png` | — |
| SL5C019 | Big Bubble Pop Fizz | SuperCharger | Magic | Big Bubble | `3420:4100` | — | `SL5C019-big-bubble-pop-fizz.png` | — |
| SL5C020 | Birthday Bash Big Bubble Pop Fizz | SuperCharger | Magic | Birthday Bash Big Bubble | `3420:450E` | — | `SL5C020-birthday-bash-big-bubble-pop-fizz.png` | — |
| SL5C021 | Bone Bash Roller Brawl | SuperCharger | Undead | Bone Bash | `3417:4100` | — | `SL5C021-bone-bash-roller-brawl.png` | — |
| SL5C022 | Dark Bronze Bone Bash Roller Brawl | SuperCharger | Undead | Dark Bronze Bone Bash | `3417:411E` | — | `SL5C022-dark-bronze-bone-bash-roller-brawl.png` | — |
| SL5C023 | Legendary Bone Bash Roller Brawl | SuperCharger | Undead | Legendary Bone Bash | `3417:4503` | — | `SL5C023-legendary-bone-bash-roller-brawl.png` | — |
| SL5C024 | Smash Hit | SuperCharger | Earth | — | `3411:4100` | — | `SL5C024-smash-hit.png` | — |
| SL5C025 | Steel Plated Smash Hit | SuperCharger | Earth | Steel Plated | `3411:4502` | — | `SL5C025-steel-plated-smash-hit.png` | — |
| SL5C026 | Spitfire | SuperCharger | Fire | — | `3412:4100` | — | `SL5C026-spitfire.png` | — |
| SL5C027 | Dark Spitfire | SuperCharger | Fire | Dark | `3412:4502` | — | `SL5C027-dark-spitfire.png` | — |
| SL5C028 | Splat | SuperCharger | Magic | — | `3402:4100` | — | `SL5C028-splat.png` | — |
| SL5C029 | Power Blue Splat | SuperCharger | Magic | Power Blue | `3402:4502` | — | `SL5C029-power-blue-splat.png` | — |
| SL5C030 | Super Shot Stealth Elf | SuperCharger | Life | Super Shot | `3415:4100` | — | `SL5C030-super-shot-stealth-elf.png` | — |
| SL5C031 | Dark Super Shot Stealth Elf | SuperCharger | Life | Dark Super Shot | `3415:4502` | — | `SL5C031-dark-super-shot-stealth-elf.png` | — |
| SL5C032 | Stormblade | SuperCharger | Air | — | `3406:4100` | — | `SL5C032-stormblade.png` | — |
| SL5C033 | Snow-Brite Stormblade | SuperCharger | Air | Snow-Brite | `3406:410E` | — | `SL5C033-snow-brite-stormblade.png` | — |
| SL5C034 | Shark Shooter Terrafin | SuperCharger | Earth | Shark Shooter | `3416:4100` | — | `SL5C034-shark-shooter-terrafin.png` | — |
| SL5C035 | Thrillipede | SuperCharger | Life | — | `3428:4100` | — | `SL5C035-thrillipede.png` | — |
| SL5C036 | Eggcited Thrillipede | SuperCharger | Life | Eggcited | `3428:450D` | — | `SL5C036-eggcited-thrillipede.png` | — |
| SL5C037 | Double Dare Trigger Happy | SuperCharger | Tech | Double Dare | `3414:4100` | — | `SL5C037-double-dare-trigger-happy.png` | — |
| SL5C038 | Power Blue Trigger Happy | SuperCharger | Tech | Power Blue Double Dare | `3414:4502` | — | `SL5C038-power-blue-trigger-happy.png` | — |
| SL5K001 | Skylanders: SuperChargers Starter Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL5K001-skylanders-superchargers-starter-pack-wii-u.png` | — |
| SL5K002 | Skylanders: SuperChargers Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL5K002-skylanders-superchargers-starter-pack-playstation-3.png` | — |
| SL5K003 | Skylanders: SuperChargers Starter Pack: PlayStation 4 | Starter Pack | — | — | — | PlayStation 4 | `SL5K003-skylanders-superchargers-starter-pack-playstation-4.png` | — |
| SL5K004 | Skylanders: SuperChargers Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL5K004-skylanders-superchargers-starter-pack-xbox-360.png` | — |
| SL5K005 | Skylanders: SuperChargers Starter Pack: Xbox One | Starter Pack | — | — | — | Xbox One | `SL5K005-skylanders-superchargers-starter-pack-xbox-one.png` | — |
| SL5K006 | Skylanders: SuperChargers Starter Pack: iOS | Starter Pack | — | — | — | iOS | `SL5K006-skylanders-superchargers-starter-pack-ios.png` | — |
| SL5K007 | Skylanders: SuperChargers Racing Starter Pack: Wii | Starter Pack | — | — | — | Wii | `SL5K007-skylanders-superchargers-racing-starter-pack-wii.png` | — |
| SL5K008 | Skylanders: SuperChargers Racing Starter Pack: Nintendo 3DS | Starter Pack | — | — | — | Nintendo 3DS | `SL5K008-skylanders-superchargers-racing-starter-pack-nintendo-3ds.png` | — |
| SL5K009 | Skylanders: SuperChargers Dark Edition Starter Pack | Starter Pack | — | — | — | — | `SL5K009-skylanders-superchargers-dark-edition-starter-pack.png` | — |
| SL5K010 | Skylanders: SuperChargers Dark Edition Starter Pack (Wii U) | Starter Pack | — | — | — | — | `SL5K010-skylanders-superchargers-dark-edition-starter-pack-wii-u.png` | — |
| SL5K011 | Skylanders: SuperChargers Racing Dark Edition Starter Pack | Starter Pack | — | — | — | — | `SL5K011-skylanders-superchargers-racing-dark-edition-starter-pack.png` | — |
| SL5R001 | Kaos Trophy | Trophy | Kaos | — | `3503:4000` | — | `SL5R001-kaos-trophy.png` | — |
| SL5R002 | Land Trophy | Trophy | Earth | — | `3501:4000` | — | `SL5R002-land-trophy.png` | — |
| SL5R003 | Sea Trophy | Trophy | Water | — | `3502:4000` | — | `SL5R003-sea-trophy.png` | — |
| SL5R004 | Sky Trophy | Trophy | Air | — | `3500:4000` | — | `SL5R004-sky-trophy.png` | — |
| SL5S001 | Eon's Elite Boomer | Skylander | Tech | Eon's Elite | `22:4810` | — | `SL5S001-eon-s-elite-boomer.png` | — |
| SL5S002 | Eon's Elite Dino-Rang | Skylander | Earth | Eon's Elite | `6:4810` | — | `SL5S002-eon-s-elite-dino-rang.png` | — |
| SL5S003 | Eon's Elite Ghost Roaster | Skylander | Undead | Eon's Elite | `31:4810` | — | `SL5S003-eon-s-elite-ghost-roaster.png` | — |
| SL5S004 | Eon's Elite Slam Bam | Skylander | Water | Eon's Elite | `15:3810` | — | `SL5S004-eon-s-elite-slam-bam.png` | — |
| SL5S005 | Eon's Elite Voodood | Skylander | Magic | Eon's Elite | `17:3810` | — | `SL5S005-eon-s-elite-voodood.png` | — |
| SL5S006 | Eon's Elite Zook | Skylander | Life | Eon's Elite | `25:3810` | — | `SL5S006-eon-s-elite-zook.png` | — |
| SL5V001 | Barrel Blaster | Vehicle | Tech | — | `3240:4000` | — | `SL5V001-barrel-blaster.png` | — |
| SL5V002 | Dark Barrel Blaster | Vehicle | Tech | Dark | `3240:4402` | — | `SL5V002-dark-barrel-blaster.png` | — |
| SL5V003 | Burn-Cycle | Vehicle | Fire | — | `3223:4000` | — | `SL5V003-burn-cycle.png` | — |
| SL5V004 | Patina Burn-Cycle | Vehicle | Fire | Patina | `3223:401E` | — | `SL5V004-patina-burn-cycle.png` | — |
| SL5V005 | Buzz Wing | Vehicle | Life | — | `3241:4000` | — | `SL5V005-buzz-wing.png` | — |
| SL5V006 | Clown Cruiser | Vehicle | Air | — | `3233:4000` | — | `SL5V006-clown-cruiser.png` | — |
| SL5V007 | Dark Clown Cruiser | Vehicle | Air | Dark | `3233:4402` | — | `SL5V007-dark-clown-cruiser.png` | — |
| SL5V008 | Crypt Crusher | Vehicle | Undead | — | `3227:4000` | — | `SL5V008-crypt-crusher.png` | — |
| SL5V009 | Dive Bomber | Vehicle | Water | — | `3231:4000` | — | `SL5V009-dive-bomber.png` | — |
| SL5V010 | Spring Ahead Dive Bomber | Vehicle | Water | Spring Ahead | `3231:4402` | — | `SL5V010-spring-ahead-dive-bomber.png` | — |
| SL5V011 | Gold Rusher | Vehicle | Tech | — | `3234:4000` | — | `SL5V011-gold-rusher.png` | — |
| SL5V012 | Power Blue Gold Rusher | Vehicle | Tech | Power Blue | `3234:4402` | — | `SL5V012-power-blue-gold-rusher.png` | — |
| SL5V013 | Hot Streak | Vehicle | Fire | — | `3224:4000` | — | `SL5V013-hot-streak.png` | — |
| SL5V014 | Exclusive Event Edition Hot Streak | Vehicle | Fire | Exclusive Event Edition | `3224:4004` | — | `SL5V014-exclusive-event-edition-hot-streak.png` | — |
| SL5V015 | Mobile Edition Hot Streak | Vehicle | Fire | Mobile Edition | `3224:411F` | — | `SL5V015-mobile-edition-hot-streak.png` | — |
| SL5V016 | Dark Hot Streak | Vehicle | Fire | Dark | `3224:4402` | — | `SL5V016-dark-hot-streak.png` | — |
| SL5V017 | Golden Hot Streak | Vehicle | Fire | Golden | `3224:441E` | — | `SL5V017-golden-hot-streak.png` | — |
| SL5V018 | Jet Stream | Vehicle | Air | — | `3220:4000` | — | `SL5V018-jet-stream.png` | — |
| SL5V019 | Reef Ripper | Vehicle | Water | — | `3222:4000` | — | `SL5V019-reef-ripper.png` | — |
| SL5V020 | Sea Shadow | Vehicle | Dark | — | `3237:4000` | — | `SL5V020-sea-shadow.png` | — |
| SL5V021 | Dark Sea Shadow | Vehicle | Dark | Dark | `3237:4402` | — | `SL5V021-dark-sea-shadow.png` | — |
| SL5V022 | Shark Tank | Vehicle | Earth | — | `3225:4000` | — | `SL5V022-shark-tank.png` | — |
| SL5V023 | Shield Striker | Vehicle | Tech | — | `3235:4000` | — | `SL5V023-shield-striker.png` | — |
| SL5V024 | Patina Shield Striker | Vehicle | Tech | Patina | `3235:401E` | — | `SL5V024-patina-shield-striker.png` | — |
| SL5V025 | Sky Slicer | Vehicle | Air | — | `3232:4000` | — | `SL5V025-sky-slicer.png` | — |
| SL5V026 | Soda Skimmer | Vehicle | Magic | — | `3239:4000` | — | `SL5V026-soda-skimmer.png` | — |
| SL5V027 | Nitro Soda Skimmer | Vehicle | Magic | Nitro | `3239:4402` | — | `SL5V027-nitro-soda-skimmer.png` | — |
| SL5V028 | Splatter Splasher | Vehicle | Magic | — | `3238:4000` | — | `SL5V028-splatter-splasher.png` | — |
| SL5V029 | Power Blue Splatter Splasher | Vehicle | Magic | Power Blue | `3238:4402` | — | `SL5V029-power-blue-splatter-splasher.png` | — |
| SL5V030 | Stealth Stinger | Vehicle | Life | — | `3228:4000` | — | `SL5V030-stealth-stinger.png` | — |
| SL5V031 | Nitro Stealth Stinger | Vehicle | Life | Nitro | `3228:4402` | — | `SL5V031-nitro-stealth-stinger.png` | — |
| SL5V032 | Sun Runner | Vehicle | Light | — | `3236:4000` | — | `SL5V032-sun-runner.png` | — |
| SL5V033 | Legendary Sun Runner | Vehicle | Light | Legendary | `3236:4403` | — | `SL5V033-legendary-sun-runner.png` | — |
| SL5V034 | Thump Truck | Vehicle | Earth | — | `3226:4000` | — | `SL5V034-thump-truck.png` | — |
| SL5V035 | Tomb Buggy | Vehicle | Undead | — | `3221:4000` | — | `SL5V035-tomb-buggy.png` | — |
| SL5V036 | Dark Bronze Tomb Buggy | Vehicle | Undead | Dark Bronze | `3221:401E` | — | `SL5V036-dark-bronze-tomb-buggy.png` | — |

### Skylanders: Imaginators (103)

| Set number | Name | Type | Element | Variant | Toy ID | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|---|
| SL6A001 | Cursed Tiki Temple Level Pack | Adventure Pack | — | — | — | — | `SL6A001-cursed-tiki-temple-level-pack.png` | — |
| SL6A002 | Enchanted Elven Forest Adventure Pack | Adventure Pack | — | — | — | — | `SL6A002-enchanted-elven-forest-adventure-pack.png` | — |
| SL6A003 | Gryphon Park Observatory Adventure Pack | Adventure Pack | — | — | — | — | `SL6A003-gryphon-park-observatory-adventure-pack.png` | — |
| SL6A004 | Lost Imaginite Mines Level Pack | Adventure Pack | — | — | — | — | `SL6A004-lost-imaginite-mines-level-pack.png` | — |
| SL6A005 | Thumpin' Wumpa Islands Adventure Pack | Adventure Pack | — | — | — | — | `SL6A005-thumpin-wumpa-islands-adventure-pack.png` | — |
| SL6E001 | Air Strike | Sensei | Air | — | `607:5000` | — | `SL6E001-air-strike.png` | — |
| SL6E002 | Egg Bomber Air Strike | Sensei | Air | Egg Bomber | `607:540D` | — | `SL6E002-egg-bomber-air-strike.png` | — |
| SL6E003 | Ambush | Sensei | Life | — | `609:5000` | — | `SL6E003-ambush.png` | — |
| SL6E004 | Aurora | Sensei | Light | — | `619:5000` | — | `SL6E004-aurora.png` | — |
| SL6E005 | Solar Flare Aurora | Sensei | Light | Solar Flare | `619:5402` | — | `SL6E005-solar-flare-aurora.png` | — |
| SL6E006 | Bad Juju | Sensei | Air | — | `622:5000` | — | `SL6E006-bad-juju.png` | — |
| SL6E007 | Mystical Bad Juju | Sensei | Air | Mystical | `622:5402` | — | `SL6E007-mystical-bad-juju.png` | — |
| SL6E008 | Barbella | Sensei | Earth | — | `606:5000` | — | `SL6E008-barbella.png` | — |
| SL6E009 | Pink Barbella | Sensei | Earth | Pink | `606:5021` | — | `SL6E009-pink-barbella.png` | — |
| SL6E010 | Blaster-Tron | Sensei | Light | — | `624:5000` | — | `SL6E010-blaster-tron.png` | — |
| SL6E011 | Boom Bloom | Sensei | Life | — | `604:5000` | — | `SL6E011-boom-bloom.png` | — |
| SL6E012 | Buckshot | Sensei | Magic | — | `618:5000` | — | `SL6E012-buckshot.png` | — |
| SL6E013 | Chain Reaction | Sensei | Tech | — | `626:5000` | — | `SL6E013-chain-reaction.png` | — |
| SL6E014 | Orange Chain Reaction | Sensei | Tech | Orange | `626:5021` | — | `SL6E014-orange-chain-reaction.png` | — |
| SL6E015 | Chompy Mage | Sensei | Life | — | `621:5000` | — | `SL6E015-chompy-mage.png` | — |
| SL6E016 | Jingle Bell Chompy Mage | Sensei | Life | Jingle Bell | `621:540E` | — | `SL6E016-jingle-bell-chompy-mage.png` | — |
| SL6E017 | Chopscotch | Sensei | Undead | — | `603:5000` | — | `SL6E017-chopscotch.png` | — |
| SL6E018 | Candy-Coated Chopscotch | Sensei | Undead | Candy-Coated | `603:5415` | — | `SL6E018-candy-coated-chopscotch.png` | — |
| SL6E019 | Crash Bandicoot | Sensei | Life | — | `630:5000` | — | `SL6E019-crash-bandicoot.png` | — |
| SL6E020 | Dr. Krankcase | Sensei | Tech | — | `610:5000` | — | `SL6E020-dr-krankcase.png` | — |
| SL6E021 | Dr. Neo Cortex | Sensei | Tech | — | `631:5000` | — | `SL6E021-dr-neo-cortex.png` | — |
| SL6E022 | Ember | Sensei | Fire | — | `608:5000` | — | `SL6E022-ember.png` | — |
| SL6E023 | Dec-Ember | Sensei | Fire | Employee Edition | `608:5004` | — | `SL6E023-dec-ember.png` | — |
| SL6E024 | Flare Wolf | Sensei | Fire | — | `620:5000` | — | `SL6E024-flare-wolf.png` | — |
| SL6E025 | Hard-Boiled Flare Wolf | Sensei | Fire | Hard-Boiled | `620:540D` | — | `SL6E025-hard-boiled-flare-wolf.png` | — |
| SL6E026 | Golden Queen | Sensei | Earth | — | `613:5000` | — | `SL6E026-golden-queen.png` | — |
| SL6E027 | Dark Golden Queen | Sensei | Earth | Dark | `613:5402` | — | `SL6E027-dark-golden-queen.png` | — |
| SL6E028 | Grave Clobber | Sensei | Water | — | `623:5000` | — | `SL6E028-grave-clobber.png` | — |
| SL6E029 | Hood Sickle | Sensei | Dark | — | `611:5000` | — | `SL6E029-hood-sickle.png` | — |
| SL6E030 | Steel Plated Hood Sickle | Sensei | Dark | Steel Plated | `611:5402` | — | `SL6E030-steel-plated-hood-sickle.png` | — |
| SL6E031 | Kaos | Sensei | Kaos | — | `627:5000` | — | `SL6E031-kaos.png` | — |
| SL6E032 | King Pen | Sensei | Water | — | `601:5000` | — | `SL6E032-king-pen.png` | — |
| SL6E033 | Dark King Pen | Sensei | Water | Dark | `601:5402` | — | `SL6E033-dark-king-pen.png` | — |
| SL6E034 | Mysticat | Sensei | Magic | — | `616:5000` | — | `SL6E034-mysticat.png` | — |
| SL6E035 | Pain-Yatta | Sensei | Magic | — | `615:5000` | — | `SL6E035-pain-yatta.png` | — |
| SL6E036 | Rock Candy Pain-Yatta | Sensei | Magic | Rock Candy | `615:5021` | — | `SL6E036-rock-candy-pain-yatta.png` | — |
| SL6E037 | Pit Boss | Sensei | Undead | — | `605:5000` | — | `SL6E037-pit-boss.png` | — |
| SL6E038 | Legendary Pit Boss | Sensei | Undead | Legendary | `605:5403` | — | `SL6E038-legendary-pit-boss.png` | — |
| SL6E039 | Ro-Bow | Sensei | Tech | — | `625:5000` | — | `SL6E039-ro-bow.png` | — |
| SL6E040 | Starcast | Sensei | Dark | — | `617:5000` | — | `SL6E040-starcast.png` | — |
| SL6E041 | Clear Starcast | Sensei | Dark | Clear | `617:5021` | — | `SL6E041-clear-starcast.png` | — |
| SL6E042 | Happy Birthday Ben! Starcast | Sensei | Dark | Happy Birthday Ben! | — | — | `SL6E042-happy-birthday-ben-starcast.png` | — |
| SL6E043 | Tae Kwon Crow | Sensei | Fire | — | `612:5000` | — | `SL6E043-tae-kwon-crow.png` | — |
| SL6E044 | Mystical Tae Kwon Crow | Sensei | Fire | Mystical | `612:5402` | — | `SL6E044-mystical-tae-kwon-crow.png` | — |
| SL6E045 | Tidepool | Sensei | Water | — | `629:5000` | — | `SL6E045-tidepool.png` | — |
| SL6E046 | Tri-Tip | Sensei | Earth | — | `602:5000` | — | `SL6E046-tri-tip.png` | — |
| SL6E047 | Legendary Tri-Tip | Sensei | Earth | Legendary | `602:5403` | — | `SL6E047-legendary-tri-tip.png` | — |
| SL6E048 | Wild Storm | Sensei | Air | — | `628:5000` | — | `SL6E048-wild-storm.png` | — |
| SL6E049 | Wolfgang | Sensei | Undead | — | `614:5000` | — | `SL6E049-wolfgang.png` | — |
| SL6E050 | Dark Wolfgang | Sensei | Undead | Dark | `614:5402` | — | `SL6E050-dark-wolfgang.png` | — |
| SL6I001 | Bronze Imaginite Mystery Chest | Magic Item | — | — | `235:5001` | — | `SL6I001-bronze-imaginite-mystery-chest.png` | — |
| SL6I002 | Cursed Tiki Temple Imaginite Mystery Chest | Magic Item | — | — | `235:5017` | — | `SL6I002-cursed-tiki-temple-imaginite-mystery-chest.png` | — |
| SL6I003 | Enchanted Elven Forest | Magic Item | — | — | `311:5000` | — | `SL6I003-enchanted-elven-forest.png` | — |
| SL6I004 | Gold Imaginite Mystery Chest | Magic Item | — | — | `235:5003` | — | `SL6I004-gold-imaginite-mystery-chest.png` | — |
| SL6I005 | Gryphon Park Observatory | Magic Item | — | — | `310:5000` | — | `SL6I005-gryphon-park-observatory.png` | — |
| SL6I006 | Lost Imaginite Mines Imaginite Mystery Chest | Magic Item | — | — | `235:5019` | — | `SL6I006-lost-imaginite-mines-imaginite-mystery-chest.png` | — |
| SL6I007 | Silver Imaginite Mystery Chest | Magic Item | — | — | `235:5002` | — | `SL6I007-silver-imaginite-mystery-chest.png` | — |
| SL6K001 | Skylanders: Imaginators Starter Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL6K001-skylanders-imaginators-starter-pack-wii-u.png` | — |
| SL6K002 | Skylanders: Imaginators Starter Pack: PlayStation 3 | Starter Pack | — | — | — | PlayStation 3 | `SL6K002-skylanders-imaginators-starter-pack-playstation-3.png` | — |
| SL6K003 | Skylanders: Imaginators Starter Pack: PlayStation 4 | Starter Pack | — | — | — | PlayStation 4 | `SL6K003-skylanders-imaginators-starter-pack-playstation-4.png` | — |
| SL6K004 | Skylanders: Imaginators Starter Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL6K004-skylanders-imaginators-starter-pack-xbox-360.png` | — |
| SL6K005 | Skylanders: Imaginators Starter Pack: Xbox One | Starter Pack | — | — | — | Xbox One | `SL6K005-skylanders-imaginators-starter-pack-xbox-one.png` | — |
| SL6K006 | Skylanders: Imaginators Starter Pack: Nintendo Switch | Starter Pack | — | — | — | Nintendo Switch | `SL6K006-skylanders-imaginators-starter-pack-nintendo-switch.png` | — |
| SL6K007 | Skylanders: Imaginators Portal Owners Pack: Wii U | Starter Pack | — | — | — | Wii U | `SL6K007-skylanders-imaginators-portal-owners-pack-wii-u.png` | — |
| SL6K008 | Skylanders: Imaginators Portal Owners Pack: PlayStation 4 | Starter Pack | — | — | — | PlayStation 4 | `SL6K008-skylanders-imaginators-portal-owners-pack-playstation-4.png` | — |
| SL6K009 | Skylanders: Imaginators Portal Owners Pack: Xbox 360 | Starter Pack | — | — | — | Xbox 360 | `SL6K009-skylanders-imaginators-portal-owners-pack-xbox-360.png` | — |
| SL6K010 | Skylanders: Imaginators Portal Owners Pack: Xbox One | Starter Pack | — | — | — | Xbox One | `SL6K010-skylanders-imaginators-portal-owners-pack-xbox-one.png` | — |
| SL6K011 | Skylanders: Imaginators Crash Edition Starter Pack | Starter Pack | — | — | — | — | `SL6K011-skylanders-imaginators-crash-edition-starter-pack.png` | — |
| SL6K012 | Skylanders: Imaginators Dark Edition Starter Pack | Starter Pack | — | — | — | — | `SL6K012-skylanders-imaginators-dark-edition-starter-pack.png` | — |
| SL6Y001 | Air Creation Crystal (Angel) | Creation Crystal | Air | — | `682:5202` | — | `SL6Y001-air-creation-crystal-angel.png` | — |
| SL6Y002 | Air Creation Crystal (Lantern) | Creation Crystal | Air | — | `682:5207` | — | `SL6Y002-air-creation-crystal-lantern.png` | — |
| SL6Y003 | Dark Creation Crystal (Pyramid) | Creation Crystal | Dark | — | `688:5206` | — | `SL6Y003-dark-creation-crystal-pyramid.png` | — |
| SL6Y004 | Dark Creation Crystal (Rune) | Creation Crystal | Dark | — | `688:520A` | — | `SL6Y004-dark-creation-crystal-rune.png` | — |
| SL6Y005 | Dark Creation Crystal (Reactor) | Creation Crystal | Dark | — | `688:520E` | — | `SL6Y005-dark-creation-crystal-reactor.png` | — |
| SL6Y006 | Earth Creation Crystal (Armor) | Creation Crystal | Earth | — | `686:5213` | — | `SL6Y006-earth-creation-crystal-armor.png` | — |
| SL6Y007 | Earth Creation Crystal (Rocket) | Creation Crystal | Earth | — | `686:521D` | — | `SL6Y007-earth-creation-crystal-rocket.png` | — |
| SL6Y008 | Fire Creation Crystal (Reactor) | Creation Crystal | Fire | — | `685:520F` | — | `SL6Y008-fire-creation-crystal-reactor.png` | — |
| SL6Y009 | Fire Creation Crystal (Acorn) | Creation Crystal | Fire | — | `685:5211` | — | `SL6Y009-fire-creation-crystal-acorn.png` | — |
| SL6Y010 | Life Creation Crystal (Acorn) | Creation Crystal | Life | — | `687:5210` | — | `SL6Y010-life-creation-crystal-acorn.png` | — |
| SL6Y011 | Life Creation Crystal (Claw) | Creation Crystal | Life | — | `687:521A` | — | `SL6Y011-life-creation-crystal-claw.png` | — |
| SL6Y012 | Life Creation Crystal (Rocket) | Creation Crystal | Life | — | `687:521E` | — | `SL6Y012-life-creation-crystal-rocket.png` | — |
| SL6Y013 | Life Creation Crystal (Rune) | Creation Crystal | Life | — | `687:521F` | — | `SL6Y013-life-creation-crystal-rune.png` | — |
| SL6Y014 | Legendary Life Creation Crystal (Acorn) | Creation Crystal | Life | Legendary | `687:5610` | — | `SL6Y014-legendary-life-creation-crystal-acorn.png` | — |
| SL6Y015 | Light Creation Crystal (Rune) | Creation Crystal | Light | — | `689:520B` | — | `SL6Y015-light-creation-crystal-rune.png` | — |
| SL6Y016 | Light Creation Crystal (Fanged) | Creation Crystal | Light | — | `689:5216` | — | `SL6Y016-light-creation-crystal-fanged.png` | — |
| SL6Y017 | Legendary Light Creation Crystal (Fanged) | Creation Crystal | Light | Legendary | `689:5616` | — | `SL6Y017-legendary-light-creation-crystal-fanged.png` | — |
| SL6Y018 | Magic Creation Crystal (Pyramid) | Creation Crystal | Magic | — | `680:5204` | — | `SL6Y018-magic-creation-crystal-pyramid.png` | — |
| SL6Y019 | Magic Creation Crystal (Lantern) | Creation Crystal | Magic | — | `680:5208` | — | `SL6Y019-magic-creation-crystal-lantern.png` | — |
| SL6Y020 | Magic Creation Crystal (Claw) | Creation Crystal | Magic | — | `680:521B` | — | `SL6Y020-magic-creation-crystal-claw.png` | — |
| SL6Y021 | Legendary Magic Creation Crystal (Lantern) | Creation Crystal | Magic | Legendary | `680:5608` | — | `SL6Y021-legendary-magic-creation-crystal-lantern.png` | — |
| SL6Y022 | Tech Creation Crystal (Reactor) | Creation Crystal | Tech | — | `684:520D` | — | `SL6Y022-tech-creation-crystal-reactor.png` | — |
| SL6Y023 | Tech Creation Crystal (Armor) | Creation Crystal | Tech | — | `684:5215` | — | `SL6Y023-tech-creation-crystal-armor.png` | — |
| SL6Y024 | Undead Creation Crystal (Lantern) | Creation Crystal | Undead | — | `683:5209` | — | `SL6Y024-undead-creation-crystal-lantern.png` | — |
| SL6Y025 | Undead Creation Crystal (Fanged) | Creation Crystal | Undead | — | `683:5217` | — | `SL6Y025-undead-creation-crystal-fanged.png` | — |
| SL6Y026 | Undead Creation Crystal (Claw) | Creation Crystal | Undead | — | `683:5219` | — | `SL6Y026-undead-creation-crystal-claw.png` | — |
| SL6Y027 | Water Creation Crystal (Armor) | Creation Crystal | Water | — | `681:5214` | — | `SL6Y027-water-creation-crystal-armor.png` | — |
| SL6Y028 | Water Creation Crystal (Fanged) | Creation Crystal | Water | — | `681:5218` | — | `SL6Y028-water-creation-crystal-fanged.png` | — |
| SL6Y029 | Water Creation Crystal (Rocket) | Creation Crystal | Water | — | `681:521C` | — | `SL6Y029-water-creation-crystal-rocket.png` | — |

## Disney Infinity (368)

### Disney Infinity (119)

| Set number | Name | Type | Franchise | Model number | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|
| DI1B001 | The Lone Ranger Play Set Pack | Play Set Pack | The Lone Ranger | — | — | `DI1B001-the-lone-ranger-play-set-pack.png` | — |
| DI1B002 | Cars Play Set Pack | Play Set Pack | Cars | — | — | `DI1B002-cars-play-set-pack.png` | — |
| DI1B003 | Toy Story in Space Play Set Pack | Play Set Pack | Toy Story | — | — | `DI1B003-toy-story-in-space-play-set-pack.png` | — |
| DI1C001 | Crystal Mr. Incredible | Crystal Figure | The Incredibles | `INF-1000030` | — | `DI1C001-crystal-mr-incredible.png` | ✓ |
| DI1C002 | Crystal Jack Sparrow | Crystal Figure | Pirates of the Caribbean | `INF-1000031` | — | `DI1C002-crystal-jack-sparrow.png` | ✓ |
| DI1C003 | Crystal Sulley | Crystal Figure | Monsters, Inc. | `INF-1000032` | — | `DI1C003-crystal-sulley.png` | ✓ |
| DI1C004 | Crystal Lightning McQueen | Crystal Figure | Cars | `INF-1000033` | — | `DI1C004-crystal-lightning-mcqueen.png` | ✓ |
| DI1C005 | Crystal Lone Ranger | Crystal Figure | The Lone Ranger | `INF-1000034` | — | `DI1C005-crystal-lone-ranger.png` | ✓ |
| DI1C006 | Crystal Buzz Lightyear | Crystal Figure | Toy Story | `INF-1000035` | — | `DI1C006-crystal-buzz-lightyear.png` | ✓ |
| DI1C007 | Crystal Agent P | Crystal Figure | Phineas and Ferb | `INF-1000036` | — | `DI1C007-crystal-agent-p.png` | ✓ |
| DI1F001 | Mr. Incredible | Figure | The Incredibles | `INF-1000001` | — | `DI1F001-mr-incredible.png` | ✓ |
| DI1F002 | Sulley | Figure | Monsters, Inc. | `INF-1000002` | — | `DI1F002-sulley.png` | ✓ |
| DI1F003 | Captain Jack Sparrow | Figure | Pirates of the Caribbean | `INF-1000003` | — | `DI1F003-captain-jack-sparrow.png` | ✓ |
| DI1F004 | The Lone Ranger | Figure | The Lone Ranger | `INF-1000004` | — | `DI1F004-the-lone-ranger.png` | ✓ |
| DI1F005 | Tonto | Figure | The Lone Ranger | `INF-1000005` | — | `DI1F005-tonto.png` | ✓ |
| DI1F006 | Lightning McQueen | Figure | Cars | `INF-1000006` | — | `DI1F006-lightning-mcqueen.png` | ✓ |
| DI1F007 | Holley Shiftwell | Figure | Cars | `INF-1000007` | — | `DI1F007-holley-shiftwell.png` | ✓ |
| DI1F008 | Buzz Lightyear | Figure | Toy Story | `INF-1000008` | — | `DI1F008-buzz-lightyear.png` | ✓ |
| DI1F009 | Jessie | Figure | Toy Story | `INF-1000009` | — | `DI1F009-jessie.png` | ✓ |
| DI1F010 | Mike Wazowski | Figure | Monsters, Inc. | `INF-1000010` | — | `DI1F010-mike-wazowski.png` | ✓ |
| DI1F011 | Mrs. Incredible | Figure | The Incredibles | `INF-1000011` | — | `DI1F011-mrs-incredible.png` | ✓ |
| DI1F012 | Hector Barbossa | Figure | Pirates of the Caribbean | `INF-1000012` | — | `DI1F012-hector-barbossa.png` | ✓ |
| DI1F013 | Davy Jones | Figure | Pirates of the Caribbean | `INF-1000013` | — | `DI1F013-davy-jones.png` | ✓ |
| DI1F014 | Randy | Figure | Monsters, Inc. | `INF-1000014` | — | `DI1F014-randy.png` | ✓ |
| DI1F015 | Syndrome | Figure | The Incredibles | `INF-1000015` | — | `DI1F015-syndrome.png` | ✓ |
| DI1F016 | Woody | Figure | Toy Story | `INF-1000016` | — | `DI1F016-woody.png` | ✓ |
| DI1F017 | Mater | Figure | Cars | `INF-1000017` | — | `DI1F017-mater.png` | ✓ |
| DI1F018 | Dash | Figure | The Incredibles | `INF-1000018` | — | `DI1F018-dash.png` | ✓ |
| DI1F019 | Violet | Figure | The Incredibles | `INF-1000019` | — | `DI1F019-violet.png` | ✓ |
| DI1F020 | Francesco Bernoulli | Figure | Cars | `INF-1000020` | — | `DI1F020-francesco-bernoulli.png` | ✓ |
| DI1F021 | Sorcerer's Apprentice Mickey | Figure | Fantasia | `INF-1000021` | — | `DI1F021-sorcerer-s-apprentice-mickey.png` | ✓ |
| DI1F022 | Jack Skellington | Figure | The Nightmare Before Christmas | `INF-1000022` | — | `DI1F022-jack-skellington.png` | ✓ |
| DI1F023 | Rapunzel | Figure | Tangled | `INF-1000023` | — | `DI1F023-rapunzel.png` | ✓ |
| DI1F024 | Anna | Figure | Frozen | `INF-1000024` | — | `DI1F024-anna.png` | ✓ |
| DI1F025 | Elsa | Figure | Frozen | `INF-1000025` | — | `DI1F025-elsa.png` | ✓ |
| DI1F026 | Phineas | Figure | Phineas and Ferb | `INF-1000026` | — | `DI1F026-phineas.png` | ✓ |
| DI1F027 | Agent P | Figure | Phineas and Ferb | `INF-1000027` | — | `DI1F027-agent-p.png` | ✓ |
| DI1F028 | Wreck-It Ralph | Figure | Wreck-It Ralph | `INF-1000028` | — | `DI1F028-wreck-it-ralph.png` | ✓ |
| DI1F029 | Vanellope von Schweetz | Figure | Wreck-It Ralph | `INF-1000029` | — | `DI1F029-vanellope-von-schweetz.png` | ✓ |
| DI1H001 | Mickey's Car | Power Disc (Hexagonal) | Mickey Mouse | `INF-4000018` | — | `DI1H001-mickey-s-car.png` | ✓ |
| DI1H002 | Cinderella's Coach | Power Disc (Hexagonal) | Cinderella | `INF-4000019` | — | `DI1H002-cinderella-s-coach.png` | ✓ |
| DI1H003 | Electric Mayhem Bus | Power Disc (Hexagonal) | The Muppets | `INF-4000020` | — | `DI1H003-electric-mayhem-bus.png` | ✓ |
| DI1H004 | Cruella De Vil's Car | Power Disc (Hexagonal) | 101 Dalmatians | `INF-4000021` | — | `DI1H004-cruella-de-vil-s-car.png` | ✓ |
| DI1H005 | Pizza Planet Delivery Truck | Power Disc (Hexagonal) | Toy Story | `INF-4000022` | — | `DI1H005-pizza-planet-delivery-truck.png` | ✓ |
| DI1H006 | Mike's New Car | Power Disc (Hexagonal) | Monsters, Inc. | `INF-4000023` | — | `DI1H006-mike-s-new-car.png` | ✓ |
| DI1H007 | Parking Lot Tram | Power Disc (Hexagonal) | Disney Parks | `INF-4000025` | — | `DI1H007-parking-lot-tram.png` | ✓ |
| DI1H008 | Captain Hook's Ship | Power Disc (Hexagonal) | Peter Pan | `INF-4000026` | — | `DI1H008-captain-hook-s-ship.png` | ✓ |
| DI1H009 | Dumbo | Power Disc (Hexagonal) | Dumbo | `INF-4000027` | — | `DI1H009-dumbo.png` | ✓ |
| DI1H010 | Calico Helicopter | Power Disc (Hexagonal) | Bolt | `INF-4000028` | — | `DI1H010-calico-helicopter.png` | ✓ |
| DI1H011 | Maximus | Power Disc (Hexagonal) | Tangled | `INF-4000029` | — | `DI1H011-maximus.png` | ✓ |
| DI1H012 | Angus | Power Disc (Hexagonal) | Brave | `INF-4000030` | — | `DI1H012-angus.png` | ✓ |
| DI1H013 | Abu the Elephant | Power Disc (Hexagonal) | Aladdin | `INF-4000031` | — | `DI1H013-abu-the-elephant.png` | ✓ |
| DI1H014 | Headless Horseman's Horse | Power Disc (Hexagonal) | The Adventures of Ichabod and Mr. Toad | `INF-4000032` | — | `DI1H014-headless-horseman-s-horse.png` | ✓ |
| DI1H015 | Philippe | Power Disc (Hexagonal) | Beauty and the Beast | `INF-4000033` | — | `DI1H015-philippe.png` | ✓ |
| DI1H016 | Khan | Power Disc (Hexagonal) | Mulan | `INF-4000034` | — | `DI1H016-khan.png` | ✓ |
| DI1H017 | Tantor | Power Disc (Hexagonal) | Tarzan | `INF-4000035` | — | `DI1H017-tantor.png` | ✓ |
| DI1H018 | Dragon Firework Cannon | Power Disc (Hexagonal) | Mulan | `INF-4000036` | — | `DI1H018-dragon-firework-cannon.png` | ✓ |
| DI1H019 | Stitch's Blaster | Power Disc (Hexagonal) | Lilo & Stitch | `INF-4000037` | — | `DI1H019-stitch-s-blaster.png` | ✓ |
| DI1H020 | Toy Story Mania Blaster | Power Disc (Hexagonal) | Toy Story | `INF-4000038` | — | `DI1H020-toy-story-mania-blaster.png` | ✓ |
| DI1H021 | Flamingo Croquet Mallet | Power Disc (Hexagonal) | Alice in Wonderland | `INF-4000039` | — | `DI1H021-flamingo-croquet-mallet.png` | ✓ |
| DI1H022 | Carl Fredricksen's Cane | Power Disc (Hexagonal) | Up | `INF-4000040` | — | `DI1H022-carl-fredricksen-s-cane.png` | ✓ |
| DI1H023 | Hangin' Ten Stitch with Surfboard | Power Disc (Hexagonal) | Lilo & Stitch | `INF-4000041` | — | `DI1H023-hangin-ten-stitch-with-surfboard.png` | ✓ |
| DI1H024 | Condorman Glider | Power Disc (Hexagonal) | Condorman | `INF-4000042` | — | `DI1H024-condorman-glider.png` | ✓ |
| DI1H025 | WALL-E's Fire Extinguisher | Power Disc (Hexagonal) | WALL-E | `INF-4000043` | — | `DI1H025-wall-e-s-fire-extinguisher.png` | ✓ |
| DI1H026 | On the Grid | Power Disc (Hexagonal) | TRON | `INF-4000044` | — | `DI1H026-on-the-grid.png` | ✓ |
| DI1H027 | WALL-E's Collection | Power Disc (Hexagonal) | WALL-E | `INF-4000045` | — | `DI1H027-wall-e-s-collection.png` | ✓ |
| DI1H028 | King Candy's Dessert Toppings | Power Disc (Hexagonal) | Wreck-It Ralph | `INF-4000046` | — | `DI1H028-king-candy-s-dessert-toppings.png` | ✓ |
| DI1H029 | Victor's Experiments | Power Disc (Hexagonal) | Frankenweenie | `INF-4000048` | — | `DI1H029-victor-s-experiments.png` | ✓ |
| DI1H030 | Jack's Scary Decorations | Power Disc (Hexagonal) | The Nightmare Before Christmas | `INF-4000049` | — | `DI1H030-jack-s-scary-decorations.png` | ✓ |
| DI1H031 | Frozen Flourish | Power Disc (Hexagonal) | Frozen | `INF-4000051` | — | `DI1H031-frozen-flourish.png` | ✓ |
| DI1H032 | Rapunzel's Kingdom | Power Disc (Hexagonal) | Tangled | `INF-4000052` | — | `DI1H032-rapunzel-s-kingdom.png` | ✓ |
| DI1H033 | TRON Interface | Power Disc (Hexagonal) | TRON | `INF-4000053` | — | `DI1H033-tron-interface.png` | ✓ |
| DI1H034 | Buy N Large Atmosphere | Power Disc (Hexagonal) | WALL-E | `INF-4000054` | — | `DI1H034-buy-n-large-atmosphere.png` | ✓ |
| DI1H035 | Sugar Rush Sky | Power Disc (Hexagonal) | Wreck-It Ralph | `INF-4000055` | — | `DI1H035-sugar-rush-sky.png` | ✓ |
| DI1H036 | New Holland Skyline | Power Disc (Hexagonal) | Frankenweenie | `INF-4000057` | — | `DI1H036-new-holland-skyline.png` | ✓ |
| DI1H037 | Halloween Town Sky | Power Disc (Hexagonal) | The Nightmare Before Christmas | `INF-4000058` | — | `DI1H037-halloween-town-sky.png` | ✓ |
| DI1H038 | Chill in the Air | Power Disc (Hexagonal) | Frozen | `INF-4000060` | — | `DI1H038-chill-in-the-air.png` | ✓ |
| DI1H039 | Rapunzel's Birthday Sky | Power Disc (Hexagonal) | Tangled | `INF-4000061` | — | `DI1H039-rapunzel-s-birthday-sky.png` | ✓ |
| DI1H040 | Astro Blasters Space Cruiser | Power Disc (Hexagonal) | Toy Story | `INF-4000064` | — | `DI1H040-astro-blasters-space-cruiser.png` | ✓ |
| DI1H041 | Marlin's Reef | Power Disc (Hexagonal) | Finding Nemo | `INF-4000065` | — | `DI1H041-marlin-s-reef.png` | ✓ |
| DI1H042 | Nemo's Seascape | Power Disc (Hexagonal) | Finding Nemo | `INF-4000066` | — | `DI1H042-nemo-s-seascape.png` | ✓ |
| DI1H043 | Alice's Wonderland | Power Disc (Hexagonal) | Alice in Wonderland | `INF-4000067` | — | `DI1H043-alice-s-wonderland.png` | ✓ |
| DI1H044 | Tulgey Wood | Power Disc (Hexagonal) | Alice in Wonderland | `INF-4000068` | — | `DI1H044-tulgey-wood.png` | ✓ |
| DI1H045 | Tri-State Area Terrain | Power Disc (Hexagonal) | Phineas and Ferb | `INF-4000069` | — | `DI1H045-tri-state-area-terrain.png` | ✓ |
| DI1H046 | Danville Sky | Power Disc (Hexagonal) | Phineas and Ferb | `INF-4000070` | — | `DI1H046-danville-sky.png` | ✓ |
| DI1K001 | Disney Infinity Starter Pack: PlayStation 3 | Starter Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | PlayStation 3 | `DI1K001-disney-infinity-starter-pack-playstation-3.png` | — |
| DI1K002 | Disney Infinity Starter Pack: Xbox 360 | Starter Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | Xbox 360 | `DI1K002-disney-infinity-starter-pack-xbox-360.png` | — |
| DI1K003 | Disney Infinity Starter Pack: Wii | Starter Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | Wii | `DI1K003-disney-infinity-starter-pack-wii.png` | — |
| DI1K004 | Disney Infinity Starter Pack: Wii U | Starter Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | Wii U | `DI1K004-disney-infinity-starter-pack-wii-u.png` | — |
| DI1K005 | Disney Infinity: Toy Box Challenge Starter Pack: Nintendo 3DS | Starter Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | Nintendo 3DS | `DI1K005-disney-infinity-toy-box-challenge-starter-pack-nintendo-3ds.png` | — |
| DI1M001 | Sidekicks Pack | Figure Pack | Monsters, Inc., The Incredibles, Pirates of the Caribbean | — | — | `DI1M001-sidekicks-pack.png` | — |
| DI1M002 | Villains Pack | Figure Pack | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | — | — | `DI1M002-villains-pack.png` | — |
| DI1M003 | Girl Power Pack | Figure Pack | Wreck-It Ralph, The Incredibles, Tangled | — | — | `DI1M003-girl-power-pack.png` | — |
| DI1P001 | Starter Pack Play Set | Play Set | Pirates of the Caribbean, The Incredibles, Monsters, Inc. | `INF-2000001` | — | `DI1P001-starter-pack-play-set.png` | ✓ |
| DI1P002 | The Lone Ranger Play Set | Play Set | The Lone Ranger | `INF-2000002` | — | `DI1P002-the-lone-ranger-play-set.png` | ✓ |
| DI1P003 | Cars Play Set | Play Set | Cars | `INF-2000003` | — | `DI1P003-cars-play-set.png` | ✓ |
| DI1P004 | Toy Story in Space Play Set | Play Set | Toy Story | `INF-2000004` | — | `DI1P004-toy-story-in-space-play-set.png` | ✓ |
| DI1R001 | Bolt's Super Strength | Power Disc (Round) | Bolt | `INF-3000003` | — | `DI1R001-bolt-s-super-strength.png` | ✓ |
| DI1R002 | Ralph's Power of Destruction | Power Disc (Round) | Wreck-It Ralph | `INF-3000004` | — | `DI1R002-ralph-s-power-of-destruction.png` | ✓ |
| DI1R003 | Chernabog's Power | Power Disc (Round) | Fantasia | `INF-3000005` | — | `DI1R003-chernabog-s-power.png` | ✓ |
| DI1R004 | C.H.R.O.M.E. Damage Increaser | Power Disc (Round) | Cars | `INF-3000006` | — | `DI1R004-c-h-r-o-m-e-damage-increaser.png` | ✓ |
| DI1R005 | Dr. Doofenshmirtz's Damage-Inator! | Power Disc (Round) | Phineas and Ferb | `INF-3000007` | — | `DI1R005-dr-doofenshmirtz-s-damage-inator.png` | ✓ |
| DI1R006 | Electro-Charge | Power Disc (Round) | Frankenweenie | `INF-3000008` | — | `DI1R006-electro-charge.png` | ✓ |
| DI1R007 | Fix-It Felix's Repair Power | Power Disc (Round) | Wreck-It Ralph | `INF-3000009` | — | `DI1R007-fix-it-felix-s-repair-power.png` | ✓ |
| DI1R008 | Rapunzel's Healing | Power Disc (Round) | Tangled | `INF-3000010` | — | `DI1R008-rapunzel-s-healing.png` | ✓ |
| DI1R009 | C.H.R.O.M.E. Armor Shield | Power Disc (Round) | Cars | `INF-3000011` | — | `DI1R009-c-h-r-o-m-e-armor-shield.png` | ✓ |
| DI1R010 | Star Command Shield | Power Disc (Round) | Toy Story | `INF-3000012` | — | `DI1R010-star-command-shield.png` | ✓ |
| DI1R011 | Violet's Force Field | Power Disc (Round) | The Incredibles | `INF-3000013` | — | `DI1R011-violet-s-force-field.png` | ✓ |
| DI1R012 | Pieces of Eight | Power Disc (Round) | Pirates of the Caribbean | `INF-3000014` | — | `DI1R012-pieces-of-eight.png` | ✓ |
| DI1R013 | Scrooge McDuck's Lucky Dime | Power Disc (Round) | DuckTales | `INF-3000015` | — | `DI1R013-scrooge-mcduck-s-lucky-dime.png` | ✓ |
| DI1R014 | User Control | Power Disc (Round) | TRON | `INF-3000016` | — | `DI1R014-user-control.png` | ✓ |
| DI1R015 | Sorcerer Mickey's Hat | Power Disc (Round) | Fantasia | `INF-3000017` | — | `DI1R015-sorcerer-mickey-s-hat.png` | ✓ |
| DI1R016 | Emperor Zurg's Wrath | Power Disc (Round) | Toy Story | `INF-3000062` | — | `DI1R016-emperor-zurg-s-wrath.png` | ✓ |
| DI1R017 | Merlin's Summon | Power Disc (Round) | The Sword in the Stone | `INF-3000063` | — | `DI1R017-merlin-s-summon.png` | ✓ |
| DI1T001 | Frozen Toy Box Pack | Toy Box Pack | Frozen | — | — | `DI1T001-frozen-toy-box-pack.png` | — |
| DI1T002 | Race to Space Toy Box Pack | Toy Box Pack | Cars, Toy Story | — | — | `DI1T002-race-to-space-toy-box-pack.png` | — |
| DI1T003 | Wreck-It Ralph Toy Box Pack | Toy Box Pack | Wreck-It Ralph | — | — | `DI1T003-wreck-it-ralph-toy-box-pack.png` | — |
| DI1T004 | Phineas and Ferb Toy Box Pack | Toy Box Pack | Phineas and Ferb | — | — | `DI1T004-phineas-and-ferb-toy-box-pack.png` | — |
| DI1X001 | Sorcerer's Apprentice Mickey (D23 Expo Exclusive) | Exclusive / Promo | Fantasia | — | — | `DI1X001-sorcerer-s-apprentice-mickey-d23-expo-exclusive.png` | ✓ |

### Disney Infinity: 2.0 (140)

| Set number | Name | Type | Franchise | Model number | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|
| DI2B001 | Marvel's Spider-Man Play Set Pack | Play Set Pack | Marvel | — | — | `DI2B001-marvel-s-spider-man-play-set-pack.png` | — |
| DI2B002 | Marvel's Guardians of the Galaxy Play Set Pack | Play Set Pack | Marvel | — | — | `DI2B002-marvel-s-guardians-of-the-galaxy-play-set-pack.png` | — |
| DI2C001 | Crystal Sorcerer's Apprentice Mickey | Crystal Figure | Fantasia | `INF-1000037` | — | `DI2C001-crystal-sorcerer-s-apprentice-mickey.png` | ✓ |
| DI2F001 | Captain America | Figure | Marvel | `INF-1000100` | — | `DI2F001-captain-america.png` | ✓ |
| DI2F002 | Hulk | Figure | Marvel | `INF-1000101` | — | `DI2F002-hulk.png` | ✓ |
| DI2F003 | Iron Man | Figure | Marvel | `INF-1000102` | — | `DI2F003-iron-man.png` | ✓ |
| DI2F004 | Thor | Figure | Marvel | `INF-1000103` | — | `DI2F004-thor.png` | ✓ |
| DI2F005 | Groot | Figure | Marvel | `INF-1000104` | — | `DI2F005-groot.png` | ✓ |
| DI2F006 | Rocket Raccoon | Figure | Marvel | `INF-1000105` | — | `DI2F006-rocket-raccoon.png` | ✓ |
| DI2F007 | Star-Lord | Figure | Marvel | `INF-1000106` | — | `DI2F007-star-lord.png` | ✓ |
| DI2F008 | Spider-Man | Figure | Marvel | `INF-1000107` | — | `DI2F008-spider-man.png` | ✓ |
| DI2F009 | Nick Fury | Figure | Marvel | `INF-1000108` | — | `DI2F009-nick-fury.png` | ✓ |
| DI2F010 | Black Widow | Figure | Marvel | `INF-1000109` | — | `DI2F010-black-widow.png` | ✓ |
| DI2F011 | Hawkeye | Figure | Marvel | `INF-1000110` | — | `DI2F011-hawkeye.png` | ✓ |
| DI2F012 | Drax | Figure | Marvel | `INF-1000111` | — | `DI2F012-drax.png` | ✓ |
| DI2F013 | Gamora | Figure | Marvel | `INF-1000112` | — | `DI2F013-gamora.png` | ✓ |
| DI2F014 | Iron Fist | Figure | Marvel | `INF-1000113` | — | `DI2F014-iron-fist.png` | ✓ |
| DI2F015 | Nova | Figure | Marvel | `INF-1000114` | — | `DI2F015-nova.png` | ✓ |
| DI2F016 | Venom | Figure | Marvel | `INF-1000115` | — | `DI2F016-venom.png` | ✓ |
| DI2F017 | Donald Duck | Figure | Mickey Mouse | `INF-1000116` | — | `DI2F017-donald-duck.png` | ✓ |
| DI2F018 | Aladdin | Figure | Aladdin | `INF-1000117` | — | `DI2F018-aladdin.png` | ✓ |
| DI2F019 | Stitch | Figure | Lilo & Stitch | `INF-1000118` | — | `DI2F019-stitch.png` | ✓ |
| DI2F020 | Merida | Figure | Brave | `INF-1000119` | — | `DI2F020-merida.png` | ✓ |
| DI2F021 | Tinker Bell | Figure | Peter Pan | `INF-1000120` | — | `DI2F021-tinker-bell.png` | ✓ |
| DI2F022 | Maleficent | Figure | Maleficent | `INF-1000121` | — | `DI2F022-maleficent.png` | ✓ |
| DI2F023 | Hiro Hamada | Figure | Big Hero 6 | `INF-1000122` | — | `DI2F023-hiro-hamada.png` | ✓ |
| DI2F024 | Baymax | Figure | Big Hero 6 | `INF-1000123` | — | `DI2F024-baymax.png` | ✓ |
| DI2F025 | Loki | Figure | Marvel | `INF-1000124` | — | `DI2F025-loki.png` | ✓ |
| DI2F026 | Ronan | Figure | Marvel | `INF-1000125` | — | `DI2F026-ronan.png` | ✓ |
| DI2F027 | Green Goblin | Figure | Marvel | `INF-1000126` | — | `DI2F027-green-goblin.png` | ✓ |
| DI2F028 | Falcon | Figure | Marvel | `INF-1000127` | — | `DI2F028-falcon.png` | ✓ |
| DI2F029 | Yondu | Figure | Marvel | `INF-1000128` | — | `DI2F029-yondu.png` | ✓ |
| DI2F030 | Jasmine | Figure | Aladdin | `INF-1000129` | — | `DI2F030-jasmine.png` | ✓ |
| DI2F031 | Black Suit Spider-Man | Figure | Marvel | `INF-1000134` | — | `DI2F031-black-suit-spider-man.png` | ✓ |
| DI2G001 | Assault on Asgard | Toy Box Game | Marvel | `INF-2000103` | — | `DI2G001-assault-on-asgard.png` | ✓ |
| DI2G002 | Escape from the Kyln | Toy Box Game | Marvel | `INF-2000104` | — | `DI2G002-escape-from-the-kyln.png` | ✓ |
| DI2G003 | Stitch's Tropical Rescue | Toy Box Game | Lilo & Stitch | `INF-2000105` | — | `DI2G003-stitch-s-tropical-rescue.png` | ✓ |
| DI2G004 | Brave Forest Siege | Toy Box Game | Brave | `INF-2000106` | — | `DI2G004-brave-forest-siege.png` | ✓ |
| DI2H001 | Stark Tech | Power Disc (Hexagonal) | Marvel | `INF-4000101` | — | `DI2H001-stark-tech.png` | ✓ |
| DI2H002 | Spider-Streets | Power Disc (Hexagonal) | Marvel | `INF-4000102` | — | `DI2H002-spider-streets.png` | ✓ |
| DI2H003 | World War Hulk | Power Disc (Hexagonal) | Marvel | `INF-4000103` | — | `DI2H003-world-war-hulk.png` | ✓ |
| DI2H004 | Gravity Falls Forest | Power Disc (Hexagonal) | Gravity Falls | `INF-4000104` | — | `DI2H004-gravity-falls-forest.png` | ✓ |
| DI2H005 | Neverland | Power Disc (Hexagonal) | Peter Pan | `INF-4000105` | — | `DI2H005-neverland.png` | ✓ |
| DI2H006 | Simba's Pridelands | Power Disc (Hexagonal) | The Lion King | `INF-4000106` | — | `DI2H006-simba-s-pridelands.png` | ✓ |
| DI2H007 | Calhoun's Command | Power Disc (Hexagonal) | Wreck-It Ralph | `INF-4000108` | — | `DI2H007-calhoun-s-command.png` | ✓ |
| DI2H008 | Star-Lord's Galaxy | Power Disc (Hexagonal) | Marvel | `INF-4000109` | — | `DI2H008-star-lord-s-galaxy.png` | ✓ |
| DI2H009 | Dinosaur World | Power Disc (Hexagonal) | Marvel | `INF-4000110` | — | `DI2H009-dinosaur-world.png` | ✓ |
| DI2H010 | Groot's Roots | Power Disc (Hexagonal) | Marvel | `INF-4000111` | — | `DI2H010-groot-s-roots.png` | ✓ |
| DI2H011 | Mulan's Countryside | Power Disc (Hexagonal) | Mulan | `INF-4000112` | — | `DI2H011-mulan-s-countryside.png` | ✓ |
| DI2H012 | The Sands of Agrabah | Power Disc (Hexagonal) | Aladdin | `INF-4000113` | — | `DI2H012-the-sands-of-agrabah.png` | ✓ |
| DI2H013 | A Small World | Power Disc (Hexagonal) | Disney Parks | `INF-4000116` | — | `DI2H013-a-small-world.png` | ✓ |
| DI2H014 | View from the Suit | Power Disc (Hexagonal) | Marvel | `INF-4000117` | — | `DI2H014-view-from-the-suit.png` | ✓ |
| DI2H015 | Spider-Sky | Power Disc (Hexagonal) | Marvel | `INF-4000118` | — | `DI2H015-spider-sky.png` | ✓ |
| DI2H016 | World War Hulk Sky | Power Disc (Hexagonal) | Marvel | `INF-4000119` | — | `DI2H016-world-war-hulk-sky.png` | ✓ |
| DI2H017 | Gravity Falls Sky | Power Disc (Hexagonal) | Gravity Falls | `INF-4000120` | — | `DI2H017-gravity-falls-sky.png` | ✓ |
| DI2H018 | Second Star to the Right | Power Disc (Hexagonal) | Peter Pan | `INF-4000121` | — | `DI2H018-second-star-to-the-right.png` | ✓ |
| DI2H019 | The King's Domain | Power Disc (Hexagonal) | The Lion King | `INF-4000122` | — | `DI2H019-the-king-s-domain.png` | ✓ |
| DI2H020 | CyBug Swarm | Power Disc (Hexagonal) | Wreck-It Ralph | `INF-4000124` | — | `DI2H020-cybug-swarm.png` | ✓ |
| DI2H021 | The Rip | Power Disc (Hexagonal) | Marvel | `INF-4000125` | — | `DI2H021-the-rip.png` | ✓ |
| DI2H022 | Forgotten Skies | Power Disc (Hexagonal) | Marvel | `INF-4000126` | — | `DI2H022-forgotten-skies.png` | ✓ |
| DI2H023 | Groot's View | Power Disc (Hexagonal) | Marvel | `INF-4000127` | — | `DI2H023-groot-s-view.png` | ✓ |
| DI2H024 | The Middle Kingdom | Power Disc (Hexagonal) | Mulan | `INF-4000128` | — | `DI2H024-the-middle-kingdom.png` | ✓ |
| DI2H025 | Skies of the World | Power Disc (Hexagonal) | Disney Parks | `INF-4000132` | — | `DI2H025-skies-of-the-world.png` | ✓ |
| DI2H026 | S.H.I.E.L.D. Containment Truck | Power Disc (Hexagonal) | Marvel | `INF-4000133` | — | `DI2H026-s-h-i-e-l-d-containment-truck.png` | ✓ |
| DI2H027 | Main Street Electrical Parade Float | Power Disc (Hexagonal) | Disney Parks | `INF-4000134` | — | `DI2H027-main-street-electrical-parade-float.png` | ✓ |
| DI2H028 | Mr. Toad's Motorcar | Power Disc (Hexagonal) | The Adventures of Ichabod and Mr. Toad | `INF-4000135` | — | `DI2H028-mr-toad-s-motorcar.png` | ✓ |
| DI2H029 | Le Maximum | Power Disc (Hexagonal) | The Muppets | `INF-4000136` | — | `DI2H029-le-maximum.png` | ✓ |
| DI2H030 | Alice in Wonderland's Caterpillar | Power Disc (Hexagonal) | Alice in Wonderland | `INF-4000137` | — | `DI2H030-alice-in-wonderland-s-caterpillar.png` | ✓ |
| DI2H031 | Eglantine's Motorcycle | Power Disc (Hexagonal) | Bedknobs and Broomsticks | `INF-4000138` | — | `DI2H031-eglantine-s-motorcycle.png` | ✓ |
| DI2H032 | Medusa's Swamp Mobile | Power Disc (Hexagonal) | The Rescuers | `INF-4000139` | — | `DI2H032-medusa-s-swamp-mobile.png` | ✓ |
| DI2H033 | Hydra Motorcycle | Power Disc (Hexagonal) | Marvel | `INF-4000140` | — | `DI2H033-hydra-motorcycle.png` | ✓ |
| DI2H034 | Darkwing Duck's Ratcatcher | Power Disc (Hexagonal) | Darkwing Duck | `INF-4000141` | — | `DI2H034-darkwing-duck-s-ratcatcher.png` | ✓ |
| DI2H035 | The USS Swinetrek | Power Disc (Hexagonal) | The Muppets | `INF-4000143` | — | `DI2H035-the-uss-swinetrek.png` | ✓ |
| DI2H036 | Spider-Copter | Power Disc (Hexagonal) | Marvel | `INF-4000145` | — | `DI2H036-spider-copter.png` | ✓ |
| DI2H037 | Aerial Area Rug | Power Disc (Hexagonal) | Phineas and Ferb | `INF-4000146` | — | `DI2H037-aerial-area-rug.png` | ✓ |
| DI2H038 | Jack-O-Lantern's Glider | Power Disc (Hexagonal) | Marvel | `INF-4000147` | — | `DI2H038-jack-o-lantern-s-glider.png` | ✓ |
| DI2H039 | Spider-Buggy | Power Disc (Hexagonal) | Marvel | `INF-4000148` | — | `DI2H039-spider-buggy.png` | ✓ |
| DI2H040 | Jack Skellington's Reindeer | Power Disc (Hexagonal) | The Nightmare Before Christmas | `INF-4000149` | — | `DI2H040-jack-skellington-s-reindeer.png` | ✓ |
| DI2H041 | Fantasyland Carousel Horse | Power Disc (Hexagonal) | Disney Parks | `INF-4000150` | — | `DI2H041-fantasyland-carousel-horse.png` | ✓ |
| DI2H042 | Odin's Horse | Power Disc (Hexagonal) | Marvel | `INF-4000151` | — | `DI2H042-odin-s-horse.png` | ✓ |
| DI2H043 | Gus the Mule | Power Disc (Hexagonal) | Gus | `INF-4000152` | — | `DI2H043-gus-the-mule.png` | ✓ |
| DI2H044 | Darkwing Duck's Grappling Gun | Power Disc (Hexagonal) | Darkwing Duck | `INF-4000154` | — | `DI2H044-darkwing-duck-s-grappling-gun.png` | ✓ |
| DI2H045 | Ghost Rider's Chain Whip | Power Disc (Hexagonal) | Marvel | `INF-4000156` | — | `DI2H045-ghost-rider-s-chain-whip.png` | ✓ |
| DI2H046 | Lew Zealand's Boomerang Fish | Power Disc (Hexagonal) | The Muppets | `INF-4000157` | — | `DI2H046-lew-zealand-s-boomerang-fish.png` | ✓ |
| DI2H047 | Sergeant Calhoun's Blaster | Power Disc (Hexagonal) | Wreck-It Ralph | `INF-4000158` | — | `DI2H047-sergeant-calhoun-s-blaster.png` | ✓ |
| DI2H048 | Falcon's Wings | Power Disc (Hexagonal) | Marvel | `INF-4000160` | — | `DI2H048-falcon-s-wings.png` | ✓ |
| DI2H049 | Mabel's Kittens for Fists | Power Disc (Hexagonal) | Gravity Falls | `INF-4000161` | — | `DI2H049-mabel-s-kittens-for-fists.png` | ✓ |
| DI2H050 | Jim Hawkins' Solar Board | Power Disc (Hexagonal) | Treasure Planet | `INF-4000162` | — | `DI2H050-jim-hawkins-solar-board.png` | ✓ |
| DI2H051 | Black Panther's Vibranium Knives | Power Disc (Hexagonal) | Marvel | `INF-4000163` | — | `DI2H051-black-panther-s-vibranium-knives.png` | ✓ |
| DI2H052 | Cloak of Levitation | Power Disc (Hexagonal) | Marvel | `INF-4000164` | — | `DI2H052-cloak-of-levitation.png` | ✓ |
| DI2H053 | Aladdin's Magic Carpet | Power Disc (Hexagonal) | Aladdin | `INF-4000165` | — | `DI2H053-aladdin-s-magic-carpet.png` | ✓ |
| DI2H054 | Honey Lemon's Ice Capsules | Power Disc (Hexagonal) | Big Hero 6 | `INF-4000166` | — | `DI2H054-honey-lemon-s-ice-capsules.png` | ✓ |
| DI2H055 | Jasmine's Palace View | Power Disc (Hexagonal) | Aladdin | `INF-4000167` | — | `DI2H055-jasmine-s-palace-view.png` | ✓ |
| DI2H056 | Lola | Power Disc (Hexagonal) | Marvel | `INF-4000193` | — | `DI2H056-lola.png` | ✓ |
| DI2H057 | Spider-Cycle | Power Disc (Hexagonal) | Marvel | `INF-4000194` | — | `DI2H057-spider-cycle.png` | ✓ |
| DI2H058 | The Avenjet | Power Disc (Hexagonal) | Marvel | `INF-4000195` | — | `DI2H058-the-avenjet.png` | ✓ |
| DI2H059 | Spider-Glider | Power Disc (Hexagonal) | Marvel | `INF-4000196` | — | `DI2H059-spider-glider.png` | ✓ |
| DI2H060 | Light Cycle | Power Disc (Hexagonal) | TRON | `INF-4000197` | — | `DI2H060-light-cycle.png` | ✓ |
| DI2H061 | Light Jet | Power Disc (Hexagonal) | TRON | `INF-4000198` | — | `DI2H061-light-jet.png` | ✓ |
| DI2K001 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: PlayStation 3 | Starter Pack | Marvel | — | PlayStation 3 | `DI2K001-disney-infinity-2-0-marvel-super-heroes-starter-pack-playstation-3.png` | — |
| DI2K002 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: PlayStation 4 | Starter Pack | Marvel | — | PlayStation 4 | `DI2K002-disney-infinity-2-0-marvel-super-heroes-starter-pack-playstation-4.png` | — |
| DI2K003 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: Xbox 360 | Starter Pack | Marvel | — | Xbox 360 | `DI2K003-disney-infinity-2-0-marvel-super-heroes-starter-pack-xbox-360.png` | — |
| DI2K004 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: Xbox One | Starter Pack | Marvel | — | Xbox One | `DI2K004-disney-infinity-2-0-marvel-super-heroes-starter-pack-xbox-one.png` | — |
| DI2K005 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: Wii U | Starter Pack | Marvel | — | Wii U | `DI2K005-disney-infinity-2-0-marvel-super-heroes-starter-pack-wii-u.png` | — |
| DI2K006 | Disney Infinity 2.0 Marvel Super Heroes Starter Pack: PC | Starter Pack | Marvel | — | PC | `DI2K006-disney-infinity-2-0-marvel-super-heroes-starter-pack-pc.png` | — |
| DI2K007 | Disney Infinity 2.0 Starter Pack: PlayStation Vita | Starter Pack | Marvel | — | PlayStation Vita | `DI2K007-disney-infinity-2-0-starter-pack-playstation-vita.png` | — |
| DI2K008 | Disney Infinity 2.0 Toy Box Starter Pack: PlayStation 3 | Starter Pack | Lilo & Stitch, Brave | — | PlayStation 3 | `DI2K008-disney-infinity-2-0-toy-box-starter-pack-playstation-3.png` | — |
| DI2K009 | Disney Infinity 2.0 Toy Box Starter Pack: PlayStation 4 | Starter Pack | Lilo & Stitch, Brave | — | PlayStation 4 | `DI2K009-disney-infinity-2-0-toy-box-starter-pack-playstation-4.png` | — |
| DI2K010 | Disney Infinity 2.0 Toy Box Starter Pack: Xbox 360 | Starter Pack | Lilo & Stitch, Brave | — | Xbox 360 | `DI2K010-disney-infinity-2-0-toy-box-starter-pack-xbox-360.png` | — |
| DI2K011 | Disney Infinity 2.0 Toy Box Starter Pack: Xbox One | Starter Pack | Lilo & Stitch, Brave | — | Xbox One | `DI2K011-disney-infinity-2-0-toy-box-starter-pack-xbox-one.png` | — |
| DI2K012 | Disney Infinity 2.0 Toy Box Starter Pack: Wii U | Starter Pack | Lilo & Stitch, Brave | — | Wii U | `DI2K012-disney-infinity-2-0-toy-box-starter-pack-wii-u.png` | — |
| DI2P001 | Marvel's The Avengers Play Set | Play Set | Marvel | `INF-2000100` | — | `DI2P001-marvel-s-the-avengers-play-set.png` | ✓ |
| DI2P002 | Marvel's Spider-Man Play Set | Play Set | Marvel | `INF-2000101` | — | `DI2P002-marvel-s-spider-man-play-set.png` | ✓ |
| DI2P003 | Marvel's Guardians of the Galaxy Play Set | Play Set | Marvel | `INF-2000102` | — | `DI2P003-marvel-s-guardians-of-the-galaxy-play-set.png` | ✓ |
| DI2R001 | S.H.I.E.L.D. Helicarrier Strike | Power Disc (Round) | Marvel | `INF-3000168` | — | `DI2R001-s-h-i-e-l-d-helicarrier-strike.png` | ✓ |
| DI2R002 | Zeus' Thunderbolts | Power Disc (Round) | Hercules | `INF-3000169` | — | `DI2R002-zeus-thunderbolts.png` | ✓ |
| DI2R003 | King Louie's Monkeys | Power Disc (Round) | The Jungle Book | `INF-3000170` | — | `DI2R003-king-louie-s-monkeys.png` | ✓ |
| DI2R004 | Infinity Gauntlet | Power Disc (Round) | Marvel | `INF-3000171` | — | `DI2R004-infinity-gauntlet.png` | ✓ |
| DI2R005 | Sorcerer Supreme | Power Disc (Round) | Marvel | `INF-3000173` | — | `DI2R005-sorcerer-supreme.png` | ✓ |
| DI2R006 | Maleficent's Spell Cast | Power Disc (Round) | Sleeping Beauty | `INF-3000174` | — | `DI2R006-maleficent-s-spell-cast.png` | ✓ |
| DI2R007 | Chernabog's Spirit Cyclone | Power Disc (Round) | Fantasia | `INF-3000175` | — | `DI2R007-chernabog-s-spirit-cyclone.png` | ✓ |
| DI2R008 | Marvel Team-Up: Captain Marvel | Power Disc (Round) | Marvel | `INF-3000176` | — | `DI2R008-marvel-team-up-captain-marvel.png` | ✓ |
| DI2R009 | Marvel Team-Up: Iron Patriot | Power Disc (Round) | Marvel | `INF-3000177` | — | `DI2R009-marvel-team-up-iron-patriot.png` | ✓ |
| DI2R010 | Marvel Team-Up: Ant-Man | Power Disc (Round) | Marvel | `INF-3000178` | — | `DI2R010-marvel-team-up-ant-man.png` | ✓ |
| DI2R011 | Marvel Team-Up: White Tiger | Power Disc (Round) | Marvel | `INF-3000179` | — | `DI2R011-marvel-team-up-white-tiger.png` | ✓ |
| DI2R012 | Marvel Team-Up: Yondu | Power Disc (Round) | Marvel | `INF-3000180` | — | `DI2R012-marvel-team-up-yondu.png` | ✓ |
| DI2R013 | Marvel Team-Up: Winter Soldier | Power Disc (Round) | Marvel | `INF-3000181` | — | `DI2R013-marvel-team-up-winter-soldier.png` | ✓ |
| DI2R014 | Stark Arc Reactor | Power Disc (Round) | Marvel | `INF-3000182` | — | `DI2R014-stark-arc-reactor.png` | ✓ |
| DI2R015 | Gamma Rays | Power Disc (Round) | Marvel | `INF-3000183` | — | `DI2R015-gamma-rays.png` | ✓ |
| DI2R016 | Alien Symbiote | Power Disc (Round) | Marvel | `INF-3000184` | — | `DI2R016-alien-symbiote.png` | ✓ |
| DI2R017 | All for One | Power Disc (Round) | Mickey Mouse | `INF-3000185` | — | `DI2R017-all-for-one.png` | ✓ |
| DI2R018 | Sandy Claws Surprise | Power Disc (Round) | The Nightmare Before Christmas | `INF-3000186` | — | `DI2R018-sandy-claws-surprise.png` | ✓ |
| DI2R019 | Glory Days | Power Disc (Round) | The Incredibles | `INF-3000187` | — | `DI2R019-glory-days.png` | ✓ |
| DI2R020 | Cursed Pirate Gold | Power Disc (Round) | Pirates of the Caribbean | `INF-3000188` | — | `DI2R020-cursed-pirate-gold.png` | ✓ |
| DI2R021 | Sentinel of Liberty | Power Disc (Round) | Marvel | `INF-3000189` | — | `DI2R021-sentinel-of-liberty.png` | ✓ |
| DI2R022 | The Immortal Iron Fist | Power Disc (Round) | Marvel | `INF-3000190` | — | `DI2R022-the-immortal-iron-fist.png` | ✓ |
| DI2R023 | Space Armor | Power Disc (Round) | Marvel | `INF-3000191` | — | `DI2R023-space-armor.png` | ✓ |
| DI2R024 | Rags to Riches | Power Disc (Round) | Aladdin | `INF-3000192` | — | `DI2R024-rags-to-riches.png` | ✓ |
| DI2R025 | Ultimate Falcon | Power Disc (Round) | Marvel | `INF-3000193` | — | `DI2R025-ultimate-falcon.png` | ✓ |
| DI2T001 | Aladdin Toy Box Pack | Toy Box Pack | Aladdin | — | — | `DI2T001-aladdin-toy-box-pack.png` | — |

### Disney Infinity 3.0 (109)

| Set number | Name | Type | Franchise | Model number | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|
| DI3B001 | Inside Out Play Set Pack | Play Set Pack | Inside Out | — | — | `DI3B001-inside-out-play-set-pack.png` | — |
| DI3B002 | Star Wars: Rise Against the Empire Play Set Pack | Play Set Pack | Star Wars | — | — | `DI3B002-star-wars-rise-against-the-empire-play-set-pack.png` | — |
| DI3B003 | Star Wars: The Force Awakens Play Set Pack | Play Set Pack | Star Wars | — | — | `DI3B003-star-wars-the-force-awakens-play-set-pack.png` | — |
| DI3B004 | Marvel Battlegrounds Play Set Pack | Play Set Pack | Marvel | — | — | `DI3B004-marvel-battlegrounds-play-set-pack.png` | — |
| DI3B005 | Finding Dory Play Set Pack | Play Set Pack | Finding Nemo | — | — | `DI3B005-finding-dory-play-set-pack.png` | — |
| DI3D001 | Tomorrowland Power Disc Pack | Power Disc Pack | Tomorrowland | — | — | `DI3D001-tomorrowland-power-disc-pack.png` | — |
| DI3D002 | Twilight of the Republic Power Disc Pack | Power Disc Pack | Star Wars | — | — | `DI3D002-twilight-of-the-republic-power-disc-pack.png` | — |
| DI3D003 | Rise Against the Empire Power Disc Pack | Power Disc Pack | Star Wars | — | — | `DI3D003-rise-against-the-empire-power-disc-pack.png` | — |
| DI3D004 | The Good Dinosaur Power Disc Pack | Power Disc Pack | The Good Dinosaur | — | — | `DI3D004-the-good-dinosaur-power-disc-pack.png` | — |
| DI3D005 | Star Wars: The Force Awakens Power Disc Pack | Power Disc Pack | Star Wars | — | — | `DI3D005-star-wars-the-force-awakens-power-disc-pack.png` | — |
| DI3D006 | Marvel Battlegrounds Power Disc Pack | Power Disc Pack | Marvel | — | — | `DI3D006-marvel-battlegrounds-power-disc-pack.png` | — |
| DI3D007 | Zootopia Power Disc Pack | Power Disc Pack | Zootopia | — | — | `DI3D007-zootopia-power-disc-pack.png` | — |
| DI3F001 | Sam Flynn | Figure | TRON | `INF-1000150` | — | `DI3F001-sam-flynn.png` | ✓ |
| DI3F002 | Quorra | Figure | TRON | `INF-1000151` | — | `DI3F002-quorra.png` | ✓ |
| DI3F003 | Anakin Skywalker | Figure | Star Wars | `INF-1000200` | — | `DI3F003-anakin-skywalker.png` | ✓ |
| DI3F004 | Obi-Wan Kenobi | Figure | Star Wars | `INF-1000201` | — | `DI3F004-obi-wan-kenobi.png` | ✓ |
| DI3F005 | Yoda | Figure | Star Wars | `INF-1000202` | — | `DI3F005-yoda.png` | ✓ |
| DI3F006 | Ahsoka Tano | Figure | Star Wars | `INF-1000203` | — | `DI3F006-ahsoka-tano.png` | ✓ |
| DI3F007 | Darth Maul | Figure | Star Wars | `INF-1000204` | — | `DI3F007-darth-maul.png` | ✓ |
| DI3F008 | Luke Skywalker | Figure | Star Wars | `INF-1000206` | — | `DI3F008-luke-skywalker.png` | ✓ |
| DI3F009 | Han Solo | Figure | Star Wars | `INF-1000207` | — | `DI3F009-han-solo.png` | ✓ |
| DI3F010 | Princess Leia | Figure | Star Wars | `INF-1000208` | — | `DI3F010-princess-leia.png` | ✓ |
| DI3F011 | Chewbacca | Figure | Star Wars | `INF-1000209` | — | `DI3F011-chewbacca.png` | ✓ |
| DI3F012 | Darth Vader | Figure | Star Wars | `INF-1000210` | — | `DI3F012-darth-vader.png` | ✓ |
| DI3F013 | Boba Fett | Figure | Star Wars | `INF-1000211` | — | `DI3F013-boba-fett.png` | ✓ |
| DI3F014 | Ezra Bridger | Figure | Star Wars | `INF-1000212` | — | `DI3F014-ezra-bridger.png` | ✓ |
| DI3F015 | Kanan Jarrus | Figure | Star Wars | `INF-1000213` | — | `DI3F015-kanan-jarrus.png` | ✓ |
| DI3F016 | Sabine Wren | Figure | Star Wars | `INF-1000214` | — | `DI3F016-sabine-wren.png` | ✓ |
| DI3F017 | Zeb Orrelios | Figure | Star Wars | `INF-1000215` | — | `DI3F017-zeb-orrelios.png` | ✓ |
| DI3F018 | Joy | Figure | Inside Out | `INF-1000216` | — | `DI3F018-joy.png` | ✓ |
| DI3F019 | Anger | Figure | Inside Out | `INF-1000217` | — | `DI3F019-anger.png` | ✓ |
| DI3F020 | Fear | Figure | Inside Out | `INF-1000218` | — | `DI3F020-fear.png` | ✓ |
| DI3F021 | Sadness | Figure | Inside Out | `INF-1000219` | — | `DI3F021-sadness.png` | ✓ |
| DI3F022 | Disgust | Figure | Inside Out | `INF-1000220` | — | `DI3F022-disgust.png` | ✓ |
| DI3F023 | Mickey Mouse | Figure | Mickey Mouse | `INF-1000221` | — | `DI3F023-mickey-mouse.png` | ✓ |
| DI3F024 | Minnie Mouse | Figure | Mickey Mouse | `INF-1000222` | — | `DI3F024-minnie-mouse.png` | ✓ |
| DI3F025 | Mulan | Figure | Mulan | `INF-1000223` | — | `DI3F025-mulan.png` | ✓ |
| DI3F026 | Olaf | Figure | Frozen | `INF-1000224` | — | `DI3F026-olaf.png` | ✓ |
| DI3F027 | Vision | Figure | Marvel | `INF-1000225` | — | `DI3F027-vision.png` | ✓ |
| DI3F028 | Ultron | Figure | Marvel | `INF-1000226` | — | `DI3F028-ultron.png` | ✓ |
| DI3F029 | Ant-Man | Figure | Marvel | `INF-1000227` | — | `DI3F029-ant-man.png` | ✓ |
| DI3F030 | Captain America - The First Avenger | Figure | Marvel | `INF-1000229` | — | `DI3F030-captain-america-the-first-avenger.png` | ✓ |
| DI3F031 | Finn | Figure | Star Wars | `INF-1000230` | — | `DI3F031-finn.png` | ✓ |
| DI3F032 | Kylo Ren | Figure | Star Wars | `INF-1000231` | — | `DI3F032-kylo-ren.png` | ✓ |
| DI3F033 | Poe Dameron | Figure | Star Wars | `INF-1000232` | — | `DI3F033-poe-dameron.png` | ✓ |
| DI3F034 | Rey | Figure | Star Wars | `INF-1000233` | — | `DI3F034-rey.png` | ✓ |
| DI3F035 | Spot | Figure | The Good Dinosaur | `INF-1000235` | — | `DI3F035-spot.png` | ✓ |
| DI3F036 | Nick Wilde | Figure | Zootopia | `INF-1000236` | — | `DI3F036-nick-wilde.png` | ✓ |
| DI3F037 | Judy Hopps | Figure | Zootopia | `INF-1000237` | — | `DI3F037-judy-hopps.png` | ✓ |
| DI3F038 | Hulkbuster | Figure | Marvel | `INF-1000238` | — | `DI3F038-hulkbuster.png` | ✓ |
| DI3F039 | Black Panther | Figure | Marvel | `INF-1000246` | — | `DI3F039-black-panther.png` | ✓ |
| DI3F040 | Nemo | Figure | Finding Nemo | `INF-1000300` | — | `DI3F040-nemo.png` | ✓ |
| DI3F041 | Dory | Figure | Finding Nemo | `INF-1000301` | — | `DI3F041-dory.png` | ✓ |
| DI3F042 | Baloo | Figure | The Jungle Book | `INF-1000302` | — | `DI3F042-baloo.png` | ✓ |
| DI3F043 | Alice | Figure | Alice in Wonderland | `INF-1000303` | — | `DI3F043-alice.png` | ✓ |
| DI3F044 | Mad Hatter | Figure | Alice in Wonderland | `INF-1000304` | — | `DI3F044-mad-hatter.png` | ✓ |
| DI3F045 | Time | Figure | Alice in Wonderland | `INF-1000305` | — | `DI3F045-time.png` | ✓ |
| DI3F046 | Peter Pan | Figure | Peter Pan | `INF-1000306` | — | `DI3F046-peter-pan.png` | ✓ |
| DI3G001 | Marvel Battlegrounds | Toy Box Game | Marvel | `INF-2000204` | — | `DI3G001-marvel-battlegrounds.png` | ✓ |
| DI3G002 | Toy Box Speedway | Toy Box Game | Disney Infinity | `INF-2000205` | — | `DI3G002-toy-box-speedway.png` | ✓ |
| DI3G003 | Toy Box Takeover | Toy Box Game | Disney Infinity | `INF-2000206` | — | `DI3G003-toy-box-takeover.png` | ✓ |
| DI3H001 | Retro Ray Gun | Power Disc (Hexagonal) | Tomorrowland | `INF-4000201` | — | `DI3H001-retro-ray-gun.png` | ✓ |
| DI3H002 | Tomorrowland Futurescape | Power Disc (Hexagonal) | Tomorrowland | `INF-4000202` | — | `DI3H002-tomorrowland-futurescape.png` | ✓ |
| DI3H003 | Tomorrowland Stratosphere | Power Disc (Hexagonal) | Tomorrowland | `INF-4000203` | — | `DI3H003-tomorrowland-stratosphere.png` | ✓ |
| DI3H004 | Skies Over Felucia | Power Disc (Hexagonal) | Star Wars | `INF-4000204` | — | `DI3H004-skies-over-felucia.png` | ✓ |
| DI3H005 | Forests of Felucia | Power Disc (Hexagonal) | Star Wars | `INF-4000205` | — | `DI3H005-forests-of-felucia.png` | ✓ |
| DI3H006 | General Grievous' Wheel Bike | Power Disc (Hexagonal) | Star Wars | `INF-4000207` | — | `DI3H006-general-grievous-wheel-bike.png` | ✓ |
| DI3H007 | Slave I Flyer | Power Disc (Hexagonal) | Star Wars | `INF-4000210` | — | `DI3H007-slave-i-flyer.png` | ✓ |
| DI3H008 | Y-Wing Fighter | Power Disc (Hexagonal) | Star Wars | `INF-4000211` | — | `DI3H008-y-wing-fighter.png` | ✓ |
| DI3H009 | Arlo | Power Disc (Hexagonal) | The Good Dinosaur | `INF-4000212` | — | `DI3H009-arlo.png` | ✓ |
| DI3H010 | Nash | Power Disc (Hexagonal) | The Good Dinosaur | `INF-4000213` | — | `DI3H010-nash.png` | ✓ |
| DI3H011 | Butch | Power Disc (Hexagonal) | The Good Dinosaur | `INF-4000214` | — | `DI3H011-butch.png` | ✓ |
| DI3H012 | Ramsey | Power Disc (Hexagonal) | The Good Dinosaur | `INF-4000215` | — | `DI3H012-ramsey.png` | ✓ |
| DI3H013 | Stars Over Sahara Square | Power Disc (Hexagonal) | Zootopia | `INF-4000220` | — | `DI3H013-stars-over-sahara-square.png` | ✓ |
| DI3H014 | Sahara Square Sands | Power Disc (Hexagonal) | Zootopia | `INF-4000221` | — | `DI3H014-sahara-square-sands.png` | ✓ |
| DI3H015 | Ghost Rider's Motorcycle | Power Disc (Hexagonal) | Marvel | `INF-4000224` | — | `DI3H015-ghost-rider-s-motorcycle.png` | ✓ |
| DI3H016 | Quad Jumper | Power Disc (Hexagonal) | Star Wars | `INF-4000229` | — | `DI3H016-quad-jumper.png` | ✓ |
| DI3K001 | Disney Infinity 3.0 Starter Pack: PlayStation 3 | Starter Pack | Star Wars | — | PlayStation 3 | `DI3K001-disney-infinity-3-0-starter-pack-playstation-3.png` | — |
| DI3K002 | Disney Infinity 3.0 Starter Pack: PlayStation 4 | Starter Pack | Star Wars | — | PlayStation 4 | `DI3K002-disney-infinity-3-0-starter-pack-playstation-4.png` | — |
| DI3K003 | Disney Infinity 3.0 Starter Pack: Xbox 360 | Starter Pack | Star Wars | — | Xbox 360 | `DI3K003-disney-infinity-3-0-starter-pack-xbox-360.png` | — |
| DI3K004 | Disney Infinity 3.0 Starter Pack: Xbox One | Starter Pack | Star Wars | — | Xbox One | `DI3K004-disney-infinity-3-0-starter-pack-xbox-one.png` | — |
| DI3K005 | Disney Infinity 3.0 Starter Pack: Wii U | Starter Pack | Star Wars | — | Wii U | `DI3K005-disney-infinity-3-0-starter-pack-wii-u.png` | — |
| DI3K006 | Disney Infinity 3.0 Starter Pack: PC | Starter Pack | Star Wars | — | PC | `DI3K006-disney-infinity-3-0-starter-pack-pc.png` | — |
| DI3K007 | Disney Infinity 3.0 Starter Pack: Apple TV | Starter Pack | Star Wars | — | Apple TV | `DI3K007-disney-infinity-3-0-starter-pack-apple-tv.png` | — |
| DI3L001 | Light FX Anakin Skywalker | Light FX Figure | Star Wars | `INF-1000239` | — | `DI3L001-light-fx-anakin-skywalker.png` | ✓ |
| DI3L002 | Light FX Obi-Wan Kenobi | Light FX Figure | Star Wars | `INF-1000240` | — | `DI3L002-light-fx-obi-wan-kenobi.png` | ✓ |
| DI3L003 | Light FX Yoda | Light FX Figure | Star Wars | `INF-1000241` | — | `DI3L003-light-fx-yoda.png` | ✓ |
| DI3L004 | Light FX Luke Skywalker | Light FX Figure | Star Wars | `INF-1000242` | — | `DI3L004-light-fx-luke-skywalker.png` | ✓ |
| DI3L005 | Light FX Darth Vader | Light FX Figure | Star Wars | `INF-1000243` | — | `DI3L005-light-fx-darth-vader.png` | ✓ |
| DI3L006 | Light FX Kanan Jarrus | Light FX Figure | Star Wars | `INF-1000244` | — | `DI3L006-light-fx-kanan-jarrus.png` | ✓ |
| DI3L007 | Light FX Kylo Ren | Light FX Figure | Star Wars | `INF-1000245` | — | `DI3L007-light-fx-kylo-ren.png` | ✓ |
| DI3P001 | Inside Out Play Set | Play Set | Inside Out | `INF-2000200` | — | `DI3P001-inside-out-play-set.png` | ✓ |
| DI3P002 | Star Wars: Twilight of the Republic Play Set | Play Set | Star Wars | `INF-2000201` | — | `DI3P002-star-wars-twilight-of-the-republic-play-set.png` | ✓ |
| DI3P003 | Star Wars: Rise Against the Empire Play Set | Play Set | Star Wars | `INF-2000202` | — | `DI3P003-star-wars-rise-against-the-empire-play-set.png` | ✓ |
| DI3P004 | Star Wars: The Force Awakens Play Set | Play Set | Star Wars | `INF-2000203` | — | `DI3P004-star-wars-the-force-awakens-play-set.png` | ✓ |
| DI3P005 | Finding Dory Play Set | Play Set | Finding Nemo | `INF-2000300` | — | `DI3P005-finding-dory-play-set.png` | ✓ |
| DI3R001 | Tomorrowland Time Bomb | Power Disc (Round) | Tomorrowland | `INF-3000200` | — | `DI3R001-tomorrowland-time-bomb.png` | ✓ |
| DI3R002 | Galactic Team-Up: Mace Windu | Power Disc (Round) | Star Wars | `INF-3000206` | — | `DI3R002-galactic-team-up-mace-windu.png` | ✓ |
| DI3R003 | Luke's Rebel Alliance Flight Suit Costume | Power Disc (Round) | Star Wars | `INF-3000209` | — | `DI3R003-luke-s-rebel-alliance-flight-suit-costume.png` | ✓ |
| DI3R004 | Finn's Stormtrooper Costume | Power Disc (Round) | Star Wars | `INF-3000216` | — | `DI3R004-finn-s-stormtrooper-costume.png` | ✓ |
| DI3R005 | Poe's Resistance Jacket | Power Disc (Round) | Star Wars | `INF-3000217` | — | `DI3R005-poe-s-resistance-jacket.png` | ✓ |
| DI3R006 | Resistance Tactical Strike | Power Disc (Round) | Star Wars | `INF-3000218` | — | `DI3R006-resistance-tactical-strike.png` | ✓ |
| DI3R007 | Officer Nick Wilde | Power Disc (Round) | Zootopia | `INF-3000222` | — | `DI3R007-officer-nick-wilde.png` | ✓ |
| DI3R008 | Meter Maid Judy | Power Disc (Round) | Zootopia | `INF-3000223` | — | `DI3R008-meter-maid-judy.png` | ✓ |
| DI3R009 | Darkhawk's Blast | Power Disc (Round) | Marvel | `INF-3000226` | — | `DI3R009-darkhawk-s-blast.png` | ✓ |
| DI3R010 | Cosmic Cube Blast | Power Disc (Round) | Marvel | `INF-3000227` | — | `DI3R010-cosmic-cube-blast.png` | ✓ |
| DI3R011 | Princess Leia's Boushh Disguise | Power Disc (Round) | Star Wars | `INF-3000228` | — | `DI3R011-princess-leia-s-boushh-disguise.png` | ✓ |
| DI3R012 | Nova Corps Strike | Power Disc (Round) | Marvel | `INF-3000230` | — | `DI3R012-nova-corps-strike.png` | ✓ |
| DI3R013 | King Mickey | Power Disc (Round) | Kingdom Hearts | `INF-3000231` | — | `DI3R013-king-mickey.png` | ✓ |

## LEGO Dimensions (67)

| Set number | Pack | Pack type | Franchise | Minifigures | Platform | Image filename | Image present |
|---|---|---|---|---|---|---|---|
| 71170 | LEGO Dimensions Starter Pack: PS3 | Starter Pack | DC Comics, The LEGO Movie, The Lord of the Rings | Batman, Wyldstyle, Gandalf | PlayStation 3 | `71170-lego-dimensions-starter-pack-ps3.png` | ✓ |
| 71171 | LEGO Dimensions Starter Pack: PS4 | Starter Pack | DC Comics, The LEGO Movie, The Lord of the Rings | Batman, Wyldstyle, Gandalf | PlayStation 4 | `71171-lego-dimensions-starter-pack-ps4.png` | ✓ |
| 71172 | LEGO Dimensions Starter Pack: Xbox One | Starter Pack | DC Comics, The LEGO Movie, The Lord of the Rings | Batman, Wyldstyle, Gandalf | Xbox One | `71172-lego-dimensions-starter-pack-xbox-one.png` | ✓ |
| 71173 | LEGO Dimensions Starter Pack: Xbox 360 | Starter Pack | DC Comics, The LEGO Movie, The Lord of the Rings | Batman, Wyldstyle, Gandalf | Xbox 360 | `71173-lego-dimensions-starter-pack-xbox-360.png` | ✓ |
| 71174 | LEGO Dimensions Starter Pack: Wii U | Starter Pack | DC Comics, The LEGO Movie, The Lord of the Rings | Batman, Wyldstyle, Gandalf | Wii U | `71174-lego-dimensions-starter-pack-wii-u.png` | ✓ |
| 71201 | Back to the Future Level Pack | Level Pack | Back to the Future | Marty McFly | — | `71201-back-to-the-future-level-pack.png` | ✓ |
| 71202 | Simpsons Level Pack | Level Pack | The Simpsons | Homer | — | `71202-simpsons-level-pack.png` | ✓ |
| 71203 | Portal 2 Level Pack | Level Pack | Portal 2 | Chell | — | `71203-portal-2-level-pack.png` | ✓ |
| 71204 | Doctor Who Level Pack | Level Pack | Doctor Who | Twelfth Doctor | — | `71204-doctor-who-level-pack.png` | ✓ |
| 71205 | Jurassic World Team Pack | Team Pack | Jurassic World | Owen Grady, ACU | — | `71205-jurassic-world-team-pack.png` | ✓ |
| 71206 | Scooby-Doo Team Pack | Team Pack | Scooby-Doo | Shaggy, Scooby-Doo | — | `71206-scooby-doo-team-pack.png` | ✓ |
| 71207 | Ninjago Team Pack | Team Pack | Ninjago | Kai, Cole | — | `71207-ninjago-team-pack.png` | ✓ |
| 71209 | DC Wonder Woman Fun Pack | Fun Pack | DC Comics | Wonder Woman | — | `71209-dc-wonder-woman-fun-pack.png` | ✓ |
| 71210 | DC Cyborg Fun Pack | Fun Pack | DC Comics | Cyborg | — | `71210-dc-cyborg-fun-pack.png` | ✓ |
| 71211 | Simpsons Bart Fun Pack | Fun Pack | The Simpsons | Bart | — | `71211-simpsons-bart-fun-pack.png` | ✓ |
| 71212 | LEGO Movie Emmet Fun Pack | Fun Pack | The LEGO Movie | Emmet | — | `71212-lego-movie-emmet-fun-pack.png` | ✓ |
| 71213 | LEGO Movie Bad Cop Fun Pack | Fun Pack | The LEGO Movie | Bad Cop | — | `71213-lego-movie-bad-cop-fun-pack.png` | ✓ |
| 71214 | LEGO Movie Benny Fun Pack | Fun Pack | The LEGO Movie | Benny | — | `71214-lego-movie-benny-fun-pack.png` | ✓ |
| 71215 | Ninjago Jay Fun Pack | Fun Pack | Ninjago | Jay | — | `71215-ninjago-jay-fun-pack.png` | ✓ |
| 71216 | Ninjago Nya Fun Pack | Fun Pack | Ninjago | Nya | — | `71216-ninjago-nya-fun-pack.png` | ✓ |
| 71217 | Ninjago Zane Fun Pack | Fun Pack | Ninjago | Zane | — | `71217-ninjago-zane-fun-pack.png` | ✓ |
| 71218 | Lord of the Rings Gollum Fun Pack | Fun Pack | The Lord of the Rings | Gollum | — | `71218-lord-of-the-rings-gollum-fun-pack.png` | ✓ |
| 71219 | Lord of the Rings Legolas Fun Pack | Fun Pack | The Lord of the Rings | Legolas | — | `71219-lord-of-the-rings-legolas-fun-pack.png` | ✓ |
| 71220 | Lord of the Rings Gimli Fun Pack | Fun Pack | The Lord of the Rings | Gimli | — | `71220-lord-of-the-rings-gimli-fun-pack.png` | ✓ |
| 71221 | Wizard of Oz Wicked Witch Fun Pack | Fun Pack | The Wizard of Oz | Wicked Witch | — | `71221-wizard-of-oz-wicked-witch-fun-pack.png` | ✓ |
| 71222 | Legends of Chima Laval Fun Pack | Fun Pack | Legends of Chima | Laval | — | `71222-legends-of-chima-laval-fun-pack.png` | ✓ |
| 71223 | Legends of Chima Cragger Fun Pack | Fun Pack | Legends of Chima | Cragger | — | `71223-legends-of-chima-cragger-fun-pack.png` | ✓ |
| 71227 | Simpsons Krusty Fun Pack | Fun Pack | The Simpsons | Krusty | — | `71227-simpsons-krusty-fun-pack.png` | ✓ |
| 71228 | Ghostbusters Level Pack | Level Pack | Ghostbusters | Peter Venkman | — | `71228-ghostbusters-level-pack.png` | ✓ |
| 71229 | DC Comics Team Pack | Team Pack | DC Comics | The Joker, Harley Quinn | — | `71229-dc-comics-team-pack.png` | ✓ |
| 71230 | Back to the Future Doc Brown Fun Pack | Fun Pack | Back to the Future | Doc Brown | — | `71230-back-to-the-future-doc-brown-fun-pack.png` | ✓ |
| 71231 | LEGO Movie Unikitty Fun Pack | Fun Pack | The LEGO Movie | Unikitty | — | `71231-lego-movie-unikitty-fun-pack.png` | ✓ |
| 71232 | Legends of Chima Eris Fun Pack | Fun Pack | Legends of Chima | Eris | — | `71232-legends-of-chima-eris-fun-pack.png` | ✓ |
| 71233 | Ghostbusters Stay Puft Fun Pack | Fun Pack | Ghostbusters | Stay Puft | — | `71233-ghostbusters-stay-puft-fun-pack.png` | ✓ |
| 71234 | Ninjago Sensei Wu Fun Pack | Fun Pack | Ninjago | Sensei Wu | — | `71234-ninjago-sensei-wu-fun-pack.png` | ✓ |
| 71235 | Midway Arcade Level Pack | Level Pack | Midway Arcade | Gamer Kid | — | `71235-midway-arcade-level-pack.png` | ✓ |
| 71236 | DC Superman Fun Pack | Fun Pack | DC Comics | Superman | — | `71236-dc-superman-fun-pack.png` | ✓ |
| 71237 | DC Aquaman Fun Pack | Fun Pack | DC Comics | Aquaman | — | `71237-dc-aquaman-fun-pack.png` | ✓ |
| 71238 | Doctor Who Cyberman Fun Pack | Fun Pack | Doctor Who | Cyberman | — | `71238-doctor-who-cyberman-fun-pack.png` | ✓ |
| 71239 | Ninjago Lloyd Fun Pack | Fun Pack | Ninjago | Lloyd Garmadon | — | `71239-ninjago-lloyd-fun-pack.png` | ✓ |
| 71240 | DC Bane Fun Pack | Fun Pack | DC Comics | Bane | — | `71240-dc-bane-fun-pack.png` | ✓ |
| 71241 | Ghostbusters Slimer Fun Pack | Fun Pack | Ghostbusters | Slimer | — | `71241-ghostbusters-slimer-fun-pack.png` | ✓ |
| 71242 | Ghostbusters (2016) Story Pack | Story Pack | Ghostbusters (2016) | Abby Yates | — | `71242-ghostbusters-2016-story-pack.png` | ✓ |
| 71244 | Sonic the Hedgehog Level Pack | Level Pack | Sonic the Hedgehog | Sonic the Hedgehog | — | `71244-sonic-the-hedgehog-level-pack.png` | ✓ |
| 71245 | Adventure Time Level Pack | Level Pack | Adventure Time | Finn the Human | — | `71245-adventure-time-level-pack.png` | ✓ |
| 71246 | Adventure Time Team Pack | Team Pack | Adventure Time | Jake the Dog, Lumpy Space Princess | — | `71246-adventure-time-team-pack.png` | ✓ |
| 71247 | Harry Potter Team Pack | Team Pack | Harry Potter | Harry Potter, Lord Voldemort | — | `71247-harry-potter-team-pack.png` | ✓ |
| 71248 | Mission Impossible Level Pack | Level Pack | Mission: Impossible | Ethan Hunt | — | `71248-mission-impossible-level-pack.png` | ✓ |
| 71251 | The A-Team B.A. Baracus Fun Pack | Fun Pack | The A-Team | B.A. Baracus | — | `71251-the-a-team-b-a-baracus-fun-pack.png` | ✓ |
| 71253 | Fantastic Beasts and Where to Find Them Story Pack | Story Pack | Fantastic Beasts | Newt Scamander | — | `71253-fantastic-beasts-and-where-to-find-them-story-pack.png` | ✓ |
| 71255 | Teen Titans Go! Team Pack | Team Pack | Teen Titans Go! | Beast Boy, Raven | — | `71255-teen-titans-go-team-pack.png` | ✓ |
| 71256 | Gremlins Team Pack | Team Pack | Gremlins | Gizmo, Stripe | — | `71256-gremlins-team-pack.png` | ✓ |
| 71257 | Tina Goldstein Fun Pack | Fun Pack | Fantastic Beasts | Tina Goldstein | — | `71257-tina-goldstein-fun-pack.png` | ✓ |
| 71258 | E.T. The Extra-Terrestrial Fun Pack | Fun Pack | E.T. the Extra-Terrestrial | E.T. | — | `71258-e-t-the-extra-terrestrial-fun-pack.png` | ✓ |
| 71264 | The LEGO Batman Movie Story Pack | Story Pack | The LEGO Batman Movie | Batgirl, Robin | — | `71264-the-lego-batman-movie-story-pack.png` | ✓ |
| 71266 | LEGO City: Undercover Chase McCain Fun Pack | Fun Pack | LEGO City Undercover | Chase McCain | — | `71266-lego-city-undercover-chase-mccain-fun-pack.png` | ✓ |
| 71267 | The Goonies Level Pack | Level Pack | The Goonies | Sloth | — | `71267-the-goonies-level-pack.png` | ✓ |
| 71285 | Adventure Time Marceline Fun Pack | Fun Pack | Adventure Time | Marceline the Vampire Queen | — | `71285-adventure-time-marceline-fun-pack.png` | ✓ |
| 71286 | Knight Rider Michael Knight Fun Pack | Fun Pack | Knight Rider | Michael Knight | — | `71286-knight-rider-michael-knight-fun-pack.png` | ✓ |
| 71287 | Starfire Fun Pack | Fun Pack | Teen Titans Go! | Starfire | — | `71287-starfire-fun-pack.png` | ✓ |
| 71340 | DC Supergirl Polybag | Polybag / Promo | DC Comics | Supergirl | — | `71340-dc-supergirl-polybag.png` | ✓ |
| 71342 | DC Green Arrow Polybag | Polybag / Promo | DC Comics | Green Arrow | — | `71342-dc-green-arrow-polybag.png` | ✓ |
| 71343 | The Powerpuff Girls Buttercup Fun Pack | Fun Pack | The Powerpuff Girls | Buttercup | — | `71343-the-powerpuff-girls-buttercup-fun-pack.png` | ✓ |
| 71344 | The LEGO Batman Movie Fun Pack | Fun Pack | The LEGO Batman Movie | Excalibur Batman | — | `71344-the-lego-batman-movie-fun-pack.png` | ✓ |
| 71346 | The Powerpuff Girls Team Pack | Team Pack | The Powerpuff Girls | Blossom, Bubbles | — | `71346-the-powerpuff-girls-team-pack.png` | ✓ |
| 71348 | Hermione Fun Pack | Fun Pack | Harry Potter | Hermione Granger | — | `71348-hermione-fun-pack.png` | ✓ |
| 71349 | Beetlejuice Fun Pack | Fun Pack | Beetlejuice | Betelgeuse | — | `71349-beetlejuice-fun-pack.png` | ✓ |
