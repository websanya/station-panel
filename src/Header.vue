<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { WlButton, useWlConfig, wlLocaleEn, wlLocaleRu } from "legato-ui";
import {
  initAppearance,
  lang,
  setLang,
  setThemeMode,
  themeMode,
  tr,
} from "./preferences-ui.js";

const { setLocale } = useWlConfig();
watch(lang, (value) => {
  setLocale(value === "en" ? wlLocaleEn : wlLocaleRu);
});

const APPEARANCE_OPTIONS = Object.freeze([
  Object.freeze({
    mode: "light",
    ru: "Светлая",
    en: "Light",
    ariaRu: "Светлая тема",
    ariaEn: "Light theme",
  }),
  Object.freeze({
    mode: "dark",
    ru: "Темная",
    en: "Dark",
    ariaRu: "Темная тема",
    ariaEn: "Dark theme",
  }),
  Object.freeze({
    mode: "system",
    ru: "Системная",
    en: "System",
    ariaRu: "Системная тема",
    ariaEn: "System theme",
  }),
]);

const LANG_OPTIONS = Object.freeze([
  Object.freeze({
    value: "ru",
    short: "RU",
    ariaRu: "Русский интерфейс",
    ariaEn: "Russian interface",
  }),
  Object.freeze({
    value: "en",
    short: "EN",
    ariaRu: "Английский интерфейс",
    ariaEn: "English interface",
  }),
]);

const PANEL_ID = "settings-pop";

const menuOpen = ref(false);
const anchorEl = ref(null);
const popEl = ref(null);

const settingsLabel = computed(() => tr("Настройки панели", "Panel settings"));
const appearanceLabel = computed(() => tr("Оформление", "Appearance"));
const langGroupLabel = computed(() => tr("Язык интерфейса", "Interface language"));

// Синхронный первый проход: тема и язык применяются до первой отрисовки.
initAppearance();

function toggleMenu() {
  menuOpen.value = !menuOpen.value;
}

function closeMenu() {
  menuOpen.value = false;
}

function openMenu() {
  menuOpen.value = true;
}

function focusTrigger() {
  const node = anchorEl.value ? anchorEl.value.querySelector("button") : null;
  if (node && typeof node.focus === "function") node.focus();
}

function isInside(target, el) {
  if (!el || !target) return false;
  if (typeof el.contains === "function") return el.contains(target) === true;
  return target === el;
}

function onPointerDown(event) {
  if (!menuOpen.value) return;
  if (isInside(event.target, anchorEl.value)) return;
  if (isInside(event.target, popEl.value)) return;
  menuOpen.value = false;
}

function onKeyDown(event) {
  if (!menuOpen.value) return;
  if (event.key !== "Escape") return;
  menuOpen.value = false;
  focusTrigger();
}

function pickTheme(mode) {
  setThemeMode(mode);
}

function pickLang(value) {
  const next = setLang(value);
  setLocale(next === "en" ? wlLocaleEn : wlLocaleRu);
}

onMounted(() => {
  document.addEventListener("pointerdown", onPointerDown, true);
  document.addEventListener("keydown", onKeyDown, true);
});

onUnmounted(() => {
  document.removeEventListener("pointerdown", onPointerDown, true);
  document.removeEventListener("keydown", onKeyDown, true);
  menuOpen.value = false;
});

defineExpose({ openMenu, closeMenu, toggleMenu });
</script>

<template>
  <header class="top">
    <div class="wrap top-wrap">
      <div class="bar">
        <a class="brand" href="/">
          <img class="mark" src="/assets/station-mark.webp" width="32" height="32" alt="">
          <span class="brand-name">{{ tr("Станции", "Station") }}</span>
        </a>

        <div class="head-center">
          <slot name="nav" />
        </div>

        <div class="head-tools">
          <slot name="before" />

          <span ref="anchorEl" class="settings-anchor">
            <WlButton
              type="button"
              variant="ghost"
              size="sm"
              class="settings-trigger"
              aria-haspopup="menu"
              :aria-expanded="menuOpen"
              :aria-controls="PANEL_ID"
              :aria-label="settingsLabel"
              :title="settingsLabel"
              @click="toggleMenu"
            >
              <span class="ico ico-gear" aria-hidden="true"></span>
            </WlButton>
          </span>

          <div
            v-if="menuOpen"
            :id="PANEL_ID"
            ref="popEl"
            class="pop settings-pop"
            role="group"
            :aria-label="settingsLabel"
          >
            <div class="settings-panel">
              <p class="pop-label" id="station-appearance-label">{{ appearanceLabel }}</p>
              <div class="seg" role="group" aria-labelledby="station-appearance-label">
                <button
                  v-for="opt in APPEARANCE_OPTIONS"
                  :key="opt.mode"
                  type="button"
                  class="seg-btn"
                  :class="{ 'seg-btn-on': themeMode === opt.mode }"
                  :aria-pressed="themeMode === opt.mode"
                  :aria-label="tr(opt.ariaRu, opt.ariaEn)"
                  :title="tr(opt.ariaRu, opt.ariaEn)"
                  @click="pickTheme(opt.mode)"
                >{{ tr(opt.ru, opt.en) }}</button>
              </div>

              <p class="pop-label" id="station-lang-label">{{ langGroupLabel }}</p>
              <div class="seg" role="group" aria-labelledby="station-lang-label">
                <button
                  v-for="opt in LANG_OPTIONS"
                  :key="opt.value"
                  type="button"
                  class="seg-btn seg-btn-lang"
                  :class="{ 'seg-btn-on': lang === opt.value }"
                  :aria-pressed="lang === opt.value"
                  :aria-label="tr(opt.ariaRu, opt.ariaEn)"
                  :title="tr(opt.ariaRu, opt.ariaEn)"
                  @click="pickLang(opt.value)"
                >{{ opt.short }}</button>
              </div>

              <slot name="menu-footer" />
            </div>
          </div>

          <slot />
        </div>
      </div>
    </div>
  </header>
</template>
