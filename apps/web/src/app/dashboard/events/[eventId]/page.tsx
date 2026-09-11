"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ArchiveIcon, CheckCircle2Icon, ImagesIcon, Loader2Icon, PencilIcon, PlusIcon, Trash2Icon } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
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
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import { toast } from "@/components/ui/toast";
import {
  EVENT_TYPES,
  formatEventDate,
  formatEventType,
  fromDateInputValue,
  selectFieldClassName,
  toDateInputValue,
} from "@/lib/events";

type EventDetail = {
  id: string;
  title: string;
  status: string;
  event_type: string;
  start_date: string;
  end_date: string;
  is_public: boolean;
};

type GalleryItem = {
  id: string;
  title: string;
  slug: string;
  is_public: boolean;
  event_is_public?: boolean;
  guest_access_ready?: boolean;
};

const createGallerySchema = z.object({
  title: z
    .string()
    .trim()
    .min(2, "Title must be at least 2 characters")
    .max(200, "Title is too long"),
});

type CreateGalleryValues = z.infer<typeof createGallerySchema>;

const editEventSchema = z
  .object({
    title: z
      .string()
      .trim()
      .min(2, "Title must be at least 2 characters")
      .max(200, "Title is too long"),
    event_type: z.enum([
      "wedding",
      "pre_wedding",
      "engagement",
      "reception",
      "birthday",
      "corporate",
      "conference",
      "concert",
      "other",
    ]),
    start_date: z.string().min(1, "Start date is required"),
    end_date: z.string().min(1, "End date is required"),
  })
  .refine((values) => values.end_date >= values.start_date, {
    message: "End date must be on or after start date",
    path: ["end_date"],
  });

type EditEventValues = z.infer<typeof editEventSchema>;

function galleryAccessLabel(item: GalleryItem) {
  if (item.guest_access_ready) return "Guest ready";
  if (item.is_public) return "Gallery public";
  return "Private";
}

export default function EventDetailPage() {
  const params = useParams<{ eventId: string }>();
  const router = useRouter();
  const eventId = params.eventId;

  const [event, setEvent] = useState<EventDetail | null>(null);
  const [galleries, setGalleries] = useState<GalleryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [archiveOpen, setArchiveOpen] = useState(false);
  const [statusBusy, setStatusBusy] = useState(false);

  const form = useForm<CreateGalleryValues>({
    resolver: zodResolver(createGallerySchema),
    defaultValues: { title: "" },
  });

  const editForm = useForm<EditEventValues>({
    resolver: zodResolver(editEventSchema),
    defaultValues: {
      title: "",
      event_type: "other",
      start_date: "",
      end_date: "",
    },
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = form;

  const {
    register: registerEdit,
    handleSubmit: handleEditSubmit,
    reset: resetEdit,
    formState: { errors: editErrors, isSubmitting: editSubmitting },
  } = editForm;

  const load = useCallback(async () => {
    const [eventRes, galleriesRes] = await Promise.all([
      fetch(`/api/events/${eventId}`),
      fetch(`/api/events/${eventId}/galleries`),
    ]);
    if (eventRes.status === 401 || galleriesRes.status === 401) {
      router.replace("/login");
      return;
    }
    const eventData = await eventRes.json().catch(() => ({}));
    const galleriesData = await galleriesRes.json().catch(() => []);
    if (!eventRes.ok) {
      setError(eventData?.error?.message || "Event not found");
      setEvent(null);
      setGalleries([]);
      return;
    }
    setEvent(eventData);
    setGalleries(Array.isArray(galleriesData) ? galleriesData : []);
    setError(null);
  }, [eventId, router]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!event || !editOpen) return;
    resetEdit({
      title: event.title,
      event_type: event.event_type as EditEventValues["event_type"],
      start_date: toDateInputValue(event.start_date),
      end_date: toDateInputValue(event.end_date),
    });
  }, [event, editOpen, resetEdit]);

  async function onCreateGallery(values: CreateGalleryValues) {
    const response = await fetch(`/api/events/${eventId}/galleries`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: values.title }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not create gallery";
      toast.add({
        type: "error",
        title: "Create failed",
        description: message,
        timeout: 4500,
      });
      form.setError("root", { message });
      return;
    }
    reset({ title: "" });
    setDialogOpen(false);
    router.push(`/dashboard/galleries/${data.id}`);
  }

  async function onEditEvent(values: EditEventValues) {
    const response = await fetch(`/api/events/${eventId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: values.title,
        event_type: values.event_type,
        start_date: fromDateInputValue(values.start_date),
        end_date: fromDateInputValue(values.end_date, true),
      }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update event";
      toast.add({
        type: "error",
        title: "Update failed",
        description: message,
        timeout: 4500,
      });
      editForm.setError("root", { message });
      return;
    }
    setEvent(data);
    setEditOpen(false);
    toast.add({
      type: "success",
      title: "Event updated",
      timeout: 3000,
    });
  }

  async function onPublicChange(checked: boolean) {
    if (!event || publishing) return;
    setPublishing(true);
    const previous = event.is_public;
    setEvent({ ...event, is_public: checked });

    const response = await fetch(`/api/events/${eventId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_public: checked }),
    });
    const data = await response.json().catch(() => ({}));
    setPublishing(false);

    if (!response.ok) {
      setEvent({ ...event, is_public: previous });
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update event";
      toast.add({
        type: "error",
        title: "Update failed",
        description: message,
        timeout: 4500,
      });
      return;
    }

    setEvent(data);
    await load();
    toast.add({
      type: "success",
      title: checked
        ? data.status === "active"
          ? "Event is live"
          : "Event is public"
        : "Event is private",
      description: checked
        ? "Status is active. Guest portals can go live when galleries are ready."
        : data.status === "draft"
          ? "Status is draft. Guest access is locked until you publish again."
          : "Guest access is locked until you publish again.",
      timeout: 3500,
    });
  }

  async function onDeleteEvent() {
    if (deleting) return;
    setDeleting(true);
    const response = await fetch(`/api/events/${eventId}`, { method: "DELETE" });
    setDeleting(false);
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not delete event";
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
      title: "Event deleted",
      description: "Galleries, photos, and face data for this event were removed.",
      timeout: 3500,
    });
    router.replace("/dashboard/events");
  }

  async function patchEventStatus(status: "archived" | "completed" | "draft") {
    if (!event || statusBusy) return;
    setStatusBusy(true);
    const response = await fetch(`/api/events/${eventId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    const data = await response.json().catch(() => ({}));
    setStatusBusy(false);
    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not update status";
      toast.add({
        type: "error",
        title: "Update failed",
        description: message,
        timeout: 4500,
      });
      return;
    }
    setEvent(data);
    setArchiveOpen(false);
    await load();
    const titles: Record<typeof status, string> = {
      archived: "Event archived",
      completed: "Event marked completed",
      draft: "Event restored to draft",
    };
    toast.add({
      type: "success",
      title: titles[status],
      description:
        status === "archived"
          ? "Guest access is off. Photos stay in storage until you delete the event."
          : undefined,
      timeout: 3500,
    });
  }

  const loading = event === null && galleries === null && !error;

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
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>{event?.title ?? "Event"}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      {loading ? (
        <div className="flex flex-col gap-4">
          <Skeleton className="h-9 w-64" />
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-24 w-full rounded-xl" />
        </div>
      ) : null}

      {error && !event ? <p className="text-sm text-destructive">{error}</p> : null}

      {event ? (
        <>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex flex-col gap-2">
              <p className="text-xs tracking-[0.14em] text-gold uppercase">Event</p>
              <h1 className="font-display text-3xl tracking-tight md:text-4xl">{event.title}</h1>
              <p className="text-sm text-muted-foreground">
                {formatEventDate(event.start_date)}
                {event.end_date !== event.start_date
                  ? ` – ${formatEventDate(event.end_date)}`
                  : ""}
              </p>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="secondary">{formatEventType(event.event_type)}</Badge>
                <Badge
                  variant={
                    event.status === "active"
                      ? "default"
                      : event.status === "draft"
                        ? "secondary"
                        : "outline"
                  }
                  className="capitalize"
                >
                  {event.status}
                </Badge>
                <Badge variant={event.is_public ? "default" : "outline"}>
                  {event.is_public ? "Public" : "Private"}
                </Badge>
              </div>
              {event.status === "archived" ? (
                <p className="max-w-md text-sm text-muted-foreground">
                  Archived — guest portals are off. Turn Public on to make this event active again,
                  or restore to draft.
                </p>
              ) : null}
            </div>

            <div className="flex flex-col gap-3 sm:items-end">
              <div className="flex items-center gap-3 rounded-xl border border-border/80 bg-card/60 px-4 py-3 ring-1 ring-border/60">
                <div className="flex flex-col gap-0.5">
                  <FieldLabel htmlFor="event-public" className="text-sm font-medium text-foreground">
                    Public event
                  </FieldLabel>
                  <p className="text-xs text-muted-foreground">
                    {event.status === "archived"
                      ? "Publishing restores this event to active"
                      : "Allow guest portals when galleries are ready"}
                  </p>
                </div>
                <Switch
                  id="event-public"
                  checked={event.is_public}
                  disabled={publishing || deleting || statusBusy}
                  onCheckedChange={(checked) => void onPublicChange(checked)}
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="outline"
                  disabled={deleting || statusBusy}
                  onClick={() => setEditOpen(true)}
                >
                  <PencilIcon data-icon="inline-start" />
                  Edit event
                </Button>
                {event.status === "archived" ? (
                  <Button
                    type="button"
                    variant="outline"
                    disabled={deleting || statusBusy}
                    onClick={() => void patchEventStatus("draft")}
                  >
                    {statusBusy ? (
                      <Loader2Icon data-icon="inline-start" className="animate-spin" />
                    ) : null}
                    Restore to draft
                  </Button>
                ) : (
                  <>
                    {event.status !== "completed" ? (
                      <Button
                        type="button"
                        variant="outline"
                        disabled={deleting || statusBusy}
                        onClick={() => void patchEventStatus("completed")}
                      >
                        <CheckCircle2Icon data-icon="inline-start" />
                        Mark completed
                      </Button>
                    ) : null}
                    <Button
                      type="button"
                      variant="outline"
                      disabled={deleting || statusBusy}
                      onClick={() => setArchiveOpen(true)}
                    >
                      <ArchiveIcon data-icon="inline-start" />
                      Archive
                    </Button>
                  </>
                )}
                <Button
                  type="button"
                  variant="outline"
                  className="text-destructive hover:text-destructive"
                  disabled={deleting || statusBusy}
                  onClick={() => setDeleteOpen(true)}
                >
                  <Trash2Icon data-icon="inline-start" />
                  Delete event
                </Button>
              </div>
            </div>
          </div>

          <Dialog open={archiveOpen} onOpenChange={setArchiveOpen}>
            <DialogContent className="sm:max-w-md">
              <DialogHeader>
                <DialogTitle className="font-display text-xl">Archive event?</DialogTitle>
                <DialogDescription>
                  “{event.title}” will be unpublished and marked archived. Photos stay in storage;
                  guest portals stop until you publish again.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                <DialogClose render={<Button variant="outline" disabled={statusBusy} />}>
                  Cancel
                </DialogClose>
                <Button
                  disabled={statusBusy}
                  onClick={() => void patchEventStatus("archived")}
                >
                  {statusBusy ? (
                    <Loader2Icon data-icon="inline-start" className="animate-spin" />
                  ) : (
                    <ArchiveIcon data-icon="inline-start" />
                  )}
                  {statusBusy ? "Archiving…" : "Archive"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>

          <Dialog open={editOpen} onOpenChange={setEditOpen}>
            <DialogContent className="sm:max-w-md">
              <form
                onSubmit={handleEditSubmit(onEditEvent)}
                noValidate
                className="flex flex-col gap-4"
              >
                <DialogHeader>
                  <DialogTitle className="font-display text-xl">Edit event</DialogTitle>
                  <DialogDescription>
                    Update the title, type, and dates for this event.
                  </DialogDescription>
                </DialogHeader>

                <FieldGroup>
                  <Field data-invalid={editErrors.title ? true : undefined}>
                    <FieldLabel htmlFor="edit-event-title">Title</FieldLabel>
                    <Input
                      id="edit-event-title"
                      autoComplete="off"
                      aria-invalid={editErrors.title ? true : undefined}
                      disabled={editSubmitting}
                      {...registerEdit("title")}
                    />
                    <FieldError errors={[editErrors.title]} />
                  </Field>

                  <Field data-invalid={editErrors.event_type ? true : undefined}>
                    <FieldLabel htmlFor="edit-event-type">Type</FieldLabel>
                    <select
                      id="edit-event-type"
                      className={selectFieldClassName}
                      aria-invalid={editErrors.event_type ? true : undefined}
                      disabled={editSubmitting}
                      {...registerEdit("event_type")}
                    >
                      {EVENT_TYPES.map((item) => (
                        <option key={item.value} value={item.value}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                    <FieldError errors={[editErrors.event_type]} />
                  </Field>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <Field data-invalid={editErrors.start_date ? true : undefined}>
                      <FieldLabel htmlFor="edit-event-start">Start date</FieldLabel>
                      <Input
                        id="edit-event-start"
                        type="date"
                        aria-invalid={editErrors.start_date ? true : undefined}
                        disabled={editSubmitting}
                        {...registerEdit("start_date")}
                      />
                      <FieldError errors={[editErrors.start_date]} />
                    </Field>
                    <Field data-invalid={editErrors.end_date ? true : undefined}>
                      <FieldLabel htmlFor="edit-event-end">End date</FieldLabel>
                      <Input
                        id="edit-event-end"
                        type="date"
                        aria-invalid={editErrors.end_date ? true : undefined}
                        disabled={editSubmitting}
                        {...registerEdit("end_date")}
                      />
                      <FieldError errors={[editErrors.end_date]} />
                    </Field>
                  </div>
                </FieldGroup>

                {editErrors.root?.message ? (
                  <p role="alert" className="text-sm text-destructive">
                    {editErrors.root.message}
                  </p>
                ) : null}

                <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                  <DialogClose render={<Button variant="outline" disabled={editSubmitting} />}>
                    Cancel
                  </DialogClose>
                  <Button type="submit" disabled={editSubmitting}>
                    {editSubmitting ? (
                      <Loader2Icon data-icon="inline-start" className="animate-spin" />
                    ) : null}
                    {editSubmitting ? "Saving…" : "Save"}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>

          <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
            <DialogContent className="sm:max-w-md">
              <DialogHeader>
                <DialogTitle className="font-display text-xl">Delete event?</DialogTitle>
                <DialogDescription>
                  “{event.title}” and all of its galleries, photos, storage files, and face
                  index data will be permanently removed. This cannot be undone.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                <DialogClose render={<Button variant="outline" disabled={deleting} />}>
                  Cancel
                </DialogClose>
                <Button
                  variant="destructive"
                  disabled={deleting}
                  onClick={() => void onDeleteEvent()}
                >
                  {deleting ? (
                    <Loader2Icon data-icon="inline-start" className="animate-spin" />
                  ) : (
                    <Trash2Icon data-icon="inline-start" />
                  )}
                  {deleting ? "Deleting…" : "Delete event"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>

          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-col gap-1">
              <h2 className="font-display text-xl tracking-tight">Galleries</h2>
              <p className="text-sm text-muted-foreground">
                Upload sets and share private guest links from each gallery.
              </p>
            </div>

            <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
              <DialogTrigger render={<Button />}>
                <PlusIcon data-icon="inline-start" />
                Create gallery
              </DialogTrigger>
              <DialogContent className="sm:max-w-md">
                <form
                  onSubmit={handleSubmit(onCreateGallery)}
                  noValidate
                  className="flex flex-col gap-4"
                >
                  <DialogHeader>
                    <DialogTitle className="font-display text-xl">Create gallery</DialogTitle>
                    <DialogDescription>
                      Name this gallery — you can upload photos on the next screen.
                    </DialogDescription>
                  </DialogHeader>

                  <FieldGroup>
                    <Field data-invalid={errors.title ? true : undefined}>
                      <FieldLabel htmlFor="gallery-title">Title</FieldLabel>
                      <Input
                        id="gallery-title"
                        placeholder="e.g. Ceremony"
                        autoComplete="off"
                        aria-invalid={errors.title ? true : undefined}
                        disabled={isSubmitting}
                        {...register("title")}
                      />
                      <FieldError errors={[errors.title]} />
                    </Field>
                  </FieldGroup>

                  {errors.root?.message ? (
                    <p role="alert" className="text-sm text-destructive">
                      {errors.root.message}
                    </p>
                  ) : null}

                  <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                    <DialogClose
                      render={<Button variant="outline" disabled={isSubmitting} />}
                    >
                      Cancel
                    </DialogClose>
                    <Button type="submit" disabled={isSubmitting}>
                      {isSubmitting ? (
                        <Loader2Icon data-icon="inline-start" className="animate-spin" />
                      ) : null}
                      {isSubmitting ? "Creating…" : "Create"}
                    </Button>
                  </DialogFooter>
                </form>
              </DialogContent>
            </Dialog>
          </div>

          {error ? <p className="text-sm text-destructive">{error}</p> : null}

          {galleries === null ? (
            <div className="grid gap-4 sm:grid-cols-2">
              {Array.from({ length: 2 }).map((_, index) => (
                <Card
                  key={index}
                  className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60"
                >
                  <CardHeader className="flex flex-col gap-3">
                    <Skeleton className="h-5 w-2/3" />
                    <Skeleton className="h-4 w-1/3" />
                  </CardHeader>
                </Card>
              ))}
            </div>
          ) : null}

          {galleries && galleries.length === 0 ? (
            <Empty className="border border-dashed border-border/80 bg-card/40 py-14">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <ImagesIcon />
                </EmptyMedia>
                <EmptyTitle className="font-display text-lg">Create first gallery</EmptyTitle>
                <EmptyDescription>
                  Start with a gallery for this event, then upload photos and share a guest link.
                </EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button type="button" onClick={() => setDialogOpen(true)}>
                  Create gallery
                </Button>
              </EmptyContent>
            </Empty>
          ) : null}

          {galleries && galleries.length > 0 ? (
            <div className="grid gap-4 sm:grid-cols-2">
              {galleries.map((item) => (
                <Link
                  key={item.id}
                  href={`/dashboard/galleries/${item.id}`}
                  className="group"
                >
                  <Card className="h-full border-border/80 bg-card/80 shadow-none ring-1 ring-border/60 transition-colors group-hover:border-primary/40 group-hover:bg-accent/30">
                    <CardHeader className="flex flex-col gap-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge
                          variant={item.guest_access_ready ? "default" : "outline"}
                        >
                          {galleryAccessLabel(item)}
                        </Badge>
                      </div>
                      <CardTitle className="font-display text-xl leading-snug group-hover:text-primary">
                        {item.title}
                      </CardTitle>
                      <CardDescription>Open gallery studio</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <p className="text-xs text-muted-foreground">Open →</p>
                    </CardContent>
                  </Card>
                </Link>
              ))}
            </div>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
