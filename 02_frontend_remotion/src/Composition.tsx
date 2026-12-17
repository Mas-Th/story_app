import { Composition } from "remotion";
import { Timeline } from "./remotion/10_RENDER_ENGINE";
import { demo, duration, format } from "./remotion/01_VIDEO_CONFIG";

export const MyComposition = () => (
  <Composition
    id="MyComp"
    component={Timeline}
    {...format}
    defaultProps={demo}
    durationInFrames={duration(demo)}
    calculateMetadata={({ props }) => ({ durationInFrames: duration(props) })}
  />
);

import { Artwork } from "./remotion/04_ELEMENT_ENGINE";
export const Plate = ({ three, phase }: { three: boolean; phase: number }) => (
  <div
    style={{
      width: format.width,
      height: format.height,
      background: "#071727",
    }}
  >
    <Artwork scene={{ ...demo.scenes[0], three }} t={phase} />
  </div>
);
