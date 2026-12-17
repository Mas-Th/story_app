import { staticFile } from "remotion";
export const asset = (path: string) => {
  if (!/^asset\/[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+\.(jpg|wav)$/.test(path))
    throw Error("Invalid asset path");
  return staticFile(path);
};
