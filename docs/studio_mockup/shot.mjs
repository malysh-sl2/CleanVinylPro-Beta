// Renders the window sketch to pictures with a headless Chromium.
//   npm install --prefix . puppeteer-core @sparticuz/chromium @fontsource-variable/inter
//   node shot.mjs . out
// Writes: sheet.png (index.html whole: the four steps at full size), step1.png .. step4.png (each step with its
// caption - a long sheet is shown tiny by a viewer that fits it into a window), w1.png .. w4.png (each window alone)
// and board.png (board.html: step 2 at full size, the others small - the picture that reads in one look).
import path from "node:path";
import fs from "node:fs";

// No browser is installed in the sandbox; the package @sparticuz/chromium carries one. It unpacks the libraries
// its Chromium needs only when it believes it runs in AWS Lambda (read when the package is loaded), and once
// /tmp/chromium exists it unpacks nothing more - a binary left by a run without the libraries is removed first.
process.env.AWS_EXECUTION_ENV ||= "AWS_Lambda_nodejs22.x";
if (fs.existsSync("/tmp/chromium") && !fs.existsSync("/tmp/al2023")) fs.rmSync("/tmp/chromium");
const chromium = (await import("@sparticuz/chromium")).default;
const puppeteer = (await import("puppeteer-core")).default;

const site = path.resolve(process.argv[2] || ".");
const out = path.resolve(process.argv[3] || "out");
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(path.join(site, "shots"), { recursive: true });
// the fonts of the page come from the npm package, not from the repository
fs.mkdirSync(path.join(site, "fonts"), { recursive: true });
for (const f of ["inter-cyrillic-wght-normal.woff2", "inter-latin-wght-normal.woff2"]) {
  fs.copyFileSync(path.join(path.dirname(new URL(import.meta.url).pathname), "node_modules/@fontsource-variable/inter/files", f),
    path.join(site, "fonts", f));
}
const browser = await puppeteer.launch({
  args: [...chromium.args, "--no-sandbox", "--disable-gpu", "--font-render-hinting=none", "--allow-file-access-from-files"],
  executablePath: await chromium.executablePath(),
  headless: "shell",
});

async function open(file, width) {
  const page = await browser.newPage();
  await page.setViewport({ width, height: 900, deviceScaleFactor: 2 });
  const problems = [];
  page.on("console", (m) => { if (m.type() === "error") problems.push("console: " + m.text()); });
  page.on("requestfailed", (r) => problems.push("not loaded: " + r.url()));
  await page.goto("file://" + path.join(site, file), { waitUntil: "networkidle0" });
  await page.evaluate(() => document.fonts.ready);
  const info = await page.evaluate(() => ({
    fonts: [...document.fonts].filter((f) => f.status === "loaded").length,
    size: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
    // a part of a window that holds more than fits in it
    overflow: [...document.querySelectorAll(".side, .foot, .steps, .tools, .view")].map((el) => ({
      win: (el.closest(".win") || {}).id || "", part: el.className.split(" ")[0],
      by: Math.max(el.scrollHeight - el.clientHeight, el.scrollWidth - el.clientWidth),
    })).filter((o) => o.by > 0),
    noPicture: [...document.images].filter((i) => !i.naturalWidth).map((i) => i.src),
  }));
  console.log(file, JSON.stringify(info), problems.length ? "PROBLEMS " + JSON.stringify(problems) : "");
  if (info.fonts < 2 || info.overflow.length || info.noPicture.length || problems.length) process.exitCode = 1;
  return page;
}

let page = await open("index.html", 1184);
await page.screenshot({ path: path.join(out, "sheet.png"), fullPage: true });
for (const id of ["w1", "w2", "w3", "w4"]) {
  await (await page.$("#" + id)).screenshot({ path: path.join(out, id + ".png") });
}
// each step with its caption above it: a picture that reads alone
const steps = await page.evaluate(() => [...document.querySelectorAll(".step-cap")].map((cap) => {
  const a = cap.getBoundingClientRect(), b = cap.nextElementSibling.getBoundingClientRect();
  return { id: cap.nextElementSibling.id, top: Math.round(a.top + scrollY), bottom: Math.round(b.bottom + scrollY), cap: Math.round(a.height) };
}));
// four steps, each caption directly above its window and on one line
if (steps.map((s) => s.id).join() !== "w1,w2,w3,w4" || steps.some((s) => s.cap > 44)) {
  console.log("PROBLEMS steps " + JSON.stringify(steps));
  process.exitCode = 1;
}
const width = await page.evaluate(() => document.documentElement.scrollWidth);
for (const [i, s] of steps.entries()) {
  await page.screenshot({ path: path.join(out, `step${i + 1}.png`), clip: { x: 0, y: s.top - 24, width, height: s.bottom - s.top + 52 } });
}
// what the board shows of the other steps: step 2 whole, of step 3 the photo field only
fs.copyFileSync(path.join(out, "w2.png"), path.join(site, "shots", "w2.png"));
await (await page.$("#w3 .view")).screenshot({ path: path.join(site, "shots", "w3_view.png") });
await page.close();
page = await open("board.html", 1612);
await page.screenshot({ path: path.join(out, "board.png"), fullPage: true });
await browser.close();
