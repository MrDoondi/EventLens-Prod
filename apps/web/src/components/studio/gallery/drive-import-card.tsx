"use client";

import { FolderInputIcon } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";

type DriveFolder = { id: string; name: string; path?: string; depth?: number };

function folderOptionLabel(folder: DriveFolder): string {
  const path = folder.path || folder.name;
  const depth = Math.max(0, folder.depth ?? 0);
  return `${"— ".repeat(depth)}${path}`;
}

type GoogleStatus = {
  configured: boolean;
  connected: boolean;
  email: string | null;
};

type DriveImportCardProps = {
  galleryId: string;
  onImported: () => void;
};

export function DriveImportCard({ galleryId, onImported }: DriveImportCardProps) {
  const [status, setStatus] = useState<GoogleStatus | null>(null);
  const [folders, setFolders] = useState<DriveFolder[]>([]);
  const [selected, setSelected] = useState("");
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
      email: data.email ?? null,
    });
    setLoading(false);
  }, []);

  const loadFolders = useCallback(async () => {
    const response = await fetch("/api/integrations/google/folders");
    const data = await response.json().catch(() => []);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: data?.error?.message || "Could not list Drive folders",
        timeout: 4500,
      });
      return;
    }
    setFolders(Array.isArray(data) ? data : []);
  }, []);

  useEffect(() => {
    void loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    if (status?.connected) void loadFolders();
  }, [status?.connected, loadFolders]);

  async function importFolder() {
    if (!selected) return;
    const folder = folders.find((f) => f.id === selected);
    setBusy(true);
    const response = await fetch(`/api/galleries/${galleryId}/import/google-drive`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        folder_id: selected,
        folder_name: folder?.name ?? null,
      }),
    });
    const data = await response.json().catch(() => ({}));
    setBusy(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: data?.error?.message || "Import failed to start",
        timeout: 4500,
      });
      return;
    }
    toast.add({
      type: "success",
      title: "Import started",
      description: "Photos will appear as they process.",
      timeout: 3500,
    });
    onImported();
  }

  if (loading) {
    return (
      <div className="rounded-xl border border-border/70 bg-card/40 p-4 text-sm text-muted-foreground">
        Checking Google Drive…
      </div>
    );
  }

  if (!status?.configured) {
    return (
      <div className="rounded-xl border border-dashed border-border/70 bg-card/30 p-4 text-sm text-muted-foreground">
        Google Drive is not configured on this server yet.
      </div>
    );
  }

  if (!status.connected) {
    return (
      <div className="flex flex-col gap-3 rounded-xl border border-border/70 bg-card/40 p-4">
        <div className="flex flex-col gap-1">
          <h3 className="text-sm font-medium">Google Drive</h3>
          <p className="text-xs text-muted-foreground">
            Connect Google Drive in Settings, then return here to import a folder into this
            gallery.
          </p>
        </div>
        <div>
          <Button
            type="button"
            size="sm"
            variant="outline"
            render={<Link href="/dashboard/settings" />}
            nativeButton={false}
          >
            Open Settings
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-border/70 bg-card/40 p-4">
      <div className="flex flex-col gap-1">
        <h3 className="text-sm font-medium">Google Drive</h3>
        <p className="text-xs text-muted-foreground">
          Pick any folder in the tree; images from that folder and nested subfolders (up to 3
          levels) import into this gallery. Studio plan quota still applies. Connected as{" "}
          <span className="text-foreground">{status.email || "Google account"}</span>.
        </p>
      </div>

      <label className="flex flex-col gap-1.5 text-sm">
        <span className="text-muted-foreground">Folder</span>
        <select
          className="h-9 rounded-lg border border-border bg-background px-3 text-sm"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
          disabled={busy || folders.length === 0}
        >
          <option value="">
            {folders.length === 0 ? "No folders found" : "Select a folder"}
          </option>
          {folders.map((folder) => (
            <option key={folder.id} value={folder.id}>
              {folderOptionLabel(folder)}
            </option>
          ))}
        </select>
      </label>
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="sm"
          disabled={busy || !selected}
          onClick={() => void importFolder()}
        >
          <FolderInputIcon data-icon="inline-start" />
          {busy ? "Working…" : "Import folder"}
        </Button>
        <Link
          href="/dashboard/settings"
          className="text-xs text-muted-foreground hover:text-foreground hover:underline"
        >
          Manage connection
        </Link>
      </div>
    </div>
  );
}
