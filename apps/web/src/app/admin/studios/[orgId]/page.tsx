"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import { toast } from "@/components/ui/toast";

type StudioDetail = {
  id: string;
  name: string;
  slug: string;
  subscription_plan: string;
  is_active: boolean;
  photos_used: number;
  photos_limit: number;
  storage_bytes_used: number;
  storage_bytes_limit: number;
  google_connected: boolean;
  google_account_email: string | null;
  event_count: number;
  gallery_count: number;
  owner_email: string | null;
  accounts: Array<{
    id: string;
    full_name: string;
    email: string;
    role: string;
    is_active: boolean;
  }>;
};

const PLANS = ["free", "starter", "professional", "enterprise"] as const;

export default function AdminStudioDetailPage() {
  const params = useParams<{ orgId: string }>();
  const router = useRouter();
  const [studio, setStudio] = useState<StudioDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirmName, setConfirmName] = useState("");
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    const response = await fetch(`/api/internal/admin/organizations/${params.orgId}`);
    const data = await response.json().catch(() => ({}));
    setLoading(false);
    if (response.status === 404) {
      router.replace("/admin");
      return;
    }
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Could not load studio",
        timeout: 4500,
      });
      return;
    }
    setStudio(data);
  }, [params.orgId, router]);

  useEffect(() => {
    void load();
  }, [load]);

  async function patch(body: { subscription_plan?: string; is_active?: boolean }) {
    setSaving(true);
    const response = await fetch(`/api/internal/admin/organizations/${params.orgId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    setSaving(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Update failed",
        description:
          typeof data?.error?.message === "string" ? data.error.message : "Try again.",
        timeout: 4500,
      });
      return;
    }
    setStudio(data);
    toast.add({ type: "success", title: "Studio updated", timeout: 2500 });
  }

  async function deleteStudio() {
    if (!studio) return;
    setDeleting(true);
    const response = await fetch(`/api/internal/admin/organizations/${params.orgId}`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ confirm_name: confirmName }),
    });
    const data = await response.json().catch(() => ({}));
    setDeleting(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Delete failed",
        description:
          typeof data?.error?.message === "string" ? data.error.message : "Try again.",
        timeout: 4500,
      });
      return;
    }
    toast.add({ type: "success", title: "Studio deleted", timeout: 2500 });
    router.replace("/admin");
    router.refresh();
  }

  if (loading || !studio) {
    return (
      <div className="flex flex-col gap-3">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col gap-2">
        <Link href="/admin" className="text-xs text-muted-foreground hover:text-foreground">
          ← Studios
        </Link>
        <h1 className="font-display text-3xl tracking-tight">{studio.name}</h1>
        <p className="text-sm text-muted-foreground">
          {studio.owner_email || studio.slug} · {studio.event_count} events · {studio.gallery_count}{" "}
          galleries
        </p>
      </div>

      <section className="flex flex-col gap-4 rounded-xl border border-border/70 p-4">
        <h2 className="text-sm font-medium">Plan</h2>
        <label className="flex flex-col gap-1.5 text-sm">
          <span className="text-muted-foreground">Subscription</span>
          <select
            className="h-9 rounded-lg border border-border bg-background px-3 text-sm capitalize"
            value={studio.subscription_plan}
            disabled={saving}
            onChange={(e) => void patch({ subscription_plan: e.target.value })}
          >
            {PLANS.map((plan) => (
              <option key={plan} value={plan}>
                {plan}
              </option>
            ))}
          </select>
        </label>
        <p className="text-xs text-muted-foreground">
          Photos {studio.photos_used} / {studio.photos_limit}. Changing plan applies to future
          uploads.
        </p>
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-sm font-medium">Active</p>
            <p className="text-xs text-muted-foreground">Off suspends studio login.</p>
          </div>
          <Switch
            checked={studio.is_active}
            disabled={saving}
            onCheckedChange={(checked) => void patch({ is_active: checked })}
          />
        </div>
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="text-sm font-medium">Accounts</h2>
        <ul className="flex flex-col gap-2 text-sm">
          {studio.accounts.map((account) => (
            <li key={account.id} className="rounded-lg border border-border/60 px-3 py-2">
              <p>{account.full_name}</p>
              <p className="text-xs text-muted-foreground">
                {account.email} · {account.role}
              </p>
            </li>
          ))}
        </ul>
        <p className="text-xs text-muted-foreground">
          Drive:{" "}
          {studio.google_connected
            ? studio.google_account_email || "connected"
            : "not connected"}
        </p>
      </section>

      <section className="flex flex-col gap-3 rounded-xl border border-destructive/40 p-4">
        <h2 className="text-sm font-medium text-destructive">Delete studio</h2>
        <p className="text-xs text-muted-foreground">
          Permanently deletes accounts, events, galleries, photos, storage, and face index for
          this studio. Type the studio name <span className="text-foreground">{studio.name}</span>{" "}
          to confirm.
        </p>
        <Input
          value={confirmName}
          onChange={(e) => setConfirmName(e.target.value)}
          placeholder={studio.name}
          aria-label="Confirm studio name"
          disabled={deleting}
        />
        <div>
          <Button
            type="button"
            variant="destructive"
            disabled={deleting || confirmName.trim() !== studio.name}
            onClick={() => void deleteStudio()}
          >
            {deleting ? "Deleting…" : "Delete studio"}
          </Button>
        </div>
      </section>
    </div>
  );
}
