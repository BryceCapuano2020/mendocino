export const tileUrl = (file: string, base: string, release: string) => `pmtiles://${new URL(`tiles/${file}.pmtiles`, base).href}?v=${release}`;
