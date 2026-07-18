import { Link, useRouterState } from "@tanstack/react-router";
import { Heart, Home, User, Settings as SettingsIcon } from "lucide-react";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { ChatBubble } from "@/components/chat/ChatBubble";
import { cn } from "@/lib/utils";
import type { ReactNode } from "react";

const NAV = [
  { to: "/", label: "Home", icon: Home },
  { to: "/favorites", label: "Favorites", icon: Heart },
  { to: "/profile", label: "Profile", icon: User },
  { to: "/settings", label: "Settings", icon: SettingsIcon },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({ select: s => s.location.pathname });

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="sticky top-0 z-30 border-b border-line bg-canvas/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2.5">
            <BrandIcon size={32} />
            <span className="font-display text-lg">Atelier</span>
          </Link>
          <nav className="hidden items-center gap-1 md:flex">
            {NAV.map(n => {
              const active = pathname === n.to;
              return (
                <Link key={n.to} to={n.to}
                  className={cn(
                    "px-3.5 py-1.5 rounded-full text-sm transition-colors",
                    active ? "bg-ink text-canvas" : "text-ink hover:bg-canvas-2",
                  )}
                >{n.label}</Link>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 pb-28 md:pb-10">{children}</main>

      {/* Mobile bottom nav */}
      <nav className="fixed bottom-0 left-0 right-0 z-30 border-t border-line bg-canvas/95 backdrop-blur md:hidden">
        <div className="mx-auto flex max-w-md items-stretch justify-around">
          {NAV.map(n => {
            const active = pathname === n.to;
            const Icon = n.icon;
            return (
              <Link key={n.to} to={n.to}
                className={cn(
                  "flex flex-1 flex-col items-center gap-1 py-2.5 text-[11px]",
                  active ? "text-accent" : "text-ink-soft",
                )}
              >
                <Icon size={18} />{n.label}
              </Link>
            );
          })}
        </div>
      </nav>

      <ChatBubble />
    </div>
  );
}
