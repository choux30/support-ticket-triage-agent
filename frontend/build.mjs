import { build } from "esbuild";
import fs from "node:fs";
import { gzipSync } from "node:zlib";
const path = "dist";
fs.mkdirSync(path, { recursive: true });
const seed = fs.existsSync("seed.json")
  ? gzipSync(fs.readFileSync("seed.json")).toString("base64")
  : "";
const bundle = await build({
  entryPoints: ["src/index.tsx"],
  bundle: true,
  write: false,
  minify: true,
  define: { "process.env.NODE_ENV": '"production"' },
  target: "es2022",
  legalComments: "inline",
});
const font = fs
  .readFileSync(
    "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
  )
  .toString("base64");
const css = fs.readFileSync("src/styles.css", "utf8");
for (const [file, data] of [
  ["index.html", ""],
  ["Dispatch.html", seed],
]) {
  if (file != "index.html" && !data) continue;
  fs.writeFileSync(
    path + "/" + file,
    `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Dispatch · Support triage</title><style>@font-face{font-family:Inter;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-display:swap}${css}</style></head><body><div id="root"></div><script>window.seed="${data}";${bundle.outputFiles[0].text.replaceAll("</script", "<\\/script")}</script></body></html>`,
  );
}
