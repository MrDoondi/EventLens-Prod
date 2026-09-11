"use client";

import { motion, useReducedMotion } from "motion/react";
import Image from "next/image";

type Frame = {
  src: string;
  alt: string;
  wide?: boolean;
};

const rowOne: Frame[] = [
  { src: "/marketing/hero-07-mandap.jpg", alt: "Couple under a floral mandap", wide: true },
  { src: "/marketing/hero-02-bouquet.jpg", alt: "Ivory bouquet" },
  { src: "/marketing/hero-01-dance.jpg", alt: "Reception dance", wide: true },
  { src: "/marketing/hero-11-jewelry.jpg", alt: "Gold kundan jewelry" },
];

const rowTwo: Frame[] = [
  { src: "/marketing/hero-09-pheras.jpg", alt: "Pheras around the fire" },
  { src: "/marketing/hero-10-baraat.jpg", alt: "Evening baraat", wide: true },
  { src: "/marketing/hero-08-mehndi.jpg", alt: "Henna and gold bangles" },
  { src: "/marketing/hero-05-reception.jpg", alt: "Guests under string lights", wide: true },
];

const rowThree: Frame[] = [
  { src: "/marketing/hero-12-sangeet.jpg", alt: "Sangeet reception dance", wide: true },
  { src: "/marketing/hero-04-table.jpg", alt: "Gold table setting" },
  { src: "/marketing/hero-03-ceremony.jpg", alt: "Ceremony aisle" },
  { src: "/marketing/hero-06-portrait.jpg", alt: "Evening terrace portrait" },
];

function HeroStrip({
  frames,
  reverse,
  duration,
  reduceMotion,
}: {
  frames: Frame[];
  reverse?: boolean;
  duration: number;
  reduceMotion: boolean | null;
}) {
  const loop = [...frames, ...frames];

  return (
    <div className="overflow-hidden">
      <motion.div
        className="flex w-max gap-3 pr-3"
        animate={
          reduceMotion
            ? undefined
            : { x: reverse ? ["-50%", "0%"] : ["0%", "-50%"] }
        }
        transition={
          reduceMotion
            ? undefined
            : { duration, ease: "linear", repeat: Infinity }
        }
      >
        {loop.map((frame, index) => (
          <div
            key={`${frame.src}-${index}`}
            className={`relative h-36 shrink-0 overflow-hidden rounded-sm bg-[#141210] md:h-44 ${
              frame.wide ? "w-56 md:w-72" : "w-36 md:w-44"
            }`}
          >
            <Image
              src={frame.src}
              alt={frame.alt}
              fill
              sizes="288px"
              className="object-cover"
              priority={index < 4}
            />
            <div className="absolute inset-0 bg-[linear-gradient(160deg,rgba(244,240,232,0.06),transparent_40%,rgba(196,165,116,0.1))]" />
          </div>
        ))}
      </motion.div>
    </div>
  );
}

export function HeroPrintWall() {
  const reduceMotion = useReducedMotion();

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_70%_40%,#1a1712_0%,#0c0b0a_55%,#080706_100%)]" />
      <div className="absolute inset-y-0 right-0 flex w-full flex-col justify-center gap-3 py-8 opacity-55 md:w-[64%] md:opacity-90">
        <HeroStrip frames={rowOne} duration={48} reduceMotion={reduceMotion} />
        <HeroStrip frames={rowTwo} reverse duration={56} reduceMotion={reduceMotion} />
        <HeroStrip frames={rowThree} duration={52} reduceMotion={reduceMotion} />
      </div>
      <div className="absolute inset-0 bg-linear-to-r from-background via-background/92 to-background/40 md:via-background/72 md:to-transparent" />
      <div className="absolute inset-x-0 bottom-0 h-40 bg-linear-to-t from-background to-transparent" />
    </div>
  );
}
