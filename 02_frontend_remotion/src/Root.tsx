import { StudioLibrary } from "./StudioLibrary";
import { Composition, Folder, getRemotionEnvironment } from "remotion";
import { MyComposition, Plate } from "./Composition";
import { format } from "./remotion/01_VIDEO_CONFIG";

export const RemotionRoot = () => (
  <>
    {getRemotionEnvironment().isStudio && <StudioLibrary />}
    <MyComposition />
    <Folder name="99-Thu-nghiem">
      <Composition
        id="Plate"
        component={Plate}
        defaultProps={{ three: false, phase: 0.5 }}
        durationInFrames={1}
        {...format}
      />
    </Folder>
  </>
);
