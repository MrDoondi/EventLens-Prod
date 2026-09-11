"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2Icon, PencilIcon, Trash2Icon } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { DriveImportCard } from "@/components/studio/gallery/drive-import-card";
import { FaceHealthCard, type FaceMeta } from "@/components/studio/gallery/face-health-card";
import { GuestAccessCard } from "@/components/studio/gallery/guest-access-card";
import { googleOAuthToastMessage } from "@/components/studio/google-drive-connection-card";
import {
  StudioPhotoGrid,
  type StudioPhoto,
} from "@/components/studio/gallery/studio-photo-grid";
import { UploadDropzone } from "@/components/studio/gallery/upload-dropzone";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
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
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { getAppUrl } from "@/lib/config";

type Gallery = {
  id: string;
  title: string;
  event_id: string;
  is_public: boolean;
  event_is_public: boolean;
  guest_access_ready: boolean;
  require_guest_otp: boolean;
  watermark_enabled: boolean;
  guest_expires_at?: string | null;
  photos_ready: number;
  photos_indexed: number;
  faces_total: number;
};

const renameGallerySchema = z.object({
  title: z
    .string()
    .trim()
    .min(2, "Title must be at least 2 characters")
    .max(200, "Title is too long"),
});

type RenameGalleryValues = z.infer<typeof renameGallerySchema>;

function GalleryDetailPage() {
  const params = useParams<{ galleryId: string }>();
  const router = useRouter();
  const searchParams = useSearchParams();
  const galleryId = params.galleryId;

  const [gallery, setGallery] = useState<Gallery | null>(null);
  const [photos, setPhotos] = useState<StudioPhoto[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [reindexing, setReindexing] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [faceMeta, setFaceMeta] = useState<FaceMeta | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingGallery, setDeletingGallery] = useState(false);
  const [renameOpen, setRenameOpen] = useState(false);

  const renameForm = useForm<RenameGalleryValues>({
    resolver: zodResolver(renameGallerySchema),
    defaultValues: { title: "" },
  });

  const {
    register: registerRename,
    handleSubmit: handleRenameSubmit,
    reset: resetRename,
    formState: { errors: renameErrors, isSubmitting: renameSubmitting },
  } = renameForm;

  const guestUrl = useMemo(
    () => `${getAppUrl()}/guest/galleries/${galleryId}`,
    [galleryId],
  );

  const load = useCallback(async () => {
    const [galleryRes, photosRes] = await Promise.all([
      fetch(`/api/galleries/${galleryId}`),
      fetch(`/api/galleries/${galleryId}/photos`),
    ]);
    if (galleryRes.status === 401 || photosRes.status === 401) {
      router.replace("/login");
      return;
    }
    const galleryData = await galleryRes.json().catch(() => ({}));
    const photosData = await photosRes.json().catch(() => []);
    if (!galleryRes.ok) {
      setError(galleryData?.error?.message || "Gallery not found");
      setGallery(null);
      setPhotos([]);
      return;
    }
    setGallery(galleryData);
    setPhotos(Array.isArray(photosData) ? photosData : []);
    setError(null);
  }, [galleryId, router]);

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => {
      void load();
    }, 3000);
    return () => window.clearInterval(timer);
  }, [load]);

  useEffect(() => {
    const google = searchParams.get("google");
    if (!google) return;
    const message = googleOAuthToastMessage(google, searchParams.get("reason"));
    if (message) {
      toast.add({
        ...message,
        description:
          google === "connected"
            ? "Pick a folder below to import photos."
            : message.description,
        timeout: message.type === "error" ? 6000 : 3500,
      });
    }
    router.replace(`/dashboard/galleries/${galleryId}`);
  }, [searchParams, galleryId, router]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const response = await fetch("/api/meta/face").catch(() => null);
      if (!response || cancelled) return;
      const data = await response.json().catch(() => ({}));
      if (!cancelled && data?.provider) {
        setFaceMeta({
          provider: String(data.provider),
          provider_ok: Boolean(data.provider_ok),
          match_threshold: Number(data.match_threshold ?? 0.45),
          min_det_score: Number(data.min_det_score ?? 0.5),
          det_size: Number(data.det_size ?? 640),
        });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function uploadFiles(files: FileList | File[]) {
    const list = Array.from(files);
    if (!list.length) return;
    setUploading(true);
    setError(null);
    for (const file of list) {
      const form = new FormData();
      form.append("file", file);
      const response = await fetch(`/api/galleries/${galleryId}/photos`, {
        method: "POST",
        body: form,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const message =
          typeof data?.error?.message === "string"
            ? data.error.message
            : `Upload failed for ${file.name}`;
        setError(message);
        toast.add({
          type: "error",
          title: "Upload failed",
          description: message,
          timeout: 4500,
        });
        break;
      }
    }
    setUploading(false);
    await load();
  }

  async function onDelete(photoId: string) {
    setDeletingId(photoId);
    const response = await fetch(`/api/photos/${photoId}`, { method: "DELETE" });
    setDeletingId(null);
    if (!response.ok && response.status !== 204) {
      toast.add({
        type: "error",
        title: "Delete failed",
        description: "Could not remove that photo.",
        timeout: 3500,
      });
      return;
    }
    toast.add({
      type: "success",
      title: "Photo deleted",
      timeout: 2500,
    });
    await load();
  }

  async function onDeleteGallery() {
    if (!gallery || deletingGallery) return;
    setDeletingGallery(true);
    const eventId = gallery.event_id;
    const response = await fetch(`/api/galleries/${galleryId}`, { method: "DELETE" });
    setDeletingGallery(false);
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not delete gallery";
      toast.add({
        type: "error",
        title: "Delete failed",
        description: message,
        timeout: 4500,
      });
      return;
    }
    toast.add({
      type: "success",
      title: "Gallery deleted",
      description: "Photos, storage files, and face data for this gallery were removed.",
      timeout: 3500,
    });
    router.replace(`/dashboard/events/${eventId}`);
  }

  async function onRenameGallery(values: RenameGalleryValues) {
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: values.title }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not rename gallery";
      toast.add({
        type: "error",
        title: "Rename failed",
        description: message,
        timeout: 4500,
      });
      renameForm.setError("root", { message });
      return;
    }
    setGallery(data);
    setRenameOpen(false);
    toast.add({
      type: "success",
      title: "Gallery renamed",
      timeout: 2500,
    });
  }

  async function enableGuestAccess() {
    setPublishing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_public: true }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not enable guest access";
      toast.add({ type: "error", title: "Publish failed", description: message, timeout: 4500 });
      return;
    }
    setGallery(data);
    toast.add({
      type: "success",
      title: "Guest portal live",
      description: "Share the link or QR with guests.",
      timeout: 3500,
    });
  }

  async function disableGuestAccess() {
    setPublishing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_public: false }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not disable guest access";
      toast.add({ type: "error", title: "Update failed", description: message, timeout: 4500 });
      return;
    }
    setGallery(data);
    toast.add({
      type: "success",
      title: "Guest access disabled",
      timeout: 3000,
    });
  }

  async function toggleGuestOtp(required: boolean) {
    setPublishing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ require_guest_otp: required }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update phone OTP setting";
      toast.add({ type: "error", title: "Update failed", description: message, timeout: 4500 });
      return;
    }
    setGallery(data);
    toast.add({
      type: "success",
      title: required ? "Phone OTP required" : "Phone OTP optional",
      description: required
        ? "Guests must verify a phone number before find-me."
        : "Guests can open find-me with the link alone.",
      timeout: 3500,
    });
  }

  async function toggleWatermark(enabled: boolean) {
    setPublishing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ watermark_enabled: enabled }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update watermark setting";
      toast.add({ type: "error", title: "Update failed", description: message, timeout: 4500 });
      return;
    }
    setGallery(data);
    toast.add({
      type: "success",
      title: enabled ? "Watermark on" : "Watermark off",
      description: enabled
        ? "Guest photos will show your studio mark. Existing photos reprocess in the background."
        : "Guest display copies will rebuild without a mark.",
      timeout: 4000,
    });
  }

  async function setGuestExpiry(expiresAt: string | null) {
    setPublishing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guest_expires_at: expiresAt }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update link expiry";
      toast.add({ type: "error", title: "Update failed", description: message, timeout: 4500 });
      return;
    }
    setGallery(data);
    toast.add({
      type: "success",
      title: expiresAt ? "Link expiry saved" : "Link expiry cleared",
      description: expiresAt
        ? "Guests will get a not-found page after that date."
        : "The guest link stays open while published.",
      timeout: 3500,
    });
  }

  async function reindexFaces() {
    setReindexing(true);
    setError(null);
    const response = await fetch(`/api/galleries/${galleryId}/faces/reindex`, {
      method: "POST",
    });
    const data = await response.json().catch(() => ({}));
    setReindexing(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Face re-index failed";
      toast.add({ type: "error", title: "Re-index failed", description: message, timeout: 4500 });
      return;
    }
    setFaceMeta((prev) =>
      prev
        ? { ...prev, provider: String(data.face_provider || prev.provider) }
        : {
            provider: String(data.face_provider || "unknown"),
            provider_ok: true,
            match_threshold: 0.45,
            min_det_score: 0.5,
            det_size: 640,
          },
    );
    toast.add({
      type: "success",
      title: "Re-index queued",
      description: `Queued ${data.queued} photo(s). Face counts refresh in about a minute.`,
      timeout: 5000,
    });
  }

  const loading = gallery === null && photos === null && !error;

  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-8">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href="/dashboard" />}>Overview</BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href="/dashboard/events" />}>Events</BreadcrumbLink>
          </BreadcrumbItem>
          {gallery ? (
            <>
              <BreadcrumbSeparator />
              <BreadcrumbItem>
                <BreadcrumbLink
                  render={<Link href={`/dashboard/events/${gallery.event_id}`} />}
                >
                  Event
                </BreadcrumbLink>
              </BreadcrumbItem>
            </>
          ) : null}
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>{gallery?.title ?? "Gallery"}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      {loading ? (
        <div className="flex flex-col gap-4">
          <Skeleton className="h-9 w-56" />
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-28 w-full rounded-xl" />
        </div>
      ) : null}

      {error && !gallery ? <p className="text-sm text-destructive">{error}</p> : null}

      {gallery ? (
        <>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex flex-col gap-1">
              <p className="text-xs tracking-[0.14em] text-gold uppercase">Gallery studio</p>
              <h1 className="font-display text-3xl tracking-tight md:text-4xl">{gallery.title}</h1>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                disabled={deletingGallery}
                onClick={() => {
                  resetRename({ title: gallery.title });
                  setRenameOpen(true);
                }}
              >
                <PencilIcon data-icon="inline-start" />
                Rename
              </Button>
              <Button
                type="button"
                variant="outline"
                className="text-destructive hover:text-destructive"
                disabled={deletingGallery}
                onClick={() => setDeleteOpen(true)}
              >
                <Trash2Icon data-icon="inline-start" />
                Delete gallery
              </Button>
            </div>
          </div>

          <Dialog open={renameOpen} onOpenChange={setRenameOpen}>
            <DialogContent className="sm:max-w-md">
              <form
                onSubmit={handleRenameSubmit(onRenameGallery)}
                noValidate
                className="flex flex-col gap-4"
              >
                <DialogHeader>
                  <DialogTitle className="font-display text-xl">Rename gallery</DialogTitle>
                  <DialogDescription>
                    Guest links stay the same — only the display name changes.
                  </DialogDescription>
                </DialogHeader>
                <FieldGroup>
                  <Field data-invalid={renameErrors.title ? true : undefined}>
                    <FieldLabel htmlFor="rename-gallery-title">Title</FieldLabel>
                    <Input
                      id="rename-gallery-title"
                      autoComplete="off"
                      aria-invalid={renameErrors.title ? true : undefined}
                      disabled={renameSubmitting}
                      {...registerRename("title")}
                    />
                    <FieldError errors={[renameErrors.title]} />
                  </Field>
                </FieldGroup>
                {renameErrors.root?.message ? (
                  <p role="alert" className="text-sm text-destructive">
                    {renameErrors.root.message}
                  </p>
                ) : null}
                <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                  <DialogClose
                    render={<Button variant="outline" disabled={renameSubmitting} />}
                  >
                    Cancel
                  </DialogClose>
                  <Button type="submit" disabled={renameSubmitting}>
                    {renameSubmitting ? (
                      <Loader2Icon data-icon="inline-start" className="animate-spin" />
                    ) : null}
                    {renameSubmitting ? "Saving…" : "Save"}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>

          <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
            <DialogContent className="sm:max-w-md">
              <DialogHeader>
                <DialogTitle className="font-display text-xl">Delete gallery?</DialogTitle>
                <DialogDescription>
                  “{gallery.title}” and all of its photos, storage files, and face index data
                  will be permanently removed. This cannot be undone.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                <DialogClose
                  render={<Button variant="outline" disabled={deletingGallery} />}
                >
                  Cancel
                </DialogClose>
                <Button
                  variant="destructive"
                  disabled={deletingGallery}
                  onClick={() => void onDeleteGallery()}
                >
                  {deletingGallery ? (
                    <Loader2Icon data-icon="inline-start" className="animate-spin" />
                  ) : (
                    <Trash2Icon data-icon="inline-start" />
                  )}
                  {deletingGallery ? "Deleting…" : "Delete gallery"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>

          <GuestAccessCard
            gallery={gallery}
            guestUrl={guestUrl}
            publishing={publishing}
            onEnable={enableGuestAccess}
            onDisable={disableGuestAccess}
            onToggleOtp={toggleGuestOtp}
            onToggleWatermark={toggleWatermark}
            onSetExpiry={setGuestExpiry}
          />

          <FaceHealthCard
            faceMeta={faceMeta}
            photosReady={gallery.photos_ready}
            photosIndexed={gallery.photos_indexed}
            facesTotal={gallery.faces_total}
            reindexing={reindexing}
            onReindex={reindexFaces}
          />

          <section className="flex flex-col gap-3">
            <div className="flex flex-col gap-1">
              <h2 className="font-display text-xl tracking-tight">Upload</h2>
              <p className="text-sm text-muted-foreground">
                Photos process in the background — processing badges update automatically.
              </p>
            </div>
            <UploadDropzone uploading={uploading} onUpload={uploadFiles} />
            <DriveImportCard galleryId={galleryId} onImported={() => void load()} />
          </section>

          {error ? <p className="text-sm text-destructive">{error}</p> : null}

          <section className="flex flex-col gap-3">
            <h2 className="font-display text-xl tracking-tight">Photos</h2>
            <StudioPhotoGrid
              photos={photos ?? []}
              deletingId={deletingId}
              onDelete={onDelete}
            />
          </section>
        </>
      ) : null}
    </div>
  );
}

export default function GalleryDetailPageRoute() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-8 md:px-8">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-64 w-full rounded-xl" />
        </div>
      }
    >
      <GalleryDetailPage />
    </Suspense>
  );
}
