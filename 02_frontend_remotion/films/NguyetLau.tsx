import { Composition, registerRoot } from "remotion";
import { Film, type FilmProps } from "./MoonFilm";
const Root = () => (
  <Composition
    id="NguyetLau"
    component={Film}
    defaultProps={{ shots: [] as FilmProps["shots"] }}
    durationInFrames={5400}
    fps={30}
    width={1280}
    height={720}
  />
);
registerRoot(Root);
