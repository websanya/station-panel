<script setup>
import { WlButton } from "legato-ui";
import { MODEL_CATALOG } from "./models.js";
import { lang, tr } from "./preferences-ui.js";

defineProps({
  activeModel: { type: String, default: "midi" },
  selectedStationLabel: { type: String, default: "" },
  canPreview: { type: Boolean, default: false },
});

const emit = defineEmits(["preview"]);

function onPreview(model) {
  if (!model || !model.id) return;
  emit("preview", model.id);
}

function previewLabel(name) {
  return tr(
    `Примерить модель «${name}»`,
    `Preview model ${name}`,
  );
}
</script>

<template>
  <section class="models-block">
    <div class="models-head">
      <h2 class="models-title">{{ tr("Поддерживаемые модели", "Supported models") }}</h2>
      <p v-if="selectedStationLabel" class="models-note">
        {{ selectedStationLabel }} · {{ tr("справочный каталог из 15 моделей", "reference catalog of 15 models") }}
      </p>
      <p v-else class="models-note">
        {{ tr("15 колонок с открытым root-доступом", "15 jailbreakable smart speakers") }}
      </p>
    </div>

    <ul class="models-grid">
      <li v-for="m in MODEL_CATALOG" :key="m.id" class="model-cell">
        <article class="card model-card" :class="{ active: m.id === activeModel }">
          <img
            class="model-thumb"
            :src="m.asset"
            :alt="m.name[lang]"
            width="120"
            height="120"
            loading="lazy"
          >

          <div class="model-body">
            <h3 class="model-name">{{ m.name[lang] }}</h3>

            <dl class="model-meta">
              <div class="model-meta-row">
                <dt>{{ tr("Код", "Codename") }}</dt>
                <dd><code>{{ m.codename }}</code></dd>
              </div>
              <div class="model-meta-row">
                <dt>{{ tr("Платформа", "SoC") }}</dt>
                <dd>{{ m.soc }}</dd>
              </div>
              <div class="model-meta-row">
                <dt>{{ tr("Метод root", "Root") }}</dt>
                <dd>{{ m.root }}</dd>
              </div>
            </dl>

            <p class="model-caps">{{ m.caps[lang] }}</p>

            <div class="model-badges">
              <span v-if="m.hasRing" class="badge badge-ring">
                {{ tr("RGB-кольцо", "RGB ring") }}
              </span>
              <span v-if="m.hasClock" class="badge badge-clock">
                {{ tr("LED-часы", "LED clock") }}
              </span>
            </div>

            <WlButton
              v-if="canPreview"
              class="model-preview"
              type="button"
              size="sm"
              variant="secondary"
              :aria-pressed="m.id === activeModel"
              :aria-label="previewLabel(m.name[lang])"
              @click="onPreview(m)"
            >
              {{ m.id === activeModel ? tr("Выбрана", "Selected") : tr("Примерить в панели", "Preview in panel") }}
            </WlButton>
          </div>
        </article>
      </li>
    </ul>
  </section>
</template>
