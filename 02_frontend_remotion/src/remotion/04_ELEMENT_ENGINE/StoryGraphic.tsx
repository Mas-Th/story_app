import type { Scene } from "../01_VIDEO_CONFIG";

const Radio = ({ frame, t }: { frame: number; t: number }) => (
  <g>
    <rect
      width="580"
      height="274"
      rx="22"
      fill="#2c2529"
      stroke="#a36e46"
      strokeWidth="9"
    />
    <rect x="18" y="18" width="544" height="237" rx="13" fill="#bb9360" />
    <rect x="34" y="35" width="207" height="204" rx="8" fill="#1b2530" />
    {Array.from({ length: 17 }, (_, i) => (
      <path
        key={i}
        d={"M45 " + (48 + i * 11) + "h185"}
        stroke="#97745c"
        strokeWidth="4"
      />
    ))}
    <rect x="261" y="36" width="285" height="89" rx="6" fill="#12242c" />
    {Array.from({ length: 43 }, (_, i) => (
      <rect
        key={i}
        x={277 + i * 6}
        y={49}
        width="2"
        height={i % 7 === 0 ? 20 : 9}
        fill="#dbc693"
      />
    ))}
    <text
      x="278"
      y="101"
      fontFamily="monospace"
      fontSize="18"
      letterSpacing="2"
      fill="#ffca80"
    >
      88 92 96 100 104 108
    </text>
    <path
      d={"M" + (300 + 152 * t + 4 * Math.sin(frame / 8)) + " 40v79"}
      stroke="#ff6740"
      strokeWidth="4"
    />
    {[319, 488].map((x) => (
      <g key={x}>
        <circle
          cx={x}
          cy="184"
          r="43"
          fill="#332e2f"
          stroke="#efd69f"
          strokeWidth="4"
        />
        <path
          d={"M" + x + " 147v16"}
          stroke="#ffdc93"
          strokeWidth="5"
          transform={"rotate(" + (t * 90 - 45) + " " + x + " 184)"}
        />
      </g>
    ))}
    <circle
      cx="404"
      cy="184"
      r="9"
      fill="#ff562c"
      opacity={0.7 + 0.3 * Math.sin(frame / 7)}
    />
  </g>
);

const Paper = ({
  map,
  t,
  label,
}: {
  map: boolean;
  t: number;
  label?: string;
}) => (
  <g>
    <rect x="-10" y="-17" width="600" height="310" rx="12" fill="#582f25" />
    <rect width="580" height="274" rx="6" fill="#efdbad" />
    {Array.from({ length: 11 }, (_, i) => (
      <path
        key={i}
        d={"M7 " + (15 + i * 24) + "h566"}
        stroke="#8a8867"
        opacity=".36"
      />
    ))}
    {map ? (
      <g>
        {Array.from({ length: 16 }, (_, i) => (
          <path
            key={i}
            d={"M" + (20 + i * 36) + " 3v269"}
            stroke="#8a8867"
            opacity=".3"
          />
        ))}
        <path
          d="M0 0H196L150 48 208 99 124 130 162 158 88 219 115 274H0Z"
          fill="#77876b"
        />
        <path
          d="M133 189Q252 192 337 123"
          stroke="#284457"
          strokeWidth="3"
          strokeDasharray="8 8"
          fill="none"
        />
        <text x="313" y="166" fontSize="26" fill="#213645">
          {label}
        </text>
        <circle cx="356" cy="112" r="9" fill="#983e29" />
        <ellipse
          cx="358"
          cy="133"
          rx="100"
          ry="64"
          fill="none"
          stroke="#963d2e"
          strokeWidth="4"
          pathLength="1"
          strokeDasharray="1"
          strokeDashoffset={1 - Math.min(1, t * 3)}
        />
      </g>
    ) : (
      <g fill="#563d77">
        <text
          x="290"
          y="81"
          fontFamily="Noto Serif"
          fontStyle="italic"
          fontSize="32"
          textAnchor="middle"
        >
          {label}
        </text>
        {[143, 222, 301].map((x, i) => (
          <rect
            key={i}
            x={x}
            y="128"
            width={i === 2 ? 129 : 38}
            height="16"
            rx="8"
            opacity={t > i * 0.22 ? 1 : 0.2}
          />
        ))}
        {Array.from({ length: 10 }, (_, i) => (
          <ellipse
            key={i}
            cx="486"
            cy="208"
            rx={3 + i * 2.4}
            ry={6 + i * 3}
            fill="none"
            stroke="#593c7b"
            opacity=".6"
            transform="rotate(22 486 208)"
          />
        ))}
      </g>
    )}
  </g>
);

export const StoryGraphic = ({
  kind,
  labels = [],
  t,
  frame,
}: {
  kind: NonNullable<Scene["graphic"]>;
  labels?: string[];
  t: number;
  frame: number;
}) =>
  kind === "cart" ? (
    <svg
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
      viewBox="0 0 1280 720"
    >
      <defs>
        <linearGradient id="covered-cart">
          <stop stopColor="#100e19" />
          <stop offset=".5" stopColor="#4c2d24" />
          <stop offset="1" stopColor="#170f19" />
        </linearGradient>
        <radialGradient id="dust-light">
          <stop stopColor="#ffe7b5" stopOpacity=".12" />
          <stop offset="1" stopColor="#161528" stopOpacity=".56" />
        </radialGradient>
      </defs>
      <rect width="1280" height="720" fill="url(#dust-light)" />
      <g transform={"translate(0 " + 3 * Math.sin(frame * 0.28) + ")"}>
        {[0, 1].map((i) => (
          <g key={i} transform={i ? "translate(1280) scale(-1 1)" : ""}>
            <path d="M-5 -10H640V62Q240 36 95 460L185 730H-5Z" fill="#221823" />
            <path d="M0 0H525Q195 140 84 470L138 720H0Z" fill="#482328" />
            {[0, 1, 2].map((j) => (
              <path
                key={j}
                d={
                  "M" + (205 + j * 100) + " 0Q65 180 84 470L" + j * 45 + " 720"
                }
                stroke="#251722"
                strokeWidth="22"
                fill="none"
              />
            ))}
            {[124, 260].map((x) => (
              <g key={x} transform={"translate(" + x + " 0)"}>
                <rect
                  y="-10"
                  width="50"
                  height="740"
                  fill="url(#covered-cart)"
                />
                <path d="M49 80V608" stroke="#c09162" strokeWidth="3" />
                {[106, 508].map((y) => (
                  <g key={y}>
                    <rect y={y} width="54" height="37" fill="#161522" />
                    <circle cx="31" cy={y + 17} r="6" fill="#987252" />
                  </g>
                ))}
              </g>
            ))}
          </g>
        ))}
        <path d="M0 552H1280V730H0Z" fill="#211822" />
        {Array.from({ length: 11 }, (_, i) => (
          <path
            key={i}
            d={"M" + (190 + 90 * i) + " 553L" + (i * 160 - 160) + " 728"}
            stroke="#100d16"
            strokeWidth="7"
          />
        ))}
        <rect y="544" width="1280" height="9" fill="#875439" />
      </g>
      {Array.from({ length: 35 }, (_, i) => (
        <circle
          key={i}
          cx={325 + ((i * 137) % 632) + 12 * Math.sin(i + t * 3)}
          cy={99 + ((i * 113) % 430) - 20 * t}
          r={1 + (i % 3)}
          opacity=".45"
          fill="#ffe6ac"
        />
      ))}
    </svg>
  ) : (
    <svg
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
      viewBox="0 0 1280 720"
    >
      <rect width="1280" height="720" fill="#06182c" opacity=".46" />
      <g
        style={{ filter: "drop-shadow(0px 16px 22px #071525bb)" }}
        transform={
          "translate(640 340) rotate(" +
          (["radio", "scale", "pills", "verdict", "token"].includes(kind)
            ? 0
            : -5 + 3 * t) +
          ") scale(" +
          (1.12 + 0.12 * t) +
          ") translate(-290 -137)"
        }
      >
        {kind === "radio" ? (
          <Radio frame={frame} t={t} />
        ) : kind === "map" || kind === "notebook" ? (
          <Paper map={kind === "map"} t={t} label={labels[0]} />
        ) : (
          <Evidence kind={kind} t={t} labels={labels} />
        )}
      </g>
    </svg>
  );

const Evidence = ({
  kind,
  t,
  labels,
}: {
  kind: string;
  t: number;
  labels: string[];
}) => (
  <g transform="translate(290 137)">
    <defs>
      <linearGradient id="aged-gold" x2="0%" y2="100%">
        <stop stopColor="#ffdf99" />
        <stop offset=".5" stopColor="#b57940" />
        <stop offset="1" stopColor="#643621" />
      </linearGradient>
      <radialGradient id="pearl" cx=".33" cy=".22" r=".8">
        <stop stopColor="#fff" />
        <stop offset=".6" stopColor="#ebe1cb" />
        <stop offset="1" stopColor="#9b846b" />
      </radialGradient>
    </defs>
    {kind === "lid" ? (
      <g transform="rotate(-12)">
        <circle
          r="153"
          fill="url(#aged-gold)"
          stroke="#623e29"
          strokeWidth="8"
        />
        <circle r="128" fill="#755034" stroke="#e6b676" strokeWidth="3" />
        <circle r="112" fill="#372c25" stroke="#51351e" strokeWidth="7" />
        {[0, 1].map((i) => (
          <g
            key={i}
            transform={"translate(0 " + (i ? -119 : 136) + ")"}
            opacity={i ? Math.min(1, t * 3) : 1}
          >
            <path
              d="M-29 -10L0 1L31 -11M-29 12L0 1L29 11"
              stroke="#2a201e"
              strokeWidth="7"
              fill="none"
            />
            <path
              d="M-29 -10L0 1L31 -11M-29 12L0 1L23 9"
              stroke={i ? "#68a792" : "#ffdf93"}
              strokeWidth="4"
              fill="none"
            />
          </g>
        ))}
      </g>
    ) : kind === "scale" ? (
      <g stroke="#e2b76d" strokeWidth="4" fill="url(#aged-gold)">
        <path d="M0 -330V-84" />
        <g
          transform={
            "rotate(" + 7 * Math.exp(-5 * t) * Math.cos(9 * t) + " 0 -84)"
          }
        >
          <rect x="-232" y="-90" width="464" height="12" rx="6" />
          {Array.from({ length: 21 }, (_, i) => (
            <path
              key={i}
              d={"M" + (i * 10 + 10) + " -88v6"}
              stroke="#493125"
              strokeWidth="2"
            />
          ))}
          <circle cy="-84" r="11" />
          <path d="M-145 -78L-238 66H-52Z" fill="none" />
          <path d="M-250 66H-40Q-145 168 -250 66Z" />
          <path d="M166 -78V26M145 26H187L205 95H127Z" />
        </g>
      </g>
    ) : kind === "pills" ? (
      <g>
        <ellipse rx="245" ry="138" fill="url(#aged-gold)" />
        <ellipse
          rx="231"
          ry="126"
          fill="#392726"
          stroke="#e7b770"
          strokeWidth="4"
        />
        {Array.from({ length: 12 }, (_, i) => (
          <g
            key={i}
            transform={
              "translate(" +
              (((i % 4) - 1.5) * 79 + Math.sin(i * 5) * 11) +
              " " +
              (Math.floor(i / 4) * 65 - 65 + Math.cos(i * 4) * 7) +
              ")"
            }
          >
            <ellipse cy="13" rx="29" ry="18" fill="#170e10" />
            <circle r="24" fill="url(#pearl)" />
          </g>
        ))}
      </g>
    ) : (
      <g
        transform="rotate(-6)"
        textAnchor="middle"
        fontFamily="Georgia, serif"
        fontWeight="bold"
      >
        <path
          d="M-222 -93H222L245 -70V70L222 93H-222L-245 70V-70Z"
          fill="#e2b776"
          stroke="#754124"
          strokeWidth="9"
        />
        {Array.from({ length: 28 }, (_, i) => (
          <path
            key={i}
            d={"M-225 " + (i * 6 - 82) + "q130 " + Math.sin(i) * 14 + " 450 0"}
            stroke="#824a28"
            opacity=".19"
            fill="none"
          />
        ))}
        <circle cx="-203" r="15" fill="#261a19" />
        <path
          d="M-203 0Q-316 12 -380 -164"
          stroke="#a16a3b"
          strokeWidth="11"
          fill="none"
        />
        {kind === "token" ? (
          <g fill="#452620">
            <text x="12" fontSize="46">
              {labels[0]}
            </text>
            <text x="12" y="48" fontSize="27">
              {labels[1]}
            </text>
          </g>
        ) : (
          <g transform="translate(19 0) rotate(3)" fill="#a11914">
            <rect
              x="-170"
              y="-59"
              width="340"
              height="118"
              stroke="#a11914"
              strokeWidth="5"
              fill="none"
            />
            <text fontSize="45">{labels[0]}</text>
            <text y="40" fontSize="28">
              {labels[1]}
            </text>
          </g>
        )}
      </g>
    )}
  </g>
);
