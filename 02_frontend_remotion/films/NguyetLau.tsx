import {
  AbsoluteFill,
  Composition,
  Img,
  registerRoot,
  staticFile,
  useCurrentFrame,
  interpolate,
} from "remotion";
type Shot = {
  at: number;
  image: string;
  art: number;
  a: number;
  b: number;
  x: number;
  y: number;
};
type FilmProps = { shots: Shot[] };
const ramp = (v: number, a: number, b: number) =>
  Math.min(1, Math.max(0, (v - a) / (b - a)));
const Picture = ({
  s,
  end,
  frame,
}: {
  s: Shot;
  end: number;
  frame: number;
}) => {
  const t = ramp(frame, s.at, end + 16);
  const scale = s.a + (s.b - s.a) * (0.5 - 0.5 * Math.cos(Math.PI * t));
  return (
    <AbsoluteFill style={{ opacity: ramp(frame, s.at, s.at + 16) }}>
      <Img
        src={staticFile(s.image)}
        style={{
          width: "100%",
          height: "100%",
          transformOrigin: s.x * 100 + "% " + s.y * 100 + "%",
          transform: "scale(" + scale + ")",
        }}
      />
    </AbsoluteFill>
  );
};
const Film = ({ shots }: FilmProps) => {
  const frame = useCurrentFrame();
  const title = interpolate(frame, [0, 30, 96, 129], [0, 1, 1, 0], {
    extrapolateRight: "clamp",
  });
  const end = interpolate(frame, [5274, 5312, 5368, 5398], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ background: "#050d18", overflow: "hidden" }}>
      {shots.map((s, i) => {
        const until = shots[i + 1]?.at ?? 5400;
        return frame >= s.at && frame < until + 16 ? (
          <Picture key={s.at} s={s} end={until} frame={frame} />
        ) : null;
      })}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(0deg, rgba(4,7,17,.87),transparent 28%),radial-gradient(ellipse,transparent 52%,rgba(10,9,22,.28))",
        }}
      />
      {Array.from({ length: 23 }, (_, i) => {
        const p = (frame * (0.0009 + (i % 5) * 0.00013) + i * 0.317) % 1;
        const r = 1 + (i % 4) * 0.85;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              top: (1 - p) * 730,
              left: ((i * 293) % 1280) + Math.sin(i + frame / 69) * 38,
              width: r,
              height: r,
              borderRadius: 10,
              background: "#ffdfa1",
              boxShadow: "0 0 7px #ff9c45",
              opacity: Math.sin(p * Math.PI) * 0.56,
            }}
          />
        );
      })}
      {title > 0 && (
        <AbsoluteFill
          style={{
            background: "rgba(2,10,26,.47)",
            opacity: title,
            alignItems: "center",
            justifyContent: "center",
            color: "#fff1ce",
            textShadow: "0 3px 14px #110c07",
          }}
        >
          <div style={{ font: "22px Noto Serif", letterSpacing: 10 }}>
            MỘT ĐÊM Ở
          </div>
          <div
            style={{
              font: "bold 96px Noto Serif",
              letterSpacing: 6,
              marginTop: 4,
              transform: "translateY(" + (1 - title) * 14 + "px)",
            }}
          >
            NGUYỆT LÂU
          </div>
          <div
            style={{
              background: "#eec282",
              height: 2,
              width: 155,
              marginTop: 16,
            }}
          />
        </AbsoluteFill>
      )}
      {end > 0 && (
        <AbsoluteFill
          style={{
            opacity: end,
            alignItems: "center",
            justifyContent: "flex-end",
            paddingBottom: 64,
            color: "#ffeaca",
            font: "26px Noto Serif",
            letterSpacing: 10,
            textShadow: "0 2px 8px #080300",
          }}
        >
          HẾT
        </AbsoluteFill>
      )}
      <AbsoluteFill
        style={{
          background: "#030916",
          opacity: Math.max(1 - ramp(frame, 0, 23), ramp(frame, 5365, 5399)),
        }}
      />
    </AbsoluteFill>
  );
};
const Root = () => (
  <Composition
    id="NguyetLau"
    component={Film}
    defaultProps={{ shots: [] as Shot[] }}
    durationInFrames={5400}
    fps={30}
    width={1280}
    height={720}
  />
);
registerRoot(Root);
