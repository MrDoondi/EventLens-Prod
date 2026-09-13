import Image from "next/image";
import Link from "next/link";

import { cn } from "@/lib/utils";

const LOGO_SRC = "/apple-touch-icon.png";

type SiteLogoProps = {
  href?: string | null;
  showWordmark?: boolean;
  size?: number;
  className?: string;
  wordmarkClassName?: string;
  priority?: boolean;
};

export function SiteLogo({
  href = "/",
  showWordmark = true,
  size = 32,
  className,
  wordmarkClassName,
  priority = false,
}: SiteLogoProps) {
  const mark = (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <Image
        src={LOGO_SRC}
        alt={showWordmark ? "" : "EventLens"}
        width={size}
        height={size}
        className="shrink-0"
        priority={priority}
      />
      {showWordmark ? (
        <span className={cn("font-display tracking-tight text-foreground", wordmarkClassName)}>
          EventLens
        </span>
      ) : null}
    </span>
  );

  if (!href) {
    return mark;
  }

  return (
    <Link href={href} className="inline-flex items-center transition-opacity hover:opacity-90">
      {mark}
    </Link>
  );
}
