import Link from "next/link";

import { DotPattern } from "@/components/ui/dot-pattern";

export default function AdminLoginLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="relative isolate min-h-svh overflow-hidden bg-background text-foreground">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_70%_30%,#1a1712_0%,#0c0b0a_55%,#080706_100%)]"
      />
      <DotPattern
        width={28}
        height={28}
        cr={0.9}
        className="text-foreground/[0.07] [mask-image:radial-gradient(ellipse_at_center,white,transparent_72%)]"
      />
      <div className="relative z-10 mx-auto flex min-h-svh w-full max-w-sm flex-col justify-center px-5 py-10">
        <Link href="/" className="mb-8 font-display text-xl tracking-tight">
          EventLens
        </Link>
        {children}
      </div>
    </div>
  );
}
