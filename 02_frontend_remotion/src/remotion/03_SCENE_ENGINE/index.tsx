import { MathStory } from "../04_ELEMENT_ENGINE/MathStory";
import { StoryGraphic } from "../04_ELEMENT_ENGINE/StoryGraphic";
import { FocusFrame } from "../06_CINEMATIC_ENGINE/FocusFrame";
import { Embers } from "../07_VFX_ENGINE/Embers";
import { Heading } from "../09_POST_PRODUCTION/Heading";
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
  const math = /^toan201-l(0[1-9]|1[0-2])-b01-s([1-4])$/.exec(scene.id);
  if (math)
    return (
      <MathStory
        scene={scene}
        grade={Number(math[1])}
        step={Number(math[2])}
        frame={frame}
      />
    );
  return (
    <AbsoluteFill style={{ background: "#071727" }}>
      <FocusFrame scene={scene} frame={frame} t={t}>
        <Camera motion={scene.motion} t={t}>
          <Artwork scene={scene} t={t} />
        </Camera>
      </FocusFrame>
      {scene.graphic && (
        <StoryGraphic
          kind={scene.graphic}
          labels={scene.graphicLabels}
          frame={frame}
          t={t}
        />
      )}
      {scene.direction?.embers && <Embers scene={scene} frame={frame} t={t} />}
      {scene.direction?.heading && (
        <Heading heading={scene.direction.heading} frame={frame} />
      )}
      {(!scene.direction || scene.direction.titles === "classic") && (
        <Atmosphere />
      )}
      <Titles scene={scene} frame={frame} />
      {scene.audio && (
        <Narration gain={scene.direction?.voice_gain} path={scene.audio} />
      )}
    </AbsoluteFill>
  );
};
