# Toys to Life logos

Each line's full-colour logo, shown on its card on the **Toys to Life** page. Pictures of the toys themselves are elsewhere, in `backend/static/toys-to-life/`, and listed in [`docs/toys-to-life.md`](../../../docs/toys-to-life.md).

- Name: the line's slug, e.g. `skylanders.png`.
- Format: SVG, or PNG with a transparent background, cropped tight.
- To add one, import it in `frontend/utils/toysToLife.ts` and add it to `LINE_LOGOS`.
- Background: the card puts the logo on the same background in both themes, so there are no dark versions. It's dark unless the line is in `LINE_LOGO_BACKGROUNDS`, for logos with black lettering.

The logos are trademarks of their owners, listed in [`docs/toys-to-life.md`](../../../docs/toys-to-life.md).

**Summary: 4 lines, all with a logo.**

## Lines

✅ means the file is in the repo, — that it isn't. When you add or remove a file, update its row and the summary.

| Line | Slug | Image filename | Card background | Image present |
|---|---|---|---|---|
| amiibo | `amiibo` | `amiibo.svg` | Light | ✅ |
| Disney Infinity | `disney-infinity` | `disney-infinity.png` | Light | ✅ |
| LEGO Dimensions | `lego-dimensions` | `lego-dimensions.png` | Dark | ✅ |
| Skylanders | `skylanders` | `skylanders.png` | Dark | ✅ |
