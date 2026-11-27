import React, {useId} from "react";
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {CinemaFilmAtmosphere, OpticalLensFlare, clamp01, quintic, settle} from "./StudioVFX";
import {FONTS} from "../theme";

const flips = [0, 5, 10, 15, 19, 23, 27, 30, 33, 36, 39, 42, 45, 48, 51, 54];
const swatches = ["#A9533B", "#3C6862", "#CB9B51", "#69627C"];
const cover: React.CSSProperties = {width: "100%", height: "100%", objectFit: "cover"};

const Page: React.FC<{index: number; images: string[]}> = ({index, images}) => {
  if (images.length) return <Img src={staticFile(images[index % images.length])} style={cover} />;
  const color = swatches[index % swatches.length];
  return (
    <AbsoluteFill style={{background: color}}>
      <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
        <g fill="none" stroke="#F5E7CF" strokeWidth="8" transform={`translate(${210 + index * 29} 920) rotate(${index * 12})`}>
          {Array.from({length: 14}, (_, n) => <ellipse key={n} rx={150 + n * 41} ry={240 + n * 43} />)}
        </g>
      </svg>
    </AbsoluteFill>
  );
};

export type PageFlipProps = {
  title: string;
  subtitle?: string;
  pages?: string[];
  titleVideo?: string;
  audio?: string;
};

/** Six seconds. Optional sources are relative to the composition's public directory. */
export const PageFlipIntro: React.FC<PageFlipProps> = ({title, subtitle = "", pages = [], titleVideo, audio}) => {
  const {fps} = useVideoConfig();
  const frame = useCurrentFrame() * 30 / fps;
  const maskId = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const fade = 1 - quintic(frame, 168, 12);
  const reveal = quintic(frame, 53, 8);
  const pull = quintic(frame, 56, 64);
  const solid = quintic(frame, 108, 14);
  const sub = settle(frame, 122, 18);
  const sheen = quintic(frame, 128, 36);
  const page = Math.max(0, flips.filter((start) => start <= frame).length - 1);
  const titleStyle = {x: 490, y: 176, textAnchor: "middle" as const, fontFamily: FONTS.display, fontSize: 150, fontWeight: 800, textLength: 820, lengthAdjust: "spacingAndGlyphs" as const};
  return (
    <AbsoluteFill style={{background: "#101112", overflow: "hidden", opacity: fade}}>
      {audio && <Audio src={staticFile(audio)} />}
      {frame < 62 && <AbsoluteFill style={{perspective: 1700, overflow: "hidden"}}>
        <Page index={page + 1} images={pages} />
        {[page - 1, page].filter((i) => i >= 0).map((i) => {
          const duration = Math.max(4, ((flips[i + 1] ?? flips[i] + 5) - flips[i]) * 1.45);
          const t = clamp01((frame - flips[i]) / duration);
          const p = t * t * (3 - 2 * t);
          const shadow = 0.62 * Math.sin(Math.PI * p);
          if (t === 1) return null;
          return <div key={i} style={{position: "absolute", inset: -16, transformOrigin: "left center", transform: `rotateY(${-122 * p}deg) translateZ(${18 * (1 - p)}px)`, boxShadow: `26px 0 65px rgba(0,0,0,${shadow})`, overflow: "hidden"}}>
            <Page index={i} images={pages} />
            <AbsoluteFill style={{background: `linear-gradient(90deg,rgba(0,0,0,.45),transparent 18%,rgba(255,242,205,${shadow * .36}) ${(1 - p) * 85}%,rgba(0,0,0,${shadow * .58}))`}} />
          </div>;
        })}
      </AbsoluteFill>}
      {frame >= 53 && <AbsoluteFill style={{opacity: reveal, perspective: 1700, background: "radial-gradient(ellipse at 50% 45%,#342F28,#101112 60%)", justifyContent: "center", alignItems: "center"}}>
        <div style={{width: "92%", textAlign: "center", transform: `scale(${interpolate(pull,[0,1],[3.6,1])}) rotateY(${-18 * (1 - pull)}deg) rotateX(${10 * (1 - pull)}deg)`}}>
          <svg width="100%" viewBox="0 0 980 240">
            <defs>
              <mask id={maskId}><text {...titleStyle} fill="#FFF">{title}</text></mask>
              <linearGradient id={maskId + "sheen"}>
                <stop stopColor="#F8F5ED" /><stop offset={sheen} stopColor="#D7AF69" /><stop offset="1" stopColor="#F8F5ED" />
              </linearGradient>
            </defs>
            {solid < 1 && <g mask={`url(#${maskId})`} opacity={1 - solid}>
              <foreignObject width="980" height="240">
                <div style={{position: "relative", width: 980, height: 240}}>
                  {titleVideo
                    ? <Sequence from={Math.round(53 * fps / 30)} layout="none"><OffthreadVideo muted src={staticFile(titleVideo)} style={cover} /></Sequence>
                    : <Page index={page} images={pages} />}
                </div>
              </foreignObject>
            </g>}
            <text {...titleStyle} fill="none" stroke="#F2EBDD" strokeWidth={1.5} opacity={1 - solid}>{title}</text>
            <text {...titleStyle} fill={`url(#${maskId}sheen)`} opacity={solid}>{title}</text>
          </svg>
          {subtitle && <div style={{fontFamily: FONTS.sans, fontSize: 36, letterSpacing: 6, opacity: sub, color: "#DED8CF"}}>{subtitle}</div>}
        </div>
      </AbsoluteFill>}
      <OpticalLensFlare triggerFrame={Math.round(120 * fps / 30)} />
      <CinemaFilmAtmosphere />
    </AbsoluteFill>
  );
};
