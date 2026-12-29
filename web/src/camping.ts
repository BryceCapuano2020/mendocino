import type { Row } from "./sheet.ts";

const MENDOCINO = "https://www.fs.usda.gov/r05/mendocino/recreation/dispersed-camping";
const ALERTS = "https://www.fs.usda.gov/r05/mendocino/alerts";
const BLM = "https://www.blm.gov/programs/recreation/recreation-activities/california";
export const CHECKED = "Dec 29, 2026";

export const LAND = [
  { id: "nfs", label: "Forest Service", color: "#7fa66f" },
  { id: "blm", label: "BLM", color: "#e3b84f" },
  { id: "tribal", label: "Tribal", color: "#c58a72" },
  { id: "state", label: "State", color: "#7f9fc4" },
  { id: "federal", label: "Dams and reservoirs", color: "#9a8bb5" },
  { id: "local", label: "County or city", color: "#b9b2a4" },
  { id: "private", label: "Private or unknown", color: "#fffaf0" },
  { id: "check", label: "Records disagree", color: "#e58f8f" },
];

export type Ground = { kind: string; name?: string; nearSite: boolean };

export const ownerOf = (ground: Ground) => ground.name ?? LAND.find((l) => l.id === ground.kind)?.label ?? "Unknown";

export function verdict({ kind, name, nearSite }: Ground): string {
  if (kind === "nfs" && name?.includes("Mendocino")) return nearSite ? "No dispersed camping here" : "Dispersed camping allowed, with limits";
  if (kind === "nfs") return "Ask this forest";
  if (kind === "blm") return "Usually allowed, unless posted closed";
  if (kind === "private") return "Owner's permission needed";
  if (kind === "tribal") return "Tribe's permission needed";
  if (kind === "check") return "Ask the ranger station first";
  return "Ask the agency first";
}

export function rules({ kind, name, nearSite }: Ground): { rows: Row[]; links: [string, string][] } {
  if (kind === "nfs" && name?.includes("Mendocino")) {
    return {
      rows: [
        [nearSite ? "Reason" : "Not allowed", "Within 1 mile of a campground, picnic area or trailhead"],
        ["Longest stay", "14 days in any 30, and 28 days in any 12 months"],
        ["Forest order", "08-25-16, through Oct 8, 2027"],
        ["Ranger office", "(530) 934-3316"],
        ["Rules checked", CHECKED],
      ],
      links: [["Mendocino National Forest, dispersed camping", MENDOCINO], ["Current closures and fire limits", ALERTS]],
    };
  }
  if (kind === "blm") {
    return {
      rows: [
        ["Longest stay", "14 days in any 28, then move more than 25 miles"],
        ["Campfire", "Free California campfire permit needed, stoves included"],
        ["Cow Mountain", "Camp at least 300 yards from water"],
        ["BLM Ukiah", "(707) 468-4000"],
        ["Rules checked", CHECKED],
      ],
      links: [["BLM California, dispersed camping", BLM]],
    };
  }
  return { rows: [], links: [] };
}

export const SEVERITY = [
  { label: "Unburned or low", color: "#9eb284" },
  { label: "Low", color: "#f2cd60" },
  { label: "Moderate", color: "#e27c2c" },
  { label: "High", color: "#801616" },
];

export type Burn = { year: number; names: string[]; acres: number[] };

export const burnTitle = (burn: Burn) => `${burn.year} ${burn.names.join(", ")}`.trim();
