import { build } from "esbuild";
import { mkdir, writeFile } from "node:fs/promises";
const outdir = "static/maison/dist";
await mkdir(outdir, { recursive: true });
const result = await build({
  entryPoints: {
    guardian: "client/guardian.tsx",
    onboarding: "client/onboarding.tsx",
    home: "client/home.tsx",
    video: "client/video.tsx",
    reader: "client/reader.tsx",
    quiz: "client/quiz.tsx",
    player: "client/player.tsx",
    story: "client/story.tsx",
    downloads: "client/downloads.tsx",
    auth: "client/auth.tsx",
    support: "client/support.tsx",
    account: "client/account.tsx",
    shell: "client/shell.ts",
    commerce: "client/commerce.tsx",
    classroom: "client/classroom.ts",
    certificate: "client/certificate.ts",
  },
  outdir,
  bundle: true,
  splitting: true,
  format: "esm",
  target: ["es2022"],
  minify: true,
  entryNames: "[name]-[hash]",
  chunkNames: "shared-[hash]",
  metafile: true,
  define: { "process.env.NODE_ENV": '"production"' },
  legalComments: "linked",
});
const manifest = {};
for (const [file, details] of Object.entries(result.metafile.outputs))
  if (details.entryPoint) {
    const name = details.entryPoint
      .split("/")
      .pop()
      .replace(/\.tsx?$/, "");
    manifest[name] = file.replace(/^static\//, "");
  }
manifest.__assets = Object.keys(result.metafile.outputs)
  .filter((path) => path.endsWith(".js"))
  .map((path) => path.replace(/^static\//, ""));
await writeFile(
  outdir + "/manifest.json",
  JSON.stringify(manifest, null, 2) + "\n",
);
console.log(
  Object.entries(result.metafile.outputs)
    .map(([name, data]) => `${name}: ${data.bytes} bytes`)
    .join("\n"),
);
