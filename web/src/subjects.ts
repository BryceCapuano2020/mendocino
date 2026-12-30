export const PAPER = "#f4ecd8";
export const INK = "#2b2620";

export type Subject = { id: string; label: string; ink: string };

let subjects: Subject[] = [];

export const setSubjects = (list: Subject[]) => { subjects = list; };
export const allSubjects = () => subjects;
export const inkOf = (subject: string) => subjects.find((s) => s.id === subject)?.ink ?? INK;
export const labelOf = (subject: string) => subjects.find((s) => s.id === subject)?.label ?? subject;

export const kindLabel = (kind: string) =>
  ({ "trail-of-removal": "Forced removal", "ccc-camp": "CCC camp" })[kind] ?? (kind[0].toUpperCase() + kind.slice(1)).replaceAll("-", " ");
