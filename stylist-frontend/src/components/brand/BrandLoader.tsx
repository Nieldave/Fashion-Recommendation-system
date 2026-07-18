import { motion, useReducedMotion } from "framer-motion";
import iconAsset from "@/assets/stylist-icon.png.asset.json";

interface Props { size?: number; label?: string; }

export function BrandLoader({ size = 24, label }: Props) {
  const reduce = useReducedMotion();
  const anim = reduce
    ? { opacity: [1, 0.55, 1] }
    : { scale: [1, 1.08, 1], opacity: [1, 0.85, 1] };
  return (
    <span className="inline-flex items-center gap-2 align-middle">
      <motion.img
        src={iconAsset.url}
        alt=""
        width={size}
        height={size}
        style={{ borderRadius: size * 0.22 }}
        animate={anim}
        transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
      />
      {label && <span className="text-sm text-muted-foreground">{label}</span>}
    </span>
  );
}

export function FullScreenBrandLoader({ label }: { label?: string }) {
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-canvas/80 backdrop-blur-sm">
      <BrandLoader size={64} />
      {label && <p className="mt-4 text-sm text-muted-foreground">{label}</p>}
    </div>
  );
}
