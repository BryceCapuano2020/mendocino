export const LAND = [
  { id: "nfs", label: "Forest Service", color: "#7fa66f" },
  { id: "blm", label: "BLM", color: "#e3b84f" },
  { id: "nps", label: "Park Service", color: "#a9905f" },
  { id: "tribal", label: "Tribal", color: "#c58a72" },
  { id: "state", label: "State", color: "#7f9fc4" },
  { id: "federal", label: "Federal", color: "#9a8bb5" },
  { id: "local", label: "Local", color: "#b9b2a4" },
  { id: "trust", label: "Land trust", color: "#a9bf8a" },
  { id: "private", label: "Private", color: "#fffaf0" },
  { id: "check", label: "Unclear", color: "#e58f8f" },
];

export type Ground = { kind: string; name?: string; state?: string; nearSite: boolean };
export type Rule = {
  kind: string;
  name?: string;
  state?: string;
  dispersed: boolean;
  siteBuffer?: { miles: number };
  rows: [string, string][];
  checked: string;
  quotes: { text: string; source: string; url: string }[];
  links: [string, string][];
};

export const ownerOf = (ground: Ground) => ground.name ?? LAND.find((l) => l.id === ground.kind)?.label ?? "Unclear";

export const rulesFor = (ground: Ground, all: Rule[]) => {
  const fitting = all.filter((r) => r.kind === ground.kind && (r.name ?? ground.name) === ground.name && (r.state ?? ground.state) === ground.state && (r.name ?? r.state) !== undefined);
  return fitting.some((r) => r.dispersed) ? fitting : [];
};

export function verdict(ground: Ground, all: Rule[]): string {
  const fitting = rulesFor(ground, all);
  if (!fitting.length) return "";
  return ground.nearSite && fitting.some((r) => r.siteBuffer) ? "No camping" : "Camping allowed";
}

const checkedOn = (day: string) => new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });

export function details(ground: Ground, all: Rule[]): Pick<Rule, "rows" | "quotes" | "links"> {
  const fitting = rulesFor(ground, all);
  const oldest = fitting.map((r) => r.checked).sort()[0];
  return {
    rows: oldest ? [...fitting.flatMap((r) => r.rows), ["Checked", checkedOn(oldest)]] : [],
    quotes: fitting.flatMap((r) => r.quotes),
    links: fitting.flatMap((r) => r.links),
  };
}

export const SEVERITY = [
  { label: "Unburned/low", color: "#9eb284" },
  { label: "Low", color: "#f2cd60" },
  { label: "Moderate", color: "#e27c2c" },
  { label: "High", color: "#801616" },
];

export type Burn = { year: number; names: string[]; acres: number[] };

export const burnTitle = (burn: Burn) => `${burn.year} ${burn.names.join(", ")}`.trim();
