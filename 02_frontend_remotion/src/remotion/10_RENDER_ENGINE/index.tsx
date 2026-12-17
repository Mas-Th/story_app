import { Series } from "remotion";
import type { TimelineProps } from "../01_VIDEO_CONFIG";
import { Shot } from "../03_SCENE_ENGINE";
export const Timeline = ({ scenes }: TimelineProps) => (
  <Series>
    {scenes.map((scene) => (
      <Series.Sequence key={scene.id} durationInFrames={scene.frames}>
        <Shot scene={scene} />
      </Series.Sequence>
    ))}
  </Series>
);
