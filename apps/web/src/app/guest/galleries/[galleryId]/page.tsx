"use client";

import { CameraIcon, ImagePlusIcon, RotateCcwIcon } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { CameraOval } from "@/components/guest/camera-oval";
import { GuestBrandHeader } from "@/components/guest/guest-brand-header";
import { GuestOtpUnlock } from "@/components/guest/guest-otp-unlock";
import {
  GuestResultsGrid,
  type GuestMatch,
  type GuestPhoto,
} from "@/components/guest/guest-results-grid";
import { Button } from "@/components/ui/button";
import { DotPattern } from "@/components/ui/dot-pattern";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty";
import { toast } from "@/components/ui/toast";

// Phone OTP / SMS is deferred for the hosted demo. Set true to restore the unlock wall.
const GUEST_OTP_ENABLED = false;

type Gallery = {
  id: string;
  title: string;
  event_id: string;
  require_guest_otp?: boolean;
  guest_unlocked?: boolean;
  organization_name?: string | null;
  organization_logo_url?: string | null;
};

type EmptyKind = "no-face" | "no-match" | null;

export default function GuestGalleryPage() {
  const params = useParams<{ galleryId: string }>();
  const galleryId = params.galleryId;

  const [gallery, setGallery] = useState<Gallery | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [photos, setPhotos] = useState<GuestPhoto[]>([]);
  const [matches, setMatches] = useState<GuestMatch[]>([]);
  const [searched, setSearched] = useState(false);
  const [emptyKind, setEmptyKind] = useState<EmptyKind>(null);
  const [cameraOn, setCameraOn] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  async function loadGallery() {
    const response = await fetch(`/api/public/galleries/${galleryId}`);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      setError(
        "This guest portal is unavailable. It may be private or the link is incorrect.",
      );
      setGallery(null);
      setLoading(false);
      return;
    }
    setGallery(data);
    setLoading(false);
  }

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const response = await fetch(`/api/public/galleries/${galleryId}`);
      const data = await response.json().catch(() => ({}));
      if (cancelled) return;
      if (!response.ok) {
        setError(
          "This guest portal is unavailable. It may be private or the link is incorrect.",
        );
        setLoading(false);
        return;
      }
      setGallery(data);
      setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [galleryId]);

  useEffect(() => {
    if (!cameraOn) return;
    const video = videoRef.current;
    return () => {
      const stream = video?.srcObject as MediaStream | null;
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, [cameraOn]);

  async function startCamera() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user" },
        audio: false,
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraOn(true);
    } catch {
      setError("Camera access was denied. You can still upload a selfie.");
      toast.add({
        type: "warning",
        title: "Camera unavailable",
        description: "You can still upload a selfie instead.",
        timeout: 4000,
      });
    }
  }

  async function findMe(file: Blob, filename: string) {
    setBusy(true);
    setError(null);
    setEmptyKind(null);
    const form = new FormData();
    form.append("file", file, filename);
    const response = await fetch(`/api/public/galleries/${galleryId}/find-me`, {
      method: "POST",
      body: form,
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    setSearched(true);

    if (!response.ok) {
      const code = data?.error?.code;
      if (code === "face_not_detected") {
        setEmptyKind("no-face");
        setPhotos([]);
        setMatches([]);
        return;
      }
      if (code === "guest_otp_required") {
        setGallery((prev) =>
          prev ? { ...prev, require_guest_otp: true, guest_unlocked: false } : prev,
        );
        setPhotos([]);
        setMatches([]);
        return;
      }
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Something went wrong. Please try again.";
      setError(message);
      setPhotos([]);
      setMatches([]);
      toast.add({
        type: "error",
        title: "Search failed",
        description: message,
        timeout: 4500,
      });
      return;
    }

    const nextPhotos = Array.isArray(data.photos) ? data.photos : [];
    const nextMatches = Array.isArray(data.matches) ? data.matches : [];
    setPhotos(nextPhotos);
    setMatches(nextMatches);
    if (!nextPhotos.length) {
      setEmptyKind("no-match");
    }
  }

  async function captureAndSearch() {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob((value) => resolve(value), "image/jpeg", 0.92),
    );
    if (!blob) return;
    await findMe(blob, "selfie.jpg");
  }

  function tryAnotherSelfie() {
    setPhotos([]);
    setMatches([]);
    setSearched(false);
    setEmptyKind(null);
    setError(null);
  }

  return (
    <main className="relative isolate min-h-svh overflow-hidden bg-background text-foreground">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_50%_0%,#1a1712_0%,#0c0b0a_50%,#080706_100%)]"
      />
      <DotPattern
        width={28}
        height={28}
        cr={0.85}
        className="text-foreground/[0.06] [mask-image:radial-gradient(ellipse_at_center,white,transparent_70%)]"
      />

      <div className="relative z-10 mx-auto flex w-full max-w-lg flex-col gap-8 px-5 py-8 pb-16 sm:py-12">
        <GuestBrandHeader
          loading={loading}
          organizationName={gallery?.organization_name}
          organizationLogoUrl={gallery?.organization_logo_url}
          galleryTitle={gallery?.title}
        />

        {!loading && !gallery ? (
          <Empty className="border border-dashed border-border/80 bg-card/40 py-12">
            <EmptyHeader>
              <EmptyTitle className="font-display text-lg">Portal unavailable</EmptyTitle>
              <EmptyDescription>{error}</EmptyDescription>
            </EmptyHeader>
          </Empty>
        ) : null}

        {gallery ? (
          GUEST_OTP_ENABLED && gallery.require_guest_otp && !gallery.guest_unlocked ? (
            <GuestOtpUnlock
              galleryId={gallery.id}
              galleryTitle={gallery.title}
              onUnlocked={() => {
                void loadGallery();
              }}
            />
          ) : (
          <>
            <CameraOval videoRef={videoRef} cameraOn={cameraOn} searching={busy} />

            <div className="flex flex-col gap-3">
              <div className="flex flex-col gap-2 sm:flex-row">
                {!cameraOn ? (
                  <Button type="button" className="w-full sm:flex-1" size="lg" onClick={() => void startCamera()}>
                    <CameraIcon data-icon="inline-start" />
                    Open camera
                  </Button>
                ) : (
                  <Button
                    type="button"
                    className="w-full sm:flex-1"
                    size="lg"
                    disabled={busy}
                    onClick={() => void captureAndSearch()}
                  >
                    <CameraIcon data-icon="inline-start" />
                    {busy ? "Searching…" : "Take selfie & find me"}
                  </Button>
                )}
                <Button
                  type="button"
                  variant="outline"
                  className="w-full sm:flex-1"
                  size="lg"
                  disabled={busy}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <ImagePlusIcon data-icon="inline-start" />
                  Upload selfie
                </Button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file) void findMe(file, file.name);
                    event.target.value = "";
                  }}
                />
              </div>

              {searched ? (
                <Button
                  type="button"
                  variant="ghost"
                  className="self-center text-muted-foreground"
                  onClick={tryAnotherSelfie}
                >
                  <RotateCcwIcon data-icon="inline-start" />
                  Try another selfie
                </Button>
              ) : null}

              <p className="text-center text-xs leading-relaxed text-muted-foreground">
                Your selfie is used only to find your photos in this gallery. It is not sold or
                used for ads.{" "}
                <Link
                  href="/privacy"
                  className="underline-offset-4 hover:text-foreground hover:underline"
                >
                  Privacy
                </Link>
              </p>
            </div>

            {error ? (
              <p role="alert" className="text-center text-sm text-destructive">
                {error}
              </p>
            ) : null}

            {emptyKind === "no-face" ? (
              <Empty className="border border-dashed border-border/80 bg-card/40 py-10">
                <EmptyHeader>
                  <EmptyTitle className="font-display text-lg">No clear face found</EmptyTitle>
                  <EmptyDescription>
                    Use a well-lit, front-facing selfie and try again.
                  </EmptyDescription>
                </EmptyHeader>
                <EmptyContent>
                  <Button type="button" variant="outline" onClick={tryAnotherSelfie}>
                    Try again
                  </Button>
                </EmptyContent>
              </Empty>
            ) : null}

            {emptyKind === "no-match" ? (
              <Empty className="border border-dashed border-border/80 bg-card/40 py-10">
                <EmptyHeader>
                  <EmptyTitle className="font-display text-lg">No matching photos</EmptyTitle>
                  <EmptyDescription>
                    Try a clearer selfie, or check with the photographer if your photos are still
                    processing.
                  </EmptyDescription>
                </EmptyHeader>
                <EmptyContent>
                  <Button type="button" variant="outline" onClick={tryAnotherSelfie}>
                    Try another selfie
                  </Button>
                </EmptyContent>
              </Empty>
            ) : null}

            {photos.length > 0 ? (
              <section className="flex flex-col gap-3">
                <div className="flex items-end justify-between gap-3">
                  <h2 className="font-display text-xl tracking-tight">Your photos</h2>
                  <p className="text-xs text-muted-foreground">
                    {photos.length} match{photos.length === 1 ? "" : "es"}
                  </p>
                </div>
                <GuestResultsGrid
                  galleryId={galleryId}
                  photos={photos}
                  matches={matches}
                />
              </section>
            ) : null}
          </>
          )
        ) : null}
      </div>
    </main>
  );
}
