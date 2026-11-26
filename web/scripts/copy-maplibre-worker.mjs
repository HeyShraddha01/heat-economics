import { copyFile } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const packageRoot = path.dirname(require.resolve("maplibre-gl/package.json"));

await copyFile(
  path.join(packageRoot, "dist", "maplibre-gl-worker.mjs"),
  path.join(root, "public", "maplibre-gl-worker.mjs"),
);
