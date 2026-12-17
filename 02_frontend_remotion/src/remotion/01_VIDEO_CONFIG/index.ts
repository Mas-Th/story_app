export const format = { width: 1280, height: 720, fps: 30 };
export type Motion = { from: number; to: number; pan: number };
export type Scene = {
  id: string;
  title: string;
  caption: string;
  frames: number;
  motion: Motion;
  image: string | null;
  audio: string | null;
  three: boolean;
};
export type TimelineProps = { version: 1; scenes: Scene[] };
export const duration = ({ scenes, version }: TimelineProps) => {
  if (
    version !== 1 ||
    !scenes.length ||
    scenes.some((s) => !Number.isInteger(s.frames) || s.frames < 1)
  )
    throw Error("Invalid timeline v1");
  return scenes.reduce((sum, s) => sum + s.frames, 0);
};
export const demo: TimelineProps = {
  version: 1,
  scenes: [
    {
      id: "01",
      title: "Miền sương",
      caption: "Chớm bình minh trên những dãy núi.",
      frames: 120,
      motion: { from: 1, to: 1.12, pan: 0 },
      image: null,
      audio: null,
      three: false,
    },
    {
      id: "02",
      title: "Quỹ đạo",
      caption: "Ánh sáng khắc một đường cong giữa màn đêm.",
      frames: 120,
      motion: { from: 1.08, to: 1, pan: 0 },
      image: null,
      audio: null,
      three: true,
    },
  ],
};
