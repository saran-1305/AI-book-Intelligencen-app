import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "AuraDocs - AI Book Intelligence",
  description: "Next-generation semantic book intelligence and Q&A platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-slate-950 text-slate-50 min-h-screen selection:bg-indigo-500/30`}>
        <div className="flex flex-col min-h-screen">
          {/* Header */}
          <header className="flex-none h-16 border-b border-white/10 bg-slate-900/50 backdrop-blur-md flex items-center px-6 shadow-sm">
            <div className="font-bold text-xl tracking-tight text-white flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                <span className="text-white">A</span>
              </div>
              AuraDocs Intelligence
            </div>
          </header>
          
          {/* Main Layout Area */}
          <div className="flex-1 flex relative">
            <main className="flex-1 overflow-y-auto">{children}</main>
          </div>
        </div>
      </body>
    </html>
  );
}
