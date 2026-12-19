import type { Scene } from "../01_VIDEO_CONFIG";
import { AbsoluteFill } from "remotion";
import { Narration } from "../08_AUDIO_ENGINE";

const ink = "#173e49",
  green = "#0a7967",
  sun = "#ffbf40",
  red = "#e7563c",
  sky = "#80cadd";
const list = (n: number) => Array.from({ length: n }, (_, i) => i);
const clamp = (t: number) => Math.min(1, Math.max(0, t));
const rise = (t: number) => 1 - (1 - clamp(t)) ** 3;
const label = (x: number, y: number, s: string, size = 25, color = ink) => (
  <text
    x={x}
    y={y}
    fontSize={size}
    textAnchor="middle"
    fill={color}
    fontWeight={750}
  >
    {s}
  </text>
);
const line = (
  x: number,
  y: number,
  u: number,
  v: number,
  stroke = ink,
  w = 4,
  dash?: string,
) => (
  <line
    x1={x}
    y1={y}
    x2={u}
    y2={v}
    strokeWidth={w}
    stroke={stroke}
    strokeDasharray={dash}
    strokeLinecap="round"
  />
);
function Cat({ t }: { t: number }) {
  return (
    <svg width="115" height="91" viewBox="0 0 140 110">
      <g transform={`translate(0 ${Math.sin(t * 7) * 3})`}>
        <path
          fill="#fa9941"
          stroke={ink}
          strokeWidth="4"
          strokeLinejoin="round"
          d="M22 50 L17 10 Q37 12 51 27 Q70 21 91 27 Q107 13 125 10 L119 50 C145 115 1 115 22 50Z"
        />
        <path d="M26 22L30 41 42 31M115 22L111 41 99 31" fill="#ffcbc0" />
        <path
          d="M55 26l5 11 3-13M70 24l4 14 4-14M85 25l1 11 6-9"
          fill="#bb6125"
        />
        {[47, 94].map((x) => (
          <g key={x}>
            <ellipse
              cx={x}
              cy={55}
              rx="5"
              ry={t > 0.57 && t < 0.6 ? 1 : 7}
              fill={ink}
            />
            <ellipse cx={x} cy="69" rx="10" ry="5" fill="#f27652" />
          </g>
        ))}
        <path d="M65 61H76L70 67Z" fill={ink} />
        <path
          fill="none"
          stroke={ink}
          strokeWidth="3"
          d="M57 68 Q64 76 70 66 Q77 76 84 68 M6 58l25 5 M8 78l24-7 M134 58l-25 5 M132 78l-24-7"
        />
        {[38, 102].map((x) => (
          <ellipse
            key={x}
            cx={x}
            cy="91"
            rx="17"
            ry="11"
            fill="#ffe4b5"
            stroke={ink}
            strokeWidth="3"
          />
        ))}
      </g>
    </svg>
  );
}
function Fruit({
  berry = false,
  fill = red,
}: {
  berry?: boolean;
  fill?: string;
}) {
  return (
    <g>
      {berry ? (
        <>
          <path
            d="M-25 -8C-30 -33 31 -33 25 -8 Q18 19 0 29 Q-17 17 -25 -8"
            fill="#e84b47"
          />
          {[-12, 0, 12].map((x) => (
            <ellipse
              key={x}
              cx={x}
              cy={x ? 0 : 11}
              rx={2}
              ry={3}
              fill="#ffedaa"
            />
          ))}
          <path
            d="M0 -20l-16 -13 3 12 -16 5 19 2 9 8 9 -10 20 1 -13 -7 3 -11Z"
            fill={green}
          />
        </>
      ) : (
        <>
          <path
            d="M0-27C-52-55-66 13-32 43Q-20 53 0 47Q23 55 38 35C67-10 42-49 0-27Z"
            fill={fill}
          />
          <path
            d="M0-24Q-3-40 7-55"
            stroke="#754827"
            strokeWidth="7"
            fill="none"
            strokeLinecap="round"
          />
          <path d="M2-39Q12-68 42-53Q30-33 2-39" fill="#24704b" />
          <path
            d="M-31-4Q-32-16-22-17"
            fill="none"
            stroke="#ffffffa0"
            strokeWidth="9"
            strokeLinecap="round"
          />
        </>
      )}
    </g>
  );
}
function Picture({ g, s, t }: { g: number; s: number; t: number }) {
  const p = rise(t * 1.7),
    a = clamp(t * 1.45);
  if (g === 1)
    return (
      <>
        <circle cx="551" cy="77" r="43" fill="#ffce52" />
        <path d="M0 192Q155 108 320 194T680 164V460H0" fill="#b5dc95" />
        <path d="M0 247Q215 160 406 224T680 200V460H0" fill="#80c49d" />
        <ellipse cx="340" cy="320" rx="300" ry="95" fill="#fff1c9" />
        {list(s === 1 ? 2 : 3).map((i) => {
          const x = (s === 1 ? 245 : 150) + i * 190;
          const u = rise((t - i * 0.22) * 5);
          const bob =
            s === 2 && i === 2
              ? -170 * (1 - p)
              : s === 4
                ? -20 * Math.sin(Math.PI * u)
                : 0;
          return (
            <g key={i}>
              <ellipse
                cx={x}
                cy="313"
                rx="64"
                ry="15"
                fill="#d8b673"
                opacity=".6"
              />
              <g
                transform={`translate(${x} ${243 + bob}) scale(${s === 1 ? 1.38 * u : 1.38})`}
              >
                <Fruit fill={i === 2 ? "#7cb538" : red} />
              </g>
              {(s === 1 || s === 4) && (
                <g opacity={u}>{label(x, 373, String(i + 1), 39)}</g>
              )}
            </g>
          );
        })}
      </>
    );
  if (g === 2)
    return (
      <>
        {list(4).map((i) => {
          const x = 200 + (i % 2) * 280,
            y = 123 + Math.floor(i / 2) * 200;
          const u = rise((t - i * 0.15) * 5);
          return (
            <g
              key={i}
              transform={`translate(${x} ${y})`}
              opacity={s === 1 ? u : s === 2 ? .5 + .5 * u : 1}
            >
              <ellipse cy="8" rx="120" ry="80" fill="#9bcabb" />
              <ellipse rx="120" ry="80" fill="white" />
              <ellipse
                rx="105"
                ry="67"
                fill="#fff7db"
                stroke={s === 4 && u > 0 ? green : "#f1dfb7"}
                strokeWidth="4"
              />
              {[-42, 42].map((z) => (
                <g key={z} transform={`translate(${z} -5) scale(1.45)`}>
                  <Fruit berry />
                </g>
              ))}
              {s === 4 && (
                <g opacity={u}>{label(0, 62, String((i + 1) * 2), 27)}</g>
              )}
            </g>
          );
        })}
      </>
    );
  if (g === 3)
    return (
      <>
        <rect
          x="136"
          y="71"
          width="408"
          height="308"
          rx="7"
          fill="#fcfff8"
          stroke={ink}
          strokeWidth="4"
        />
        {list(12).map((i) => (
          <g
            key={i}
            transform={`translate(${140 + (i % 4) * 100} ${75 + Math.floor(i / 4) * 100})`}
          >
            <rect
              width="100"
              height="100"
              stroke={ink}
              strokeWidth="2"
              fill={
                s === 2 && i === 0
                  ? sun
                  : (i + Math.floor(i / 4)) % 2
                    ? "#84c9b5"
                    : "#b4e3cc"
              }
            />
            {s === 4 && (
              <g opacity={rise((t - i * 0.06) * 9)}>
                {label(50, 61, String(i + 1), 30)}
              </g>
            )}
            {s === 2 && i === 0 && label(50, 57, "1 cm²", 22)}
          </g>
        ))}
        {label(340, 53, "4 cm")}
        {label(601, 232, "3 cm")}
        {line(140, 409, 140 + 400 * p, 409, green, 6)}
      </>
    );
  if (g === 4)
    return (
      <>
        <circle cx="340" cy="227" r="199" fill="white" />
        <circle cx="340" cy="227" r="183" fill="#f0c294" />
        {list(4).map((i) => {
          const on = i < [0, 1, 3, 3][s - 1];
          return (
            <g
              key={i}
              transform={`translate(340 227) rotate(${i * 90}) translate(${on ? 10 * p : 0} ${on ? -10 * p : 0})`}
            >
              <path
                d="M0 0 V-165 A165 165 0 0 1 165 0 Z"
                fill={on ? red : "#ffe1aa"}
                stroke="#fff9e7"
                strokeWidth="6"
              />
              <g transform="translate(83 -83) rotate(45)">
                <Fruit berry />
              </g>
              {on && (
                <path
                  d="M28 -30L63 -65"
                  stroke="white"
                  strokeWidth="7"
                  strokeLinecap="round"
                />
              )}
            </g>
          );
        })}
      </>
    );
  if (g === 5)
    return (
      <>
        {list(100).map((i) => {
          const x = i % 10,
            y = Math.floor(i / 10);
          const on = x < 5 && y < 5 && s > 1;
          return (
            <rect
              key={i}
              x={150 + x * 38}
              y={35 + y * 38}
              width="36"
              height="36"
              rx="5"
              fill={on ? sun : "#74b99f"}
              opacity={s === 2 && on ? rise((t - (y * 5 + x) * 0.024) * 8) : 1}
            />
          );
        })}
        {s >= 3 && (
          <g opacity={s === 3 ? 0 : p}>
            {line(339, 35, 339, 415, ink, 5)}
            {line(150, 224, 530, 224, ink, 5)}
          </g>
        )}
        {label(600, 129, s === 1 ? "10 × 10" : "25 ô", 24)}
      </>
    );
  if (g === 6) {
    const h =
      s === 1 ? 0 : s === 2 ? -3 * p : s === 3 ? -3 : s === 4 ? -3 + 5 * a : 2;
    return (
      <>
        <rect y="174" width="680" height="286" fill="#77cecf" />
        {line(144, 174, 680, 174, green, 4)}
        {list(7).map((i) => (
          <g key={i}>
            {line(160, 64 + i * 55, 186, 64 + i * 55)}
            {label(102, 72 + i * 55, 2 - i + " m", 22)}
          </g>
        ))}
        {line(173, 39, 173, 428)}
        {line(298, 0, 298, 450, "#428583", 4)}
        {line(410, 0, 410, 450, "#428583", 4)}
        <g transform={`translate(354 ${174 - h * 55})`}>
          <rect
            x="-69"
            y="-43"
            width="138"
            height="86"
            rx="25"
            fill={sun}
            stroke={ink}
            strokeWidth="4"
          />
          <circle r="30" fill="#f0fdff" stroke={ink} strokeWidth="5" />
          <path
            d="M-25 0L-3-22"
            stroke={sky}
            strokeWidth="5"
            strokeLinecap="round"
          />
        </g>
        {label(553, 155, "Mặt nước", 24)}
        {[0, 1, 2].map((i) => (
          <g
            key={i}
            transform={`translate(${510 + 45 * i - 40 * t} ${254 + 57 * i})`}
          >
            <ellipse rx="27" ry="14" fill="#eaf5ed" />
            <path d="M22 0l22-15v30Z" fill="#eaf5ed" />
            <circle cx="-15" cy="-3" r="3" fill={ink} />
          </g>
        ))}
      </>
    );
  }
  if (g === 7)
    return (
      <>
        <path d="M0 346Q167 287 341 350T680 333V460H0" fill="#80c8d4" />
        <path
          d="M538 228L555 85H587L607 228Z"
          fill="white"
          stroke={ink}
          strokeWidth="4"
        />
        <path d="M547 147H597L603 188H543Z" fill={red} />
        <path d="M539 85L571 48L603 85Z" fill={ink} />
        <rect x="556" y="89" width="30" height="23" fill={sun} />
        {line(107, 245, 571, 245, ink, 4, "8 12")}
        {line(107, 245, 107 + 116 * (s < 3 ? 1 : 4) * p, 245, red, 7)}
        {list(5).map((i) => (
          <g key={i}>
            <circle cx={107 + i * 116} cy="245" r="9" fill={ink} />
            {label(107 + i * 116, 294, String(i))}
          </g>
        ))}
        {label(338, 329, "Bản đồ (cm)", 22)}
        {label(265, 119, s === 4 ? "4 cm → 8 km" : "1 cm → 2 km", 32)}
      </>
    );
  if (g === 8)
    return (
      <>
        {line(211, 36, 211, 389, ink, 10)}
        {line(123, 389, 586, 389, ink, 10)}
        <path d="M211 352H248V389" fill="none" stroke={ink} strokeWidth="3" />
        {line(211, 69, 211 + 240 * p, 69 + 320 * p, red, 13)}
        {label(148, 230, "4 m", 29)}
        {label(331, 432, "3 m", 29)}
        {label(454, 188, s === 4 ? "5 m" : "c", 39, red)}
        {s >= 2 && label(462, 78, s === 4 ? "9 + 16 = 25" : "Cạnh huyền", 24)}
      </>
    );
  if (g === 9)
    return (
      <>
        {list(5).map((i) => {
          const adult = s === 4 && i < 2;
          return (
            <g
              key={i}
              transform={`translate(${54 + i * 117} ${150 - (adult ? 18 * p : 0)})`}
            >
              <rect
                width="103"
                height="145"
                rx="15"
                fill={adult ? green : s < 3 ? "#d2e4dc" : sun}
              />
              {line(8, 107, 95, 107, "white", 3, "5 7")}
              {label(
                51,
                80,
                s < 3 ? "?" : adult ? "3" : "2",
                44,
                adult ? "white" : ink,
              )}
            </g>
          );
        })}
        {label(340, 71, "Người lớn  3     •     Trẻ em  2", 26)}
        {label(
          340,
          366,
          s === 4
            ? "3 + 3 + 2 + 2 + 2 = 12"
            : s === 3
              ? "2 + 2 + 2 + 2 + 2 = 10"
              : "5 vé",
          32,
        )}
        {label(340, 411, "Đơn vị tiền: chục nghìn đồng", 21)}
      </>
    );
  return <Graph g={g} s={s} p={p} a={a} />;
}
function Graph({ g, s, p, a }: { g: number; s: number; p: number; a: number }) {
  const dx = g === 10 ? 126 : 153,
    dy = g === 10 ? 79 : g === 11 ? 35 : 54;
  const X = (n: number) => 89 + n * dx,
    Y = (n: number) => 390 - n * dy;
  const curve = (x: number) =>
    g === 10 ? x * (4 - x) : g === 11 ? x * x : 2 * x;
  const n = g === 10 ? 4 : 3;
  const u =
    g === 11
      ? 2 + (s <= 2 ? 1 : 0) * (s === 2 ? 1 - a * 0.97 : 1)
      : g === 12
        ? 3 * p
        : 2;
  const mark = (x: number, y: number) => (
    <circle
      cx={X(x)}
      cy={Y(y)}
      r="9"
      fill={red}
      stroke="white"
      strokeWidth="3"
    />
  );
  return (
    <>
      {list(n).map((i) => (
        <g key={i}>
          {line(X(i + 1), Y(0), X(i + 1), 36, "#c9ddd8", 2)}
          {label(X(i + 1), 425, String(i + 1), 21)}
        </g>
      ))}
      {list(g === 10 ? 4 : g === 11 ? 9 : 6).map((i) => (
        <g key={i}>
          {line(X(0), Y(i + 1), X(n), Y(i + 1), "#c9ddd8", 2)}
          {label(60, Y(i + 1) + 7, String(i + 1), 19)}
        </g>
      ))}
      {g === 12 && s >= 2 && (
        <path
          d={`M89 390 L${X(u)} 390 L${X(u)} ${Y(2 * u)} Z`}
          fill="#ffc65199"
        />
      )}
      {line(89, 390, 600, 390)}
      {line(89, 390, 89, 25)}
      {label(64, 418, "0", 20)}
      {label(
        631,
        409,
        g === 10 ? "x (m)" : g === 11 ? "t (s)" : "t (phút)",
        19,
      )}
      {label(
        172,
        35,
        g === 10 ? "y (m)" : g === 11 ? "s (m)" : "q (L/phút)",
        20,
      )}
      <polyline
        points={list(121)
          .map((i) => {
            const x = ((n * i) / 120) * (s === 1 ? p : 1);
            return X(x) + "," + Y(curve(x));
          })
          .join(" ")}
        stroke={green}
        fill="none"
        strokeWidth="7"
        strokeLinecap="round"
      />
      {g === 10 && (
        <>
          {mark(0, 0)}
          {mark(4, 0)}
          {s >= 3 && (
            <>
              {line(X(2), Y(0), X(2), Y(4), red, 3, "6 7")}
              {mark(2, 4)}
              {s === 4 && label(X(2) + 62, Y(4) - 14, "(2; 4)", 25, red)}
            </>
          )}
        </>
      )}
      {g === 11 && (
        <>
          {s >= 2 && (
            <>
              {line(X(1.1), Y(4 - 0.9 * (u + 2)), X(3), Y(4 + u + 2), red, 4)}
              {label(277, 107, s === 2 ? "Cát tuyến" : "Tiếp tuyến", 22, red)}
              {mark(u, u * u)}
            </>
          )}
          {mark(2, 4)}
          {label(X(2) + 79, Y(4) + 9, "(2; 4)", 22)}
        </>
      )}
      {g === 12 && (
        <>
          {line(X(u), Y(0), X(u), Y(2 * u), red, 4, "7 8")}
          {mark(u, 2 * u)}
          {s === 4 && label(412, 315, "9 L", 37)}
        </>
      )}
    </>
  );
}
export function MathStory({
  scene,
  grade,
  step,
  frame,
}: {
  scene: Scene;
  grade: number;
  step: number;
  frame: number;
}) {
  const t = clamp(frame / (scene.frames - 1));
  const young = grade <= 5;
  const dark = grade >= 10;
  const theme = young ? green : dark ? "#3e4392" : "#146884";
  const eq = scene.direction?.heading ?? "";
  const headline = scene.title;
  const color = dark ? "#f9f5ed" : ink;
  const font = '"Noto Sans", "DejaVu Sans", sans-serif';
  return (
    <AbsoluteFill
      style={{
        fontFamily: font,
        background: dark ? "#172846" : young ? "#fff5dc" : "#eff4ed",
        color,
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: `radial-gradient(${dark ? "#ffffff15" : "#34585416"} 1.5px,transparent 1.6px)`,
          backgroundSize: "25px 25px",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 54,
          top: 32,
          display: "flex",
          gap: 22,
          alignItems: "center",
          fontSize: 26,
          fontWeight: 800,
        }}
      >
        <div
          style={{
            background: dark ? sun : theme,
            color: dark ? ink : "white",
            padding: "9px 22px",
            borderRadius: 16,
          }}
        >
          LỚP {grade}
        </div>
        <span>Toán kể chuyện</span>
        <span style={{ opacity: 0.46 }}> / </span>
        <span style={{ fontWeight: 550 }}>Mi và Mít</span>
      </div>
      <div
        style={{
          position: "absolute",
          right: 54,
          top: 46,
          display: "flex",
          gap: 11,
        }}
      >
        {list(4).map((i) => (
          <div
            key={i}
            style={{
              height: 13,
              borderRadius: 9,
              width: 64,
              background: dark ? "#415274" : "#d5e0d5",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                background: dark ? sun : theme,
                width:
                  (i + 1 < step ? 100 : i + 1 === step ? 100 * t : 0) + "%",
              }}
            />
          </div>
        ))}
      </div>
      <svg
        width="680"
        height="450"
        viewBox="0 0 680 450"
        style={{
          position: "absolute",
          left: 54,
          top: 111,
          borderRadius: 36,
          background: young ? "#d8f1ed" : "#f6fbf7",
          boxShadow: "0 8px 0 #19364a16",
          overflow: "hidden",
          fontFamily: font,
        }}
      >
        <Picture g={grade} s={step} t={t} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: 777,
          top: 106,
          width: 450,
          height: 455,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          gap: 18,
        }}
      >
        <div
          style={{
            fontSize: 21,
            fontWeight: 850,
            letterSpacing: 3,
            color: dark ? sun : theme,
          }}
        >
          {["CÂU CHUYỆN", "KHÁM PHÁ", "THỬ SỨC", "LỜI GIẢI"][step - 1]}
        </div>
        <div
          style={{
            fontSize: headline.length > 21 ? 37 : 42,
            lineHeight: 1.2,
            fontWeight: 800,
            maxWidth: 450,
            textAlign: "center",
            textWrap: "balance",
          }}
        >
          {headline}
        </div>
        <div style={{ height: young ? 55 : 10 }} />
        <div
          style={{
            position: "relative",
            textAlign: "center",
            width: 448,
            padding: "30px 0",
            borderRadius: 26,
            color: dark ? ink : "white",
            background: dark ? sun : theme,
            fontSize: Math.min(young ? 63 : 55, 594 / eq.length),
            fontFamily: "DejaVu Sans",
            fontWeight: 700,
            transform: `translateY(${10 * (1 - rise(t * 7))}px)`,
          }}
        >
          {young && (
            <div style={{ position: "absolute", right: 6, top: -73 }}>
              <Cat t={t} />
            </div>
          )}
          {eq}
        </div>
        {step === 3 && (
          <div
            style={{
              height: 12,
              background: dark ? "#415274" : "#dedac7",
              width: 320,
              borderRadius: 10,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                background: red,
                width:
                  100 * (1 - clamp((frame - (scene.frames - 90)) / 90)) + "%",
              }}
            />
          </div>
        )}
      </div>
      <div
        style={{
          position: "absolute",
          left: 54,
          right: 54,
          bottom: 20,
          height: 117,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
          fontWeight: 550,
          fontSize:
            scene.caption.length > 135
              ? 26
              : scene.caption.length > 93
                ? 29
                : young
                  ? 35
                  : 32,
          lineHeight: 1.31,
          textWrap: "balance",
        }}
      >
        {scene.caption}
      </div>
      {scene.audio && <Narration path={scene.audio} />}
    </AbsoluteFill>
  );
}
