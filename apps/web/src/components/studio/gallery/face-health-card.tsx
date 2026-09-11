"use client";

import { Loader2Icon, RefreshCwIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export type FaceMeta = {
  provider: string;
  provider_ok: boolean;
  match_threshold: number;
  min_det_score: number;
  det_size: number;
};

type FaceHealthCardProps = {
  faceMeta: FaceMeta | null;
  photosReady: number;
  photosIndexed: number;
  facesTotal: number;
  reindexing: boolean;
  onReindex: () => Promise<void>;
};

export function FaceHealthCard({
  faceMeta,
  photosReady,
  photosIndexed,
  facesTotal,
  reindexing,
  onReindex,
}: FaceHealthCardProps) {
  const provider = faceMeta?.provider ?? "…";
  const realFaces = provider === "insightface";
  const healthy = faceMeta?.provider_ok !== false;
  const statusLabel = !faceMeta
    ? "Checking"
    : !realFaces
      ? "Needs InsightFace"
      : !healthy
        ? "Engine error"
        : "Healthy";

  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60">
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle className="font-display text-xl">Face indexing</CardTitle>
            <Badge variant={realFaces && healthy ? "default" : "outline"}>{statusLabel}</Badge>
          </div>
          <CardDescription>
            {photosIndexed}/{photosReady} photos indexed · {facesTotal} face vector
            {facesTotal === 1 ? "" : "s"}
          </CardDescription>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={reindexing}
          onClick={() => void onReindex()}
        >
          {reindexing ? (
            <Loader2Icon data-icon="inline-start" className="animate-spin" />
          ) : (
            <RefreshCwIcon data-icon="inline-start" />
          )}
          {reindexing ? "Re-indexing…" : "Re-index faces"}
        </Button>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm text-muted-foreground">
        {faceMeta ? (
          <p>
            Engine: <span className="text-foreground">{faceMeta.provider}</span>
            {!realFaces
              ? " — set FACE_DETECTION_PROVIDER=insightface, then re-index."
              : !healthy
                ? " — failed to load. Check API/worker logs, restart, then re-index."
                : ` — match ≥ ${faceMeta.match_threshold}, min det ${faceMeta.min_det_score}, det ${faceMeta.det_size}.`}
          </p>
        ) : (
          <p>Loading face engine status…</p>
        )}
      </CardContent>
    </Card>
  );
}
