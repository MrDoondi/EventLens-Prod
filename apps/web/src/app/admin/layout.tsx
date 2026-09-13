"use client";

import { usePathname, useRouter } from "next/navigation";

import { SiteLogo } from "@/components/brand/site-logo";
import { Button } from "@/components/ui/button";

export default function AdminShellLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();

  async function logout() {
    await fetch("/api/internal/admin/logout", { method: "POST" });
    router.replace("/admin/login");
    router.refresh();
  }

  if (pathname === "/admin/login") {
    return children;
  }

  return (
    <div className="min-h-svh bg-background text-foreground">
      <header className="flex items-center justify-between border-b border-border/70 px-5 py-4 md:px-8">
        <div className="flex items-center gap-3">
          <SiteLogo href="/admin" size={28} wordmarkClassName="text-lg" />
          <span className="font-display text-sm tracking-tight text-muted-foreground">
            operator
          </span>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => void logout()}>
          Sign out
        </Button>
      </header>
      <main className="mx-auto w-full max-w-5xl px-5 py-8 md:px-8">{children}</main>
    </div>
  );
}
