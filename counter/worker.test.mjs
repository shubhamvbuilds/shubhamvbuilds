// Run: node --test counter/worker.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";

const source = readFileSync(new URL("./worker.js", import.meta.url), "utf8");
const { default: worker } = await import("data:text/javascript," + encodeURIComponent(source));

test("views count up from 787, likes count up from 187 once per visitor", async () => {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(new URL("./migrations/0001_init.sql", import.meta.url), "utf8"));
  const prepare = (sql, args = []) => ({
    bind: (...a) => prepare(sql, a),
    first: async () => db.prepare(sql).get(...args),
    run: async () => db.prepare(sql).run(...args),
  });
  const env = { DB: { prepare }, LIKE_SALT: "test" };
  const get = (path, headers = {}, method = "GET") =>
    worker.fetch(new Request("https://x.test" + path, { headers, method }), env);

  assert.match(await (await get("/views.svg")).text(), />000788</);
  assert.match(await (await get("/views.svg")).text(), />000789</);

  const like = await get("/like", { "CF-Connecting-IP": "1.1.1.1" });
  assert.equal(like.status, 302);
  assert.equal(like.headers.get("Location"), "https://github.com/shubhamvbuilds");
  await get("/like", { "CF-Connecting-IP": "1.1.1.1" });
  await get("/like", { "CF-Connecting-IP": "2.2.2.2" });
  await get("/like", { "CF-Connecting-IP": "3.3.3.3", "Sec-Purpose": "prefetch" });
  await get("/like", { "CF-Connecting-IP": "4.4.4.4" }, "HEAD");
  assert.match(await (await get("/like.svg")).text(), /aria-label="Like this profile. 189 likes"/);
});
