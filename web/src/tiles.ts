export const tileUrl = (path: string, page: string) => `pmtiles://${new URL(path, page).href}`;
