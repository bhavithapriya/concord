import type { Metadata } from "next";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "./globals.css";
import { AppStoreProvider } from "@/lib/store";
import { WorkProvider } from "@/lib/work";
// Fonts are self-hosted (no third-party requests; matches the CSP in next.config.mjs).
export const metadata: Metadata = { title: "CONCORD – Healthcare Interoperability" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body className="font-sans"><AppStoreProvider><WorkProvider>{children}</WorkProvider></AppStoreProvider></body></html>;
}
