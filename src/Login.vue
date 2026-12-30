<script setup>
import { ref } from "vue";
import { WlButton, WlInput } from "legato-ui";
import Header from "./Header.vue";
import { post } from "./api.js";
import { tr } from "./preferences-ui.js";

const password = ref("");
const error = ref("");
const busy = ref(false);

async function login() {
  if (busy.value || !password.value) return;
  busy.value = true;
  error.value = "";
  try {
    await post("/login", { password: password.value });
    location.replace("/");
  } catch (e) {
    error.value = e.message;
    busy.value = false;
    document.getElementById("password")?.focus();
  } finally {
    password.value = "";
  }
}
</script>

<template>
  <Header />

  <main class="gate">
    <div class="gate-grid">
      <section class="login-hero">
        <img
          class="shelf shelf-ceramic"
          src="/assets/hero-midi-ceramic.webp"
          width="520"
          height="200"
          alt=""
        >
        <img
          class="shelf shelf-dusk"
          src="/assets/hero-midi-dusk.webp"
          width="520"
          height="200"
          alt=""
        >
        <h1 class="hero-title">{{ tr("Управление станциями", "Station control") }}</h1>
        <p class="hero-sub">
          {{
            tr(
              "Сообщения, фоновый поиск, подсветка, часы и журналы для колонок на Linux.",
              "Messages, background search, ring lighting, clock display, and journals for Linux smart speakers.",
            )
          }}
        </p>
      </section>

      <form class="card login" id="login" @submit.prevent="login">
        <h2 class="login-title">{{ tr("Вход в панель", "Panel sign-in") }}</h2>

        <label class="login-label" for="password">{{ tr("Пароль", "Password") }}</label>
        <WlInput
          id="password"
          v-model="password"
          type="password"
          autocomplete="current-password"
          required
          maxlength="256"
          autofocus
          :invalid="!!error"
          aria-describedby="error"
        />

        <p v-if="error" id="error" class="login-error" role="alert">{{ error }}</p>

        <WlButton
          class="login-submit"
          type="submit"
          variant="primary"
          block
          :loading="busy"
          :disabled="busy || !password"
        >
          {{ tr("Войти", "Sign in") }}
        </WlButton>

        <p class="login-note">
          {{
            tr(
              "Пароль открывает доступ к подключенным колонкам.",
              "The password grants access to connected speakers.",
            )
          }}
        </p>
      </form>
    </div>
  </main>
</template>
