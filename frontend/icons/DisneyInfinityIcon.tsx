import { createSvgIcon } from "@mui/material/SvgIcon";

// A plain currentColor Disney Infinity mark for the nav: the logo's slanted hexagon badge with
// "IN" cut out of it. Same role as LegoDimensionsIcon; the full-color logo
// (assets/toys-to-life/disney-infinity.png) stays for the Toys to Life card.
const DisneyInfinityIcon = createSvgIcon(
  <path
    fillRule="evenodd"
    d="M3.2 5.6L15.6 2.4L20.8 5.4V18.6L15.6 21.6L3.2 18.4ZM6.2 8.2V16.6L8.4 17.1V7.7ZM10 7.3V17.5L12.2 18V12.4L15.6 18.8L17.8 18.4V5.8L15.6 5.3V11.2L12.2 6.8Z"
  />,
  "DisneyInfinity"
);

export default DisneyInfinityIcon;
