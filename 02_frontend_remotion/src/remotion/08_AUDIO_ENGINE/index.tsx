import { Html5Audio } from "remotion";
import { asset } from "../02_ASSET_MANAGER";
export const Narration = ({ path }: { path: string }) => (
  <Html5Audio src={asset(path)} />
);
