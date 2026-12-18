import { AbsoluteFill, Img, useCurrentFrame } from "remotion";
import { asset } from "./index";

export type Card = {
  key: string;
  title: string;
  image: string;
  jobs: string[];
};
export const sheetFrames = 180;
export const sheetSize = 6;
export const ContactSheet = ({ cards }: { cards: Card[] }) => {
  const page = Math.floor(useCurrentFrame() / sheetFrames);
  return (
    <AbsoluteFill
      style={{
        background: "#0b1520",
        color: "#f7f2e7",
        fontFamily: "DejaVu Sans",
        padding: "32px 48px",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          justifyContent: "space-between",
          marginBottom: 24,
        }}
      >
        <div style={{ fontSize: 36, fontFamily: "DejaVu Serif" }}>
          Tranh dùng chung
        </div>
        <div style={{ color: "#dfbd87", fontSize: 20 }}>
          {cards.length} tranh  ·  {page + 1} /{" "}
          {Math.ceil(cards.length / sheetSize)}
        </div>
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3,minmax(0,1fr))",
          gap: "24px 20px",
        }}
      >
        {cards.slice(page * sheetSize, (page + 1) * sheetSize).map((card) => (
          <div key={card.image + card.key}>
            <Img
              src={asset(card.image)}
              style={{
                width: "100%",
                height: 199,
                objectFit: "cover",
                borderRadius: 8,
              }}
            />
            <div
              style={{
                fontSize: 20,
                marginTop: 7,
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {card.title}
            </div>
            <div
              style={{
                fontSize: 16,
                color: "#e1bd84",
                marginTop: 5,
                display: "flex",
                justifyContent: "space-between",
              }}
            >
              <span>{card.key}</span>
              <span style={{ color: "#adc0ce" }}>{card.jobs.length} video</span>
            </div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
