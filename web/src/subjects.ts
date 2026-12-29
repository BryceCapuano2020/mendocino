export const PAPER = "#f4ecd8";
export const INK = "#2b2620";

export const SUBJECTS = [
  { id: "native", label: "Native history", ink: "#6d2f63" },
  { id: "settlers", label: "Settlers", ink: "#4a3b2a" },
  { id: "forest-service", label: "Forest Service", ink: "#2a5c38" },
  { id: "industry", label: "Industry", ink: "#8a5b06" },
  { id: "fires-memorials", label: "Fires, memorials", ink: "#b12a1c" },
  { id: "nature", label: "Nature, camps", ink: "#17686b" },
  { id: "trip-reports", label: "Trip reports", ink: "#39498f" },
];

export const inkOf = (subject: string) => SUBJECTS.find((s) => s.id === subject)?.ink ?? INK;

export const kindLabel = (kind: string) =>
  ({ "trail-of-removal": "Forced removal", "ccc-camp": "CCC camp" })[kind] ?? (kind[0].toUpperCase() + kind.slice(1)).replaceAll("-", " ");
