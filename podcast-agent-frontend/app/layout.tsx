import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Blog to Podcast",
  description: "Turn any blog post into a podcast episode",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col font-sans bg-paper text-ink">{children}</body>
    </html>
  );
}
