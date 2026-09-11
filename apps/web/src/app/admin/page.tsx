"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";

type StudioRow = {
  id: string;
  name: string;
  slug: string;
  subscription_plan: string;
  is_active: boolean;
  photos_used: number;
  photos_limit: number;
  owner_email: string | null;
  created_at: string;
};

export default function AdminStudiosPage() {
  const [query, setQuery] = useState("");
  const [rows, setRows] = useState<StudioRow[] | null>(null);
  const [loading, setLoading] = useState(true);

  async function load(q: string) {
    setLoading(true);
    const url = q
      ? `/api/internal/admin/organizations?q=${encodeURIComponent(q)}`
      : "/api/internal/admin/organizations";
    const response = await fetch(url);
    const data = await response.json().catch(() => []);
    setLoading(false);
    if (!response.ok) {
      toast.add({
        type: "error",
        title: "Could not load studios",
        description:
          typeof data?.error?.message === "string" ? data.error.message : "Try again.",
        timeout: 4500,
      });
      setRows([]);
      return;
    }
    setRows(Array.isArray(data) ? data : []);
  }

  useEffect(() => {
    void load("");
  }, []);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-display text-3xl tracking-tight">Studios</h1>
        <p className="text-sm text-muted-foreground">Grant plans and suspend studios.</p>
      </div>

      <form
        className="flex flex-col gap-2 sm:flex-row"
        onSubmit={(event) => {
          event.preventDefault();
          void load(query.trim());
        }}
      >
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search name, slug, or email"
          aria-label="Search studios"
        />
        <Button type="submit" variant="outline" disabled={loading}>
          Search
        </Button>
      </form>

      {loading && rows === null ? (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : rows && rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">No studios match.</p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border/70">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border/70 text-muted-foreground">
              <tr>
                <th className="px-4 py-3 font-medium">Studio</th>
                <th className="px-4 py-3 font-medium">Plan</th>
                <th className="px-4 py-3 font-medium">Photos</th>
                <th className="px-4 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {(rows ?? []).map((row) => (
                <tr key={row.id} className="border-b border-border/50 last:border-0">
                  <td className="px-4 py-3">
                    <Link href={`/admin/studios/${row.id}`} className="hover:underline">
                      {row.name}
                    </Link>
                    <p className="text-xs text-muted-foreground">{row.owner_email || row.slug}</p>
                  </td>
                  <td className="px-4 py-3 capitalize">{row.subscription_plan}</td>
                  <td className="px-4 py-3">
                    {row.photos_used} / {row.photos_limit}
                  </td>
                  <td className="px-4 py-3">{row.is_active ? "Active" : "Suspended"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
