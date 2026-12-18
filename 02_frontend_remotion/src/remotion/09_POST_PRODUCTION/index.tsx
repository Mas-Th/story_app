import { AbsoluteFill, interpolate } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";
export const Titles = ({ scene, frame }: { scene: Scene; frame: number }) => {
  const enter = interpolate(frame, [0, 12], [0, 1], {
    extrapolateRight: "clamp",
  });
  const pages = scene.caption.match(/.{1,54}(?:\s+|$)|.{1,54}/gu) ?? [];
  let page = pages[Math.floor((frame * pages.length) / scene.frames)];
  if (scene.direction && scene.speech_frames) {
    const lines: string[] = [];
    const words = scene.caption.trim().split(/\s+/);
    while (words.length) {
      const remaining = words.length;
      let count = remaining;
      if (remaining > 12) {
        const target = Math.round(remaining / Math.ceil(remaining / 11));
        const pauses = words
          .slice(0, Math.min(12, remaining - 4))
          .map((word, i) => (i >= 4 && /[,.!?…]$/.test(word) ? i + 1 : 0))
          .filter(Boolean);
        count =
          pauses.sort(
            (a, b) => Math.abs(a - target) - Math.abs(b - target),
          )[0] || target;
      }
      while (count > 1 && words.slice(0, count).join(" ").length > 60) count--;
      lines.push(words.splice(0, count).join(" "));
    }
    const weights = lines.map(
      (l) => l.split(" ").length + 0.4 * (l.match(/[,.!?]/g)?.length ?? 0),
    );
    let left =
      (frame / scene.speech_frames) * weights.reduce((a, b) => a + b, 0);
    page = lines[weights.findIndex((w) => (left -= w) < 0)] ?? "";
  }
  if (scene.direction?.titles === "clean") return null;
  if (scene.direction?.titles === "subtitle")
    return (
      <AbsoluteFill
        style={{
          justifyContent: "flex-end",
          alignItems: "center",
          paddingBottom: 52,
          background: "linear-gradient(transparent 66%,rgba(4,12,24,.72))",
        }}
      >
        <div
          style={{
            color: "#fffcf4",
            fontFamily: "DejaVu Sans",
            fontSize: 31,
            lineHeight: 1.42,
            textAlign: "center",
            maxWidth: 1060,
            textShadow: "0 2px 6px #000",
          }}
        >
          {page}
        </div>
      </AbsoluteFill>
    );
  return (
    <AbsoluteFill
      style={{
        padding: "76px 85px",
        color: "#fff9ec",
        fontFamily: "DejaVu Sans, sans-serif",
      }}
    >
      <div style={{ fontSize: 17, letterSpacing: 5, color: "#ffcf92" }}>
        {scene.chapterLabel ?? "CẢNH"} {scene.id}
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
