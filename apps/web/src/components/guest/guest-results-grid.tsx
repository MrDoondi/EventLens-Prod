"use client";

import { DownloadIcon } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useEffect, useMemo, useState } from "react";
import Lightbox from "yet-another-react-lightbox";
import "yet-another-react-lightbox/styles.css";

import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";

export type GuestPhoto = {
  id: string;
  original_filename: string;
  status: string;
  url: string | null;
  thumbnail_url: string | null;
};

export type GuestMatch = {
  photo_id: string;
  score: number;
};

type GuestResultsGridProps = {
  galleryId: string;
  photos: GuestPhoto[];
  matches: GuestMatch[];
};

async function saveZipBlob(response: Response, fallbackName: string) {
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="([^"]+)"/i.exec(disposition);
  const filename = match?.[1] || fallbackName;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export function GuestResultsGrid({
  galleryId,
  photos,
  matches,
}: GuestResultsGridProps) {
  const reduceMotion = useReducedMotion();
  const [lightboxIndex, setLightboxIndex] = useState(-1);
  const [selected, setSelected] = useState<Set<string>>(() => new Set());
  const [downloading, setDownloading] = useState(false);

  // Show every match the API returned (FACE_MATCH_LIMIT, typically 50) — no UI slice.
  const visible = photos;
  const visibleIds = useMemo(() => visible.map((photo) => photo.id), [visible]);

  useEffect(() => {
    setSelected(new Set(visibleIds));
  }, [visibleIds]);

  const slides = useMemo(
    () =>
      visible
        .filter((photo) => photo.url || photo.thumbnail_url)
        .map((photo) => ({
          src: photo.url || photo.thumbnail_url || "",
          alt: photo.original_filename,
        })),
    [visible],
  );

  const scoreById = useMemo(() => {
    const map = new Map<string, number>();
    for (const match of matches) {
      map.set(match.photo_id, match.score);
    }
    return map;
  }, [matches]);

  const allSelected = visible.length > 0 && selected.size === visible.length;

  function toggle(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleAll() {
    setSelected(allSelected ? new Set() : new Set(visibleIds));
  }

  async function downloadZip() {
    if (selected.size === 0 || downloading) return;
    setDownloading(true);
    try {
      const response = await fetch(`/api/public/galleries/${galleryId}/download-zip`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ photo_ids: Array.from(selected) }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        const message =
          typeof data?.error?.message === "string"
            ? data.error.message
            : "Could not prepare your download. Try again.";
        toast.add({ type: "error", title: message, timeout: 4500 });
        return;
      }
      await saveZipBlob(response, "photos.zip");
      toast.add({
        type: "success",
        title: `Downloaded ${selected.size} photo${selected.size === 1 ? "" : "s"}`,
        timeout: 2500,
      });
    } catch {
      toast.add({
        type: "error",
        title: "Could not prepare your download. Try again.",
        timeout: 4500,
      });
    } finally {
      setDownloading(false);
    }
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        <p className="text-sm text-muted-foreground">
          Showing {visible.length} match{visible.length === 1 ? "" : "es"}
        </p>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="flex cursor-pointer items-center gap-2 text-sm text-muted-foreground">
            <input
              type="checkbox"
              className="size-4 rounded border-border accent-foreground"
              checked={allSelected}
              onChange={toggleAll}
            />
            {allSelected ? "Deselect all" : "Select all"}
          </label>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={selected.size === 0 || downloading}
            onClick={() => void downloadZip()}
          >
            <DownloadIcon data-icon="inline-start" />
            {downloading
              ? "Preparing…"
              : `Download${selected.size > 0 ? ` (${selected.size})` : ""}`}
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Downloads are web-sized and may include a studio watermark. Full-resolution
          originals stay with the photographer.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {visible.map((photo, index) => {
          const src = photo.thumbnail_url || photo.url || "";
          const score = scoreById.get(photo.id);
          const isSelected = selected.has(photo.id);
          return (
            <div
              key={photo.id}
              className="relative overflow-hidden rounded-xl border border-border/70 bg-card/70 ring-1 ring-border/40"
            >
              <label
                className="absolute left-2 top-2 z-10 flex size-8 cursor-pointer items-center justify-center rounded-md bg-background/80 backdrop-blur-sm"
                onClick={(event) => event.stopPropagation()}
              >
                <span className="sr-only">Select {photo.original_filename}</span>
                <input
                  type="checkbox"
                  className="size-4 rounded border-border accent-foreground"
                  checked={isSelected}
                  onChange={() => toggle(photo.id)}
                />
              </label>
              <motion.button
                type="button"
                className="w-full text-left"
                initial={reduceMotion ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.28,
                  delay: Math.min(index, 24) * 0.03,
                  ease: "easeOut",
                }}
                onClick={() => {
                  const slideIndex = slides.findIndex(
                    (slide) => slide.src === (photo.url || photo.thumbnail_url || ""),
                  );
                  if (slideIndex >= 0) setLightboxIndex(slideIndex);
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={src}
                  alt={photo.original_filename}
                  className="aspect-[3/4] w-full object-cover"
                />
                <span className="block px-2.5 py-2 text-xs text-muted-foreground">
                  {score != null ? `Match ${Math.round(score * 100)}%` : "Match"}
                </span>
              </motion.button>
            </div>
          );
        })}
      </div>

      <Lightbox
        open={lightboxIndex >= 0}
        close={() => setLightboxIndex(-1)}
        index={lightboxIndex < 0 ? 0 : lightboxIndex}
        slides={slides}
        carousel={{ finite: slides.length <= 1, imageFit: "contain" }}
        controller={{ closeOnBackdropClick: true }}
        styles={{
          container: { backgroundColor: "rgba(8, 7, 6, 0.94)" },
          slide: { padding: "4vh 2vw" },
        }}
        render={{
          buttonPrev: slides.length <= 1 ? () => null : undefined,
          buttonNext: slides.length <= 1 ? () => null : undefined,
        }}
      />
    </>
  );
}
