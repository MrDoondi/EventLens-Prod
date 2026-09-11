"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { CalendarPlusIcon, Loader2Icon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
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
import { toast } from "@/components/ui/toast";
import {
  EVENT_TYPES,
  formatEventDate,
  formatEventType,
  fromDateInputValue,
  selectFieldClassName,
  toDateInputValue,
} from "@/lib/events";

type EventItem = {
  id: string;
  title: string;
  slug: string;
  status: string;
  start_date: string;
  event_type: string;
  is_public?: boolean;
};

const createEventSchema = z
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

type CreateEventValues = z.infer<typeof createEventSchema>;

function statusBadgeVariant(
  status: string,
): "default" | "secondary" | "outline" {
  switch (status) {
    case "active":
      return "default";
    case "draft":
      return "secondary";
    case "completed":
    case "archived":
      return "outline";
    default:
      return "outline";
  }
}

function defaultCreateDates() {
  const now = new Date();
  const end = new Date(now.getTime() + 24 * 60 * 60 * 1000);
  return {
    start_date: toDateInputValue(now.toISOString()),
    end_date: toDateInputValue(end.toISOString()),
  };
}

export default function EventsPage() {
  const router = useRouter();
  const [events, setEvents] = useState<EventItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  const form = useForm<CreateEventValues>({
    resolver: zodResolver(createEventSchema),
    defaultValues: {
      title: "",
      event_type: "wedding",
      ...defaultCreateDates(),
    },
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = form;

  const load = useCallback(async () => {
    const response = await fetch("/api/events");
    if (response.status === 401) {
      router.replace("/login");
      return;
    }
    const data = await response.json().catch(() => []);
    if (!response.ok) {
      setError(data?.error?.message || "Failed to load events");
      setEvents([]);
      return;
    }
    setEvents(Array.isArray(data) ? data : []);
    setError(null);
  }, [router]);

  useEffect(() => {
    void load();
  }, [load]);

  async function onCreate(values: CreateEventValues) {
    const response = await fetch("/api/events", {
      method: "POST",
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
          : "Could not create event";
      toast.add({
        type: "error",
        title: "Create failed",
        description: message,
        timeout: 4500,
      });
      form.setError("root", { message });
      return;
    }

    reset({
      title: "",
      event_type: "wedding",
      ...defaultCreateDates(),
    });
    setDialogOpen(false);
    router.push(`/dashboard/events/${data.id}`);
  }

  const loading = events === null;

  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-1">
          <p className="text-xs tracking-[0.14em] text-gold uppercase">Events</p>
          <h1 className="font-display text-3xl tracking-tight md:text-4xl">Your events</h1>
          <p className="max-w-xl text-sm text-muted-foreground">
            Create an event, then add galleries and share guest portals.
          </p>
        </div>

        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger render={<Button />}>
            <CalendarPlusIcon data-icon="inline-start" />
            Create event
          </DialogTrigger>
          <DialogContent className="sm:max-w-md" showCloseButton>
            <form onSubmit={handleSubmit(onCreate)} noValidate className="flex flex-col gap-4">
              <DialogHeader>
                <DialogTitle className="font-display text-xl">Create event</DialogTitle>
                <DialogDescription>
                  Set the title, type, and dates — you can edit them later.
                </DialogDescription>
              </DialogHeader>

              <FieldGroup>
                <Field data-invalid={errors.title ? true : undefined}>
                  <FieldLabel htmlFor="event-title">Title</FieldLabel>
                  <Input
                    id="event-title"
                    placeholder="e.g. Ananya & Rohan wedding"
                    autoComplete="off"
                    aria-invalid={errors.title ? true : undefined}
                    disabled={isSubmitting}
                    {...register("title")}
                  />
                  <FieldError errors={[errors.title]} />
                </Field>

                <Field data-invalid={errors.event_type ? true : undefined}>
                  <FieldLabel htmlFor="event-type">Type</FieldLabel>
                  <select
                    id="event-type"
                    className={selectFieldClassName}
                    aria-invalid={errors.event_type ? true : undefined}
                    disabled={isSubmitting}
                    {...register("event_type")}
                  >
                    {EVENT_TYPES.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                  <FieldError errors={[errors.event_type]} />
                </Field>

                <div className="grid gap-4 sm:grid-cols-2">
                  <Field data-invalid={errors.start_date ? true : undefined}>
                    <FieldLabel htmlFor="event-start">Start date</FieldLabel>
                    <Input
                      id="event-start"
                      type="date"
                      aria-invalid={errors.start_date ? true : undefined}
                      disabled={isSubmitting}
                      {...register("start_date")}
                    />
                    <FieldError errors={[errors.start_date]} />
                  </Field>
                  <Field data-invalid={errors.end_date ? true : undefined}>
                    <FieldLabel htmlFor="event-end">End date</FieldLabel>
                    <Input
                      id="event-end"
                      type="date"
                      aria-invalid={errors.end_date ? true : undefined}
                      disabled={isSubmitting}
                      {...register("end_date")}
                    />
                    <FieldError errors={[errors.end_date]} />
                  </Field>
                </div>
              </FieldGroup>

              {errors.root?.message ? (
                <p role="alert" className="text-sm text-destructive">
                  {errors.root.message}
                </p>
              ) : null}

              <DialogFooter className="border-0 bg-transparent p-0 sm:justify-end">
                <DialogClose render={<Button variant="outline" disabled={isSubmitting} />}>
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

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <Card
              key={index}
              className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60"
            >
              <CardHeader className="flex flex-col gap-3">
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="h-4 w-1/3" />
                <Skeleton className="h-4 w-1/2" />
              </CardHeader>
            </Card>
          ))}
        </div>
      ) : null}

      {!loading && events.length === 0 ? (
        <Empty className="border border-dashed border-border/80 bg-card/40 py-14">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <CalendarPlusIcon />
            </EmptyMedia>
            <EmptyTitle className="font-display text-lg">No events yet</EmptyTitle>
            <EmptyDescription>
              Create your first event to organize galleries and guest access.
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button type="button" onClick={() => setDialogOpen(true)}>
              Create event
            </Button>
          </EmptyContent>
        </Empty>
      ) : null}

      {!loading && events.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2">
          {events.map((item) => (
            <Link key={item.id} href={`/dashboard/events/${item.id}`} className="group">
              <Card className="h-full border-border/80 bg-card/80 shadow-none ring-1 ring-border/60 transition-colors group-hover:border-primary/40 group-hover:bg-accent/30">
                <CardHeader className="flex flex-col gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={statusBadgeVariant(item.status)} className="capitalize">
                      {item.status}
                    </Badge>
                    {item.is_public ? <Badge variant="outline">Public</Badge> : null}
                  </div>
                  <CardTitle className="font-display text-xl leading-snug group-hover:text-primary">
                    {item.title}
                  </CardTitle>
                  <CardDescription>
                    {formatEventType(item.event_type)} · {formatEventDate(item.start_date)}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <p className="text-xs text-muted-foreground">Open event →</p>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      ) : null}
    </div>
  );
}
