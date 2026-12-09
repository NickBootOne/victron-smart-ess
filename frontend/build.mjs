import { build } from "esbuild";

await build({
  entryPoints: ["src/card.ts"],
  bundle: true,
  minify: true,
  format: "esm",
  target: "es2021",
  legalComments: "eof",
  outfile: "../custom_components/victron_smart_ess/frontend/victron-smart-ess-card.js",
});
console.log("built victron-smart-ess-card.js");
