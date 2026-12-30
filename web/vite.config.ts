import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { generate } from "./site/generate.ts";

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url));

export default defineConfig(({ command, isPreview }) => {
  const drafts = command === "serve" || process.env.DRAFTS === "1";
  const site = isPreview ? null : generate(at(".."), at(".site"), drafts);
  return {
    base: "./",
    ...(site && { root: site.root, publicDir: site.publicDir }),
    server: { fs: { allow: [at(".")] } },
    worker: { format: "es" as const },
    build: { target: "es2023", chunkSizeWarningLimit: 1500, outDir: at("dist"), emptyOutDir: true, rolldownOptions: { input: site?.pages } },
  };
});
