import { Easing, interpolate } from "remotion";
export const progress = (frame: number, frames: number) =>
  interpolate(frame, [0, Math.max(1, frames - 1)], [0, 1], {
    easing: Easing.inOut(Easing.sin),
    extrapolateRight: "clamp",
  });
