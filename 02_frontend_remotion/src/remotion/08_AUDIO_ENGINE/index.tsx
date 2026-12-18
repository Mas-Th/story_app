import { Html5Audio } from "remotion";
import { asset } from "../02_ASSET_MANAGER";
export const Narration = ({
  path,
  gain = 1,
}: {
  path: string;
  gain?: number;
}) => <Html5Audio src={asset(path)} volume={gain} />;
