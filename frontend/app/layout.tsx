import './globals.css';
import React from 'react';
import Link from 'next/link';
import { BrainCircuit, BookOpen, LayoutDashboard, Sparkles } from 'lucide-react';

export const metadata = {
  title: 'Adaptive Learning Platform',
  description: 'AI-driven personalized computer science curriculum with deterministic mastery modeling',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen flex flex-col">
        {/* Navigation Bar */}
        <header className="sticky top-0 z-40 glass-panel border-b border-slate-800/80 px-6 py-4">
          <div className="max-w-7xl mx-auto flex items-center justify-between">
            <Link href="/" className="flex items-center gap-3 group">
              <div className="p-2 rounded-xl bg-gradient-to-tr from-indigo-600 to-cyan-500 text-white shadow-lg shadow-indigo-500/20 group-hover:scale-105 transition-transform">
                <BrainCircuit className="w-5 h-5" />
              </div>
              <div>
                <span className="text-base font-extrabold tracking-tight text-white block">
                  Adaptive Learning
                </span>
                <span className="text-[10px] uppercase tracking-widest text-indigo-400 font-semibold">
                  Product v3.0
                </span>
              </div>
            </Link>

            <nav className="flex items-center gap-2">
              <Link
                href="/"
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-800/60 transition-all flex items-center gap-1.5"
              >
                <BookOpen className="w-4 h-4" /> Courses
              </Link>
              <Link
                href="/dashboard"
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-800/60 transition-all flex items-center gap-1.5"
              >
                <LayoutDashboard className="w-4 h-4" /> Mastery Dashboard
              </Link>
            </nav>
          </div>
        </header>

        {/* Main Content */}
        <main className="flex-1 max-w-7xl w-full mx-auto p-6 md:p-8">{children}</main>

        {/* Footer */}
        <footer className="border-t border-slate-800/80 py-6 text-center text-xs text-slate-500">
          <p>© 2026 Adaptive Learning Platform. Powered by Groq LLM & LangGraph.</p>
        </footer>
      </body>
    </html>
  );
}
