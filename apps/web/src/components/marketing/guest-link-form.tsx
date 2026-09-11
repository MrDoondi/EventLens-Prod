"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

function parseGuestGalleryId(raw: string): string | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;

  try {
    const url = new URL(trimmed);
    const fromPath = url.pathname.match(/\/guest\/galleries\/([^/]+)/);
    if (fromPath?.[1]) return fromPath[1];
  } catch {
    // not a full URL — fall through
  }

  const pathMatch = trimmed.match(/guest\/galleries\/([^/?#]+)/i);
  if (pathMatch?.[1]) return pathMatch[1];

  if (/^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(trimmed)) {
    return trimmed;
  }

  return null;
}

export function GuestLinkForm() {
  const router = useRouter();
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const galleryId = parseGuestGalleryId(value);
    if (!galleryId) {
      setError("Paste a guest gallery link or ID.");
      return;
    }
    setError(null);
    router.push(`/guest/galleries/${galleryId}`);
  }

  return (
    <form
      onSubmit={onSubmit}
      className="flex w-full max-w-md flex-col flex-wrap gap-2 sm:flex-row sm:items-end"
    >
      <Field className="min-w-0 flex-1" data-invalid={error ? true : undefined}>
        <FieldLabel htmlFor="guest-link" className="sr-only">
          Guest gallery link
        </FieldLabel>
        <Input
          id="guest-link"
          name="guest-link"
          type="text"
          inputMode="url"
          autoComplete="off"
          placeholder="Paste a guest gallery link"
          value={value}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? "guest-link-error" : undefined}
          onChange={(event) => {
            setValue(event.target.value);
            if (error) setError(null);
          }}
          className="h-10 bg-card/40"
        />
      </Field>
      <Button type="submit" variant="outline" size="lg" className="h-10 shrink-0 px-4">
        Open gallery
      </Button>
      {error ? (
        <p id="guest-link-error" role="alert" className="basis-full text-sm text-destructive">
          {error}
        </p>
      ) : null}
    </form>
  );
}
