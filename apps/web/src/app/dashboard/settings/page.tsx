"use client";

import { ImagePlusIcon, Trash2Icon } from "lucide-react";
import Image from "next/image";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";

import {
  GoogleDriveConnectionCard,
  googleOAuthToastMessage,
} from "@/components/studio/google-drive-connection-card";
import { QuotaMeterCard } from "@/components/studio/quota-meter-card";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import type { OrgQuota } from "@/lib/quota";

type Organization = OrgQuota & {
  id: string;
  name: string;
  slug: string;
  logo_url: string | null;
};

function StudioSettingsPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [org, setOrg] = useState<Organization | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [driveKey, setDriveKey] = useState(0);

  const load = useCallback(async () => {
    const response = await fetch("/api/organizations/me");
    if (response.status === 401) {
      router.replace("/login");
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      setError(data?.error?.message || "Could not load studio settings");
      setLoading(false);
      return;
    }
    setOrg(data);
    setError(null);
    setLoading(false);
  }, [router]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const google = searchParams.get("google");
    if (!google) return;
    const message = googleOAuthToastMessage(google, searchParams.get("reason"));
    if (message) {
      toast.add({ ...message, timeout: message.type === "error" ? 6000 : 3500 });
      if (google === "connected") setDriveKey((k) => k + 1);
    }
    router.replace("/dashboard/settings");
  }, [searchParams, router]);

  async function onUpload(file: File) {
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    const response = await fetch("/api/organizations/me/logo", {
      method: "POST",
      body: form,
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Upload failed",
        description: data?.error?.message || "Could not update logo",
        timeout: 4500,
      });
      return;
    }
    setOrg(data);
    toast.add({
      type: "success",
      title: "Logo updated",
      description: "Guests will see this on your portal.",
      timeout: 3000,
    });
  }

  async function onRemove() {
    setBusy(true);
    const response = await fetch("/api/organizations/me/logo", { method: "DELETE" });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Remove failed",
        description: data?.error?.message || "Could not remove logo",
        timeout: 4500,
      });
      return;
    }
    setOrg(data);
    toast.add({ type: "success", title: "Logo removed", timeout: 2500 });
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 px-4 py-8 md:px-8">
      <div className="flex flex-col gap-1">
        <p className="text-xs tracking-[0.14em] text-gold uppercase">Studio</p>
        <h1 className="font-display text-3xl tracking-tight md:text-4xl">Settings</h1>
        <p className="max-w-xl text-sm text-muted-foreground">
          Plan usage, Google Drive, and branding for guest portals.
        </p>
      </div>

      {loading ? (
        <>
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-36 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
        </>
      ) : error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : org ? (
        <>
          <QuotaMeterCard
            quota={{
              subscription_plan: org.subscription_plan,
              photos_used: org.photos_used,
              photos_limit: org.photos_limit,
              storage_bytes_used: org.storage_bytes_used,
              storage_bytes_limit: org.storage_bytes_limit,
            }}
          />

          <GoogleDriveConnectionCard key={driveKey} returnTo="/dashboard/settings" />

          <div className="flex flex-col gap-1">
            <h2 className="font-display text-xl tracking-tight">Branding</h2>
            <p className="text-sm text-muted-foreground">
              Your logo appears on the guest portal when someone opens a gallery link or QR.
            </p>
          </div>

          <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
            <CardHeader>
              <CardTitle className="font-display text-xl">{org.name}</CardTitle>
              <CardDescription>JPEG, PNG, or WEBP · max 2 MB</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-6 sm:flex-row sm:items-center">
              <div className="flex size-28 items-center justify-center overflow-hidden rounded-xl border border-border/70 bg-background/50">
                {org.logo_url ? (
                  <Image
                    src={org.logo_url}
                    alt={`${org.name} logo`}
                    width={112}
                    height={112}
                    unoptimized
                    className="size-full object-contain p-2"
                  />
                ) : (
                  <span className="font-display text-3xl text-primary/80">
                    {org.name.slice(0, 1).toUpperCase()}
                  </span>
                )}
              </div>
              <div className="flex flex-col gap-3">
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    disabled={busy}
                    onClick={() => inputRef.current?.click()}
                  >
                    <ImagePlusIcon data-icon="inline-start" />
                    {org.logo_url ? "Replace logo" : "Upload logo"}
                  </Button>
                  {org.logo_url ? (
                    <Button
                      type="button"
                      variant="outline"
                      disabled={busy}
                      onClick={() => void onRemove()}
                    >
                      <Trash2Icon data-icon="inline-start" />
                      Remove
                    </Button>
                  ) : null}
                </div>
                <p className="text-xs text-muted-foreground">
                  Square logos work best. Guests still see your studio name if no logo is set.
                </p>
                <input
                  ref={inputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file) void onUpload(file);
                    event.target.value = "";
                  }}
                />
              </div>
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}

export default function StudioSettingsPageRoute() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 px-4 py-8 md:px-8">
          <Skeleton className="h-10 w-48" />
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-36 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
        </div>
      }
    >
      <StudioSettingsPage />
    </Suspense>
  );
}
