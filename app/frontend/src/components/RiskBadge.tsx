import type { Clase } from "../types/api";

export const RISK_STYLES: Record<
  Clase,
  { bg: string; text: string; border: string; dot: string; fill: string; bar: string }
> = {
  Baja: {
    bg: "bg-emerald-50",
    text: "text-emerald-700",
    border: "border-emerald-200",
    dot: "bg-emerald-500",
    fill: "#16A34A",
    bar: "bg-emerald-500",
  },
  Media: {
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-200",
    dot: "bg-amber-500",
    fill: "#D97706",
    bar: "bg-amber-500",
  },
  Alta: {
    bg: "bg-red-50",
    text: "text-red-700",
    border: "border-red-200",
    dot: "bg-red-600",
    fill: "#DC2626",
    bar: "bg-red-600",
  },
};

interface Props {
  clase: Clase;
  size?: "sm" | "md" | "lg";
}

export function RiskBadge({ clase, size = "sm" }: Props) {
  const s = RISK_STYLES[clase];
  const sizeClass =
    size === "lg"
      ? "px-3.5 py-1.5 text-sm font-bold"
      : size === "md"
        ? "px-2.5 py-1 text-xs font-semibold"
        : "px-2 py-0.5 text-[11px] font-semibold";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border ${s.bg} ${s.text} ${s.border} ${sizeClass}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${s.dot}`} />
      {clase}
    </span>
  );
}