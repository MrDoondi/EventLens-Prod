"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2Icon } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { toast } from "@/components/ui/toast";

const schema = z.object({
  organizationName: z
    .string()
    .trim()
    .min(2, "Studio name must be at least 2 characters")
    .max(150, "Studio name is too long"),
});

type FormValues = z.infer<typeof schema>;

export function GoogleRegisterForm() {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { organizationName: "" },
  });

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = form;

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const response = await fetch("/api/auth/google/pending");
      if (cancelled) return;
      if (!response.ok) {
        toast.add({
          type: "error",
          title: "Google signup expired",
          description: "Start again with Continue with Google.",
          timeout: 4500,
        });
        router.replace("/register");
        return;
      }
      setReady(true);
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  async function onSubmit(values: FormValues) {
    const response = await fetch("/api/auth/google/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ organization_name: values.organizationName }),
    });
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not finish Google signup.";
      if (response.status === 401) {
        toast.add({
          type: "error",
          title: "Google signup expired",
          description: message,
          timeout: 4500,
        });
        router.replace("/register");
        return;
      }
      toast.add({
        type: "error",
        title: "Could not create studio",
        description: message,
        timeout: 4500,
      });
      form.setError("root", { message });
      return;
    }

    router.push("/dashboard");
    router.refresh();
  }

  if (!ready) {
    return (
      <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60 backdrop-blur-sm">
        <CardContent className="py-8 text-sm text-muted-foreground">Loading…</CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60 backdrop-blur-sm">
      <CardHeader>
        <CardTitle className="font-display text-2xl tracking-tight">Name your studio</CardTitle>
        <CardDescription>
          You signed in with Google. Choose the studio name guests and your team will see.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-5">
          <FieldGroup>
            <Field data-invalid={errors.organizationName ? true : undefined}>
              <FieldLabel htmlFor="organization">Studio name</FieldLabel>
              <Input
                id="organization"
                autoComplete="organization"
                placeholder="Studio name"
                aria-invalid={errors.organizationName ? true : undefined}
                disabled={isSubmitting}
                {...register("organizationName")}
              />
              <FieldError errors={[errors.organizationName]} />
            </Field>
          </FieldGroup>

          {errors.root?.message ? (
            <p role="alert" className="text-sm text-destructive">
              {errors.root.message}
            </p>
          ) : null}

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            {isSubmitting ? (
              <Loader2Icon data-icon="inline-start" className="animate-spin" />
            ) : null}
            {isSubmitting ? "Creating…" : "Create studio"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
