"use client";

import { UploadIcon } from "lucide-react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type UploadDropzoneProps = {
  uploading: boolean;
  onUpload: (files: FileList | File[]) => Promise<void>;
};

export function UploadDropzone({ uploading, onUpload }: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragOver(false);
        void onUpload(event.dataTransfer.files);
      }}
      className={cn(
        "flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed px-6 py-10 text-center transition-colors",
        dragOver
          ? "border-primary bg-primary/10"
          : "border-border/80 bg-card/40",
      )}
    >
      <div className="flex size-10 items-center justify-center rounded-lg bg-primary/12 text-primary">
        <UploadIcon className="size-4" />
      </div>
      <div className="flex flex-col gap-1">
        <p className="text-sm font-medium text-foreground">
          {uploading ? "Uploading…" : "Drop JPEG / PNG / WEBP here"}
        </p>
        <p className="text-xs text-muted-foreground">or choose files from your computer</p>
      </div>
      <Button
        type="button"
        size="sm"
        disabled={uploading}
        onClick={() => inputRef.current?.click()}
      >
        Select photos
      </Button>
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        className="hidden"
        onChange={(event) => {
          if (event.target.files) void onUpload(event.target.files);
          event.target.value = "";
        }}
      />
    </div>
  );
}
