import Link from "next/link";

import { SiteLegalLinks } from "@/components/legal/site-legal-links";
import { DotPattern } from "@/components/ui/dot-pattern";
import { cn } from "@/lib/utils";

type AuthShellProps = {
  children: React.ReactNode;
  className?: string;
};

export function AuthShell({ children, className }: AuthShellProps) {
  return (
    <div className="relative isolate min-h-svh overflow-hidden bg-background text-foreground">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_70%_30%,#1a1712_0%,#0c0b0a_55%,#080706_100%)]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_15%_80%,color-mix(in_oklab,var(--sage)_16%,transparent),transparent_50%),radial-gradient(ellipse_at_90%_10%,color-mix(in_oklab,var(--gold)_12%,transparent),transparent_45%)]"
      />
      <DotPattern
        width={28}
        height={28}
        cr={0.9}
        className="text-foreground/[0.07] [mask-image:radial-gradient(ellipse_at_center,white,transparent_72%)]"
      />

      <div className="relative z-10 grid min-h-svh lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
        <aside className="hidden flex-col justify-between border-r border-border/80 p-10 lg:flex">
          <div className="flex flex-col gap-6">
            <Link
              href="/"
              className="font-display text-xl tracking-tight text-foreground transition-colors hover:text-primary"
            >
              EventLens
            </Link>
            <div className="h-px w-12 bg-gold/70" aria-hidden="true" />
          </div>
          <div className="flex max-w-sm flex-col gap-3">
            <p className="font-display text-3xl leading-snug tracking-tight text-foreground">
              Event photography that finds every guest.
            </p>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Sign in to manage events, upload photos, and share private guest portals.
            </p>
          </div>
          <div className="flex flex-col gap-3">
            <p className="text-xs text-muted-foreground">Quiet tools. Clear delivery.</p>
            <SiteLegalLinks className="text-xs text-muted-foreground" />
          </div>
        </aside>

        <main
          className={cn(
            "flex flex-col justify-center px-5 py-10 sm:px-8 lg:px-12",
            className,
          )}
        >
          <div className="mx-auto w-full max-w-[24rem]">
            <div className="mb-8 lg:hidden">
              <Link
                href="/"
                className="font-display text-xl tracking-tight text-foreground transition-colors hover:text-primary"
              >
                EventLens
              </Link>
            </div>
            {children}
            <div className="mt-8 flex justify-center lg:justify-start">
              <SiteLegalLinks className="text-xs text-muted-foreground" />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
