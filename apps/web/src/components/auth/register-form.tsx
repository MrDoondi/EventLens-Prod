"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2Icon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { GoogleContinueButton } from "@/components/auth/google-continue-button";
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
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { toast } from "@/components/ui/toast";

const registerSchema = z.object({
  organizationName: z
    .string()
    .trim()
    .min(2, "Organization name must be at least 2 characters")
    .max(150, "Organization name is too long"),
  fullName: z
    .string()
    .trim()
    .min(2, "Name must be at least 2 characters")
    .max(150, "Name is too long"),
  email: z.string().email("Enter a valid email"),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .max(128, "Password is too long"),
});

type RegisterValues = z.infer<typeof registerSchema>;

export function RegisterForm() {
  const router = useRouter();

  const form = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      organizationName: "",
      fullName: "",
      email: "",
      password: "",
    },
  });

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = form;

  async function onSubmit(values: RegisterValues) {
    const response = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        organization_name: values.organizationName,
        full_name: values.fullName,
        email: values.email,
        password: values.password,
      }),
    });
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const message =
        typeof data?.error?.message === "string"
          ? data.error.message
          : "Could not create your studio. Try again.";
      toast.add({
        type: "error",
        title: "Registration failed",
        description: message,
        timeout: 4500,
      });
      form.setError("root", { message });
      return;
    }

    router.push("/dashboard");
    router.refresh();
  }

  return (
    <Card className="border-border/80 bg-card/80 shadow-none ring-1 ring-border/60 backdrop-blur-sm">
      <CardHeader>
        <CardTitle className="font-display text-2xl tracking-tight">Create studio</CardTitle>
        <CardDescription>Set up your organization with Google or email.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-5">
          <GoogleContinueButton returnTo="/dashboard" />

          <FieldGroup>
            <Field data-invalid={errors.organizationName ? true : undefined}>
              <FieldLabel htmlFor="organization">Organization</FieldLabel>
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

            <Field data-invalid={errors.fullName ? true : undefined}>
              <FieldLabel htmlFor="full-name">Your name</FieldLabel>
              <Input
                id="full-name"
                autoComplete="name"
                placeholder="Full name"
                aria-invalid={errors.fullName ? true : undefined}
                disabled={isSubmitting}
                {...register("fullName")}
              />
              <FieldError errors={[errors.fullName]} />
            </Field>

            <Field data-invalid={errors.email ? true : undefined}>
              <FieldLabel htmlFor="email">Email</FieldLabel>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@studio.com"
                aria-invalid={errors.email ? true : undefined}
                disabled={isSubmitting}
                {...register("email")}
              />
              <FieldError errors={[errors.email]} />
            </Field>

            <Field data-invalid={errors.password ? true : undefined}>
              <FieldLabel htmlFor="password">Password</FieldLabel>
              <Input
                id="password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                aria-invalid={errors.password ? true : undefined}
                disabled={isSubmitting}
                {...register("password")}
              />
              <FieldError errors={[errors.password]} />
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
            {isSubmitting ? "Creating…" : "Create account"}
          </Button>

          <FieldDescription className="text-center">
            Already registered?{" "}
            <Link href="/login" className="font-medium text-primary underline-offset-4 hover:underline">
              Sign in
            </Link>
          </FieldDescription>
        </form>
      </CardContent>
    </Card>
  );
}
