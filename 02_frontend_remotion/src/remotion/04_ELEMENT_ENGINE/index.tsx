import { AbsoluteFill, Img } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";
import { asset } from "../02_ASSET_MANAGER";
import { Coast, shift } from "./Coast";
import { Orbit } from "./Orbit";

export const Artwork = ({ scene, t }: { scene: Scene; t: number }) => {
  const d = scene.direction;
  if (!d) return <Base scene={scene} t={t} />;
  const filter = {
    neutral: "none",
    warm: "sepia(.2) saturate(1.2)",
    cool: "hue-rotate(12deg) saturate(.84)",
  }[d.grade];
  return (
    <AbsoluteFill style={{ filter }}>
      <Base scene={scene} t={t} />
      {d.layers.map(({ image, depth }) => (
        <svg
          key={image}
          viewBox="0 0 1280 720"
          style={{ position: "absolute", inset: 0 }}
        >
          <foreignObject
            width="1280"
            height="720"
            transform={shift(scene, t, depth)}
          >
            <Img src={asset(image)} width={1280} height={720} />
          </foreignObject>
        </svg>
      ))}
    </AbsoluteFill>
  );
};

const Base = ({ scene, t }: { scene: Scene; t: number }) => {
  if (scene.direction?.art === "coast" && !scene.image)
    return <Coast scene={scene} t={t} />;
  if (scene.three) return <Orbit t={t} />;
  if (scene.image)
    return (
      <Img
        src={asset(scene.image)}
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />
    );
  return (
    <svg viewBox="0 0 1280 720" width="100%" height="100%">
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#394568" />
          <stop offset=".52" stopColor="#ef9770" />
          <stop offset="1" stopColor="#f5d89d" />
        </linearGradient>
      </defs>
      <rect width="1280" height="720" fill="url(#sky)" />
      <circle cx="946" cy={287 - t * 45} r="106" fill="#ffedbb" />
      {["#9a6c70", "#604e65", "#343e59", "#162f43", "#092033"].map(
        (color, i) => {
          const points = Array.from({ length: 161 }, (_, j) => {
            const x = j * 8;
            const y =
              344 +
              i * 62 +
              68 * Math.sin(x / 146 + i * 2) +
              21 * Math.cos(x / 51 + i) +
              6 * Math.sin(j * 1.9 + i);
            return x + "," + y;
          }).join(" ");
          return (
            <polygon
              key={color}
              transform={shift(scene, t, (i + 1) / 5)}
              fill={color}
              points={"0,720 " + points + " 1280,720"}
            />
          );
        },
      )}
    </svg>
  );
};
