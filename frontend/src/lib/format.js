export const FALLBACK_TIERS = [
  { id: "low", label: "Low", directory: "/Title/low", quota: 100, points: 1 },
  { id: "medium", label: "Medium", directory: "/Title/medim", quota: 60, points: 3 },
  { id: "high", label: "High", directory: "/Title/high", quota: 60, points: 5 },
  { id: "xhigh", label: "Xhigh", directory: "/Title/xigh", quota: 20, points: 10 },
  { id: "max", label: "Max", directory: "/Title/max", quota: 5, points: 50 },
  { id: "impossible", label: "Impossible", directory: "/Title/Impossible", quota: 1, points: 200 },
];

export function number(value) {
  return Number.isFinite(Number(value)) && value !== null && value !== undefined
    ? new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(Number(value))
    : "-";
}

export function date(value) {
  if (!value) return "-";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? String(value)
    : new Intl.DateTimeFormat("en-US", {
        month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit",
      }).format(parsed);
}

export function label(value) {
  if (value === null || value === undefined || value === "") return "Pending";
  return String(value).replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function verdictValue(verdict) {
  if (verdict === true) return "passed";
  if (verdict === false) return "failed";
  if (verdict && typeof verdict === "object") return verdict.verdict ?? verdict.status ?? "pending";
  return verdict || "pending";
}

export function verdictPassed(verdict) {
  return ["approve", "approved", "pass", "passed", "accepted"].includes(
    String(verdictValue(verdict)).toLowerCase(),
  );
}

export function tierGates(tier) {
  const normalized = String(tier).toLowerCase();
  return {
    agent: ["xhigh", "xigh", "max", "impossible"].includes(normalized),
    human: ["max", "impossible"].includes(normalized),
  };
}

export function safeUrl(value) {
  try {
    const parsed = new URL(value);
    return ["https:", "http:"].includes(parsed.protocol) ? parsed.href : null;
  } catch {
    return null;
  }
}

export function bytes(value) {
  if (value === null || value === undefined) return "-";
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}

export function asList(value, key) {
  return Array.isArray(value) ? value : Array.isArray(value?.[key]) ? value[key] : [];
}
