#!/usr/bin/env node
// Rebrand the BIHG Spectrum Compact set for a BIHG subsidiary tenant.
// Copies BIHG/Spectrum-Compact and BIHG/Spectrum-Compact-Preview to <TENANT>/..., swapping
// logo, pattern bar, palette, font and company names. Layout, texts and Ivanti fields stay identical.
// "BIHG support team" (Active - With BIHG) is kept on purpose: subsidiaries escalate to BIHG.
//
// Usage: node scripts/make-tenant.js SSCL|CPC   (re-running overwrites <TENANT>/Spectrum-Compact*)
//        then python -I scripts/outlook-dark.py SSCL|CPC to rebuild the tenant's dark-mode-safe images

const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const PAGES = "https://asemzaidan2003.github.io/Ivanti-ITSM-Emial-Templates/assets";
const BIHG_LOGO = /<img src="https:\/\/bihg\.sa\/wp-content\/uploads\/2024\/03\/logo22-1\.png" width="210" height="56" alt="[^"]*"/g;

// BIHG colour -> tenant colour. "bg" = the BIHG green used as a fill (button, bar); "#007A4C" = green as text.
const TENANTS = {
  SSCL: {
    logo: "sscl-logo.png", logoW: 163, en: "Saudi Services Company Limited", ar: "الشركة السعودية للخدمات المحدودة",
    url: "https://www.sscl.sa/", font: "'Readex Pro','Segoe UI',Tahoma,Arial,sans-serif",
    bg: "#071D49", shadow: "rgba(7,29,73,0.08)",
    map: {
      "#007A4C": "#00805F", "#E6F2ED": "#E3F6F1", "#CCE4DB": "#B8E8DC",           // status green (accent #00B388, darkened for AA text)
      "#1C283F": "#071D49", "#485264": "#3B4A6B", "#E8EAEE": "#E6E9F0", "#CED1D5": "#C8CEDB", // navy
      "#F6F3EE": "#F1F1EF", "#F9F8F6": "#F7F7F6",                                  // page + details box (cool grey)
      "#F7F1E7": "#FDF4E3", "#DED2BE": "#F0D9A8", "#6B4F20": "#7A4F00", "#9F7734": "#B7791F", // warning amber (no gold in SSCL)
    },
  },
  CPC: {
    logo: "cpc-logo.png", logoW: 120, en: "Construction Products Holding Company", ar: "شركة مواد الإعمار القابضة",
    url: "https://www.cpcholding.com/", font: "'Roboto','Frutiger LT Arabic','Segoe UI',Tahoma,Arial,sans-serif",
    bg: "#231F20", shadow: "rgba(35,31,32,0.08)",
    map: {
      "#007A4C": "#231F20", "#E6F2ED": "#EFEFEF", "#CCE4DB": "#D1D3D4",           // monochrome first
      "#1C283F": "#231F20", "#485264": "#58595B", "#E8EAEE": "#EDEDEE", "#CED1D5": "#D1D3D4",
      "#F6F3EE": "#F1F1F2", "#F9F8F6": "#F7F7F7",
      "#F7F1E7": "#F8F3E9", "#DED2BE": "#E6D6B5", "#6B4F20": "#6E5626", "#9F7734": "#A8884A", // CPC gold accent #C09F5E
    },
  },
};

function rebrand(h, t, slug) {
  h = h.replace(BIHG_LOGO, `<img src="${PAGES}/${t.logo}" width="${t.logoW}" height="56" alt="${t.en} | ${t.ar}"`)
    .replace(/max-width:210px; height:auto/g, `max-width:${t.logoW}px; height:auto`)
    .replace(/bihg-pattern\.png\); background-repeat:repeat; background-size:36px 24px/g,
      `${slug}-pattern.png); background-repeat:no-repeat; background-size:600px 30px`)
    .replace(/'IBM Plex Sans','Huwiya','Segoe UI',Tahoma,Arial,sans-serif/g, t.font)
    .replace(/rgba\(23,43,77,0\.08\)/g, t.shadow)
    .replace(/\/assets\/email\/bihg\//g, `/assets/email/${slug}/`)  // dark-mode images: rerun scripts/outlook-dark.py <TENANT> after this
    .replace(/https:\/\/www\.bihg\.sa\//g, t.url)
    .replace(/@bihg\.sa/g, "@" + new URL(t.url).hostname.replace(/^www\./, ""))  // preview sample addresses
    .replace(/Binladin International Holding Group/g, t.en)
    .replace(/مجموعة بن لادن العالمية القابضة/g, t.ar)
    .replace(/the BIHG IT Service Management system/g, `the ${slug.toUpperCase()} IT Service Management system`)
    .replace(/background-color:#007A4C/gi, `background-color:${t.bg}`);
  for (const [from, to] of Object.entries(t.map)) h = h.replace(new RegExp(from, "gi"), to);
  return h;
}

function copyTree(src, dst, fn) {
  fs.mkdirSync(dst, { recursive: true });
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (e.isDirectory()) copyTree(s, d, fn);
    else if (e.name.endsWith(".html")) fs.writeFileSync(d, fn(fs.readFileSync(s, "utf8")), "utf8");
  }
}

const name = (process.argv[2] || "").toUpperCase();
const t = TENANTS[name];
if (!t) { console.error(`usage: node scripts/make-tenant.js ${Object.keys(TENANTS).join("|")}`); process.exit(1); }
for (const set of ["Spectrum-Compact", "Spectrum-Compact-Preview"]) {
  copyTree(path.join(ROOT, "BIHG", set), path.join(ROOT, name, set), (h) => rebrand(h, t, name.toLowerCase()));
}
// guard: nothing of the BIHG brand may survive except the intended "BIHG support team"
const left = [];
const scan = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((e) => {
  const p = path.join(dir, e.name);
  if (e.isDirectory()) return scan(p);
  let h = fs.readFileSync(p, "utf8").replace(/BIHG support team/g, "");
  if (/with-bihg/.test(e.name)) h = h.replace(/BIHG/g, "");  // the escalate-to-BIHG emails name BIHG by design
  const hit = h.match(/bihg\.sa|Binladin|بن لادن|BIHG|IBM Plex|#007A4C|#1C283F|#F6F3EE/i);
  if (hit) left.push(`${path.relative(ROOT, p)}: ${hit[0]}`);
});
scan(path.join(ROOT, name));
if (left.length) { console.error("BIHG leftovers:\n" + left.join("\n")); process.exit(1); }
console.log(`${name}: Spectrum-Compact + Preview written, no BIHG leftovers`);
