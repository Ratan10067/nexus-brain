import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "NexusBrain — Autonomous Personal Intelligence Agent",
  description: "Hybrid Edge-Cloud Autonomous Personal Intelligence Agent & Chief-of-Staff",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <div className="app-layout">
          <Sidebar />
          <main className="content-viewport">{children}</main>
        </div>
      </body>
    </html>
  );
}
