// Каталог из 15 прошиваемых колонок. Единый источник правды для panel-ui.
export const MODEL_IDS = Object.freeze([
  "midi",
  "lite2",
  "lite",
  "fiero",
  "mini",
  "mini2",
  "mini3",
  "mini3pro",
  "station2",
  "station3",
  "max",
  "gen1",
  "street",
  "jbl_music",
  "jbl_portable",
]);

const CATALOG = [
  {
    id: "midi",
    name: { ru: "Станция Миди", en: "Station Midi" },
    codename: "cucumber",
    soc: "Amlogic A5",
    root: "DNS",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Контур 4 грани + LED-часы", en: "Faceted ring + LED clock" },
    asset: "/assets/models/midi.webp",
  },
  {
    id: "lite2",
    name: { ru: "Станция Лайт 2", en: "Station Lite 2" },
    codename: "plum",
    soc: "Amlogic AXG",
    root: "Retail CA",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Кольцо 3 RGB + часы 36 зон", en: "3-zone RGB ring + 36-zone clock" },
    asset: "/assets/models/lite2.webp",
  },
  {
    id: "lite",
    name: { ru: "Станция Лайт", en: "Station Lite" },
    codename: "micro",
    soc: "Amlogic AXG",
    root: "DNS",
    hasRing: true,
    hasClock: false,
    caps: { ru: "Индикатор 3 RGB, без часов", en: "3 RGB indicators, no clock" },
    asset: "/assets/models/lite.webp",
  },
  {
    id: "fiero",
    name: { ru: "Fiero Hi", en: "Fiero Hi" },
    codename: "blackthorn",
    soc: "Amlogic AXG",
    root: "DNS (factory)",
    hasRing: true,
    hasClock: false,
    caps: { ru: "Индикатор 3 RGB, без часов", en: "3 RGB indicators, no clock" },
    asset: "/assets/models/fiero.webp",
  },
  {
    id: "mini",
    name: { ru: "Станция Мини", en: "Station Mini" },
    codename: "YNDX-0004",
    soc: "Amlogic AXG",
    root: "USB / DNS",
    hasRing: true,
    hasClock: false,
    caps: { ru: "Кольцо 6 RGB + ToF, без часов", en: "6-zone RGB ring + ToF, no clock" },
    asset: "/assets/models/mini.webp",
  },
  {
    id: "mini2",
    name: { ru: "Станция Мини 2", en: "Station Mini 2" },
    codename: "station-mini2",
    soc: "Amlogic AXG",
    root: "DNS",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Кольцо 6 RGB + LED-часы", en: "6-zone RGB ring + LED clock" },
    asset: "/assets/models/mini2.webp",
  },
  {
    id: "mini3",
    name: { ru: "Станция Мини 3", en: "Station Mini 3" },
    codename: "bergamot",
    soc: "Amlogic AXG",
    root: "Retail CA",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Кольцо 6 RGB + дисплей", en: "6-zone RGB ring + display" },
    asset: "/assets/models/mini3.webp",
  },
  {
    id: "mini3pro",
    name: { ru: "Станция Мини 3 Про", en: "Station Mini 3 Pro" },
    codename: "pickle",
    soc: "Amlogic A4",
    root: "DNS (factory-12)",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Ободок 16 RGB + Zigbee + часы", en: "16-zone RGB rim + Zigbee + clock" },
    asset: "/assets/models/mini3pro.webp",
  },
  {
    id: "station2",
    name: { ru: "Станция 2", en: "Station 2" },
    codename: "station-midi (DT)",
    soc: "Amlogic AXG",
    root: "DNS",
    hasRing: true,
    hasClock: false,
    caps: { ru: "Панель 88 LED, без часов", en: "88 LED panel, no clock" },
    asset: "/assets/models/station2.webp",
  },
  {
    id: "station3",
    name: { ru: "Станция 3", en: "Station 3" },
    codename: "orion",
    soc: "Amlogic A5",
    root: "DNS",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Кольцо 36 RGB + эмбиент + дисплей", en: "36-zone RGB ring + ambient + display" },
    asset: "/assets/models/station3.webp",
  },
  {
    id: "max",
    name: { ru: "Станция Макс", en: "Station Max" },
    codename: "yandexstation_2",
    soc: "S905X2, Android 9",
    root: "DNS + ADB Max",
    hasRing: true,
    hasClock: true,
    caps: { ru: "Колесо 24 RGB + матрица 25x11", en: "24-zone RGB wheel + 25x11 matrix" },
    asset: "/assets/models/max.webp",
  },
  {
    id: "gen1",
    name: { ru: "Станция (1 пок.)", en: "Station (Gen 1)" },
    codename: "tulip-d1",
    soc: "R18, Android 6",
    root: "AliceBridge",
    hasRing: true,
    hasClock: false,
    caps: { ru: "Колесо 24 RGB + HDMI, без экрана", en: "24-zone RGB wheel + HDMI, no display" },
    asset: "/assets/models/gen1.webp",
  },
  {
    id: "street",
    name: { ru: "Станция Стрит", en: "Station Street" },
    codename: "mango",
    soc: "A1, ARMv7",
    root: "DNS",
    hasRing: true,
    hasClock: false,
    caps: { ru: "3 RGBW + 4 LED заряда (IP67)", en: "3 RGBW + 4 charge LEDs (IP67)" },
    asset: "/assets/models/street.webp",
  },
  {
    id: "jbl_music",
    name: { ru: "JBL Link Music", en: "JBL Link Music" },
    codename: "mt8167",
    soc: "MT8516, Yocto",
    root: "ADB USB",
    hasRing: false,
    hasClock: false,
    caps: { ru: "4 фронтальных LED, ARMv7", en: "4 front LEDs, ARMv7" },
    asset: "/assets/models/jbl_music.webp",
  },
  {
    id: "jbl_portable",
    name: { ru: "JBL Link Portable", en: "JBL Link Portable" },
    codename: "mt8167",
    soc: "MT8516, Yocto",
    root: "ADB USB-C",
    hasRing: false,
    hasClock: false,
    caps: { ru: "Статус + док-зарядка, ARMv7", en: "Status + dock charging, ARMv7" },
    asset: "/assets/models/jbl_portable.webp",
  },
];

for (const entry of CATALOG) {
  Object.freeze(entry.name);
  Object.freeze(entry.caps);
  Object.freeze(entry);
}

export const MODEL_CATALOG = Object.freeze(CATALOG);

export const MODELS_BY_ID = Object.freeze(
  Object.assign(
    Object.create(null),
    Object.fromEntries(MODEL_CATALOG.map((entry) => [entry.id, entry])),
  ),
);

const CODENAME_TO_MODEL = Object.freeze(
  Object.assign(Object.create(null), {
    cucumber: "midi",
    plum: "lite2",
    micro: "lite",
    blackthorn: "fiero",
    "yndx-0004": "mini",
    "station-mini2": "mini2",
    bergamot: "mini3",
    pickle: "mini3pro",
    orion: "station3",
    yandexstation_2: "max",
    "tulip-d1": "gen1",
    mango: "street",
  }),
);

// Порядок важен: от самого частного к общему.
export const MODEL_KEYWORD_RULES = Object.freeze([
  { id: "mini3pro", keywords: Object.freeze(["mini3pro", "мини 3 про", "mini 3 pro", "мини3про"]) },
  { id: "mini3", keywords: Object.freeze(["mini3", "мини 3", "mini 3", "мини3"]) },
  { id: "mini2", keywords: Object.freeze(["mini2", "мини 2", "mini 2", "мини2"]) },
  { id: "mini", keywords: Object.freeze(["mini", "мини"]) },
  { id: "lite2", keywords: Object.freeze(["lite2", "лайт 2", "lite 2", "лайт2"]) },
  { id: "lite", keywords: Object.freeze(["lite", "лайт"]) },
  { id: "fiero", keywords: Object.freeze(["fiero"]) },
  { id: "station3", keywords: Object.freeze(["station3", "станция 3", "station 3", "orion"]) },
  { id: "station2", keywords: Object.freeze(["station2", "станция 2", "station 2"]) },
  { id: "max", keywords: Object.freeze(["max", "макс"]) },
  { id: "street", keywords: Object.freeze(["street", "стрит"]) },
  { id: "jbl_music", keywords: Object.freeze(["jbl_music", "jbl music", "link music"]) },
  { id: "jbl_portable", keywords: Object.freeze(["portable", "jbl"]) },
  { id: "gen1", keywords: Object.freeze(["gen1", "gen 1", "1 пок"]) },
  { id: "midi", keywords: Object.freeze(["midi", "миди", "cucumber"]) },
]);

function asModelId(value) {
  if (typeof value !== "string") return null;
  const key = value.trim().toLowerCase();
  return MODEL_IDS.includes(key) ? key : null;
}

function lookupOverride(overrides, key) {
  if (!overrides || typeof overrides !== "object" || !key) return undefined;
  const target = key.toLowerCase();
  for (const k of Object.keys(overrides)) {
    if (k.toLowerCase() === target) return overrides[k];
  }
  return undefined;
}

function codenameToModelId(raw) {
  if (typeof raw !== "string") return null;
  const key = raw.trim().toLowerCase();
  if (!key) return null;
  const direct = asModelId(key);
  if (direct) return direct;
  if (!Object.prototype.hasOwnProperty.call(CODENAME_TO_MODEL, key)) return null;
  return asModelId(CODENAME_TO_MODEL[key]);
}

function matchByKeyword(unit) {
  const blob = `${unit?.id || ""} ${unit?.label || ""}`.toLowerCase();
  if (!blob.trim()) return null;
  for (const rule of MODEL_KEYWORD_RULES) {
    for (const keyword of rule.keywords) {
      if (blob.includes(keyword)) return rule.id;
    }
  }
  return null;
}

export function getModel(id) {
  return MODELS_BY_ID[codenameToModelId(id) ?? "midi"];
}

export function resolveSpeakerModel(unit, overrides = {}) {
  const fromOverride = asModelId(lookupOverride(overrides, unit?.id));
  if (fromOverride) return fromOverride;

  const fromSnapshot = codenameToModelId(unit?.snapshot?.model);
  if (fromSnapshot) return fromSnapshot;

  const fromKeyword = matchByKeyword(unit);
  if (fromKeyword) return fromKeyword;

  return "midi";
}

export function isMidiHero(modelId) {
  return modelId === "midi";
}
