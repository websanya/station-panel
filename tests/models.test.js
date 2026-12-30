import test from "node:test";
import assert from "node:assert/strict";

import {
  MODEL_IDS,
  MODEL_CATALOG,
  MODELS_BY_ID,
  getModel,
  resolveSpeakerModel,
  isMidiHero,
} from "../src/models.js";

const BAD_TEXT = /[\u2014\u2013\u202f]|ё|Ё/;

function walkStrings(value, out = []) {
  if (typeof value === "string") out.push(value);
  else if (Array.isArray(value)) for (const item of value) walkStrings(item, out);
  else if (value && typeof value === "object") {
    for (const item of Object.values(value)) walkStrings(item, out);
  }
  return out;
}

test("catalog has 15 unique models", () => {
  assert.equal(MODEL_IDS.length, 15);
  assert.equal(new Set(MODEL_IDS).size, 15);
  assert.equal(MODEL_CATALOG.length, 15);
  assert.deepEqual(
    [...MODEL_IDS].sort(),
    MODEL_CATALOG.map((model) => model.id).sort(),
  );
  assert.ok(Object.isFrozen(MODEL_IDS));
  assert.ok(Object.isFrozen(MODEL_CATALOG));
  assert.ok(Object.isFrozen(MODELS_BY_ID));
  assert.throws(() => MODEL_IDS.push("extra"), TypeError);
});

test("every model has assets, names and caps", () => {
  for (const model of MODEL_CATALOG) {
    assert.ok(MODEL_IDS.includes(model.id), `unknown id: ${model.id}`);
    assert.equal(model.asset, `/assets/models/${model.id}.webp`);
    assert.ok(model.asset.startsWith("/assets/models/"));
    assert.ok(model.asset.endsWith(".webp"));
    assert.ok(model.name.ru.length > 0);
    assert.ok(model.name.en.length > 0);
    assert.ok(model.caps.ru.length > 0);
    assert.ok(model.caps.en.length > 0);
    assert.equal(typeof model.codename, "string");
    assert.equal(typeof model.soc, "string");
    assert.equal(typeof model.root, "string");
    assert.equal(typeof model.hasRing, "boolean");
    assert.equal(typeof model.hasClock, "boolean");
    assert.equal(MODELS_BY_ID[model.id], model);
    assert.ok(Object.isFrozen(model.name));
    assert.ok(Object.isFrozen(model.caps));
  }
});

test("catalog text has no em dash, ё or narrow nbsp", () => {
  const bad = walkStrings(MODEL_CATALOG).filter((text) => BAD_TEXT.test(text));
  assert.deepEqual(bad, []);
});

test("overrides win over codename and label", () => {
  const unit = { id: "bedroom", label: "Спальня · Лайт 2", snapshot: { model: "plum" } };
  assert.equal(resolveSpeakerModel(unit, { bedroom: "mini3pro" }), "mini3pro");
  assert.equal(resolveSpeakerModel(unit), "lite2");
  assert.equal(resolveSpeakerModel(unit, {}), "lite2");
  assert.equal(resolveSpeakerModel(unit, { Bedroom: "street" }), "street");
});

test("invalid overrides are ignored", () => {
  const unit = { id: "kitchen", label: "Кухня" };
  assert.equal(resolveSpeakerModel(unit, { kitchen: "nope" }), "midi");
  assert.equal(resolveSpeakerModel(unit, { kitchen: 42 }), "midi");
  assert.equal(resolveSpeakerModel(unit, { kitchen: null }), "midi");
  assert.equal(resolveSpeakerModel(unit, { living: "lite2" }), "midi");
  assert.equal(resolveSpeakerModel(unit, null), "midi");
  assert.equal(resolveSpeakerModel(unit, { kitchen: "lite2" }), "lite2");
  assert.equal(resolveSpeakerModel(undefined, { kitchen: "lite2" }), "midi");
});

test("snapshot codenames resolve", () => {
  const cases = [
    ["cucumber", "midi"],
    ["plum", "lite2"],
    ["micro", "lite"],
    ["blackthorn", "fiero"],
    ["yndx-0004", "mini"],
    ["station-mini2", "mini2"],
    ["bergamot", "mini3"],
    ["pickle", "mini3pro"],
    ["orion", "station3"],
    ["yandexstation_2", "max"],
    ["tulip-d1", "gen1"],
    ["mango", "street"],
  ];
  for (const [codename, expected] of cases) {
    const unit = { id: "room", snapshot: { model: codename } };
    assert.equal(resolveSpeakerModel(unit), expected, codename);
    assert.equal(resolveSpeakerModel({ id: "room", snapshot: { model: codename.toUpperCase() } }), expected);
  }
});

test("direct model ids in snapshot.model", () => {
  assert.equal(resolveSpeakerModel({ id: "x", snapshot: { model: "station3" } }), "station3");
  assert.equal(resolveSpeakerModel({ id: "x", snapshot: { model: "lite2" } }), "lite2");
  assert.equal(resolveSpeakerModel({ id: "x", snapshot: { model: "mystery-soc" } }), "midi");
  assert.equal(resolveSpeakerModel({ id: "x", snapshot: {} }), "midi");
  assert.equal(resolveSpeakerModel({ id: "x" }), "midi");
});

test("label fallbacks, most specific first", () => {
  const cases = [
    ["Спальня · Лайт 2", "lite2"],
    ["Mini 3 Pro", "mini3pro"],
    ["Гостиная · Мини 3 Про", "mini3pro"],
    ["Детская · Станция Мини 3", "mini3"],
    ["Mini 2", "mini2"],
    ["Терраса · Станция Мини", "mini"],
    ["Кухня · Лайт", "lite"],
    ["Гостиная · Fiero Hi", "fiero"],
    ["Прихожая · Станция 3", "station3"],
    ["Зал · Станция 2", "station2"],
    ["Кабинет · Макс", "max"],
    ["Балкон · Стрит", "street"],
    ["Гостиная · JBL Link Portable", "jbl_portable"],
    ["Гостиная · JBL Link Music", "jbl_music"],
    ["Прихожая · Станция (1 пок.)", "gen1"],
    ["Спальня · Станция Миди", "midi"],
    ["Кухня", "midi"],
  ];
  for (const [label, expected] of cases) {
    assert.equal(resolveSpeakerModel({ id: "room-1", label }), expected, label);
  }
});

test("getModel falls back to midi", () => {
  assert.equal(getModel("pickle").id, "mini3pro");
  assert.equal(getModel("lite2").name.ru, "Станция Лайт 2");
  assert.equal(getModel("nope").id, "midi");
  assert.equal(getModel("constructor").id, "midi");
  assert.equal(getModel(undefined).id, "midi");
  assert.equal(getModel().id, "midi");
  assert.equal(MODELS_BY_ID.midi.codename, "cucumber");
});

test("isMidiHero only for midi", () => {
  assert.equal(isMidiHero("midi"), true);
  assert.equal(isMidiHero("lite2"), false);
  assert.equal(isMidiHero("MIDI"), false);
  assert.equal(isMidiHero(undefined), false);
  assert.equal(isMidiHero(""), false);
});
