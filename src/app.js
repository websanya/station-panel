import "./styles.css";
import "./themes/station-ceramic.css";
import "./themes/station-dusk.css";
import "./signals.css";
import "./preferences.css";
import "./insights.css";

import { createApp } from "vue";
import { WlConfig, wlLocaleEn, wlLocaleRu } from "legato-ui";
import Dashboard from "./Dashboard.vue";
import { initAppearance, lang } from "./preferences-ui.js";

initAppearance();

createApp(Dashboard)
  .use(WlConfig, { locale: lang.value === "en" ? wlLocaleEn : wlLocaleRu })
  .mount(document.getElementById("panel") ?? document.body);
