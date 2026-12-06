"use client";

import { useEffect, useState } from "react";
import { User, auth } from "@/lib/auth";
import { Bell, ShieldCheck, Zap } from "lucide-react";

export default function Navbar({ title }: { title: string }) {
  const [currentUser, setCurrentUser] = useState<User | null>(null);

  useEffect(() => {
    setCurrentUser(auth.getUser());
  }, []);

  return (
    <header className="h-16 border-b border-zinc-800 bg-[#0c0c0e]/80 backdrop-blur-md sticky top-0 z-20 px-8 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <h1 className="text-lg font-semibold text-white tracking-tight">{title}</h1>
      </div>

      <div className="flex items-center gap-4">
        {/* System Status Pill */}
        <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-medium">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          AI Core Online
        </div>

        {/* User Badge */}
        {currentUser && (
          <div className="flex items-center gap-3 pl-3 border-l border-zinc-800">
            <div className="w-8 h-8 rounded-full bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 font-semibold text-xs flex items-center justify-center">
              {currentUser.full_name?.charAt(0) || "U"}
            </div>
            <div className="hidden sm:flex flex-col">
              <span className="text-xs font-medium text-zinc-200">{currentUser.full_name}</span>
              <span className="text-[10px] text-zinc-500 truncate max-w-[120px]">{currentUser.email}</span>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
