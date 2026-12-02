# Epic Store Sync

**Settings → Epic Store Sync** lists every game your Epic Games Store account owns, matched to
IGDB, the same way GOG Sync does for GOG. Nothing is added to your collection until you
**Sync** a row (or **Sync all**): a game becomes an owned **Digital, Epic Games Store** copy on
the platform shown in its **Platform** column. Epic doesn't share playtime, so there's no
playtime to bring over. DLC, add-ons and Unreal Engine assets are left out.

## Connecting your Epic account

Epic has no API keys, so VGT signs in to your account the same way the open-source Epic
launchers do (Legendary, Heroic):

1. Open **Settings → Integrations → Epic Games Store** and click **Sign in to Epic Games**.
   Epic's sign-in opens in a popup.
2. Sign in. Epic then shows a short page of text starting with `{` and containing
   `"authorizationCode"`.
3. Select all of that text, copy it and paste it into the field in VGT. VGT connects straight
   away and closes the popup. (Pasting only the `authorizationCode` value works too.)

Each code works only once, and only for a few minutes. If connecting fails, sign in again and
paste the new page. **Disconnect** forgets the sign-in; your Epic Store Sync list, ignores and
links stay.

Then click **Run Import** on the Epic Store Sync page. The import fetches your library and
matches it to IGDB; it never changes your collection on its own. Running Import again re-matches
every row still showing **No catalog match**.

## How games are matched

Each step only looks at the games the earlier ones didn't match, and a title only matches when
exactly one game fits (two IGDB games with the same name are left for you to choose):

1. IGDB's own Epic Games Store listings, by store title.
2. IGDB's edition records, so *Forza Horizon 5 Premium Edition* becomes that edition, the way
   VGT keeps editions as their own games.
3. IGDB's games of their own (main games, standalone expansions, remakes, remasters and ports).
   Punctuation doesn't matter here: "Forza Horizon 5 Premium Edition" and "Forza Horizon 5:
   Premium Edition" are the same title.
4. The title with an edition word that never names another game removed: *Game of the Year*,
   *GOTY*, *Deluxe*, *Gold*, *Ultimate* and *Collector's Edition*, and the "Sid Meier's"
   prefix. *Remastered*, *Definitive*, *Enhanced*, *Director's Cut* and *Special Edition* are
   never removed, because they're often a different game in IGDB.
5. A game you added by hand with exactly the same name, when there's only one.

Some games Epic's catalog doesn't describe properly still show up, named from your library.

## Platforms

Each row's **Platform** column shows where its copy goes: PC (Microsoft Windows) for most games,
or the Android, iOS or Mac platform when your Epic library says you own it only there.

A game Epic sells as separate listings, like *112 Operator* on PC and on Android, shows one row
per listing, both linked to the same game, and each syncs its own copy on its own platform. For
any other game, the Epic copy counts wherever it is: if you move a synced copy to another
platform, the row stays **Up to date**.

## The list

- **Hide synced** is on to begin with; **Ignored only** shows just the rows you ignored.
- **Sync all** syncs every row that's ready, after a confirmation.

## Games IGDB doesn't match

An unmatched row shows **No catalog match** and offers:

- **Link to a game in your library**, to point it at a game you already have in VGT, or create a
  new game from that dialog.
- **Add as custom game**, which opens the custom game form filled in with the game's name and
  Epic box art, and links the new game to the row.

## Starting over

**Reset Epic import** (Settings → Integrations → Epic Games Store) deletes the whole Epic Store
Sync list, ignored and unmatched rows included, so the next Import fetches everything again.
Games and copies already in your library aren't touched.

## Please note

- **Unofficial sign-in.** Epic doesn't offer a public API for this. VGT uses the Epic Games
  launcher's sign-in, like other third-party launchers, so Epic could change or block it at any
  time.
- **Sign-ins expire.** Epic's sign-in lasts a limited time between uses. If **Run Import** says
  the sign-in has expired, sign in again on the Integrations page.
- **No wishlist.** Epic doesn't let other apps read your Epic wishlist, so wishlisted games have
  to be added by hand.
- **The sign-in token is stored on the server.** It's kept in VGT's database as plain text, never
  sent to the browser and never included in backups. Treat the database (and any copy of it) as
  sensitive, and use **Disconnect** if you stop using Epic Store Sync.
