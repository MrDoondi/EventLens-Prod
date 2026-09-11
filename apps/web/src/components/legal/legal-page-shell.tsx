import Link from "next/link";

import { SiteLegalLinks } from "@/components/legal/site-legal-links";
import { DotPattern } from "@/components/ui/dot-pattern";

type LegalPageShellProps = {
  title: string;
  description?: string;
  children: React.ReactNode;
};

export function LegalPageShell({ title, description, children }: LegalPageShellProps) {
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

      <div className="relative z-10 mx-auto flex min-h-svh w-full max-w-2xl flex-col px-5 py-10 sm:px-8">
        <header className="mb-10 flex flex-col gap-4">
          <Link
            href="/"
            className="font-display text-xl tracking-tight text-foreground transition-colors hover:text-primary"
          >
            EventLens
          </Link>
          <div className="h-px w-12 bg-gold/70" aria-hidden="true" />
          <div className="flex flex-col gap-2">
            <h1 className="font-display text-3xl tracking-tight sm:text-4xl">{title}</h1>
            {description ? (
              <p className="text-sm leading-relaxed text-muted-foreground">{description}</p>
            ) : null}
          </div>
        </header>

        <main className="flex-1 text-sm leading-relaxed text-muted-foreground [&_h2]:mt-8 [&_h2]:mb-2 [&_h2]:font-display [&_h2]:text-lg [&_h2]:tracking-tight [&_h2]:text-foreground [&_p+p]:mt-3 [&_ul]:mt-3 [&_ul]:list-disc [&_ul]:space-y-2 [&_ul]:pl-5">
          {children}
        </main>

        <footer className="mt-12 flex flex-col gap-3 border-t border-border/70 pt-6 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
          <p>EventLens</p>
          <SiteLegalLinks />
        </footer>
      </div>
    </div>
  );
}
