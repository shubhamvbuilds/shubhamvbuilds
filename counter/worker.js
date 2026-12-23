const PROFILE = "https://github.com/shubhamvbuilds";
const LIKES_START = 187;

// Palette and type match scripts/render.py.
const W = 420, H = 92;
const INK = "#e6f0ff", AMBER = "#ffc857";
const MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace";

function card(label, body) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${label}">
<style>text{font-family:${MONO};fill:${INK}}.dim{fill:#9fbde0}.amber{fill:${AMBER}}
.beat{animation:beat 1.8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes beat{0%,40%,100%{transform:none}20%{transform:scale(1.18)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>
<defs><pattern id="g" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#ffffff12"/></pattern>
<pattern id="G" width="50" height="50" patternUnits="userSpaceOnUse"><rect width="50" height="50" fill="url(#g)"/><path d="M50 0H0V50" fill="none" stroke="#ffffff24"/></pattern>
<radialGradient id="v" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="#0f4c8a"/><stop offset="1" stop-color="#0b3d70"/></radialGradient></defs>
<rect width="${W}" height="${H}" rx="10" fill="url(#v)"/><rect width="${W}" height="${H}" rx="10" fill="url(#G)"/>
<rect x="8" y="8" width="${W - 16}" height="${H - 16}" rx="4" fill="none" stroke="${INK}" stroke-opacity=".55"/>
${body}</svg>`;
  return new Response(svg, {
    headers: {
      "Content-Type": "image/svg+xml; charset=utf-8",
      // GitHub's image proxy caches unless told not to.
      "Cache-Control": "no-cache, no-store, max-age=0, must-revalidate",
    },
  });
}

const viewsCard = (n) => card(`${n} profile views`, `
<text x="24" y="34" font-size="10" class="dim" letter-spacing="2">PROFILE VIEWS</text>
<text x="24" y="68" font-size="26" font-weight="700" letter-spacing="3">${String(n).padStart(6, "0")}</text>`);

const likeCard = (n) => card(`Like this profile. ${n} likes`, `
<text x="24" y="34" font-size="10" class="dim" letter-spacing="2">LIKE THIS PROFILE</text>
<text x="24" y="68" font-size="26" font-weight="700">${n}</text>
<rect x="278" y="26" width="118" height="40" rx="6" fill="${AMBER}" fill-opacity=".12" stroke="${AMBER}"/>
<path class="beat" d="M306 54l-8-8a5 5 0 0 1 8-6a5 5 0 0 1 8 6z" fill="${AMBER}"/>
<text x="326" y="51" font-size="14" font-weight="700" class="amber" letter-spacing="2">LIKE</text>`);

// Only a salted hash is stored, never the IP address.
async function visitorId(request, salt) {
  if (!salt) throw new Error("LIKE_SALT secret is not set");
  const ip = request.headers.get("CF-Connecting-IP") ?? "unknown";
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(salt + ip));
  return [...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export default {
  async fetch(request, env) {
    if (request.method !== "GET") return new Response("Method not allowed", { status: 405 });
    const { pathname } = new URL(request.url);

    if (pathname === "/views.svg") {
      const row = await env.DB.prepare("UPDATE views SET n = n + 1 WHERE id = 1 RETURNING n").first();
      return viewsCard(row.n);
    }
    if (pathname === "/like.svg") {
      const row = await env.DB.prepare("SELECT COUNT(*) AS n FROM likes").first();
      return likeCard(LIKES_START + row.n);
    }
    if (pathname === "/like") {
      // Browsers may prefetch links; only a real click counts.
      if (!request.headers.get("Sec-Purpose")?.includes("prefetch")) {
        // shortcut: one like per IP, so people sharing a network share a like; use GitHub sign-in if that matters
        await env.DB.prepare("INSERT OR IGNORE INTO likes (visitor) VALUES (?)")
          .bind(await visitorId(request, env.LIKE_SALT)).run();
      }
      return new Response(null, { status: 302, headers: { Location: PROFILE, "Cache-Control": "no-store" } });
    }
    return new Response("Not found", { status: 404 });
  },
};
