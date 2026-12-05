import { createSvgIcon } from "@mui/material/SvgIcon";

// A plain currentColor amiibo mark for the nav: the ring of six segments the logo draws around
// its wordmark. Same role as LegoDimensionsIcon; the full logo (assets/toys-to-life/amiibo.svg)
// stays for the Toys to Life card.
const AmiiboIcon = createSvgIcon(
  <path d="M22.34 13.82A10.5 10.5 0 0 1 18.75 20.04L16.24 17.06A6.6 6.6 0 0 0 18.5 13.15ZM15.59 21.87A10.5 10.5 0 0 1 8.41 21.87L9.74 18.2A6.6 6.6 0 0 0 14.26 18.2ZM5.25 20.04A10.5 10.5 0 0 1 1.66 13.82L5.5 13.15A6.6 6.6 0 0 0 7.76 17.06ZM1.66 10.18A10.5 10.5 0 0 1 5.25 3.96L7.76 6.94A6.6 6.6 0 0 0 5.5 10.85ZM8.41 2.13A10.5 10.5 0 0 1 15.59 2.13L14.26 5.8A6.6 6.6 0 0 0 9.74 5.8ZM18.75 3.96A10.5 10.5 0 0 1 22.34 10.18L18.5 10.85A6.6 6.6 0 0 0 16.24 6.94Z" />,
  "Amiibo"
);

export default AmiiboIcon;
