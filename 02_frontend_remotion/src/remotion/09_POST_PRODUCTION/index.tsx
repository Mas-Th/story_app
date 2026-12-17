import { AbsoluteFill, interpolate } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";
export const Titles = ({ scene, frame }: { scene: Scene; frame: number }) => {
  const enter = interpolate(frame, [0, 12], [0, 1], {
    extrapolateRight: "clamp",
  });
  const pages = scene.caption.match(/.{1,54}(?:\s+|$)|.{1,54}/gu) ?? [];
  const page = pages[Math.floor((frame * pages.length) / scene.frames)];
  return (
    <AbsoluteFill
      style={{
        padding: "76px 85px",
        color: "#fff9ec",
        fontFamily: "DejaVu Sans, sans-serif",
      }}
    >
      <div style={{ fontSize: 17, letterSpacing: 5, color: "#ffcf92" }}>
        CHƯƠNG {scene.id}
      </div>
      <div
        style={{
          marginTop: 115,
          fontFamily: "DejaVu Serif,serif",
          fontSize: scene.title.length > 25 ? 48 : 76,
          lineHeight: 1.16,
          maxWidth: 700,
          overflowWrap: "anywhere",
          opacity: enter,
          transform: "translateY(" + (1 - enter) * 18 + "px)",
        }}
      >
        {scene.title}
      </div>
      <div
        style={{
          marginTop: "auto",
          fontSize: 30,
          lineHeight: 1.4,
          maxWidth: 1090,
          overflowWrap: "anywhere",
          textShadow: "0 2px 5px #000",
        }}
      >
        {page}
      </div>
      <div style={{ height: 3, background: "#ffffff35", marginTop: 24 }}>
        <div
          style={{
            height: 3,
            background: "#ffcb8f",
            width: (100 * (frame + 1)) / scene.frames + "%",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
