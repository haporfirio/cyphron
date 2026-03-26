import type { AlertSeverity } from "@/types";

interface SeverityBadgeProps {
  severity: AlertSeverity;
  size?: "sm" | "lg";
}

const styleMap: Record<AlertSeverity, { bg: string; text: string; border: string }> = {
  critical: {
    bg: "rgba(220, 38, 38, 0.16)",
    text: "#fca5a5",
    border: "rgba(220, 38, 38, 0.32)",
  },
  high: {
    bg: "rgba(220, 38, 38, 0.16)",
    text: "#fca5a5",
    border: "rgba(220, 38, 38, 0.32)",
  },
  info: {
    bg: "rgba(29, 200, 122, 0.10)",
    text: "#1dc87a",
    border: "rgba(29, 200, 122, 0.25)",
  },
};

const labelMap: Record<AlertSeverity, string> = {
  critical: "Crítico",
  high: "Alto",
  info: "Info",
};

export function SeverityBadge({ severity, size = "sm" }: SeverityBadgeProps) {
  const s = styleMap[severity] ?? styleMap.info;
  const sizeStyle = size === "lg"
    ? { height: "28px", padding: "0 12px", fontSize: "13px" }
    : { height: "20px", padding: "0 8px", fontSize: "11px" };

  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        borderRadius: "5px",
        fontWeight: 600,
        fontFamily: "'Fira Sans', sans-serif",
        letterSpacing: "0.03em",
        backgroundColor: s.bg,
        color: s.text,
        border: `1px solid ${s.border}`,
        ...sizeStyle,
      }}
    >
      {labelMap[severity]}
    </span>
  );
}
