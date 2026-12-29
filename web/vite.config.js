const release = Date.now().toString(36);

export default {
  base: "./",
  define: { __RELEASE__: JSON.stringify(release) },
  worker: { format: "es" },
  build: { target: "es2023", chunkSizeWarningLimit: 1500 },
};
