"use client";

import { motion, useReducedMotion } from "motion/react";
import { type RefObject } from "react";

import { cn } from "@/lib/utils";

type CameraOvalProps = {
  videoRef: RefObject<HTMLVideoElement | null>;
  cameraOn: boolean;
  searching: boolean;
};

export function CameraOval({ videoRef, cameraOn, searching }: CameraOvalProps) {
  const reduceMotion = useReducedMotion();

  return (
    <div className="relative mx-auto aspect-[3/4] w-full max-w-[280px] sm:max-w-[320px]">
      <div
        className={cn(
          "absolute inset-0 overflow-hidden rounded-[50%] border border-gold/40 bg-card shadow-[0_0_0_1px_rgba(196,165,116,0.12)]",
        )}
      >
        <video
          ref={videoRef}
          muted
          playsInline
          className={cn(
            "size-full object-cover",
            cameraOn ? "opacity-100" : "opacity-0",
          )}
        />
        {!cameraOn ? (
          <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-b from-[#1a1712] to-[#0c0b0a] px-6 text-center">
            <p className="text-sm text-muted-foreground">
              Center your face in the oval for the best match.
            </p>
          </div>
        ) : null}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_45%,rgba(12,11,10,0.55)_100%)]"
        />
      </div>

      {searching && !reduceMotion ? (
        <motion.div
          aria-hidden="true"
          className="pointer-events-none absolute inset-[-6px] rounded-[50%] border border-gold/70"
          animate={{ opacity: [0.25, 0.9, 0.25], scale: [0.98, 1.03, 0.98] }}
          transition={{ duration: 1.4, repeat: Infinity, ease: "easeInOut" }}
        />
      ) : null}

      {searching ? (
        <div className="absolute inset-x-0 bottom-6 flex justify-center">
          <span className="rounded-full border border-border/70 bg-background/80 px-3 py-1 text-xs text-foreground backdrop-blur-sm">
            Searching…
          </span>
        </div>
      ) : null}
    </div>
  );
}
