import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { FONTS } from "../theme";
import { quintic, settle } from "./StudioVFX";

export interface V4Chunk {
  text: string;
  hl: string;
  tone: "gold" | "red";
  start: number;
  end: number;
  startFrame: number;
  endFrame: number;
}

export interface V4Scene {
  id: string;
  act: number;
  source: string;
  start: number;
  end: number;
  duration: number;
  startFrame: number;
  endFrame: number;
  chunks: V4Chunk[];
}

export interface V4Timeline {
  title: string;
  fps: number;
  width: number;
  height: number;
  totalDuration: number;
  totalFrames: number;
  introStart?: number;
  introEnd?: number;
  introStartFrame?: number;
  introEndFrame?: number;
  scenes: V4Scene[];
}

export interface CamKey {
  f: number;
  cx: number;
  cy: number;
  scale: number;
  tiltX: number;
  rotZ: number;
}

export function evalCamera(frame: number, keys: CamKey[]) {
  if (!keys.length) throw new Error("A camera track needs at least one keyframe.");
  if (frame <= keys[0].f) return keys[0];
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (frame <= b.f) {
      const p = quintic(frame, a.f, Math.max(1, b.f - a.f));
      return {
        cx: a.cx + (b.cx - a.cx) * p,
        cy: a.cy + (b.cy - a.cy) * p,
        scale: a.scale + (b.scale - a.scale) * p,
        tiltX: a.tiltX + (b.tiltX - a.tiltX) * p,
        rotZ: a.rotZ + (b.rotZ - a.rotZ) * p,
      };
    }
  }
  return keys[keys.length - 1];
}

export const Pushpin: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <div
    style={{
      position: "absolute",
      left: x - 13,
      top: y - 13,
      width: 26,
      height: 26,
      borderRadius: 999,
      background: "radial-gradient(circle at 35% 30%, #FF7868, #C9281D 68%, #680E08 100%)",
      boxShadow: "0 8px 16px rgba(0,0,0,0.8)",
      zIndex: 30,
    }}
  />
);

export const DeskTileGrid: React.FC<{
  src: string;
  cols: number;
  rows: number;
  parallaxX: number;
  parallaxY: number;
  brightness?: number;
}> = ({ src, cols, rows, parallaxX, parallaxY, brightness = 0.55 }) => (
  <div
    style={{
      position: "absolute",
      inset: -400,
      transform: `translate3d(${parallaxX}px, ${parallaxY}px, 0)`,
    }}
  >
    {Array.from({ length: cols }).map((_, cx) =>
      Array.from({ length: rows }).map((_, ry) => (
        <Img
          key={`${cx}-${ry}`}
          src={staticFile(src)}
          style={{
            position: "absolute",
            left: cx * 1800,
            top: ry * 1500,
            width: 1800,
            height: 1500,
            objectFit: "cover",
            filter: `brightness(${brightness}) contrast(1.14)`,
          }}
        />
      ))
    )}
  </div>
);

export const CinemaSubtitles: React.FC<{ scenes: V4Scene[] }> = ({ scenes }) => {
  const frame = useCurrentFrame();
  let cur: V4Chunk | null = null;
  let meta = "";

  for (const sc of scenes) {
    if (frame >= sc.startFrame - 1 && frame <= sc.endFrame + 4) {
      meta = sc.source || "";
      for (const ch of sc.chunks) {
        if (frame >= ch.startFrame - 1 && frame <= ch.endFrame + 2) {
          cur = ch;
          break;
        }
      }
      if (!cur && sc.chunks.length > 0 && frame <= sc.endFrame + 3) {
        cur = sc.chunks[sc.chunks.length - 1];
      }
      break;
    }
  }
  if (!cur) return null;

  const enter = settle(frame, cur.startFrame, 5);
  const hlColor = cur.tone === "red" ? "#FF6B5A" : "#F5D582";
  const parts = cur.hl && cur.text.includes(cur.hl) ? cur.text.split(cur.hl) : null;

  return (
    <div
      style={{
        position: "absolute",
        bottom: 222,
        left: 34,
        right: 34,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        textAlign: "center",
        zIndex: 80,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          fontFamily: FONTS.sans,
          fontSize: cur.text.length > 18 ? 35 : cur.text.length > 15 ? 38 : 40,
          fontWeight: 900,
          lineHeight: 1.28,
          letterSpacing: 1.2,
          color: "#FAF8F4",
          whiteSpace: "nowrap",
          textShadow: "0 4px 22px rgba(0,0,0,0.98), 0 1px 6px rgba(0,0,0,0.98)",
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [5, 0])}px)`,
        }}
      >
        {parts ? (
          <>
            {parts[0]}
            <span style={{ color: hlColor }}>{cur.hl}</span>
            {parts[1]}
          </>
        ) : (
          cur.text
        )}
      </div>
      {meta ? (
        <div
          style={{
            marginTop: 14,
            fontFamily: FONTS.mono,
            fontSize: 15,
            letterSpacing: 2.2,
            color: "rgba(218, 212, 200, 0.56)",
            textShadow: "0 2px 6px rgba(0,0,0,0.9)",
          }}
        >
          {meta}
        </div>
      ) : null}
    </div>
  );
};
