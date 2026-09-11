import type { Metadata } from "next";

import { LandingPage } from "@/components/marketing/landing-page";

export const metadata: Metadata = {
  title: "Event photography that finds every guest",
  description:
    "Upload galleries, share one link, and let guests discover their photos with a selfie.",
};

export default function HomePage() {
  return <LandingPage />;
}
