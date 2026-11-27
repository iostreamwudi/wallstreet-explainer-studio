// Black-Gold Editorial Documentary Design Tokens (9:16 Vertical, De-Branded)
export const THEME = {
  bgBase: "#14120F",
  bgWarm: "#1B1712",
  card: "#211D17",
  cardElevated: "#2A251D",
  cardSubtle: "rgba(33, 29, 23, 0.88)",
  borderGold: "rgba(229, 183, 88, 0.22)",
  borderMuted: "rgba(247, 244, 238, 0.08)",
  gold: "#E5B758",
  goldSoft: "rgba(229, 183, 88, 0.14)",
  goldGlow: "rgba(229, 183, 88, 0.35)",
  red: "#E85A3C",
  redSoft: "rgba(232, 90, 60, 0.16)",
  green: "#5CD28E",
  greenSoft: "rgba(92, 210, 142, 0.14)",
  textPrimary: "#F7F4EE",
  textPure: "#FFFFFF",
  textMuted: "#736D64",
  textDim: "#57524B",
  textCitation: "#8D867B",
  paperWhite: "#F8F6F1",
  paperInk: "#171512",
} as const;

export const FONTS = {
  sans: "'Noto Sans SC', -apple-system, BlinkMacSystemFont, 'PingFang SC', sans-serif",
  display: "'Noto Sans SC', sans-serif",
  num: "'Bebas Neue', 'Noto Sans SC', sans-serif",
  mono: "'SF Mono', monospace",
} as const;

export const SAFE = {
  topBreadcrumbY: 108,
  stageTop: 196,
  stageBottom: 1265,
  subtitleY: 1320,
  padX: 54,
} as const;

export interface ChunkItem {
  text: string;
  start: number;
  end: number;
  startFrame: number;
  endFrame: number;
}

export interface BeatItem {
  id: string;
  shot: string;
  act: number;
  start: number;
  end: number;
  duration: number;
  startFrame: number;
  endFrame: number;
  source: string;
  text: string;
  chunks: ChunkItem[];
}

export interface ShotItem {
  shot: string;
  act: number;
  start: number;
  end: number;
  startFrame: number;
  endFrame: number;
  beats: string[];
}

export interface TimelineData {
  title: string;
  fps: number;
  width: number;
  height: number;
  totalDuration: number;
  totalFrames: number;
  acts: { id: number; code: string; label: string }[];
  shots: ShotItem[];
  beats: BeatItem[];
}
