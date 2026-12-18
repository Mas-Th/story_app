import {
  ContactSheet,
  sheetFrames,
  sheetSize,
} from "./remotion/02_ASSET_MANAGER/ContactSheet";
import {
  AbsoluteFill,
  Composition,
  Folder,
  Series,
  Html5Audio,
  useCurrentFrame,
} from "remotion";
import { Film } from "../films/MoonFilm";
import {
  duration,
  format,
  type TimelineProps,
} from "./remotion/01_VIDEO_CONFIG";
import { catalog } from "./remotion/01_VIDEO_CONFIG/catalog";
import type { StudioFilm } from "./remotion/01_VIDEO_CONFIG/studio-types";
import { asset } from "./remotion/02_ASSET_MANAGER";
import { Timeline } from "./remotion/10_RENDER_ENGINE";

const MoonPreview = ({ shots, mix, captions }: StudioFilm) => {
  const frame = useCurrentFrame();
  const line = captions.find((c) => frame >= c.start && frame < c.end);
  return (
    <>
      <Film shots={shots} />
      <Html5Audio src={asset(mix)} />
      {line && (
        <AbsoluteFill
          style={{
            justifyContent: "flex-end",
            alignItems: "center",
            whiteSpace: "pre-line",
            textAlign: "center",
            font: "32px Noto Sans",
            color: "white",
            paddingBottom: 46,
            textShadow: "0 2px 6px black",
          }}
        >
          {line.text}
        </AbsoluteFill>
      )}
    </>
  );
};

const Empty = ({ title, message }: { title: string; message: string }) => (
  <AbsoluteFill
    style={{
      background: "#101c2e",
      color: "#ffdb9e",
      alignItems: "center",
      justifyContent: "center",
      font: "48px Noto Serif",
      gap: 22,
    }}
  >
    {title}
    <div style={{ font: "27px Noto Sans", color: "white" }}>{message}</div>
  </AbsoluteFill>
);

const Episode = ({ chapters }: { chapters: TimelineProps[] }) => (
  <Series>
    {chapters.map((chapter, index) => (
      <Series.Sequence key={index} durationInFrames={duration(chapter)}>
        <Timeline {...chapter} />
      </Series.Sequence>
    ))}
  </Series>
);

export const StudioLibrary = () => (
  <>
    {catalog.map((group) => (
      <Folder key={group.name} name={group.name}>
        {group.items.map(
          ({ id, title, timeline, film, message, cards, parts }) => {
            if (parts) {
              const chapters = parts.map((part) => {
                const source = group.items.find(
                  (item) => item.id === part,
                )?.timeline;
                if (!source) throw new Error("Thiếu chương " + part);
                return source;
              });
              return (
                <Composition
                  key={id}
                  id={id}
                  component={Episode}
                  {...format}
                  durationInFrames={chapters.reduce(
                    (total, chapter) => total + duration(chapter),
                    0,
                  )}
                  defaultProps={{ chapters }}
                />
              );
            }
            if (cards)
              return (
                <Composition
                  key={id}
                  id={id}
                  component={ContactSheet}
                  {...format}
                  durationInFrames={
                    sheetFrames * Math.ceil(cards.length / sheetSize)
                  }
                  defaultProps={{ cards }}
                />
              );
            if (film)
              return (
                <Composition
                  key={id}
                  id={id}
                  component={MoonPreview}
                  {...format}
                  durationInFrames={5400}
                  defaultProps={film}
                />
              );
            if (timeline)
              return (
                <Composition
                  key={id}
                  id={id}
                  component={Timeline}
                  {...format}
                  durationInFrames={duration(timeline)}
                  defaultProps={timeline}
                />
              );
            return (
              <Composition
                key={id}
                id={id}
                component={Empty}
                {...format}
                durationInFrames={90}
                defaultProps={{ title, message: message ?? "Chưa có dữ liệu" }}
              />
            );
          },
        )}
      </Folder>
    ))}
  </>
);
