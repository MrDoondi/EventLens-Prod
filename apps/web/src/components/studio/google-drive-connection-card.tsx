"use client";

import { LinkIcon, UnlinkIcon } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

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

type GoogleStatus = {
  configured: boolean;
  connected: boolean;
  email: string | null;
};

type GoogleDriveConnectionCardProps = {
  /** Path to return to after OAuth (default settings). */
  returnTo?: string;
};

export function GoogleDriveConnectionCard({
  returnTo = "/dashboard/settings",
}: GoogleDriveConnectionCardProps) {
  const [status, setStatus] = useState<GoogleStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadStatus = useCallback(async () => {
    const response = await fetch("/api/integrations/google/status");
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      setStatus({ configured: false, connected: false, email: null });
      setLoading(false);
      return;
    }
    setStatus({
      configured: Boolean(data.configured),
      connected: Boolean(data.connected),
      email: typeof data.email === "string" ? data.email : null,
    });
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadStatus();
  }, [loadStatus]);

  async function connect() {
    setBusy(true);
    const response = await fetch("/api/integrations/google/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ return_to: returnTo }),
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok || typeof data.authorize_url !== "string") {
      toast.add({
        type: "error",
        title: data?.error?.message || "Could not start Google sign-in",
        timeout: 4500,
      });
      return;
    }
    window.location.href = data.authorize_url;
  }

  async function disconnect() {
    setBusy(true);
    const response = await fetch("/api/integrations/google/connection", {
      method: "DELETE",
    });
    setBusy(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Could not disconnect Google Drive",
        timeout: 4000,
      });
      return;
    }
    toast.add({ type: "success", title: "Google Drive disconnected", timeout: 2500 });
    void loadStatus();
  }

  if (loading) {
    return <Skeleton className="h-36 w-full rounded-xl" />;
  }

  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
      <CardHeader>
        <CardTitle className="font-display text-xl">Google Drive</CardTitle>
        <CardDescription>
          Connect once for the studio. Import folders from any gallery after that.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {!status?.configured ? (
          <p className="text-sm text-muted-foreground">
            Google Drive is not configured on this server yet. Set{" "}
            <code className="text-xs">GOOGLE_OAUTH_CLIENT_ID</code> and related env vars,
            then restart.
          </p>
        ) : status.connected ? (
          <>
            <p className="text-sm text-muted-foreground">
              Connected as{" "}
              <span className="font-medium text-foreground">
                {status.email || "Google account"}
              </span>
            </p>
            <div>
              <Button
                type="button"
                variant="outline"
                disabled={busy}
                onClick={() => void disconnect()}
              >
                <UnlinkIcon data-icon="inline-start" />
                {busy ? "Working…" : "Disconnect"}
              </Button>
            </div>
          </>
        ) : (
          <>
            <p className="text-sm text-muted-foreground">
              Sign in with Google to import photo folders into galleries.
            </p>
            <div>
              <Button type="button" disabled={busy} onClick={() => void connect()}>
                <LinkIcon data-icon="inline-start" />
                {busy ? "Redirecting…" : "Connect Google Drive"}
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

/** Reload connection status after OAuth redirect. Call from parent. */
export function googleOAuthToastMessage(
  google: string,
  reason: string | null,
): { type: "success" | "error"; title: string; description?: string } | null {
  if (google === "connected") {
    return {
      type: "success",
      title: "Google Drive connected",
      description: "You can import folders from any gallery studio.",
    };
  }
  if (google === "denied" || google === "error" || google === "missing") {
    return {
      type: "error",
      title: "Google connect failed",
      description:
        reason === "google_missing_refresh"
          ? "Google did not return a refresh token. Revoke EventLens access in your Google Account and connect again."
          : reason === "google_invalid_client"
            ? "Google rejected Client ID/Secret. Re-copy them from Google Cloud (Web client) into .env and restart."
            : reason === "google_redirect_mismatch"
              ? "Redirect URI mismatch. In Google Console add: http://localhost:3000/api/integrations/google/callback"
              : reason
                ? `Could not finish sign-in (${reason}). Try connecting again.`
                : "Try connecting Google Drive again from Settings.",
    };
  }
  return null;
}
