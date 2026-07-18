import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { MessageCircle, X, Send } from "lucide-react";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { BrandLoader } from "@/components/brand/BrandLoader";
import { ProductCard } from "@/components/product/ProductCard";
import { sendChatMessage } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";
import { useAuth } from "@/stores/auth";

export function ChatBubble() {
  const [open, setOpen] = useState(false);
  const [session, setSession] = useState<string | null>(null);
  const [msgs, setMsgs] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const { isAuthed, profile } = useAuth();

  useEffect(() => {
    if (open && msgs.length === 0) {
      setMsgs([{
        id: "welcome", role: "assistant", created_at: new Date().toISOString(),
        text: `Hi${profile?.name ? " " + profile.name : ""} — tell me the occasion or category, and I'll pull picks with reasons.`,
      }]);
    }
  }, [open, msgs.length, profile?.name]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [msgs, busy]);

  if (!isAuthed || !profile?.onboarding_complete) return null;

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    const userMsg: ChatMessage = { id: "u_" + Date.now(), role: "user", text, created_at: new Date().toISOString() };
    setMsgs(m => [...m, userMsg]);
    setBusy(true);
    try {
      const res = await sendChatMessage({ session_id: session, text });
      setSession(res.session_id);
      setMsgs(m => [...m, res.message]);
    } finally { setBusy(false); }
  }

  return (
    <>
      <motion.button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="fixed bottom-5 right-5 z-40 grid h-14 w-14 place-items-center rounded-full bg-ink text-canvas shadow-[0_10px_30px_-10px_rgba(31,27,24,0.4)]"
        whileTap={{ scale: 0.95 }}
        aria-label={open ? "Close stylist chat" : "Open stylist chat"}
      >
        {open ? <X size={20} /> : <BrandIcon size={36} alt="" />}
      </motion.button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.98 }}
            transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            className="fixed bottom-24 right-5 z-40 flex h-[min(620px,80vh)] w-[min(420px,calc(100vw-2.5rem))] flex-col overflow-hidden rounded-2xl bg-canvas hairline shadow-2xl"
          >
            <header className="flex items-center gap-3 border-b border-line px-4 py-3">
              <BrandIcon size={28} />
              <div>
                <p className="font-display text-base">Your stylist</p>
                <p className="text-xs text-muted-foreground">Ask for anything — an occasion, a category</p>
              </div>
            </header>
            <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
              {msgs.map(m => (
                <div key={m.id} className={m.role === "user" ? "flex justify-end" : ""}>
                  <div className={m.role === "user"
                    ? "max-w-[80%] rounded-2xl rounded-br-sm bg-ink text-canvas px-3.5 py-2 text-sm"
                    : "max-w-[92%] rounded-2xl rounded-bl-sm bg-canvas-2 px-3.5 py-2 text-sm text-ink"
                  }>
                    {m.text}
                  </div>
                  {m.recommendations && (
                    <div className="mt-3 w-full">
                      <div className="flex gap-3 overflow-x-auto pb-2 -mx-4 px-4">
                        {m.recommendations.map(r => (
                          <div key={r.id} className="w-56 shrink-0"><ProductCard rec={r} /></div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
              {busy && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <BrandLoader size={18} /> Thinking through your picks…
                </div>
              )}
            </div>
            <form
              onSubmit={(e) => { e.preventDefault(); send(); }}
              className="flex items-center gap-2 border-t border-line p-3"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="I have a wedding Saturday…"
                className="flex-1 rounded-full bg-canvas-2 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-ring"
              />
              <button
                type="submit" disabled={busy || !input.trim()}
                className="grid h-10 w-10 place-items-center rounded-full bg-accent text-primary-foreground disabled:opacity-40"
                aria-label="Send"
              >
                {busy ? <BrandLoader size={18} /> : <Send size={16} />}
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
