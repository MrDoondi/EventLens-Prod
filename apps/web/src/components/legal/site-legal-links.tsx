import Link from "next/link";

import { cn } from "@/lib/utils";

type SiteLegalLinksProps = {
  className?: string;
  separator?: string;
};

export function SiteLegalLinks({ className, separator = "·" }: SiteLegalLinksProps) {
  return (
    <nav
      aria-label="Legal"
      className={cn("flex flex-wrap items-center gap-x-3 gap-y-1 text-sm", className)}
    >
      <Link href="/privacy" className="transition-colors hover:text-foreground">
        Privacy
      </Link>
      <span className="text-muted-foreground/50" aria-hidden>
        {separator}
      </span>
      <Link href="/terms" className="transition-colors hover:text-foreground">
        Terms
      </Link>
    </nav>
  );
}
