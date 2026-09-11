"use client";

import { ImagesIcon, Loader2Icon, Trash2Icon } from "lucide-react";
import { useMemo, useState } from "react";
import Lightbox from "yet-another-react-lightbox";
import "yet-another-react-lightbox/styles.css";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";

export type StudioPhoto = {
  id: string;
  original_filename: string;
  status: string;
  face_count: number | null;
  faces_indexed_at: string | null;
  url: string | null;
  thumbnail_url: string | null;
};

type StudioPhotoGridProps = {
  photos: StudioPhoto[];
  deletingId: string | null;
  onDelete: (photoId: string) => Promise<void>;
};

function statusVariant(status: string): "default" | "secondary" | "outline" {
  switch (status) {
    case "ready":
      return "default";
    case "processing":
    case "uploaded":
      return "secondary";
    default:
      return "outline";
  }
}

export function StudioPhotoGrid({
  photos,
  deletingId,
  onDelete,
}: StudioPhotoGridProps) {
  const [lightboxIndex, setLightboxIndex] = useState(-1);
  const [pendingDelete, setPendingDelete] = useState<StudioPhoto | null>(null);

  const viewable = useMemo(
    () => photos.filter((photo) => photo.url || photo.thumbnail_url),
    [photos],
  );

  const slides = useMemo(
    () =>
      viewable.map((photo) => ({
        src: photo.url || photo.thumbnail_url || "",
        alt: photo.original_filename,
      })),
    [viewable],
  );

  if (!photos.length) {
    return (
      <Empty className="border border-dashed border-border/80 bg-card/40 py-12">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <ImagesIcon />
          </EmptyMedia>
          <EmptyTitle className="font-display text-lg">No photos yet</EmptyTitle>
          <EmptyDescription>Upload images above to start indexing faces.</EmptyDescription>
        </EmptyHeader>
      </Empty>
    );
  }

  return (
    <>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {photos.map((photo) => {
          const src = photo.thumbnail_url || photo.url || "";
          const processing = photo.status !== "ready";
          return (
            <figure
              key={photo.id}
              className="group overflow-hidden rounded-xl border border-border/70 bg-card/70 ring-1 ring-border/50"
            >
              <button
                type="button"
                className="relative block w-full overflow-hidden bg-muted/40"
                onClick={() => {
                  const idx = viewable.findIndex((item) => item.id === photo.id);
                  if (idx >= 0) setLightboxIndex(idx);
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={src}
                  alt={photo.original_filename}
                  className={`aspect-square w-full object-cover transition-opacity ${
                    processing ? "opacity-55" : "opacity-100"
                  }`}
                />
                {processing ? (
                  <span className="absolute top-2 left-2">
                    <Badge variant="secondary" className="gap-1">
                      <Loader2Icon className="size-3 animate-spin" />
                      Processing
                    </Badge>
                  </span>
                ) : null}
              </button>
              <figcaption className="flex flex-col gap-2 p-2.5">
                <p className="truncate text-xs text-foreground">{photo.original_filename}</p>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] text-muted-foreground">
                    <Badge variant={statusVariant(photo.status)} className="capitalize">
                      {photo.status}
                    </Badge>
                    {photo.face_count != null ? ` · ${photo.face_count} face(s)` : ""}
                  </span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    className="text-destructive hover:text-destructive"
                    aria-label={`Delete ${photo.original_filename}`}
                    onClick={() => setPendingDelete(photo)}
                  >
                    <Trash2Icon />
                  </Button>
                </div>
              </figcaption>
            </figure>
          );
        })}
      </div>

      <Lightbox
        open={lightboxIndex >= 0}
        close={() => setLightboxIndex(-1)}
        index={lightboxIndex < 0 ? 0 : lightboxIndex}
        slides={slides}
      />

      <Dialog
        open={pendingDelete != null}
        onOpenChange={(open) => {
          if (!open) setPendingDelete(null);
        }}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="font-display text-xl">Delete photo?</DialogTitle>
            <DialogDescription>
              {pendingDelete
                ? `“${pendingDelete.original_filename}” will be removed from this gallery.`
                : "This photo will be removed from this gallery."}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
            <DialogClose render={<Button variant="outline" disabled={deletingId != null} />}>
              Cancel
            </DialogClose>
            <Button
              variant="destructive"
              disabled={deletingId != null}
              onClick={() => {
                if (!pendingDelete) return;
                void (async () => {
                  await onDelete(pendingDelete.id);
                  setPendingDelete(null);
                })();
              }}
            >
              {deletingId === pendingDelete?.id ? (
                <Loader2Icon data-icon="inline-start" className="animate-spin" />
              ) : (
                <Trash2Icon data-icon="inline-start" />
              )}
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
