"use client";

import Image from "next/image";

type GuestBrandHeaderProps = {
  organizationName?: string | null;
  organizationLogoUrl?: string | null;
  galleryTitle?: string | null;
  loading?: boolean;
  subtitle?: string;
};

export function GuestBrandHeader({
  organizationName,
  organizationLogoUrl,
  galleryTitle,
  loading,
  subtitle = "Privacy first — we only show photos that match your face. The full gallery is not listed.",
}: GuestBrandHeaderProps) {
  const brand = organizationName?.trim() || "EventLens";

  return (
    <header className="flex flex-col items-center gap-5 text-center sm:items-start sm:text-left">
      <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-center sm:gap-5">
        {organizationLogoUrl ? (
          <div className="relative size-20 shrink-0 overflow-hidden rounded-xl border border-border/60 bg-background/40 sm:size-24">
            <Image
              src={organizationLogoUrl}
              alt={`${brand} logo`}
              fill
              unoptimized
              className="object-contain p-2"
              sizes="96px"
              priority
            />
          </div>
        ) : (
          <div className="flex size-20 shrink-0 items-center justify-center rounded-xl border border-border/60 bg-primary/10 sm:size-24">
            <span className="font-display text-4xl text-primary sm:text-5xl">
              {brand.slice(0, 1).toUpperCase()}
            </span>
          </div>
        )}
        <div className="flex min-w-0 flex-col gap-1">
          <p className="font-display text-2xl leading-tight tracking-tight text-foreground sm:text-3xl">
            {brand}
          </p>
          {!organizationName ? (
            <p className="text-xs tracking-[0.14em] text-muted-foreground uppercase">
              Guest portal
            </p>
          ) : (
            <p className="text-xs tracking-[0.14em] text-gold uppercase">Guest gallery</p>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex w-full flex-col gap-2">
          <div className="mx-auto h-9 w-48 animate-pulse rounded-md bg-muted/40 sm:mx-0" />
          <div className="mx-auto h-4 w-64 animate-pulse rounded-md bg-muted/30 sm:mx-0" />
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          <h1 className="font-display text-3xl tracking-tight text-foreground/95 sm:text-4xl">
            {galleryTitle ?? "Unavailable"}
          </h1>
          <p className="text-sm leading-relaxed text-muted-foreground">{subtitle}</p>
        </div>
      )}
    </header>
  );
}
