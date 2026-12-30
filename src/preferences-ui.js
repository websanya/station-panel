// Реактивный стор appearance: тема (system/light/dark) и язык (ru/en).
// Только vue, без TypeScript. В DOM пишем dataset, meta и lang, без inline style.
import { computed, ref } from "vue";

export const THEME_KEY = "station-theme";
export const LANG_KEY = "station-lang";

export const THEME_MODES = Object.freeze(["system", "light", "dark"]);
export const LANG_VALUES = Object.freeze(["ru", "en"]);

// Старые значения из localStorage -> новые режимы.
export const LEGACY_THEME_MIGRATION = Object.freeze({
  legato: "light",
  "legato-dark": "dark",
  "station-ceramic": "light",
  "station-dusk": "dark",
});

export const RESOLVED_THEME_BY_SCHEME = Object.freeze({
  light: "station-ceramic",
  dark: "station-dusk",
});

const DEFAULT_MODE = "system";
const DEFAULT_LANG = "ru";

const hasDom = () => typeof window !== "undefined" && typeof document !== "undefined";

function readStored(key) {
  try {
    if (!hasDom()) return null;
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStored(key, value) {
  try {
    if (!hasDom()) return;
    window.localStorage.setItem(key, value);
  } catch {
    // Приватный режим или забитое хранилище: приложению не мешаем.
  }
}

export function normalizeThemeMode(raw) {
  const value = typeof raw === "string" ? raw.trim().toLowerCase() : "";
  if (!value) return DEFAULT_MODE;
  if (THEME_MODES.includes(value)) return value;
  if (Object.prototype.hasOwnProperty.call(LEGACY_THEME_MIGRATION, value)) {
    return LEGACY_THEME_MIGRATION[value];
  }
  return DEFAULT_MODE;
}

export function normalizeLang(raw) {
  const value = typeof raw === "string" ? raw.trim().toLowerCase() : "";
  return value === "en" ? "en" : DEFAULT_LANG;
}

export function systemPrefersDark() {
  try {
    if (!hasDom() || typeof window.matchMedia !== "function") return false;
    return window.matchMedia("(prefers-color-scheme: dark)").matches === true;
  } catch {
    return false;
  }
}

const systemDark = ref(false);

export const themeMode = ref(DEFAULT_MODE);
export const lang = ref(DEFAULT_LANG);

export const isDark = computed(() =>
  themeMode.value === "system" ? systemDark.value : themeMode.value === "dark",
);

export const resolvedTheme = computed(() =>
  isDark.value ? RESOLVED_THEME_BY_SCHEME.dark : RESOLVED_THEME_BY_SCHEME.light,
);

// Первый проход при импорте: подтягиваем сохраненное и системную схему.
themeMode.value = normalizeThemeMode(readStored(THEME_KEY));
lang.value = normalizeLang(readStored(LANG_KEY));
systemDark.value = systemPrefersDark();

function writeColorSchemeMeta(content) {
  if (!hasDom()) return;
  let meta = document.querySelector('meta[name="color-scheme"]');
  if (!meta) {
    meta = document.createElement("meta");
    meta.setAttribute("name", "color-scheme");
    (document.head ?? document.documentElement).appendChild(meta);
  }
  meta.setAttribute("content", content);
}

export function applyAppearance() {
  if (!hasDom()) return;
  const root = document.documentElement;
  root.dataset.wlTheme = resolvedTheme.value;
  root.lang = lang.value;
  const scheme = themeMode.value === "system" ? "light dark" : (isDark.value ? "dark" : "light");
  writeColorSchemeMeta(scheme);
}

export function setThemeMode(next) {
  const mode = normalizeThemeMode(next);
  // Режим system хранится как есть: смена системной схемы никогда не стирает значение.
  themeMode.value = mode;
  writeStored(THEME_KEY, mode);
  applyAppearance();
  return mode;
}

export function setLang(next) {
  const value = normalizeLang(next);
  lang.value = value;
  writeStored(LANG_KEY, value);
  applyAppearance();
  return value;
}

export function tr(ru, en) {
  return lang.value === "en" ? en : ru;
}

function onSystemSchemeChange(event) {
  systemDark.value = event?.matches === true;
  // Сохраненный режим не трогаем: system обязан остаться system.
  applyAppearance();
}

function onStorageEvent(event) {
  if (!event || typeof event.key !== "string") return;
  if (event.key === THEME_KEY) {
    themeMode.value = normalizeThemeMode(event.newValue);
  } else if (event.key === LANG_KEY) {
    lang.value = normalizeLang(event.newValue);
  } else {
    return;
  }
  applyAppearance();
}

let bound = false;
let dispose = null;

function bindSchemeQuery() {
  try {
    if (!hasDom() || typeof window.matchMedia !== "function") return null;
    return window.matchMedia("(prefers-color-scheme: dark)");
  } catch {
    return null;
  }
}

export function initAppearance() {
  themeMode.value = normalizeThemeMode(readStored(THEME_KEY));
  lang.value = normalizeLang(readStored(LANG_KEY));
  systemDark.value = systemPrefersDark();
  applyAppearance();

  if (dispose) return dispose;
  if (!hasDom()) return () => {};
  bound = true;

  window.addEventListener("storage", onStorageEvent);
  const query = bindSchemeQuery();
  if (query) {
    if (typeof query.addEventListener === "function") {
      query.addEventListener("change", onSystemSchemeChange);
    } else if (typeof query.addListener === "function") {
      query.addListener(onSystemSchemeChange);
    }
  }

  dispose = () => {
    if (!bound) return;
    bound = false;
    window.removeEventListener("storage", onStorageEvent);
    if (query) {
      if (typeof query.removeEventListener === "function") {
        query.removeEventListener("change", onSystemSchemeChange);
      } else if (typeof query.removeListener === "function") {
        query.removeListener(onSystemSchemeChange);
      }
    }
  };
  return dispose;
}

export function disposeAppearance() {
  if (dispose) dispose();
  dispose = null;
}

export default {
  THEME_KEY,
  LANG_KEY,
  THEME_MODES,
  LANG_VALUES,
  LEGACY_THEME_MIGRATION,
  RESOLVED_THEME_BY_SCHEME,
  themeMode,
  lang,
  resolvedTheme,
  isDark,
  setThemeMode,
  setLang,
  tr,
  applyAppearance,
  initAppearance,
  disposeAppearance,
  normalizeThemeMode,
  normalizeLang,
};
