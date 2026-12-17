import { Composition } from "remotion";
import { MyComposition, Plate } from "./Composition";
import { format } from "./remotion/01_VIDEO_CONFIG";

export const RemotionRoot = () => (
  <>
    <MyComposition />
    <Composition
      id="Plate"
      component={Plate}
      defaultProps={{ three: false, phase: 0.5 }}
      durationInFrames={1}
      {...format}
    />
  </>
);
