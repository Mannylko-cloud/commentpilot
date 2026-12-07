import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CommentPilot — Instagram Automation",
  description:
    "Comments, eligible private replies, DMs and booking enquiries on Instagram, powered by Meta's official API.",
};

export const viewport: Viewport = {
  themeColor: "#06070a",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-base text-white">{children}</body>
    </html>
  );
}
