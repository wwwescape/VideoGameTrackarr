# Assets

Images bundled into the frontend. Vite gives each one a hashed address when it builds, so a new or changed file needs a rebuild. Files that need a fixed address, like the app icons, are in `frontend/public/` instead.

Each folder has a README with its naming and format rules, and a table of every expected file and whether it's in the repo.

| Folder | What's in it | How a file is found |
|---|---|---|
| [`game-cases/`](game-cases/README.md) | Spine logos for the cases on the Game Shelf | Named in `Game_Cases.csv` |
| [`platforms/`](platforms/README.md) | Platform logos | By platform slug |
| [`services/`](services/README.md) | Logos of connected services, and of Steam, GOG and Epic Games Store | Imported in the code |
| [`storefronts/`](storefronts/README.md) | Logos for the PC storefront cards on Games → Platforms | By storefront name |
| [`toys-to-life/`](toys-to-life/README.md) | Logos of the Toys to Life lines | Imported in the code |
