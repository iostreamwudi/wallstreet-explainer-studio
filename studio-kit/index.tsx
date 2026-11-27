import React from "react";
import {AbsoluteFill, Composition, registerRoot} from "remotion";
import {PageFlipIntro} from "./components/PageFlipIntro";
import {ChipStackIcon, WaferDieIcon} from "./components/ChipIcons";
import {CinemaFilmAtmosphere, DeskLampLightSweep, HandDrawnRedCircle, RadarSonarPin} from "./components/StudioVFX";
import {DiagonalGoldWipe} from "./components/EditorialChrome";

const DeskDemo: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: "#25231E", justifyContent: "center", alignItems: "center"}}>
    <div style={{display: "flex", alignItems: "center", gap: 56}}><ChipStackIcon size={210} /><WaferDieIcon size={210} /></div>
    <HandDrawnRedCircle startFrame={12} width={340} height={290} style={{position: "absolute", left: 550, top: 807}} />
    <RadarSonarPin x={811} y={890} active />
    <DeskLampLightSweep startFrame={23} duration={32} />
    <CinemaFilmAtmosphere />
    <DiagonalGoldWipe triggerFrame={90} />
  </AbsoluteFill>
);

const StudioKit: React.FC = () => <>
  <Composition id="PageFlipIntro" component={PageFlipIntro} durationInFrames={180} width={1080} height={1920} fps={30} defaultProps={{title: "FIELD NOTES", subtitle: "观察手记"}} />
  <Composition id="DeskMarks" component={DeskDemo} durationInFrames={120} width={1080} height={1920} fps={30} />
</>;

registerRoot(StudioKit);
