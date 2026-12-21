import Box from "@mui/material/Box";
import { useBrandIcon } from "../hooks/useBrandIcon";

// The app's logo, beside its name. Decorative: the name next to it is what's read out.
const BrandIcon = ({ size }: { size: number }) => (
  <Box component="img" src={useBrandIcon()} alt="" sx={{ width: size, height: size, display: "block" }} />
);

export default BrandIcon;
