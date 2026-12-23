import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const snapshotPath = path.join(root, "public", "data", "snapshot.json");
const districtPath = path.join(root, "public", "data", "district_snapshot.json");

const snapshot = JSON.parse(fs.readFileSync(snapshotPath, "utf8"));
assert.ok(snapshot.meta && typeof snapshot.meta === "object", "snapshot.meta missing");
assert.ok(snapshot.meta.version >= 3, `expected snapshot version >= 3, got ${snapshot.meta.version}`);
assert.equal(snapshot.meta.provisional, true, "snapshot.meta.provisional must be true");
assert.equal(snapshot.meta.illustrative, false, "snapshot.meta.illustrative must be false");
assert.ok(Array.isArray(snapshot.states) && snapshot.states.length > 0, "snapshot.states empty");

const seenRanks = new Set();
for (const s of snapshot.states) {
  assert.ok(typeof s.code === "string" && s.code.length > 0, `invalid state code for ${s.name}`);
  assert.ok(typeof s.name === "string" && s.name.length > 0, "state name missing");
  for (const field of [
    "composite",
    "spec_b_composite",
    "no_ac_composite",
    "exposure",
    "sensitivity",
    "adaptive_capacity",
  ]) {
    assert.ok(
      typeof s[field] === "number" && Number.isFinite(s[field]),
      `state ${s.name}: ${field} must be a finite number`,
    );
  }
  assert.ok(Number.isInteger(s.rank) && s.rank >= 1, `state ${s.name}: invalid rank`);
  seenRanks.add(s.rank);
  assert.ok(
    s.rank_lo_90 <= s.rank_median && s.rank_median <= s.rank_hi_90,
    `state ${s.name}: invalid 90% rank interval (${s.rank_lo_90}, ${s.rank_median}, ${s.rank_hi_90})`,
  );
  assert.ok(
    s.quartile_stability >= 0 && s.quartile_stability <= 1,
    `state ${s.name}: quartile_stability out of [0, 1]`,
  );
}
assert.equal(seenRanks.size, snapshot.states.length, "state ranks must be unique");

assert.ok(Array.isArray(snapshot.claims) && snapshot.claims.length > 0, "snapshot.claims empty");
const unverifiedGated = snapshot.claims.filter(
  (c) => (c.used_in === "brief" || c.used_in === "index") && c.status === "unverified",
);
assert.equal(
  unverifiedGated.length,
  0,
  `unverified brief/index claims found: ${unverifiedGated.map((c) => c.claim_id).join(", ")}`,
);

assert.ok(snapshot.grid_analysis && typeof snapshot.grid_analysis.status === "string");
if (snapshot.grid_analysis.status === "computed") {
  assert.ok(Array.isArray(snapshot.grid_analysis.models), "computed grid models missing");
  for (const model of snapshot.grid_analysis.models) {
    assert.ok(model && typeof model === "object", "grid model must be an object");
    for (const field of ["geo", "geo_level", "basis", "tau_c", "slope_mw_per_c", "intercept_mw", "r_squared", "n_days", "points"]) {
      assert.notEqual(model[field], null, `grid model ${model.geo ?? "<unknown>"}: ${field} must not be null`);
      assert.notEqual(model[field], undefined, `grid model ${model.geo ?? "<unknown>"}: ${field} is required`);
    }
    assert.equal(typeof model.geo, "string", "grid model geo must be a string");
    assert.ok(model.geo_level === "state" || model.geo_level === "region", `grid model ${model.geo}: invalid geo_level`);
    assert.ok(model.basis === "day_max" || model.basis === "night_evening_peak", `grid model ${model.geo}: invalid basis`);
    for (const field of ["tau_c", "slope_mw_per_c", "intercept_mw", "r_squared", "n_days"]) {
      assert.ok(Number.isFinite(model[field]), `grid model ${model.geo}: ${field} must be finite`);
    }
    assert.ok(Array.isArray(model.points), `grid model ${model.geo}: points must be an array`);
    assert.ok(model.points.length > 0, `grid model ${model.geo}: points must not be empty`);
    for (const point of model.points) {
      assert.ok(point && typeof point === "object", `grid model ${model.geo}: point must be an object`);
      assert.notEqual(point.temp_c, null, `grid model ${model.geo}: temp_c must not be null`);
      assert.notEqual(point.demand_mw, null, `grid model ${model.geo}: demand_mw must not be null`);
      assert.ok(Number.isFinite(point.temp_c), `grid model ${model.geo}: invalid temp_c`);
      assert.ok(Number.isFinite(point.demand_mw), `grid model ${model.geo}: invalid demand_mw`);
    }
  }
}
assert.ok(snapshot.mgnrega_seasonality && typeof snapshot.mgnrega_seasonality.status === "string");

const districtSnap = JSON.parse(fs.readFileSync(districtPath, "utf8"));
const districtEntries = Object.values(districtSnap.districts ?? {});
assert.ok(districtEntries.length >= 300, `expected >= 300 districts, got ${districtEntries.length}`);
for (const d of districtEntries) {
  assert.ok(Number.isFinite(d.exposure), `district ${d.district}: exposure must be finite`);
  assert.ok(Number.isFinite(d.sensitivity), `district ${d.district}: sensitivity must be finite`);
}

console.log(
  `snapshot contract checks PASSED (${snapshot.states.length} states, ${snapshot.claims.length} claims, ${districtEntries.length} districts)`,
);
