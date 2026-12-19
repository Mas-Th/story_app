import { AbsoluteFill } from "remotion";
export const Heading = ({
  heading,
  frame,
}: {
  heading: string;
  frame: number;
}) => {
  if (frame >= 110) return null;
  const [label, title] = heading.split("\n");
  if (title && heading.split("\n").length === 2) {
    const enter = Math.min(1, frame / 23);
    return (
      <AbsoluteFill
        style={{
          justifyContent: "center",
          paddingLeft: 92,
          background: "linear-gradient(90deg,#040a14ba,transparent 76%)",
          opacity: Math.min(enter, (110 - frame) / 22),
          textShadow: "0 3px 14px #040910",
        }}
      >
        <div
          style={{
            font: "bold 21px Noto Sans",
            letterSpacing: 5,
            color: "#efc47c",
          }}
        >
          {label}
        </div>
        <div
          style={{
            margin: "24px 0 18px",
            height: 2,
            width: 110 * enter,
            background: "#efc47c",
          }}
        />
        <div
          style={{
            font: "bold 58px Noto Serif",
            color: "#fff5df",
            transform: `translateY(${12 * (1 - enter)}px)`,
          }}
        >
          {title}
        </div>
      </AbsoluteFill>
    );
  }
  return (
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
  );
};
