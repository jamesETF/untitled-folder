// Sibling-campaign visit log (Dec 2026). Appends opaque visit records: no IP, no user-agent, no email.
// POST /api/sib  (sendBeacon from _includes/sib-ref.html)   GET /api/sib?since=<iso>  (header x-sib-key)
// Allowed tokens: SHA-256 hashes in ./sib-hashes.json (a hash list, not personal data).
// Remove this file, sib-hashes.json and _includes/sib-ref.html by Feb 20, 2027.
import type { Context, Config } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import hashList from "./sib-hashes.json";

const ALLOWED = new Set<string>(hashList as string[]);
const MAX_BODY = 2048;
const MAX_PER_TOKEN_PER_DAY = 300;
const TOKEN_RX = /^[a-z2-9]{8}$/;
const ID_RX = /^[a-z0-9]{8,32}$/;
const HUTK_RX = /^[a-f0-9]{32}$/;
const UC_RX = /^[A-Za-z0-9_-]{0,60}$/;
const PATH_RX = /^\/(?!\/)[A-Za-z0-9\-._~!$&'()*+,;=:@%\/]{0,298}$/;

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });

async function sha256Hex(s: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

function sameSite(req: Request): boolean {
  const o = req.headers.get("origin");
  if (!o) return true; // beacons from the same origin may omit it; the path check still applies
  try {
    const h = new URL(o).hostname;
    return h === "ethicalfrenchie.com" || h.endsWith(".ethicalfrenchie.com") || h.endsWith(".netlify.app") || h === "localhost";
  } catch {
    return false;
  }
}

export default async (req: Request, context: Context) => {
  // Production writes to store "sib"; previews and branch deploys write to "sib-preview" so tests never touch real data.
  const store = getStore(context.deploy?.context === "production" ? "sib" : "sib-preview");

  if (req.method === "GET") {
    const key = Netlify.env.get("SIB_EXPORT_KEY") || "";
    const given = req.headers.get("x-sib-key") || "";
    if (!key || !given || !safeEqual(key, given)) return json(401, { error: "unauthorized" });
    const since = new URL(req.url).searchParams.get("since") || "";
    const sinceMs = since ? Date.parse(since) : 0;
    if (since && isNaN(sinceMs)) return json(400, { error: "bad since" });
    const out: unknown[] = [];
    const { blobs } = await store.list({ prefix: "rec/" });
    const keys = blobs.map((b) => b.key).filter((k) => !sinceMs || Date.parse(k.slice(4, 28)) >= sinceMs).sort();
    for (const k of keys.slice(0, 5000)) {
      const rec = await store.get(k, { type: "json" });
      if (rec) out.push(rec);
    }
    return json(200, { count: out.length, records: out });
  }

  if (req.method !== "POST") return json(405, { error: "method" });
  if (!sameSite(req)) return json(403, { error: "origin" });

  const len = Number(req.headers.get("content-length") || "0");
  if (len > MAX_BODY) return json(413, { error: "too large" });
  const text = await req.text();
  if (text.length > MAX_BODY) return json(413, { error: "too large" });

  let b: any;
  try {
    b = JSON.parse(text);
  } catch {
    return json(400, { error: "json" });
  }
  if (!b || typeof b !== "object") return json(400, { error: "shape" });

  const token = String(b.r ?? "");
  if (!TOKEN_RX.test(token)) return json(400, { error: "token" });
  if (!ALLOWED.has(await sha256Hex(token))) return json(403, { error: "token" });

  const bid = String(b.b ?? "");
  const tid = String(b.t ?? "");
  const path = String(b.p ?? "");
  const ms = Number(b.ms);
  const uc = String(b.c ?? "");
  const hutk = String(b.u ?? "");
  if (!ID_RX.test(bid) || !ID_RX.test(tid)) return json(400, { error: "id" });
  if (!PATH_RX.test(path)) return json(400, { error: "path" });
  if (!Number.isFinite(ms) || ms < 0 || ms > 86400000) return json(400, { error: "ms" });
  if (!UC_RX.test(uc)) return json(400, { error: "utm" });
  if (hutk && !HUTK_RX.test(hutk)) return json(400, { error: "hutk" });
  const clientTs = Date.parse(String(b.ts ?? ""));

  const now = new Date();
  const iso = now.toISOString(); // 24 chars: YYYY-MM-DDTHH:mm:ss.sssZ
  const day = iso.slice(0, 10);

  // Per-token daily cap (a counter blob; a small race is acceptable at this volume).
  const ckey = `cnt/${day}/${token}`;
  const n = Number((await store.get(ckey)) || "0");
  if (n >= MAX_PER_TOKEN_PER_DAY) return json(429, { error: "cap" });
  await store.set(ckey, String(n + 1));

  const rec = {
    token,
    bid,
    tid,
    path,
    ms: Math.round(ms),
    ix: b.ix ? 1 : 0,
    hutk,
    utm_content: uc,
    client_ts: isNaN(clientTs) ? null : new Date(clientTs).toISOString(),
    server_ts: iso,
    headless: b.hl ? 1 : 0,
  };
  const rand = Math.random().toString(36).slice(2, 8);
  await store.setJSON(`rec/${iso}-${token}-${rand}`, rec);
  return new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
};

export const config: Config = {
  path: "/api/sib",
  rateLimit: {
    windowLimit: 60,
    windowSize: 60,
    aggregateBy: ["ip", "domain"],
  },
};
