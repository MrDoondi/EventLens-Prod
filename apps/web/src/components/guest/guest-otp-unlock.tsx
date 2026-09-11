"use client";

import { FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { toast } from "@/components/ui/toast";

type GuestOtpUnlockProps = {
  galleryId: string;
  galleryTitle: string;
  onUnlocked: () => void;
  /** "hd" = verify only for unmarked original downloads */
  purpose?: "unlock" | "hd";
};

export function GuestOtpUnlock({
  galleryId,
  galleryTitle,
  onUnlocked,
  purpose = "unlock",
}: GuestOtpUnlockProps) {
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [notifyOptIn, setNotifyOptIn] = useState(true);
  const [step, setStep] = useState<"phone" | "code">("phone");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [maskedPhone, setMaskedPhone] = useState<string | null>(null);

  async function requestCode(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const response = await fetch(`/api/public/galleries/${galleryId}/otp/request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone, notify_opt_in: notifyOptIn }),
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok) {
      setError(data?.error?.message || "Could not send a code. Try again.");
      return;
    }
    setMaskedPhone(data.phone_e164 ?? phone);
    setStep("code");
    toast.add({
      type: "success",
      title: "Code sent",
      description: "Check your phone for a 6-digit code.",
      timeout: 3500,
    });
  }

  async function verifyCode(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const response = await fetch(`/api/public/galleries/${galleryId}/otp/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone, code }),
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok) {
      setError(data?.error?.message || "That code did not work.");
      return;
    }
    toast.add({
      type: "success",
      title: purpose === "hd" ? "Phone verified" : "You're in",
      description:
        purpose === "hd"
          ? "You can download HD originals now."
          : "You can find your photos now.",
      timeout: 2500,
    });
    onUnlocked();
  }

  return (
    <div className="flex flex-col gap-5 rounded-xl border border-border/70 bg-card/50 p-5">
      <div className="flex flex-col gap-2">
        <h2 className="font-display text-xl tracking-tight">
          {purpose === "hd" ? "Verify for HD downloads" : "Verify your phone"}
        </h2>
        <p className="text-sm leading-relaxed text-muted-foreground">
          {purpose === "hd" ? (
            <>
              HD originals are unmarked full-resolution files. Enter your number to unlock
              downloads for <span className="text-foreground">{galleryTitle}</span>.
            </>
          ) : (
            <>
              Enter your number to open <span className="text-foreground">{galleryTitle}</span>.
              We&apos;ll only use it to notify you when more photos are ready — if you opt in.
            </>
          )}
        </p>
      </div>

      {step === "phone" ? (
        <form onSubmit={(e) => void requestCode(e)} className="flex flex-col gap-4">
          <Field data-invalid={error ? true : undefined}>
            <FieldLabel htmlFor="guest-phone">Phone number</FieldLabel>
            <Input
              id="guest-phone"
              name="phone"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              placeholder="98765 43210"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              required
            />
            <p className="text-xs text-muted-foreground">India numbers default to +91.</p>
          </Field>

          <label
            htmlFor="guest-notify"
            className="flex items-start gap-3 text-sm text-muted-foreground"
          >
            <input
              id="guest-notify"
              type="checkbox"
              checked={notifyOptIn}
              onChange={(e) => setNotifyOptIn(e.target.checked)}
              className="mt-1 size-4 accent-[var(--primary)]"
            />
            <span>
              Notify me on this number when new photos are added to this gallery.
            </span>
          </label>

          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}

          <Button type="submit" size="lg" disabled={busy || phone.trim().length < 8}>
            {busy ? "Sending…" : "Send code"}
          </Button>
        </form>
      ) : (
        <form onSubmit={(e) => void verifyCode(e)} className="flex flex-col gap-4">
          <p className="text-sm text-muted-foreground">
            Code sent to <span className="text-foreground">{maskedPhone}</span>
          </p>
          <Field data-invalid={error ? true : undefined}>
            <FieldLabel htmlFor="guest-otp">6-digit code</FieldLabel>
            <Input
              id="guest-otp"
              name="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="123456"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              required
            />
          </Field>

          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}

          <div className="flex flex-col gap-2 sm:flex-row">
            <Button type="submit" size="lg" className="sm:flex-1" disabled={busy || code.length < 4}>
              {busy ? "Checking…" : "Verify & continue"}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="lg"
              className="sm:flex-1"
              disabled={busy}
              onClick={() => {
                setStep("phone");
                setCode("");
                setError(null);
              }}
            >
              Change number
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
