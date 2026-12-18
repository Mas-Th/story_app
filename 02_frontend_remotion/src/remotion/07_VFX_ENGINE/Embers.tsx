import { AbsoluteFill } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";
export const Embers = ({
  scene,
  frame,
  t,
}: {
  scene: Scene;
  frame: number;
  t: number;
}) => (
  <AbsoluteFill
    style={{
      background: "radial-gradient(ellipse,transparent 47%,rgba(7,4,19,.43))",
    }}
  >
    {Array.from({ length: 32 }, (_, i) => {
      const z = ((i % 7) + 1) / 7;
      const p = (i * 0.317 + frame * (0.0009 + 0.0015 * z)) % 1;
      const size = 2 + z * 5;
      const drift =
        scene.direction?.mode === "2.5d"
          ? scene.direction.travel * 12.8 * z * (2 * t - 1)
          : 0;
      return (
        <div
          key={i}
          style={{
            position: "absolute",
            top: (1 - p) * 730,
            left: ((i * 293) % 1280) + Math.sin(i + frame / 69) * 35 + drift,
            width: size,
            height: size,
            background: "#ffe0a3",
            borderRadius: "50%",
            boxShadow: "0 0 10px #ff9430",
            filter: z > 0.8 ? "blur(2px)" : undefined,
            opacity: Math.sin(p * Math.PI) * 0.65,
          }}
        />
      );
    })}
  </AbsoluteFill>
);
