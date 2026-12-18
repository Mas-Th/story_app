import { AbsoluteFill } from "remotion";
export const Heading = ({
  heading,
  frame,
}: {
  heading: string;
  frame: number;
}) =>
  frame < 110 ? (
    <AbsoluteFill
      style={{
        opacity: Math.min(1, frame / 14, (110 - frame) / 22),
        padding: "55px 72px",
        background: "linear-gradient(145deg,#09091999,transparent 48%)",
        color: "#ffe5ad",
        font: "bold 44px Noto Serif",
        letterSpacing: 3,
        textShadow: "0 2px 6px #090718",
      }}
    >
      {heading}
      <div
        style={{
          marginTop: 16,
          width: 136,
          height: 2,
          background: "#f4c77c",
        }}
      />
    </AbsoluteFill>
  ) : null;
