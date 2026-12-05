import { createSvgIcon } from "@mui/material/SvgIcon";

// A plain currentColor Skylanders mark for the nav: the Portal of Power, a glowing ring on its
// round base. Same role as LegoDimensionsIcon; the full-color logo
// (assets/toys-to-life/skylanders.png) stays for the Toys to Life card.
const SkylandersIcon = createSvgIcon(
  <path
    fillRule="evenodd"
    d="M12 4A9 4 0 1 1 12 12A9 4 0 1 1 12 4ZM12 6A5 2 0 1 0 12 10A5 2 0 1 0 12 6ZM3 10.5A9 4 0 0 0 21 10.5V15.5A9 4 0 0 1 3 15.5Z"
  />,
  "Skylanders"
);

export default SkylandersIcon;
