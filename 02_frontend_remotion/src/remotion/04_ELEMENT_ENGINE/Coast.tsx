import type { Scene } from "../01_VIDEO_CONFIG";

// Scale around the canvas centre to keep the lateral travel inside the plate.
export function shift(scene: Scene, t: number, depth: number) {
  const d = scene.direction;
  if (d?.mode !== "2.5d") return undefined;
  const dx = d.travel * 12.8 * depth;
  const scale = 1 + Math.abs(dx) / 640;
  return (
    "translate(" +
    (dx * (2 * t - 1) + 640 * (1 - scale)) +
    " " +
    360 * (1 - scale) +
    ") scale(" +
    scale +
    ")"
  );
}

export const Coast = ({ scene, t }: { scene: Scene; t: number }) => {
  const plane = (z: number) => shift(scene, t, z);
  return (
    <svg viewBox="0 0 1280 720" width="100%" height="100%">
      <defs>
        <linearGradient id="dusk" x2="0" y2="1">
          <stop stopColor="#203754" />
          <stop offset=".55" stopColor="#ae7c86" />
          <stop offset="1" stopColor="#ffbf7e" />
        </linearGradient>
        <linearGradient id="sea" x2="0" y2="1">
          <stop stopColor="#527587" />
          <stop offset="1" stopColor="#10283b" />
        </linearGradient>
      </defs>
      <rect width="1280" height="450" fill="url(#dusk)" />
      <circle cx="830" cy="324" r="83" fill="#ffdf9d" />
      <g transform={plane(0.12)} fill="#645975">
        <path d="M0 310L87 333 144 321 296 360 390 346 480 384 693 420H0ZM970 416L1083 364 1129 378 1280 319V440H970Z" />
        <path d="M0 344L280 388 352 372 554 422H0Z" fill="#384962" />
      </g>
      <rect y="413" width="1280" height="307" fill="url(#sea)" />
      <g transform={plane(0.32)}>
        {Array.from({ length: 110 }, (_, i) => (
          <rect
            key={i}
            x={((i * 491) % 1300) - 45 + 9 * Math.sin(i + 5 * t)}
            y={425 + ((i * 37) % 290)}
            width={12 + (i % 9) * 9}
            height={1 + (i % 3)}
            fill="#9ad4cc"
            opacity=".24"
          />
        ))}
        {Array.from({ length: 26 }, (_, i) => (
          <rect
            key={i}
            x={770 + Math.sin(i * 3 + 4 * t) * i * 2}
            y={422 + i * 6}
            width={120 - i * 4}
            height="3"
            rx="2"
            fill="#ffd497"
            opacity={0.78 - i * 0.026}
          />
        ))}
      </g>
      <g transform={plane(0.55)}>
        <path
          fill="#192e41"
          d="M0 429L79 391 157 386 223 354 327 379 390 425 519 458H0Z"
        />
        <path fill="#f4cca0" d="M214 360L229 198H263L278 366Z" />
        <path fill="#98505a" d="M223 260H269L272 296H220Z" />
        <path fill="#142b42" opacity=".58" d="M214 360L229 198H246V364Z" />
        <path
          fill="#17283c"
          d="M213 198H279V208H213ZM222 198V161L246 139 270 161V198Z"
        />
        <path fill="#ffd481" d="M228 166H264V191H228Z" />
        <path
          fill="#ffe6ac"
          opacity={0.13 + 0.06 * t}
          d="M254 170L763 112V238L254 186Z"
        />
      </g>
      <g transform={plane(0.78)} fill="#11283b">
        <path d="M915 495H1070L1047 513H935Z M996 490V358L939 490Z" />
        <path fill="#ffd7a0" d="M1003 489V381Q1058 443 1051 489Z" />
      </g>
      <g transform={plane(1)} fill="#0b1c2c">
        <path d="M0 522L102 534 197 600 368 652 495 720H0ZM824 720L1073 605 1192 589 1280 511V720Z" />
        {Array.from({ length: 64 }, (_, i) => (
          <path
            key={i}
            transform={
              "translate(" +
              (i % 2 ? 1280 : 0) +
              " 0) scale(" +
              (i % 2 ? -1 : 1) +
              " 1)"
            }
            d={
              "M" +
              i * 4 +
              " 681q-9 -118 -" +
              (32 + (i % 7) * 5) +
              " -" +
              (118 + (i % 11) * 12) +
              "q48 60 48 236Z"
            }
          />
        ))}
      </g>
    </svg>
  );
};
