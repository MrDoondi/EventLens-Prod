"use client";

import Link from "next/link";
import { Camera, Share2, Sparkles } from "lucide-react";

import { SiteLogo } from "@/components/brand/site-logo";
import { GuestLinkForm } from "@/components/marketing/guest-link-form";
import { HeroPrintWall } from "@/components/marketing/hero-print-wall";
import { SiteLegalLinks } from "@/components/legal/site-legal-links";
import { BentoGrid } from "@/components/ui/bento-grid";
import { BlurFade } from "@/components/ui/blur-fade";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import { DotPattern } from "@/components/ui/dot-pattern";
import { MagicCard } from "@/components/ui/magic-card";
import { SparklesText } from "@/components/ui/sparkles-text";
import { cn } from "@/lib/utils";

const steps = [
  {
    Icon: Camera,
    name: "Upload the day",
    description: "Drop event galleries into a calm studio built for photographers.",
  },
  {
    Icon: Sparkles,
    name: "Index every face",
    description: "Photos are prepared so guests can find themselves in seconds.",
  },
  {
    Icon: Share2,
    name: "Share the portal",
    description: "Send one link. Guests open a private gallery and search with a selfie.",
  },
] as const;

export function LandingPage() {
  return (
    <div className="min-h-svh bg-background text-foreground">
      <header className="relative z-20 flex items-center justify-between px-5 py-5 md:px-10">
        <SiteLogo size={28} priority wordmarkClassName="text-lg text-foreground/90" />
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            className="text-muted-foreground"
            render={<Link href="/login" />}
            nativeButton={false}
          >
            Sign in
          </Button>
          <Button size="sm" render={<Link href="/register" />} nativeButton={false}>
            Start free
          </Button>
        </div>
      </header>

      <section className="relative isolate flex min-h-[calc(100svh-4.5rem)] flex-col justify-end overflow-hidden px-5 pb-16 pt-10 md:justify-center md:px-10 md:pb-24 md:pt-6">
        <HeroPrintWall />
        <DotPattern
          width={28}
          height={28}
          cr={0.9}
          className="text-foreground/[0.07] [mask-image:radial-gradient(ellipse_at_center,white,transparent_75%)]"
        />

        <div className="relative z-10 flex max-w-2xl flex-col gap-6">
          <BlurFade delay={0.02} duration={0.28} offset={8} direction="up" inView>
            <div className="flex flex-col items-start gap-5">
              <SiteLogo href={null} showWordmark={false} size={72} priority />
              <SparklesText
                sparklesCount={6}
                colors={{ first: "#c4a574", second: "#f4f0e8" }}
                className="font-display text-5xl font-semibold tracking-tight text-foreground sm:text-6xl md:text-7xl"
              >
                EventLens
              </SparklesText>
            </div>
          </BlurFade>

          <BlurFade delay={0.08} duration={0.28} offset={8} direction="up" inView>
            <h1 className="max-w-xl font-display text-2xl leading-snug font-medium text-foreground/95 sm:text-3xl md:text-4xl">
              Event photography that finds every guest.
            </h1>
          </BlurFade>

          <BlurFade delay={0.12} duration={0.28} offset={8} direction="up" inView>
            <p className="max-w-md text-base leading-relaxed text-muted-foreground md:text-lg">
              Upload galleries, share one link, and let guests discover their photos with a selfie.
            </p>
          </BlurFade>

          <BlurFade delay={0.16} duration={0.3} offset={8} direction="up" inView>
            <div className="flex flex-col gap-4 pt-1">
              <div className="flex flex-wrap items-center gap-3">
                <Button
                  size="lg"
                  className="h-10 px-5"
                  render={<Link href="/login" />}
                  nativeButton={false}
                >
                  Open studio
                </Button>
                <Button
                  variant="ghost"
                  size="lg"
                  className="h-10 px-3 text-muted-foreground"
                  render={<Link href="/register" />}
                  nativeButton={false}
                >
                  Create an account
                </Button>
              </div>
              <GuestLinkForm />
            </div>
          </BlurFade>
        </div>
      </section>

      <section className="relative border-t border-border px-5 py-20 md:px-10 md:py-28">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-10">
          <BlurFade delay={0.04} duration={0.28} offset={8} direction="up" inView>
            <div className="flex max-w-xl flex-col gap-3">
              <p className="text-sm tracking-[0.14em] text-gold uppercase">How it works</p>
              <h2 className="font-display text-3xl tracking-tight md:text-4xl">
                Three steps from shoot to guest portal.
              </h2>
              <p className="text-sm text-muted-foreground">
                From the shoot day to the guest selfie — one calm flow.
              </p>
            </div>
          </BlurFade>

          <BentoGrid className="auto-rows-auto grid-cols-1 gap-4 md:auto-rows-[17rem] md:grid-cols-3">
            {steps.map((step, index) => (
              <BlurFade
                key={step.name}
                delay={0.06 + index * 0.05}
                duration={0.28}
                offset={8}
                direction="up"
                inView
                className="h-full"
              >
                <MagicCard
                  className="h-full rounded-xl"
                  gradientFrom="#c4a574"
                  gradientTo="#6b645c"
                  gradientColor="rgba(196, 165, 116, 0.12)"
                  gradientOpacity={0.55}
                >
                  <div
                    className={cn(
                      "relative flex h-full min-h-56 flex-col justify-between overflow-hidden p-6 md:min-h-0",
                    )}
                  >
                    <BorderBeam
                      size={80}
                      duration={9}
                      borderWidth={1}
                      colorFrom="#c4a574"
                      colorTo="#f4f0e8"
                      initialOffset={index * 20}
                    />
                    <step.Icon className="size-8 text-gold" aria-hidden="true" />
                    <div className="flex flex-col gap-2">
                      <h3 className="font-display text-xl text-foreground">{step.name}</h3>
                      <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">
                        {step.description}
                      </p>
                      <div className="mt-2 h-px w-8 bg-sage-soft/50" aria-hidden="true" />
                    </div>
                  </div>
                </MagicCard>
              </BlurFade>
            ))}
          </BentoGrid>
        </div>
      </section>

      <footer className="border-t border-border px-5 py-8 md:px-10">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
          <p>EventLens · event photography, delivered.</p>
          <div className="flex flex-wrap gap-4">
            <SiteLegalLinks className="text-muted-foreground" />
            <Link href="/login" className="transition-colors hover:text-foreground">
              Sign in
            </Link>
            <Link href="/register" className="transition-colors hover:text-foreground">
              Register
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
