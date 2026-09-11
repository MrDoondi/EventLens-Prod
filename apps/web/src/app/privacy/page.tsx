import type { Metadata } from "next";

import { LegalPageShell } from "@/components/legal/legal-page-shell";

export const metadata: Metadata = {
  title: "Privacy",
  description: "How EventLens handles studio accounts, event photos, and guest selfies.",
};

export default function PrivacyPage() {
  return (
    <LegalPageShell
      title="Privacy"
      description="How we handle studio accounts, event photos, and guest find-me selfies."
    >
      <h2>What we collect</h2>
      <p>
        EventLens collects information needed to run the service: studio account details
        (name, email, authentication), organization and event metadata, photos uploaded by
        studios, and—when a guest uses find-me—a selfie used only to search that gallery.
      </p>

      <h2>Guest selfies</h2>
      <p>
        A guest selfie is used only to find matching photos in the gallery they opened. It is
        not sold, not used for advertising, and not used to train third-party models. Matching
        happens for that gallery request; studios control the photos and guest access settings
        (including link expiry).
      </p>

      <h2>Photos and ownership</h2>
      <p>
        Event photos remain under the control of the studio that uploaded them. Retention
        follows studio actions and gallery settings (for example, deleting events, galleries,
        or photos, or letting a guest link expire). Guests receive access only through links
        or invitations the studio shares.
      </p>

      <h2>Accounts and security</h2>
      <p>
        Studio sign-in may use email and password or Google. We store credentials securely and
        use session tokens to keep you signed in. Do not share your studio login.
      </p>

      <h2>Contact</h2>
      <p>
        Guests with privacy questions about a specific event should contact the studio that
        shared the gallery link. Studios can reach EventLens at{" "}
        <a
          href="mailto:support@eventlens.app"
          className="text-foreground underline-offset-4 hover:underline"
        >
          support@eventlens.app
        </a>
        .
      </p>
    </LegalPageShell>
  );
}
