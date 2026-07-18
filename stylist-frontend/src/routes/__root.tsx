import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet, Link, createRootRouteWithContext, useRouter,
  HeadContent, Scripts,
} from "@tanstack/react-router";
import { useEffect, type ReactNode } from "react";
import { Toaster } from "sonner";

import appCss from "../styles.css?url";
import iconAsset from "@/assets/stylist-icon.png.asset.json";
import { reportLovableError } from "../lib/lovable-error-reporting";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { useSettings } from "@/stores/settings";

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas px-4">
      <div className="max-w-md text-center">
        <BrandIcon size={56} className="mx-auto opacity-40" />
        <h1 className="mt-6 font-display text-4xl text-ink">Not found</h1>
        <p className="mt-2 text-sm text-muted-foreground">This page slipped out of the wardrobe.</p>
        <Link to="/" className="mt-6 inline-flex rounded-full bg-accent px-5 py-2.5 text-sm text-primary-foreground">
          Back home
        </Link>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: { error: Error; reset: () => void }) {
  const router = useRouter();
  useEffect(() => { reportLovableError(error, { boundary: "tanstack_root_error_component" }); }, [error]);
  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas px-4 text-center">
      <div className="max-w-md">
        <BrandIcon size={48} className="mx-auto opacity-40" />
        <h1 className="mt-6 font-display text-2xl">Something snagged</h1>
        <p className="mt-2 text-sm text-muted-foreground">Give it another go.</p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button onClick={() => { router.invalidate(); reset(); }}
            className="rounded-full bg-accent px-4 py-2 text-sm text-primary-foreground">Try again</button>
          <a href="/" className="rounded-full border border-line px-4 py-2 text-sm">Home</a>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: "Atelier — Your AI Personal Stylist" },
      { name: "description", content: "An AI stylist that learns your shape, tone, budget, and taste, then explains every pick." },
      { property: "og:title", content: "Atelier — Your AI Personal Stylist" },
      { property: "og:description", content: "Considered picks, with the reasoning behind each one. No storefront — just styling." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [
      { rel: "stylesheet", href: appCss },
      { rel: "icon", type: "image/png", href: iconAsset.url },
      { rel: "preconnect", href: "https://fonts.googleapis.com" },
      { rel: "preconnect", href: "https://fonts.gstatic.com", crossOrigin: "anonymous" },
      { rel: "stylesheet", href: "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600&display=swap" },
    ],
  }),
  shellComponent: RootShell,
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootShell({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head><HeadContent /></head>
      <body>{children}<Scripts /></body>
    </html>
  );
}

function ThemeSync() {
  const dark = useSettings(s => s.darkMode);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);
  return null;
}

function RootComponent() {
  const { queryClient } = Route.useRouteContext();
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeSync />
      <Outlet />
      <Toaster position="top-center" toastOptions={{ style: { borderRadius: 12 } }} />
    </QueryClientProvider>
  );
}
