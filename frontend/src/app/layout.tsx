import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sanatma — Indian Scriptures Guide",
  description:
    "A RAG-powered chatbot delivering wisdom from Indian scriptures to guide you through life's challenges.",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className="h-full bg-white text-gray-900 antialiased font-sans">
        {children}
      </body>
    </html>
  );
}
