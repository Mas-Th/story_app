import { AbsoluteFill, useCurrentFrame } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";
import { Artwork } from "../04_ELEMENT_ENGINE";
import { progress } from "../05_ANIMATION_ENGINE";
import { Camera } from "../06_CINEMATIC_ENGINE";
import { Atmosphere } from "../07_VFX_ENGINE";
import { Narration } from "../08_AUDIO_ENGINE";
import { Titles } from "../09_POST_PRODUCTION";
export const Shot = ({ scene }: { scene: Scene }) => {
  const frame = useCurrentFrame();
  const t = progress(frame, scene.frames);
  return (
    <AbsoluteFill style={{ background: "#071727" }}>
      <Camera motion={scene.motion} t={t}>
        <Artwork scene={scene} t={t} />
      </Camera>
      <Atmosphere />
      <Titles scene={scene} frame={frame} />
      {scene.audio && <Narration path={scene.audio} />}
    </AbsoluteFill>
  );
};
