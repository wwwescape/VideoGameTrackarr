# Service logos

Logos of the services VideoGameTrackarr connects to, and of the three storefronts it had logos for first. Unlike [platform](../platforms/README.md) and [storefront](../storefronts/README.md) logos, these are imported by name in the code, so a new file does nothing until something imports it.

- Format: PNG with a transparent background, as a palette PNG when that looks identical. All are 256×256 except PlatPrices, a 332×60 wordmark.
- Dark theme: `<name>-dark.png` is the version for the dark theme, only where the regular logo would vanish on it.
- A new storefront's logo goes in [`../storefronts/`](../storefronts/README.md) instead, where it's picked up by name.

The logos are trademarks of their owners, used only to identify each service.

**Summary: 8 files, all present.**

## Files

✅ means the file is in the repo, — that it isn't. When you add or remove a file, update its row and the summary.

| Service | Image filename | Used on | Image present |
|---|---|---|---|
| Epic Games Store | `epic-games.png` | Games → Platforms | ✅ |
| Epic Games Store (dark theme) | `epic-games-dark.png` | Games → Platforms | ✅ |
| GOG | `gog.png` | Games → Platforms | ✅ |
| GOG (dark theme) | `gog-dark.png` | Games → Platforms | ✅ |
| IGDB | `igdb.png` | Settings → Integrations, About | ✅ |
| IsThereAnyDeal | `isthereanydeal.png` | Settings → Integrations | ✅ |
| PlatPrices | `platprices.png` | Settings → Integrations | ✅ |
| Steam | `steam.png` | Games → Platforms, Settings → Integrations | ✅ |
