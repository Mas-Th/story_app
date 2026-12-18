import { staticFile } from "remotion";
export const asset = (path: string) => {
  if (
    !/^shared\/[a-f0-9]{64}\.(jpg|png|wav)$/.test(path) &&
    !/^asset\/[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+\.(jpg|png|wav)$/.test(path)
  )
    throw Error("Invalid asset path");
  return staticFile(path);
};
