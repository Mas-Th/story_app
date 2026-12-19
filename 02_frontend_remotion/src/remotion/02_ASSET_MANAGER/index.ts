import { staticFile } from "remotion";

// Only relative paths with plain folder names. No dot segments, URLs or escapes.
const shared = /^shared\/(?:audio|image|layers)\/[a-f0-9]{64}\.(jpg|png|wav)$/;
const media = /^asset\/(?:[A-Za-z0-9_-]+\/){1,6}[A-Za-z0-9_-]+\.(jpg|png|wav)$/;

export const asset = (path: string) => {
  if (!shared.test(path) && !media.test(path)) throw Error("Invalid asset path");
  return staticFile(path);
};
