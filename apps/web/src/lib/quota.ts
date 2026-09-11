export type OrgQuota = {
  subscription_plan: string;
  photos_used: number;
  photos_limit: number;
  storage_bytes_used: number;
  storage_bytes_limit: number;
};

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"] as const;
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = value >= 10 || unit === 0 ? 0 : 1;
  return `${value.toFixed(digits)} ${units[unit]}`;
}

export function usageRatio(used: number, limit: number): number {
  if (limit <= 0) return 0;
  return Math.min(1, Math.max(0, used / limit));
}

export function usageNearLimit(used: number, limit: number, threshold = 0.8): boolean {
  return usageRatio(used, limit) >= threshold;
}
