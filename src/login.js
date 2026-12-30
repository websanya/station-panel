import { createApp } from "vue";
import { WlConfig, wlLocaleEn, wlLocaleRu } from "legato-ui";
import Login from "./Login.vue";
import { initAppearance, lang } from "./preferences-ui.js";

// Никакого CSS: стили входа приходят из <link rel="stylesheet"> в login.html.
initAppearance();

createApp(Login)
  .use(WlConfig, { locale: lang.value === "en" ? wlLocaleEn : wlLocaleRu })
  .mount(document.getElementById("panel") ?? document.body);
