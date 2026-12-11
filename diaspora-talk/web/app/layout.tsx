import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Diaspora Talk | The Headlines. The People. The Stories.", template: "%s | Diaspora Talk" },
  description: "Major headlines, Kenyan news, celebrity stories, entertainment and what's trending across Africa.",
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
  openGraph: { type: "website", locale: "en_KE", siteName: "Diaspora Talk", title: "Diaspora Talk | The Headlines. The People. The Stories.", description: "Major headlines, Kenyan news, celebrity stories, entertainment and what's trending across Africa." },
  twitter: { card: "summary_large_image", title: "Diaspora Talk", description: "Kenyan and African headlines, entertainment and public-interest reporting." }
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
