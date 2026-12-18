import { AbsoluteFill } from "remotion";
import type { Scene } from "../01_VIDEO_CONFIG";

export function FocusFrame({
  scene,
  frame,
  t,
  children,
}: {
  scene: Scene;
  frame: number;
  t: number;
  children: React.ReactNode;
}) {
  const focus = scene.direction?.focus;
  const fade = focus
    ? Math.min(1, (frame + 3) / 8, (scene.frames - frame + 2) / 8)
    : 1;
  return (
    <AbsoluteFill
      style={{
        opacity: fade,
        transformOrigin: focus
          ? focus.x * 100 + "% " + focus.y * 100 + "%"
          : undefined,
        transform: focus
          ? "scale(" + (focus.start + (focus.end - focus.start) * t) + ")"
          : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
}
