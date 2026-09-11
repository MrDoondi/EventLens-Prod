"use client";

import {
  CalendarDaysIcon,
  LayoutDashboardIcon,
  LogOutIcon,
  PaletteIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Separator } from "@/components/ui/separator";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

type MeResponse = {
  account: { full_name: string; email: string; role: string };
  organization: { name: string; slug: string; logo_url?: string | null };
};

const navItems = [
  {
    title: "Overview",
    href: "/dashboard",
    icon: LayoutDashboardIcon,
    match: (pathname: string) => pathname === "/dashboard",
  },
  {
    title: "Events",
    href: "/dashboard/events",
    icon: CalendarDaysIcon,
    match: (pathname: string) => pathname.startsWith("/dashboard/events"),
  },
  {
    title: "Branding",
    href: "/dashboard/settings",
    icon: PaletteIcon,
    match: (pathname: string) => pathname.startsWith("/dashboard/settings"),
  },
] as const;

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function StudioShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<MeResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const response = await fetch("/api/auth/me");
      if (response.status === 401) {
        router.replace("/login");
        return;
      }
      const data = await response.json().catch(() => null);
      if (!cancelled && response.ok) setMe(data);
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  }

  return (
    <SidebarProvider>
      <Sidebar collapsible="icon" className="border-sidebar-border">
        <SidebarHeader>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton
                size="lg"
                className="data-[slot=sidebar-menu-button]:p-2"
                render={<Link href="/dashboard" />}
              >
                <div className="flex size-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
                  <span className="font-display text-sm font-semibold">E</span>
                </div>
                <div className="grid min-w-0 flex-1 text-left text-sm leading-tight">
                  <span className="font-display truncate font-medium">EventLens</span>
                  <span className="truncate text-xs text-muted-foreground">
                    {me?.organization.name ?? "Studio"}
                  </span>
                </div>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>Studio</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {navItems.map((item) => (
                  <SidebarMenuItem key={item.href}>
                    <SidebarMenuButton
                      isActive={item.match(pathname)}
                      tooltip={item.title}
                      render={<Link href={item.href} />}
                    >
                      <item.icon />
                      <span>{item.title}</span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>

        <SidebarFooter>
          <SidebarMenu>
            <SidebarMenuItem>
              {me ? (
                <div className="flex items-center gap-2 overflow-hidden rounded-lg px-2 py-1.5 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0">
                  <Avatar size="sm">
                    <AvatarFallback className="bg-secondary text-foreground">
                      {initials(me.account.full_name) || "EL"}
                    </AvatarFallback>
                  </Avatar>
                  <div className="grid min-w-0 flex-1 text-left text-xs leading-tight group-data-[collapsible=icon]:hidden">
                    <span className="truncate font-medium text-foreground">
                      {me.account.full_name}
                    </span>
                    <span className="truncate text-muted-foreground">{me.account.email}</span>
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-2 px-2 py-1.5 group-data-[collapsible=icon]:justify-center">
                  <Skeleton className="size-6 rounded-full" />
                  <div className="grid flex-1 gap-1 group-data-[collapsible=icon]:hidden">
                    <Skeleton className="h-3 w-20" />
                    <Skeleton className="h-3 w-28" />
                  </div>
                </div>
              )}
            </SidebarMenuItem>
            <SidebarMenuItem>
              <SidebarMenuButton tooltip="Sign out" onClick={() => void logout()}>
                <LogOutIcon />
                <span>Sign out</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarFooter>
        <SidebarRail />
      </Sidebar>

      <SidebarInset className="bg-background">
        <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-3 border-b border-border/80 bg-background/80 px-4 backdrop-blur-sm">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="h-4" />
          <p className="truncate text-sm text-muted-foreground">
            {me?.organization.name ?? "Your studio"}
          </p>
        </header>
        <div className={cn("flex flex-1 flex-col gap-6 p-4 md:p-6")}>{children}</div>
      </SidebarInset>
    </SidebarProvider>
  );
}
