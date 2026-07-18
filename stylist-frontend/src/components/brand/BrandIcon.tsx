import iconAsset from "@/assets/stylist-icon.png.asset.json";

interface Props { size?: number; className?: string; alt?: string; }
export function BrandIcon({ size = 32, className, alt = "Atelier" }: Props) {
  return (
    <img
      src={iconAsset.url}
      alt={alt}
      width={size}
      height={size}
      className={className}
      style={{ borderRadius: size * 0.22 }}
    />
  );
}
