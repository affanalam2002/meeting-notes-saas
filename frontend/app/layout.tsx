import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Meeting Notes",
  description: "Upload a recording, get structured notes.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">
        <div className="min-h-screen max-w-4xl mx-auto px-6 py-8">
          <header className="mb-8">
            <Link href="/" className="text-lg font-semibold hover:text-white">
              Meeting Notes
            </Link>
          </header>
          {children}
        </div>
      </body>
    </html>
  );
}
