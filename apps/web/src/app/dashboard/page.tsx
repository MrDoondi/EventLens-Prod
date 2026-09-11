"use client";

import { CalendarDaysIcon, GlobeIcon, PenLineIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { QuotaMeterCard } from "@/components/studio/quota-meter-card";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import type { OrgQuota } from "@/lib/quota";

type MeResponse = {
  account: { full_name: string; email: string; role: string };
  organization: {
    name: string;
    slug: string;
    subscription_plan: string;
    photos_used: number;
    photos_limit: number;
    storage_bytes_used: number;
    storage_bytes_limit: number;
  };
};

type EventItem = {
  id: string;
  title: string;
  status: string;
  is_public?: boolean;
  start_date?: string;
};

export default function DashboardOverviewPage() {
  const router = useRouter();
  const [me, setMe] = useState<MeResponse | null>(null);
  const [events, setEvents] = useState<EventItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [meRes, eventsRes] = await Promise.all([
        fetch("/api/auth/me"),
        fetch("/api/events"),
      ]);

      if (meRes.status === 401 || eventsRes.status === 401) {
        router.replace("/login");
        return;
      }

      const meData = await meRes.json().catch(() => ({}));
      const eventsData = await eventsRes.json().catch(() => []);

      if (!meRes.ok) {
        if (!cancelled) setError(meData?.error?.message || "Failed to load studio");
        return;
      }
      if (!eventsRes.ok) {
        if (!cancelled) {
          setError(eventsData?.error?.message || "Failed to load events");
          setMe(meData);
          setEvents([]);
        }
        return;
      }

      if (!cancelled) {
        setMe(meData);
        setEvents(Array.isArray(eventsData) ? eventsData : []);
        setError(null);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  const metrics = useMemo(() => {
    const list = events ?? [];
    const publicCount = list.filter((item) => item.is_public).length;
    const draftCount = list.filter((item) => item.status === "draft").length;
    return {
      total: list.length,
      publicCount,
      draftCount,
    };
  }, [events]);

  const quota: OrgQuota | null = me
    ? {
        subscription_plan: me.organization.subscription_plan,
        photos_used: me.organization.photos_used,
        photos_limit: me.organization.photos_limit,
        storage_bytes_used: me.organization.storage_bytes_used,
        storage_bytes_limit: me.organization.storage_bytes_limit,
      }
    : null;

  const recent = (events ?? []).slice(0, 5);
  const loading = !me || events === null;

  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-8">
      <div className="flex flex-col gap-1">
        <p className="text-xs tracking-[0.14em] text-gold uppercase">Overview</p>
        <h1 className="font-display text-3xl tracking-tight md:text-4xl">
          {me ? `Welcome back, ${me.account.full_name.split(" ")[0]}` : "Welcome back"}
        </h1>
        <p className="max-w-xl text-sm text-muted-foreground">
          {me
            ? `${me.organization.name} · manage events and guest portals from one studio.`
            : "Loading your studio…"}
        </p>
      </div>

      {error ? <p className="text-sm text-destructive">{error}</p> : null}

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Card
              key={index}
              className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60"
            >
              <CardHeader className="flex flex-col gap-3">
                <Skeleton className="size-8 rounded-lg" />
                <Skeleton className="h-4 w-20" />
                <Skeleton className="h-8 w-12" />
              </CardHeader>
            </Card>
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-3">
          <MetricCard
            icon={CalendarDaysIcon}
            label="Events"
            value={metrics.total}
            hint="All events in this studio"
          />
          <MetricCard
            icon={GlobeIcon}
            label="Public"
            value={metrics.publicCount}
            hint="Visible guest portals"
          />
          <MetricCard
            icon={PenLineIcon}
            label="Drafts"
            value={metrics.draftCount}
            hint="Not published yet"
          />
        </div>
      )}

      {loading ? <Skeleton className="h-40 w-full rounded-xl" /> : null}
      {!loading && quota ? <QuotaMeterCard quota={quota} showSettingsLink /> : null}

      {!loading && metrics.total === 0 ? (
        <Empty className="border border-dashed border-border/80 bg-card/40 py-14">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <CalendarDaysIcon />
            </EmptyMedia>
            <EmptyTitle className="font-display text-lg">No events yet</EmptyTitle>
            <EmptyDescription>
              Create your first event to start uploading galleries and sharing guest links.
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button render={<Link href="/dashboard/events" />} nativeButton={false}>
              Go to events
            </Button>
          </EmptyContent>
        </Empty>
      ) : null}

      {!loading && metrics.total > 0 ? (
        <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
          <CardHeader className="flex flex-row items-center justify-between gap-3">
            <div className="flex flex-col gap-1">
              <CardTitle className="font-display text-xl">Recent events</CardTitle>
              <CardDescription>Jump back into your latest work.</CardDescription>
            </div>
            <Button
              variant="outline"
              size="sm"
              render={<Link href="/dashboard/events" />}
              nativeButton={false}
            >
              View all
            </Button>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {recent.map((event) => (
              <Link
                key={event.id}
                href={`/dashboard/events/${event.id}`}
                className="flex items-center justify-between gap-3 rounded-lg border border-border/60 bg-background/40 px-3 py-2.5 transition-colors hover:border-primary/40 hover:bg-accent/40"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-foreground">{event.title}</p>
                  <p className="text-xs text-muted-foreground capitalize">
                    {event.status}
                    {event.is_public ? " · public" : ""}
                  </p>
                </div>
                <span className="shrink-0 text-xs text-primary">Open</span>
              </Link>
            ))}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
  hint,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: number;
  hint: string;
}) {
  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
      <CardHeader className="flex flex-col gap-3">
        <div className="flex size-9 items-center justify-center rounded-lg bg-primary/12 text-primary">
          <Icon className="size-4" />
        </div>
        <div className="flex flex-col gap-1">
          <CardDescription>{label}</CardDescription>
          <CardTitle className="font-display text-3xl tracking-tight">{value}</CardTitle>
          <p className="text-xs text-muted-foreground">{hint}</p>
        </div>
      </CardHeader>
    </Card>
  );
}
