import React from "react";
import { Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { clamp, EASE } from "./ui";

// The recorded demo card (public/rec.mp4 is the card cropped out of the screen recording, 2342x1396).
const SRC_W = 2342;
const SRC_H = 1396;
const BASE_W = 1600; // card width on a 1920x1080 frame when not zoomed
const BASE_H = (BASE_W * SRC_H) / SRC_W;

// A camera keyframe: at scene second `t`, zoom `z` centred on card point (fx, fy) in 0..1 card coordinates.
export type Cam = { t: number; z: number; fx: number; fy: number };
const REST = { z: 1, fx: 0.5, fy: 0.5 };

const camAt = (cams: Cam[], sec: number) => {
  if (!cams.length) return REST;
  if (sec <= cams[0].t) return cams[0];
  for (let i = 1; i < cams.length; i++) {
    const a = cams[i - 1];
    const b = cams[i];
    if (sec <= b.t) {
      const p = Easing.bezier(0.65, 0, 0.35, 1)((sec - a.t) / Math.max(0.001, b.t - a.t));
      return { z: a.z + (b.z - a.z) * p, fx: a.fx + (b.fx - a.fx) * p, fy: a.fy + (b.fy - a.fy) * p };
    }
  }
  return cams[cams.length - 1];
};

export const Card: React.FC<{
  clip: readonly [number, number]; // source seconds
  durationInFrames: number;
  cams?: Cam[];
  enter?: "fly" | "swing";
}> = ({ clip, durationInFrames, cams = [], enter = "swing" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const rate = (clip[1] - clip[0]) / (durationInFrames / fps);
  const { z, fx, fy } = camAt(cams, sec);

  // entrance: "fly" = big 3D tilt-in for the first appearance, "swing" = quick 3D swing between scenes
  const inDur = enter === "fly" ? 1.6 * fps : 0.55 * fps;
  const p = interpolate(frame, [0, inDur], [0, 1], { ...clamp, easing: EASE });
  const rotX = enter === "fly" ? (1 - p) * 38 : 0;
  const rotY = enter === "fly" ? (1 - p) * -26 : (1 - p) * 14;
  const rotZ = enter === "fly" ? (1 - p) * 6 : 0;
  const s0 = enter === "fly" ? 0.55 : 0.94;
  const blurIn = (1 - p) * (enter === "fly" ? 6 : 14);
  // exit: slight push + blur in the last frames so cuts feel like motion, not jumps
  const q = interpolate(frame, [durationInFrames - 0.3 * fps, durationInFrames], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });

  const W = BASE_W * z;
  const H = BASE_H * z;
  const left = 960 - fx * W;
  const top = 540 - fy * H;
  return (
    <div style={{ position: "absolute", inset: 0, perspective: 1800, perspectiveOrigin: "50% 40%" }}>
      <div
        style={{
          position: "absolute",
          left,
          top,
          width: W,
          height: H,
          borderRadius: 26 * z,
          overflow: "hidden",
          background: "#fff",
          boxShadow: `0 ${40 * (1 - p * 0.3)}px ${120}px rgba(20,21,24,${0.18 + (1 - p) * 0.1}), 0 6px 18px rgba(20,21,24,.08)`,
          transformOrigin: `${fx * 100}% ${fy * 100}%`,
          rotate: `${rotZ}deg`,
          transform: `rotateX(${rotX}deg) rotateY(${rotY + q * -6}deg)`,
          scale: (s0 + (1 - s0) * p) * (1 + q * 0.03),
          filter: `blur(${blurIn + q * 10}px)`,
          opacity: interpolate(frame, [0, 0.25 * fps], [0, 1], clamp),
        }}
      >
        <Video
          src={staticFile("rec.mp4")}
          muted
          trimBefore={Math.round(clip[0] * fps)}
          trimAfter={Math.round(clip[1] * fps)}
          playbackRate={rate}
          style={{ width: "100%", height: "100%", display: "block" }}
        />
      </div>
    </div>
  );
};
