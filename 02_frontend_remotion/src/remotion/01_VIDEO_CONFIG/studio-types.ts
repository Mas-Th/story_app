import type { Card } from "../02_ASSET_MANAGER/ContactSheet";
import type { FilmProps } from "../../../films/MoonFilm";
import type { TimelineProps } from "./index";

export type StudioFilm = FilmProps & {
  mix: string;
  captions: { start: number; end: number; text: string }[];
};
export type StudioGroup = {
  name: string;
  items: {
    id: string;
    title: string;
    parts?: string[];
    timeline?: TimelineProps;
    film?: StudioFilm;
    cards?: Card[];
    message?: string;
  }[];
};
