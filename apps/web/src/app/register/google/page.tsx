import type { Metadata } from "next";

import { AuthShell } from "@/components/auth/auth-shell";
import { GoogleRegisterForm } from "./google-register-form";

export const metadata: Metadata = {
  title: "Name your studio",
};

export default function GoogleRegisterPage() {
  return (
    <AuthShell>
      <GoogleRegisterForm />
    </AuthShell>
  );
}
