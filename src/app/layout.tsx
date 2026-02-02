import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
    title: "AutoVId - Automated Video Editing",
    description: "Agent-orchestrated video editing workflow for YouTube talking-head videos",
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="en">
            <body>{children}</body>
        </html>
    );
}
