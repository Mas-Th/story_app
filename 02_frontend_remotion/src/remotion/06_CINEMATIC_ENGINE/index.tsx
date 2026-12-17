import { AbsoluteFill } from "remotion";
import type { Motion } from "../01_VIDEO_CONFIG";
export const Camera = ({
  motion,
  t,
  children,
}: {
  motion: Motion;
  t: number;
  children: React.ReactNode;
}) => {
  const scale = motion.from + (motion.to - motion.from) * t;
  return (
    <AbsoluteFill
      style={{
        transform:
          "translateX(" + motion.pan * (2 * t - 1) + "%) scale(" + scale + ")",
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
