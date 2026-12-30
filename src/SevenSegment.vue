<script setup>
import { computed } from "vue";

const TONES = Object.freeze([
  "amber",
  "coral",
  "pink",
  "violet",
  "blue",
  "green",
  "warm",
  "aqua",
  "white",
]);

const SEGMENT_BARS = Object.freeze(["a", "b", "c", "d", "e", "f", "g"]);

const DIGIT_BARS = Object.freeze({
  "0": ["a", "b", "c", "d", "e", "f"],
  "1": ["b", "c"],
  "2": ["a", "b", "g", "e", "d"],
  "3": ["a", "b", "g", "c", "d"],
  "4": ["f", "g", "b", "c"],
  "5": ["a", "f", "g", "c", "d"],
  "6": ["a", "f", "g", "e", "d", "c"],
  "7": ["a", "b", "c"],
  "8": ["a", "b", "c", "d", "e", "f", "g"],
  "9": ["a", "b", "c", "d", "f", "g"],
  "-": ["g"],
});

const props = defineProps({
  value: { type: String, default: "21:40" },
  tone: { type: String, default: "amber" },
  dim: { type: Boolean, default: false },
});

const safeTone = computed(() => (TONES.includes(props.tone) ? props.tone : "amber"));

const chars = computed(() => String(props.value ?? "").split(""));

function kindOf(ch) {
  if (ch === ":") return "colon";
  if (ch === "°") return "deg";
  if (Object.prototype.hasOwnProperty.call(DIGIT_BARS, ch)) return "digit";
  return "space";
}

function isLit(ch, seg) {
  const list = DIGIT_BARS[ch];
  if (!Array.isArray(list)) return false;
  return list.includes(seg) === true;
}
</script>

<template>
  <div
    class="segdisp"
    :class="[`seg-tone-${safeTone}`, { 'seg-dim': dim }]"
    role="img"
    :aria-label="value"
  >
    <template v-for="(ch, index) in chars" :key="index">
      <span v-if="kindOf(ch) === 'colon'" class="segcol">
        <span class="segdot segdot-top"></span>
        <span class="segdot segdot-bot"></span>
      </span>

      <span v-else-if="kindOf(ch) === 'deg'" class="segdeg"></span>

      <span v-else-if="kindOf(ch) === 'digit'" class="segdig">
        <span
          v-for="seg in SEGMENT_BARS"
          :key="seg"
          class="segbar"
          :class="['seg-' + seg, { lit: isLit(ch, seg) }]"
        ></span>
      </span>

      <span v-else class="segspace"></span>
    </template>
  </div>
</template>
