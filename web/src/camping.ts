export const LAND = [
  { id: "nfs", label: "Forest Service", color: "#7fa66f" },
  { id: "blm", label: "BLM", color: "#e3b84f" },
  { id: "tribal", label: "Tribal", color: "#c58a72" },
  { id: "state", label: "State", color: "#7f9fc4" },
  { id: "federal", label: "Federal", color: "#9a8bb5" },
  { id: "local", label: "Local", color: "#b9b2a4" },
  { id: "private", label: "Private", color: "#fffaf0" },
  { id: "check", label: "Unclear", color: "#e58f8f" },
];

export type Ground = { kind: string; name?: string; nearSite: boolean };
export type Rules = { rows: [string, string][]; quotes: { text: string; source: string; url: string }[]; links: [string, string][] };

const isMendocino = ({ kind, name }: Ground) => kind === "nfs" && !!name?.includes("Mendocino");

export const ownerOf = (ground: Ground) => ground.name ?? LAND.find((l) => l.id === ground.kind)?.label ?? "Unclear";

export function verdict(ground: Ground): string {
  if (isMendocino(ground)) return ground.nearSite ? "No camping" : "Camping allowed";
  if (ground.kind === "blm") return "Camping allowed";
  return "";
}

const BLM = "https://www.blm.gov/programs/recreation/recreation-activities/california";

export function rules(ground: Ground): Rules {
  if (isMendocino(ground)) {
    return {
      rows: [["Site buffer", "1 mile"], ["Stay", "14/30 days"], ["Yearly", "28 days"], ["Order", "08-25-16"], ["Expires", "Oct 8, 2027"], ["Phone", "(530) 934-3316"], ["Checked", "Dec 29, 2026"]],
      quotes: [],
      links: [["Dispersed Camping", "https://www.fs.usda.gov/r05/mendocino/recreation/dispersed-camping"], ["Alerts", "https://www.fs.usda.gov/r05/mendocino/alerts"]],
    };
  }
  if (ground.kind === "blm") {
    return {
      rows: [["Phone", "(707) 468-4000"], ["Checked", "Dec 29, 2026"]],
      quotes: [
        { text: "Dispersed camping is allowed on Public Lands in California for no more than a period of 14 days within any period of 28 consecutive days.", source: "BLM California", url: BLM },
        { text: "Most of the remainder of public lands in California are open to dispersed camping, as long as such use does not conflict with other authorized uses or occurs in areas posted \"closed to camping,\" or in some way adversely affects wildlife species or natural resources.", source: "BLM California", url: BLM },
        { text: "All campfires and gas stove fires on public lands in California require a California Camp Fire permit", source: "BLM California", url: BLM },
      ],
      links: [],
    };
  }
  return { rows: [], quotes: [], links: [] };
}

export const SEVERITY = [
  { label: "Unburned/low", color: "#9eb284" },
  { label: "Low", color: "#f2cd60" },
  { label: "Moderate", color: "#e27c2c" },
  { label: "High", color: "#801616" },
];

export type Burn = { year: number; names: string[]; acres: number[] };

export const burnTitle = (burn: Burn) => `${burn.year} ${burn.names.join(", ")}`.trim();
