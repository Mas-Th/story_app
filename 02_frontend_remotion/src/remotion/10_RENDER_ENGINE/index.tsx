import { Series, Html5Audio, useVideoConfig, interpolate } from "remotion";
import type { TimelineProps } from "../01_VIDEO_CONFIG";
import { Shot } from "../03_SCENE_ENGINE";
import { asset } from "../02_ASSET_MANAGER";

const PreviewMusic = ({ path }: { path: string }) => {
  const { durationInFrames } = useVideoConfig();
  return (
    <Html5Audio
      src={asset(path)}
      loop
      volume={(frame) =>
        interpolate(
          frame,
          [
            Math.max(0, durationInFrames - 60),
            Math.max(1, durationInFrames - 1),
          ],
          [0.72, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
        )
      }
    />
  );
};

export const Timeline = ({ scenes, music }: TimelineProps) => (
  <>
    {music && <PreviewMusic path={music} />}
    <Series>
      {scenes.map((scene) => (
        <Series.Sequence key={scene.id} durationInFrames={scene.frames}>
          <Shot scene={scene} />
        </Series.Sequence>
      ))}
    </Series>
  </>
);
