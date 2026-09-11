import Link from "next/link";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  formatBytes,
  type OrgQuota,
  usageNearLimit,
  usageRatio,
} from "@/lib/quota";
import { cn } from "@/lib/utils";

type QuotaMeterCardProps = {
  quota: OrgQuota;
  className?: string;
  showSettingsLink?: boolean;
};

export function QuotaMeterCard({
  quota,
  className,
  showSettingsLink = false,
}: QuotaMeterCardProps) {
  const planLabel = quota.subscription_plan.replaceAll("_", " ");
  const photoWarn = usageNearLimit(quota.photos_used, quota.photos_limit);
  const storageWarn = usageNearLimit(
    quota.storage_bytes_used,
    quota.storage_bytes_limit,
  );

  return (
    <Card
      className={cn(
        "border-border/80 bg-card/80 shadow-none ring-1 ring-border/60",
        className,
      )}
    >
      <CardHeader className="flex flex-row items-start justify-between gap-3">
        <div className="flex flex-col gap-1">
          <CardTitle className="font-display text-xl">Plan usage</CardTitle>
          <CardDescription className="capitalize">
            {planLabel} plan · photos and original storage
          </CardDescription>
        </div>
        {showSettingsLink ? (
          <Link
            href="/dashboard/settings"
            className="shrink-0 text-xs text-primary hover:underline"
          >
            Settings
          </Link>
        ) : null}
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        <MeterRow
          label="Photos"
          detail={`${quota.photos_used.toLocaleString()} / ${quota.photos_limit.toLocaleString()}`}
          ratio={usageRatio(quota.photos_used, quota.photos_limit)}
          warn={photoWarn}
        />
        <MeterRow
          label="Storage"
          detail={`${formatBytes(quota.storage_bytes_used)} / ${formatBytes(quota.storage_bytes_limit)}`}
          ratio={usageRatio(quota.storage_bytes_used, quota.storage_bytes_limit)}
          warn={storageWarn}
        />
        {photoWarn || storageWarn ? (
          <p className="text-xs text-amber-600 dark:text-amber-400">
            You’re near a plan limit. New uploads will fail with a quota error once either bar is
            full.
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}

function MeterRow({
  label,
  detail,
  ratio,
  warn,
}: {
  label: string;
  detail: string;
  ratio: number;
  warn: boolean;
}) {
  const percent = Math.round(ratio * 100);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-sm font-medium text-foreground">{label}</p>
        <p className="text-xs text-muted-foreground">{detail}</p>
      </div>
      <div
        className="h-2 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
      >
        <div
          className={cn(
            "h-full rounded-full transition-[width]",
            warn ? "bg-amber-500" : "bg-primary",
          )}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
