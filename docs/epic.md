# Epic Store Sync

**Settings → Epic Store Sync** lists every game your Epic Games Store account owns, matched to
IGDB, the same way GOG Sync does for GOG. Nothing is added to your collection until you
**Sync** a row: a game becomes an owned **PC, Digital, Epic Games Store** copy. Epic doesn't
share playtime, so there's no playtime to bring over. DLC, add-ons and Unreal Engine assets are
left out.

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
matches it to IGDB's Epic Games Store entries by each game's store title; it never changes your
collection on its own. Running Import again re-matches every row still showing **No catalog
match**.

## Games IGDB doesn't match

IGDB doesn't map every Epic game. An unmatched row shows **No catalog match** and offers:

- **Link to a game in your library**, to point it at a game you already have in VGT.
- **Add as custom game**, which opens the custom game form filled in with the game's name and
  Epic box art, and links the new game to the row.

## Please note

- **Unofficial sign-in.** Epic doesn't offer a public API for this. VGT uses the Epic Games
  launcher's sign-in, like other third-party launchers, so Epic could change or block it at any
  time.
- **Sign-ins expire.** Epic's sign-in lasts a limited time between uses. If **Run Import** says
  the sign-in has expired, sign in again on the Integrations page.
- **The sign-in token is stored on the server.** It's kept in VGT's database as plain text, never
  sent to the browser and never included in backups. Treat the database (and any copy of it) as
  sensitive, and use **Disconnect** if you stop using Epic Store Sync.
