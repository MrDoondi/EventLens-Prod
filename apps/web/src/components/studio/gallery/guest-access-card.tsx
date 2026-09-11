"use client";

import { CheckIcon, CopyIcon, ExternalLinkIcon } from "lucide-react";
import Link from "next/link";
import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { toast } from "@/components/ui/toast";

// Phone OTP / SMS is deferred for the hosted demo. Set true to restore the studio switch.
const GUEST_OTP_UI_ENABLED = false;

export type GalleryAccess = {
  id: string;
  title: string;
  is_public: boolean;
  event_is_public: boolean;
  guest_access_ready: boolean;
  require_guest_otp: boolean;
  watermark_enabled: boolean;
  guest_expires_at?: string | null;
};

type GuestAccessCardProps = {
  gallery: GalleryAccess;
  guestUrl: string;
  publishing: boolean;
  onEnable: () => Promise<void>;
  onDisable: () => Promise<void>;
  onToggleOtp: (required: boolean) => Promise<void>;
  onToggleWatermark: (enabled: boolean) => Promise<void>;
  onSetExpiry: (expiresAt: string | null) => Promise<void>;
};

function toDateInputValue(iso: string | null | undefined): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 10);
}

function endOfUtcDayIso(dateYmd: string): string {
  return `${dateYmd}T23:59:59.999Z`;
}

function isExpired(iso: string | null | undefined): boolean {
  if (!iso) return false;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return false;
  return date.getTime() < Date.now();
}

export function GuestAccessCard({
  gallery,
  guestUrl,
  publishing,
  onEnable,
  onDisable,
  onToggleOtp,
  onToggleWatermark,
  onSetExpiry,
}: GuestAccessCardProps) {
  const ready = gallery.guest_access_ready;
  const expired = ready && isExpired(gallery.guest_expires_at);
  const [copied, setCopied] = useState(false);
  const [expiryDate, setExpiryDate] = useState(() =>
    toDateInputValue(gallery.guest_expires_at),
  );

  useEffect(() => {
    setExpiryDate(toDateInputValue(gallery.guest_expires_at));
  }, [gallery.guest_expires_at]);

  async function copyLink() {
    if (!ready) {
      toast.add({
        type: "warning",
        title: "Guest access is off",
        description: "Enable guest access before copying the link.",
        timeout: 3500,
      });
      return;
    }
    await navigator.clipboard.writeText(guestUrl);
    setCopied(true);
    toast.add({
      type: "success",
      title: "Link copied",
      description: "Guest portal URL is on your clipboard.",
      timeout: 2500,
    });
    window.setTimeout(() => setCopied(false), 1500);
  }

  async function saveExpiry() {
    if (!expiryDate) {
      await onSetExpiry(null);
      return;
    }
    await onSetExpiry(endOfUtcDayIso(expiryDate));
  }

  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle className="font-display text-xl">Guest access</CardTitle>
            <Badge variant={ready && !expired ? "default" : "outline"}>
              {expired ? "Expired" : ready ? "Live" : "Not published"}
            </Badge>
          </div>
          <CardDescription>
            Gallery {gallery.is_public ? "public" : "private"} · Event{" "}
            {gallery.event_is_public ? "public" : "private"}
          </CardDescription>
        </div>

        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-3 rounded-lg border border-border/70 bg-background/40 px-3 py-2">
            <div className="flex flex-col gap-0.5">
              <FieldLabel htmlFor="guest-access" className="text-sm text-foreground">
                Enable guest portal
              </FieldLabel>
              <p className="text-xs text-muted-foreground">Publishes gallery + event</p>
            </div>
            <Switch
              id="guest-access"
              checked={ready}
              disabled={publishing}
              onCheckedChange={(checked) => {
                void (checked ? onEnable() : onDisable());
              }}
            />
          </div>
          {GUEST_OTP_UI_ENABLED ? (
            <div className="flex items-center gap-3 rounded-lg border border-border/70 bg-background/40 px-3 py-2">
              <div className="flex flex-col gap-0.5">
                <FieldLabel htmlFor="guest-otp" className="text-sm text-foreground">
                  Require phone OTP
                </FieldLabel>
                <p className="text-xs text-muted-foreground">Guests verify before find-me</p>
              </div>
              <Switch
                id="guest-otp"
                checked={gallery.require_guest_otp}
                disabled={publishing}
                onCheckedChange={(checked) => {
                  void onToggleOtp(checked);
                }}
              />
            </div>
          ) : null}
          <div className="flex items-center gap-3 rounded-lg border border-border/70 bg-background/40 px-3 py-2">
            <div className="flex flex-col gap-0.5">
              <FieldLabel htmlFor="guest-watermark" className="text-sm text-foreground">
                Watermark guest photos
              </FieldLabel>
              <p className="text-xs text-muted-foreground">
                Applies studio logo on guest display copies
              </p>
            </div>
            <Switch
              id="guest-watermark"
              checked={gallery.watermark_enabled}
              disabled={publishing}
              onCheckedChange={(checked) => {
                void onToggleWatermark(checked);
              }}
            />
          </div>
          <div className="flex flex-col gap-2 rounded-lg border border-border/70 bg-background/40 px-3 py-2">
            <div className="flex flex-col gap-0.5">
              <FieldLabel htmlFor="guest-expires" className="text-sm text-foreground">
                Link expires on
              </FieldLabel>
              <p className="text-xs text-muted-foreground">
                Optional. Empty means no expiry. End of that day (UTC).
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Input
                id="guest-expires"
                type="date"
                value={expiryDate}
                disabled={publishing}
                className="h-8 w-auto min-w-[10rem]"
                onChange={(event) => setExpiryDate(event.target.value)}
              />
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={publishing}
                onClick={() => void saveExpiry()}
              >
                Save
              </Button>
              {gallery.guest_expires_at ? (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  disabled={publishing}
                  onClick={() => {
                    setExpiryDate("");
                    void onSetExpiry(null);
                  }}
                >
                  Clear
                </Button>
              ) : null}
            </div>
          </div>
        </div>
      </CardHeader>

      <CardContent className="grid gap-4 md:grid-cols-[1fr_auto] md:items-start">
        <div className="flex flex-col gap-3">
          <p className="break-all rounded-lg border border-border/60 bg-background/50 px-3 py-2 text-xs text-muted-foreground">
            {guestUrl}
          </p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => void copyLink()} disabled={!ready}>
              {copied ? (
                <CheckIcon data-icon="inline-start" />
              ) : (
                <CopyIcon data-icon="inline-start" />
              )}
              {copied ? "Copied" : "Copy link"}
            </Button>
            {ready ? (
              <Button
                size="sm"
                variant="outline"
                render={<Link href={`/guest/galleries/${gallery.id}`} target="_blank" />}
                nativeButton={false}
              >
                <ExternalLinkIcon data-icon="inline-start" />
                Open portal
              </Button>
            ) : (
              <Button size="sm" variant="outline" disabled>
                Open portal
              </Button>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            {expired
              ? "This guest link has expired. Extend the date above or clear expiry to reopen it."
              : ready
                ? GUEST_OTP_UI_ENABLED && gallery.require_guest_otp
                  ? "Guests enter a phone code first, then only see photos that match their selfie."
                  : "Guests scan the QR, take or upload a selfie, and only see photos that match — the full gallery is not listed."
                : "Guest links stay private until you enable access."}
          </p>
        </div>

        {ready ? (
          <div className="justify-self-start rounded-xl bg-ivory p-3 md:justify-self-end">
            <QRCodeSVG value={guestUrl} size={120} level="M" includeMargin={false} />
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
