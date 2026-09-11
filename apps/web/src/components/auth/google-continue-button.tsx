"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";

type GoogleContinueButtonProps = {
  returnTo?: string;
};

export function GoogleContinueButton({ returnTo = "/dashboard" }: GoogleContinueButtonProps) {
  const [configured, setConfigured] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const response = await fetch("/api/auth/google/status");
      const data = await response.json().catch(() => ({ configured: false }));
      if (!cancelled) {
        setConfigured(Boolean(data?.configured));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (configured !== true) {
    return null;
  }

  const href = `/api/auth/google/start?return_to=${encodeURIComponent(returnTo)}`;

  return (
    <div className="flex flex-col gap-3">
      <Button
        type="button"
        variant="outline"
        className="w-full"
        size="lg"
        disabled={busy}
        onClick={() => {
          setBusy(true);
          window.location.href = href;
        }}
      >
        {busy ? "Redirecting…" : "Continue with Google"}
      </Button>
      <div className="relative py-1">
        <div className="absolute inset-0 flex items-center" aria-hidden>
          <div className="w-full border-t border-border/70" />
        </div>
        <div className="relative flex justify-center text-xs uppercase tracking-wide">
          <span className="bg-card px-2 text-muted-foreground">or</span>
        </div>
      </div>
    </div>
  );
}
