#!/usr/bin/env python3
"""Deterministic static site, SEO, and GEO generator for station-panel."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
CHANGELOG = ROOT / "CHANGELOG.md"

REPO: str = "station-panel"
VERSION: str = "0.9.1"
PUBLISHED_DATE: str = "2026-12-30"
RELEASE_DATE: str = "2026-12-30"
ORIGIN: str = "https://websanya.github.io"
BASE_URL: str = f"{ORIGIN}/{REPO}/"
RU_URL: str = f"{ORIGIN}/{REPO}/ru/"
GH_URL: str = f"https://github.com/websanya/{REPO}"
RELATED_EN: str = f"{ORIGIN}/station-suite/"
RELATED_RU: str = f"{ORIGIN}/station-suite/ru/"
RELATED_NAME: str = "station-suite"

PERSON_ID: str = "https://websanya.ru/#/schema/person/d2396e7429f1981ab0b746873ae3a117"
PERSON_SAME_AS: list[str] = [
    "https://github.com/websanya",
    "https://t.me/websanya",
    "https://habr.com/ru/users/websanya/",
    "https://contacts.usetech.ru/websanya/",
]

CSP: str = (
    "default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'none';"
)

DARK_BG: str = "#131519"


class ModelEntry(TypedDict):
    id: str
    en: str
    ru: str
    codename: str
    soc: str
    root: str
    caps_en: str
    caps_ru: str


class LangContent(TypedDict):
    lang: str
    locale: str
    alt_locale: str
    url: str
    alt_url: str
    md_url: str
    og_image: str
    og_alt: str
    hero_alt: str
    title: str
    description: str
    eyebrow: str
    h1: str
    lead: str
    cta_gh: str
    cta_install: str
    disclaimer: str
    nav_home: str
    nav_ru: str
    nav_en: str
    theme_dark: str
    theme_light: str
    copy: str
    copied: str
    sec_features: str
    feature_cards: list[tuple[str, str]]
    sec_models: str
    models_caption: str
    model_headers: list[str]
    sec_install: str
    install_cmd: str
    sec_faq: str
    faqs: list[tuple[str, str]]
    sec_contributors: str
    contributor_name: str
    footer_author: str
    footer_related_label: str
    footer_license: str
    feature_list: list[str]
    breadcrumb_home: str
    sec_source: str


MODELS: list[ModelEntry] = [
    {
        "id": "midi",
        "en": "Station Midi",
        "ru": "Станция Миди",
        "codename": "cucumber",
        "soc": "Amlogic A5",
        "root": "DNS",
        "caps_en": "Faceted ring + LED clock",
        "caps_ru": "Контур 4 грани + LED-часы",
    },
    {
        "id": "lite2",
        "en": "Station Lite 2",
        "ru": "Станция Лайт 2",
        "codename": "plum",
        "soc": "Amlogic AXG",
        "root": "Retail CA",
        "caps_en": "3-zone RGB ring + 36-zone clock",
        "caps_ru": "Кольцо 3 RGB + часы 36 зон",
    },
    {
        "id": "lite",
        "en": "Station Lite",
        "ru": "Станция Лайт",
        "codename": "micro",
        "soc": "Amlogic AXG",
        "root": "DNS",
        "caps_en": "3 RGB indicators, no clock",
        "caps_ru": "Индикатор 3 RGB, без часов",
    },
    {
        "id": "fiero",
        "en": "Fiero Hi",
        "ru": "Fiero Hi",
        "codename": "blackthorn",
        "soc": "Amlogic AXG",
        "root": "DNS (factory)",
        "caps_en": "3 RGB indicators, no clock",
        "caps_ru": "Индикатор 3 RGB, без часов",
    },
    {
        "id": "mini",
        "en": "Station Mini",
        "ru": "Станция Мини",
        "codename": "YNDX-0004",
        "soc": "Amlogic AXG",
        "root": "USB / DNS",
        "caps_en": "6-zone RGB ring + ToF, no clock",
        "caps_ru": "Кольцо 6 RGB + ToF, без часов",
    },
    {
        "id": "mini2",
        "en": "Station Mini 2",
        "ru": "Станция Мини 2",
        "codename": "station-mini2",
        "soc": "Amlogic AXG",
        "root": "DNS",
        "caps_en": "6-zone RGB ring + LED clock",
        "caps_ru": "Кольцо 6 RGB + LED-часы",
    },
    {
        "id": "mini3",
        "en": "Station Mini 3",
        "ru": "Станция Мини 3",
        "codename": "bergamot",
        "soc": "Amlogic AXG",
        "root": "Retail CA",
        "caps_en": "6-zone RGB ring + display",
        "caps_ru": "Кольцо 6 RGB + дисплей",
    },
    {
        "id": "mini3pro",
        "en": "Station Mini 3 Pro",
        "ru": "Станция Мини 3 Про",
        "codename": "pickle",
        "soc": "Amlogic A4",
        "root": "DNS (factory-12)",
        "caps_en": "16-zone RGB rim + Zigbee + clock",
        "caps_ru": "Ободок 16 RGB + Zigbee + часы",
    },
    {
        "id": "station2",
        "en": "Station 2",
        "ru": "Станция 2",
        "codename": "station-midi (DT)",
        "soc": "Amlogic AXG",
        "root": "DNS",
        "caps_en": "88 LED panel, no clock",
        "caps_ru": "Панель 88 LED, без часов",
    },
    {
        "id": "station3",
        "en": "Station 3",
        "ru": "Станция 3",
        "codename": "orion",
        "soc": "Amlogic A5",
        "root": "DNS",
        "caps_en": "36-zone RGB ring + ambient + display",
        "caps_ru": "Кольцо 36 RGB + эмбиент + дисплей",
    },
    {
        "id": "max",
        "en": "Station Max",
        "ru": "Станция Макс",
        "codename": "yandexstation_2",
        "soc": "S905X2, Android 9",
        "root": "DNS + ADB Max",
        "caps_en": "24-zone RGB wheel + 25x11 matrix",
        "caps_ru": "Колесо 24 RGB + матрица 25x11",
    },
    {
        "id": "gen1",
        "en": "Station (Gen 1)",
        "ru": "Станция (1 пок.)",
        "codename": "tulip-d1",
        "soc": "R18, Android 6",
        "root": "AliceBridge",
        "caps_en": "24-zone RGB wheel + HDMI, no display",
        "caps_ru": "Колесо 24 RGB + HDMI, без экрана",
    },
    {
        "id": "street",
        "en": "Station Street",
        "ru": "Станция Стрит",
        "codename": "mango",
        "soc": "A1, ARMv7",
        "root": "DNS",
        "caps_en": "3 RGBW + 4 charge LEDs (IP67)",
        "caps_ru": "3 RGBW + 4 LED заряда (IP67)",
    },
    {
        "id": "jbl_music",
        "en": "JBL Link Music",
        "ru": "JBL Link Music",
        "codename": "mt8167",
        "soc": "MT8516, Yocto",
        "root": "ADB USB",
        "caps_en": "4 front LEDs, ARMv7",
        "caps_ru": "4 фронтальных LED, ARMv7",
    },
    {
        "id": "jbl_portable",
        "en": "JBL Link Portable",
        "ru": "JBL Link Portable",
        "codename": "mt8167",
        "soc": "MT8516, Yocto",
        "root": "ADB USB-C",
        "caps_en": "Status + dock charging, ARMv7",
        "caps_ru": "Статус + док-зарядка, ARMv7",
    },
]


CONTENT: dict[str, LangContent] = {
    "en": {
        "lang": "en",
        "locale": "en_US",
        "alt_locale": "ru_RU",
        "url": BASE_URL,
        "alt_url": RU_URL,
        "md_url": f"{BASE_URL}index.md",
        "og_image": f"{BASE_URL}og-image.png",
        "og_alt": "station-panel Vue 3 control panel for rooted Yandex Station speakers",
        "hero_alt": "station-panel web control panel shown on a rooted Yandex Station Midi",
        "title": "station-panel | Web control panel for smart speakers",
        "description": "Vue 3 and Legato UI panel with Ceramic and Dusk themes for rooted Yandex Station speakers, guarded ring and clock control, voice routing, and strict CSP.",
        "eyebrow": f"Vue 3 · Legato UI · v{VERSION}",
        "h1": "Web control panel for rooted Yandex Station smart speakers",
        "lead": "station-panel is a Vue 3 and Legato UI web panel that drives rooted Yandex Station speakers. It queues per-speaker messages with background web search, writes guarded RGB ring and 7-segment clock frames, shows journals with latency insights, verifies music playback, and separates privileges across hardware adapters behind a strict CSP.",
        "cta_gh": "View on GitHub",
        "cta_install": "Install and run",
        "disclaimer": "Tested daily on rooted Yandex Station Midi (cucumber) and Yandex Station Lite 2 (plum) speakers. Not affiliated with or endorsed by Yandex, and it ships no rooting guides or vendor firmware.",
        "nav_home": "All projects",
        "nav_ru": "Русский",
        "nav_en": "EN",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "copy": "Copy",
        "copied": "Copied",
        "sec_features": "What the panel does",
        "feature_cards": [
            (
                "On Air & voice routing",
                "Per-speaker message queue with background web search, voice routing preferences for route, ChatGPT answer detail, and auto-listen continuation, plus Master volume and Bluetooth output.",
            ),
            (
                "Guarded RGB ring & 7-segment clock",
                "Color, brightness, and warm Sunrise animations guarded by panel_ring=guarded-v1, a manual or weather temperature override on the clock, and a pure CSS 7-segment preview.",
            ),
            (
                "Journals / Insights / Music verification",
                "Paired conversation turns, stage durations, median and P95 response latency, player-verified stream playback within 90 seconds, and a UBIFS storage view.",
            ),
            (
                "Security & privilege-separated adapters",
                "A Python server.py bound to IPv4 loopback behind an HTTPS proxy, a strict 8-directive CSP, scrypt auth, the __Host-station session cookie, SO_BINDTODEVICE VPN pinning, and privilege-separated station-profiles and station-ops UNIX socket handlers, with demo.py as the offline loopback demo stand using the password demo.",
            ),
        ],
        "sec_models": "15-model hardware catalog",
        "models_caption": "Fifteen jailbreakable speaker models for reference and preview. Live hardware controls are verified on Midi (cucumber) and Lite 2 (plum).",
        "model_headers": ["Model", "Codename", "SoC", "Root", "Capabilities"],
        "sec_install": "Install and run",
        "install_cmd": "npm ci --ignore-scripts\nnpm run build\npython3 -B demo.py",
        "sec_faq": "Frequently asked questions",
        "faqs": [
            (
                "Does station-panel include rooting guides or firmware?",
                "No. It assumes you already control a rooted speaker and ships no vendor firmware or rooting instructions.",
            ),
            (
                "How is the panel secured on a LAN or VPN?",
                "A Python server.py binds IPv4 loopback behind an HTTPS proxy, sets a strict 8-directive CSP, uses scrypt auth and the __Host-station session cookie, can pin sockets with SO_BINDTODEVICE, and hands work to privilege-separated station-profiles and station-ops UNIX socket handlers.",
            ),
            (
                "Is there a demo I can try?",
                "Yes. Run python3 -B demo.py and open the offline loopback demo stand with the password demo.",
            ),
        ],
        "sec_contributors": "Contributors",
        "contributor_name": "Alexander Goncharov (@websanya)",
        "footer_author": "Alexander Goncharov",
        "footer_related_label": "Related project",
        "footer_license": "MIT",
        "feature_list": [
            "Vue 3 control panel with Legato UI components",
            "Ceramic and Dusk themes with zero-flash switching",
            "15-model hardware catalog with per-model thumbnails",
            "On Air indicator with per-speaker queue and background web search",
            "Voice routing preferences, Master volume, and Bluetooth output",
            "Guarded RGB ring, Sunrise animations, and 7-segment clock",
            "Journals with latency insights and music playback verification",
            "Privilege-separated station-profiles and station-ops handlers",
            "Strict 8-directive CSP, loopback binding, __Host-station cookie, SO_BINDTODEVICE",
        ],
        "breadcrumb_home": "websanya Open Source",
        "sec_source": "Source",
    },
    "ru": {
        "lang": "ru",
        "locale": "ru_RU",
        "alt_locale": "en_US",
        "url": RU_URL,
        "alt_url": BASE_URL,
        "md_url": f"{RU_URL}index.md",
        "og_image": f"{BASE_URL}og-image-ru.png",
        "og_alt": "Vue 3-панель station-panel для рутованных Яндекс Станций",
        "hero_alt": "веб-панель station-panel на рутованной Яндекс Станции Миди",
        "title": "station-panel | Веб-панель управления умными колонками",
        "description": "Панель на Vue 3 и Legato UI с темами Ceramic и Dusk для рутованных Яндекс Станций, каталог из 15 моделей, RGB-кольцо, маршруты голоса и строгий CSP.",
        "eyebrow": f"Vue 3 · Legato UI · v{VERSION}",
        "h1": "Веб-панель для рутованных Яндекс Станций",
        "lead": "station-panel построена на Vue 3 и Legato UI и управляет рутованными Яндекс Станциями. Она ведет очередь сообщений и фоновый веб-поиск для каждой колонки, пишет кадры защищенного RGB-кольца и 7-сегментных часов, показывает журналы с задержками, проверяет музыку и разделяет привилегии адаптеров под строгим CSP.",
        "cta_gh": "Открыть на GitHub",
        "cta_install": "Установка и запуск",
        "disclaimer": "Проверено ежедневно на рутованных колонках Яндекс Станция Миди (cucumber) и Яндекс Станция Лайт 2 (plum). Проект не связан с Яндексом и не поддерживается им, инструкций по рутованию и прошивок производителя в репозитории нет.",
        "nav_home": "Все проекты",
        "nav_ru": "RU",
        "nav_en": "English",
        "theme_dark": "Темная",
        "theme_light": "Светлая",
        "copy": "Копировать",
        "copied": "Скопировано",
        "sec_features": "Что умеет панель",
        "feature_cards": [
            (
                "On Air и маршрутизация голоса",
                "Очередь сообщений и фоновый веб-поиск для каждой колонки, выбор маршрута, подробность ответа ChatGPT, ожидание продолжения, громкость Master и вывод Bluetooth.",
            ),
            (
                "Защищенное RGB-кольцо и 7-сегментные часы",
                "Цвет, яркость и теплый «Рассвет» под защитой panel_ring=guarded-v1, показ уличной или ручной температуры на часах и превью семисегментного индикатора на чистом CSS.",
            ),
            (
                "Журналы / Статистика / Музыка",
                "Пары «вопрос и ответ», длительности этапов, медиана и P95 задержки ответа, подтверждение потока плеером за 90 секунд и свободное место в UBIFS.",
            ),
            (
                "Безопасность и разделение привилегий",
                "Python server.py на IPv4 loopback за HTTPS-прокси, строгий CSP из 8 директив, scrypt, cookie __Host-station, привязка VPN через SO_BINDTODEVICE и обработчики station-profiles и station-ops на UNIX-сокетах. Для проверки без железа есть локальный демо-стенд demo.py с паролем demo.",
            ),
        ],
        "sec_models": "Каталог из 15 моделей",
        "models_caption": "Пятнадцать прошиваемых моделей умных колонок для справки и предпросмотра. Живое управление железом проверено на Миди (cucumber) и Лайт 2 (plum).",
        "model_headers": ["Модель", "Кодовое имя", "SoC", "Рут-метод", "Возможности"],
        "sec_install": "Установка и запуск",
        "install_cmd": "npm ci --ignore-scripts\nnpm run build\npython3 -B demo.py",
        "sec_faq": "Частые вопросы",
        "faqs": [
            (
                "Есть ли в station-panel инструкции по рутованию или прошивки?",
                "Нет. Проект рассчитан на рутованные колонки и не содержит прошивок производителя или инструкций по рутованию.",
            ),
            (
                "Как защищена панель в локальной сети или VPN?",
                "Python server.py слушает IPv4 loopback за HTTPS-прокси, ставит строгий CSP из 8 директив, использует scrypt и cookie __Host-station, привязывает сокеты через SO_BINDTODEVICE и выносит операции в отдельные обработчики station-profiles и station-ops на UNIX-сокетах.",
            ),
            (
                "Есть ли демо для проверки?",
                "Да. Запустите python3 -B demo.py и откройте локальный демо-стенд с паролем demo.",
            ),
        ],
        "sec_contributors": "Участники",
        "contributor_name": "Александр Гончаров (@websanya)",
        "footer_author": "Александр Гончаров",
        "footer_related_label": "Связанный проект",
        "footer_license": "MIT",
        "feature_list": [
            "Панель управления на Vue 3 с компонентами Legato UI",
            "Темы Ceramic и Dusk с переключением без вспышки",
            "Каталог из 15 моделей железа с миниатюрами",
            "Очередь сообщений и фоновый веб-поиск для каждой колонки",
            "Настройки маршрутизации голоса, громкость Master и вывод Bluetooth",
            "Защищенное RGB-кольцо, «Рассвет» и 7-сегментные часы",
            "Журналы с задержками и подтверждение воспроизведения музыки",
            "Разделенные обработчики station-profiles и station-ops",
            "Строгий CSP из 8 директив, loopback, cookie __Host-station, SO_BINDTODEVICE",
        ],
        "breadcrumb_home": "websanya Open Source",
        "sec_source": "Источник",
    },
}


def nbsp_ru(text: str) -> str:
    """Bind hanging Russian single-letter prepositions in visible HTML body."""
    return re.sub(
        r"(^|[\s(«])([вксоуиаяВКСОУИАЯ])\s+",
        lambda m: f"{m.group(1)}{m.group(2)}\u00A0",
        text,
    )


def identity(text: str) -> str:
    """Return text unchanged for the English locale."""
    return text


def build_json_ld(lang: str) -> str:
    c = CONTENT[lang]
    is_ru = lang == "ru"
    person_name = "Александр Гончаров" if is_ru else "Alexander Goncharov"
    alt_names = (
        ["websanya", "Alexander Goncharov", "Вебсаня"]
        if is_ru
        else ["websanya", "Александр Гончаров", "Вебсаня"]
    )
    graph: dict[str, object] = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Person",
                "@id": PERSON_ID,
                "name": person_name,
                "alternateName": alt_names,
                "url": "https://websanya.ru/",
                "sameAs": PERSON_SAME_AS,
            },
            {
                "@type": "WebPage",
                "@id": f"{c['url']}#webpage",
                "url": c["url"],
                "name": c["title"],
                "description": c["description"],
                "inLanguage": lang,
                "isPartOf": {"@id": f"{ORIGIN}/#website"},
                "mainEntity": {"@id": f"{BASE_URL}#software"},
                "primaryImageOfPage": {"@type": "ImageObject", "url": c["og_image"]},
                "relatedLink": [RELATED_RU if is_ru else RELATED_EN, "https://websanya.ru/"],
                "datePublished": PUBLISHED_DATE,
                "dateModified": RELEASE_DATE,
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{c['url']}#breadcrumb",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": c["breadcrumb_home"],
                        "item": f"{ORIGIN}/ru/" if is_ru else f"{ORIGIN}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": REPO,
                        "item": c["url"],
                    },
                ],
            },
            {
                "@type": ["SoftwareApplication", "SoftwareSourceCode"],
                "@id": f"{BASE_URL}#software",
                "name": REPO,
                "description": c["description"],
                "url": c["url"],
                "codeRepository": GH_URL,
                "programmingLanguage": ["Python", "JavaScript", "Vue"],
                "operatingSystem": "Linux (aarch64, x86_64)",
                "applicationCategory": "UtilitiesApplication",
                "softwareVersion": VERSION,
                "datePublished": PUBLISHED_DATE,
                "dateModified": RELEASE_DATE,
                "license": "https://opensource.org/licenses/MIT",
                "downloadUrl": f"{GH_URL}/releases",
                "installUrl": f"{c['url']}#install",
                "softwareRequirements": "Rooted Linux smart speaker, Python 3.12+ (runtime), Node.js 24+ (build)",
                "softwareHelp": f"{GH_URL}/blob/main/README.md",
                "featureList": c["feature_list"],
                "screenshot": c["og_image"],
                "author": {"@id": PERSON_ID},
                "contributor": [{"@id": PERSON_ID}],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            },
        ],
    }
    raw = json.dumps(graph, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/")


def render_html(lang: str) -> str:
    c = CONTENT[lang]
    is_ru = lang == "ru"
    base = "../" if is_ru else ""
    t: Callable[[str], str] = nbsp_ru if is_ru else identity

    feature_cards_html = "\n".join(
        f'        <article class="card">\n'
        f'          <h3>{html.escape(t(title))}</h3>\n'
        f'          <p>{html.escape(t(desc))}</p>\n'
        f'        </article>'
        for title, desc in c["feature_cards"]
    )

    model_headers_html = "".join(
        f'<th scope="col">{html.escape(h)}</th>' for h in c["model_headers"]
    )

    model_rows_html = "\n".join(
        f'          <tr>'
        f'<th scope="row">'
        f'<img class="model-thumb" src="{base}assets/models/{m["id"]}.webp" alt="" width="56" height="56" loading="lazy">'
        f' <span class="model-name">{html.escape(t(m["ru"] if is_ru else m["en"]))}</span></th>'
        f'<td>{html.escape(m["codename"])}</td>'
        f'<td>{html.escape(m["soc"])}</td>'
        f'<td>{html.escape(m["root"])}</td>'
        f'<td>{html.escape(t(m["caps_ru"] if is_ru else m["caps_en"]))}</td>'
        f'</tr>'
        for m in MODELS
    )

    faqs_html = "\n".join(
        f'        <details>\n'
        f'          <summary>{html.escape(t(q))}</summary>\n'
        f'          <p>{html.escape(t(a))}</p>\n'
        f'        </details>'
        for q, a in c["faqs"]
    )

    en_link = (
        f'<a class="pill" href="../" hreflang="en" lang="en">{html.escape(c["nav_en"])}</a>'
        if is_ru
        else f'<a class="pill" href="./" hreflang="en" lang="en" aria-current="page">{html.escape(c["nav_en"])}</a>'
    )
    ru_link = (
        f'<a class="pill" href="./" hreflang="ru" lang="ru" aria-current="page">{html.escape(c["nav_ru"])}</a>'
        if is_ru
        else f'<a class="pill" href="ru/" hreflang="ru" lang="ru">{html.escape(c["nav_ru"])}</a>'
    )
    hub_href = f"{ORIGIN}/ru/" if is_ru else f"{ORIGIN}/"
    related_href = RELATED_RU if is_ru else RELATED_EN
    html_attr = ' data-asset-base="../"' if is_ru else ""

    return f"""<!DOCTYPE html>
<html lang="{lang}"{html_attr}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="color-scheme" content="light dark">
  <meta id="meta-theme-color" name="theme-color" content="{DARK_BG}">
  <script src="{base}theme-init.js"></script>
  <title>{html.escape(c["title"])}</title>
  <meta name="description" content="{html.escape(c["description"])}">
  <link rel="canonical" href="{c["url"]}">
  <link rel="alternate" hreflang="en" href="{BASE_URL}">
  <link rel="alternate" hreflang="ru" href="{RU_URL}">
  <link rel="alternate" hreflang="x-default" href="{BASE_URL}">
  <link rel="alternate" type="text/markdown" href="{c["md_url"]}">
  <link rel="me" href="https://websanya.ru/">
  <link rel="preload" as="image" href="{base}assets/hero-midi-ceramic.webp" media="(prefers-color-scheme: light)" fetchpriority="high">
  <link rel="preload" as="image" href="{base}assets/hero-midi-dusk.webp" media="(prefers-color-scheme: dark)" fetchpriority="high">
  <link rel="icon" href="{base}favicon.ico" sizes="32x32">
  <link rel="icon" type="image/png" sizes="48x48" href="{base}favicon-48x48.png">
  <link rel="icon" type="image/svg+xml" href="{base}favicon.svg" sizes="any">
  <link rel="apple-touch-icon" sizes="180x180" href="{base}apple-touch-icon.png">
  <link rel="manifest" href="{base}site.webmanifest">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="websanya Open Source">
  <meta property="og:locale" content="{c["locale"]}">
  <meta property="og:locale:alternate" content="{c["alt_locale"]}">
  <meta property="og:title" content="{html.escape(c["title"])}">
  <meta property="og:description" content="{html.escape(c["description"])}">
  <meta property="og:url" content="{c["url"]}">
  <meta property="og:image" content="{c["og_image"]}">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{html.escape(c["og_alt"])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(c["title"])}">
  <meta name="twitter:description" content="{html.escape(c["description"])}">
  <meta name="twitter:image" content="{c["og_image"]}">
  <meta name="twitter:image:alt" content="{html.escape(c["og_alt"])}">
  <link rel="stylesheet" href="{base}styles.css">
  <script type="application/ld+json">{build_json_ld(lang)}</script>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <a class="brand" href="{c["url"]}">
        <img src="{base}assets/station-mark.webp" alt="" width="28" height="28">
        <span>{REPO}</span>
      </a>
      <nav class="nav-controls" aria-label="Navigation">
        <a class="pill" href="{hub_href}">{html.escape(c["nav_home"])}</a>
        {en_link}
        {ru_link}
        <button id="theme-toggle" class="pill" type="button" data-label-dark="{html.escape(c["theme_dark"])}" data-label-light="{html.escape(c["theme_light"])}">{html.escape(c["theme_dark"])}</button>
      </nav>
    </header>

    <main>

      <div class="hero">
        <div class="hero-split">
          <div class="hero-copy">
            <span class="eyebrow">{html.escape(c["eyebrow"])}</span>
            <h1>{html.escape(t(c["h1"]))}</h1>
            <p class="lead">{html.escape(t(c["lead"]))}</p>
            <div class="cta-row">
              <a class="btn primary" href="{GH_URL}">{html.escape(c["cta_gh"])}</a>
              <a class="btn" href="#install">{html.escape(c["cta_install"])}</a>
            </div>
            <p class="disclaimer">{html.escape(t(c["disclaimer"]))}</p>
          </div>
          <div class="hero-media">
            <img class="hero-img hero-img-light" src="{base}assets/hero-midi-ceramic.webp" alt="{html.escape(c["hero_alt"])}" width="561" height="400">
            <img class="hero-img hero-img-dark" src="{base}assets/hero-midi-dusk.webp" alt="{html.escape(c["hero_alt"])}" width="737" height="400">
          </div>
        </div>
      </div>

      <section aria-labelledby="sec-features">

        <h2 id="sec-features">{html.escape(c["sec_features"])}</h2>
        <div class="feature-grid">
{feature_cards_html}
        </div>
      </section>

      <section aria-labelledby="sec-models">
        <h2 id="sec-models">{html.escape(c["sec_models"])}</h2>
        <div class="table-wrap">
          <table>
            <caption>{html.escape(c["models_caption"])}</caption>
            <thead>
              <tr>{model_headers_html}</tr>
            </thead>
            <tbody>
{model_rows_html}
            </tbody>
          </table>
        </div>
      </section>

      <section id="install" aria-labelledby="sec-install">
        <h2 id="sec-install">{html.escape(c["sec_install"])}</h2>
        <div class="code-block">
          <button class="copy-btn" type="button" data-copy="{html.escape(c["copy"])}" data-copied="{html.escape(c["copied"])}">{html.escape(c["copy"])}</button>
          <pre><code>{html.escape(c["install_cmd"])}</code></pre>
        </div>
      </section>

      <section class="faq" aria-labelledby="sec-faq">
        <h2 id="sec-faq">{html.escape(c["sec_faq"])}</h2>
{faqs_html}
      </section>

      <section id="contributors" aria-labelledby="sec-contributors">
        <h2 id="sec-contributors">{html.escape(c["sec_contributors"])}</h2>
        <p><a href="https://github.com/websanya">{html.escape(c["contributor_name"])}</a></p>
      </section>
    </main>

    <footer>
      <span><a href="https://websanya.ru/">{html.escape(c["footer_author"])}</a> · {html.escape(c["footer_license"])}</span>
      <span>{html.escape(c["footer_related_label"])} <a href="{related_href}">{RELATED_NAME}</a> · <a href="{BASE_URL}llms.txt">llms.txt</a></span>
    </footer>
  </div>
  <script src="{base}app.js" defer></script>
</body>
</html>
"""


def render_404() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">

  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="color-scheme" content="light dark">
  <meta id="meta-theme-color" name="theme-color" content="{DARK_BG}">
  <script src="/{REPO}/theme-init.js"></script>
  <title>404 | {REPO}</title>
  <link rel="stylesheet" href="/{REPO}/styles.css">
</head>
<body>
  <div class="wrap">
    <main class="hero">
      <h1>404</h1>
      <p class="lead">Page not found.</p>
      <div class="cta-row">
        <a class="btn primary" href="/{REPO}/">English home</a>
        <a class="btn" href="/{REPO}/ru/">Русская версия</a>
      </div>
    </main>
  </div>
</body>
</html>
"""


def render_sitemap() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>{BASE_URL}</loc>
    <lastmod>{RELEASE_DATE}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE_URL}"/>
    <xhtml:link rel="alternate" hreflang="ru" href="{RU_URL}"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE_URL}"/>
  </url>
  <url>
    <loc>{RU_URL}</loc>
    <lastmod>{RELEASE_DATE}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE_URL}"/>
    <xhtml:link rel="alternate" hreflang="ru" href="{RU_URL}"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE_URL}"/>
  </url>
</urlset>
"""


def render_llms() -> str:
    return f"""# {REPO}

> station-panel is a Vue 3 and Legato UI web control panel for rooted Yandex Station speakers, with live hardware controls verified on Midi and Lite 2 plus a 15-model reference catalog, Ceramic and Dusk themes, message queue, voice routing preferences, guarded RGB ring and clock, journals, music verification, and strict CSP.

### Disambiguation and scope
- Not affiliated with or endorsed by Yandex; codenames cucumber and plum refer to rooted Linux smart speaker hardware.
- Assumes root shell access already exists on the speaker; ships no rooting guides, firmware dumps, or vendor audio files.
- Built with Vue 3 and Legato UI; demo.py is an offline loopback demo stand that accepts the password demo.
- Covers a 15-model hardware catalog, per-speaker message queues, voice routing preferences, guarded ring and clock writes, journals with latency insights, and music playback verification.
- A Python server.py bound to IPv4 loopback, an 8-directive CSP, scrypt auth, the __Host-station cookie, and SO_BINDTODEVICE are part of the security model.
- Release version `{VERSION}`, last updated `{RELEASE_DATE}`.

## Project pages
- [station-panel landing (EN)]({BASE_URL}): Overview, feature grid, 15-model catalog, install commands, and FAQ
- [station-panel landing (RU)]({RU_URL}): Russian landing page with the full feature overview
- [Markdown mirror (EN)]({BASE_URL}index.md): Plain Markdown mirror of the English page
- [Markdown mirror (RU)]({RU_URL}index.md): Plain Markdown mirror of the Russian page

## Source and releases

- [GitHub repository]({GH_URL}): Vue 3 station-panel frontend, Python demo stand, and the 15-model catalog source
- [Releases]({GH_URL}/releases): Packaged station-panel web panel builds and release notes
- [Security policy]({GH_URL}/blob/main/SECURITY.md): Threat model, CSP and cookie defaults, and vulnerability reporting

## Related projects
- [station-suite]({RELATED_EN}): Rust hardware daemon and MCP server for rooted Linux smart speakers (separate repository)
- [station-suite llms.txt]({RELATED_EN}llms.txt): Facts and scope for station-suite
- [tonearm]({ORIGIN}/tonearm/): Headless Rust Apple Music daemon with /live.mp3 and /live.flac streams (sink PCM), REST/SSE, and MCP
- [tonearm llms.txt]({ORIGIN}/tonearm/llms.txt): Facts and scope for tonearm
- [tg-mtproto-rss]({ORIGIN}/tg-mtproto-rss/): Passive Rust MTProto Telegram-to-RSS 2.0 bridge
- [tg-mtproto-rss llms.txt]({ORIGIN}/tg-mtproto-rss/llms.txt): Facts and scope for tg-mtproto-rss
- [websanya Open Source Hub]({ORIGIN}/): Catalog of open-source projects by Alexander Goncharov
- [Author llms.txt](https://websanya.ru/llms.txt): Canonical author profile
"""


def render_md(lang: str) -> str:
    c = CONTENT[lang]
    is_ru = lang == "ru"
    lines: list[str] = [
        f"# {REPO}",
        "",
        c["lead"],
        "",
        c["disclaimer"],
        "",
        f"## {c['sec_features']}",
        "",
    ]
    for title, desc in c["feature_cards"]:
        lines.append(f"- {title}. {desc}")
    lines += [
        "",
        f"## {c['sec_models']}",
        "",
        c["models_caption"],
        "",
    ]
    for m in MODELS:
        name = m["ru"] if is_ru else m["en"]
        caps = m["caps_ru"] if is_ru else m["caps_en"]
        lines.append(f"- {name} ({m['codename']}, {m['soc']}, {m['root']}). {caps}")
    lines += [
        "",
        f"## {c['sec_install']}",
        "",
        "```bash",
        c["install_cmd"],
        "```",
        "",
        f"## {c['sec_faq']}",
        "",
    ]
    for q, a in c["faqs"]:
        lines.append(f"### {q}")
        lines.append("")
        lines.append(a)
        lines.append("")
    lines += [
        f"## {c['sec_contributors']}",
        "",
        f"- [{c['contributor_name']}](https://github.com/websanya)",
        "",
        f"## {c['sec_source']}",
        "",
        f"- [{REPO}]({GH_URL})",
        "",
    ]
    return "\n".join(lines)


def render_manifest() -> str:
    data: dict[str, object] = {
        "name": REPO,
        "short_name": REPO,
        "start_url": BASE_URL,
        "display": "standalone",
        "background_color": DARK_BG,
        "theme_color": DARK_BG,
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    return json.dumps(data, indent=2) + "\n"


def check_changelog() -> None:
    text = CHANGELOG.read_text(encoding="utf-8")
    expected = f"## [{VERSION}] - {RELEASE_DATE}"
    if expected not in text:
        raise SystemExit(f"CHANGELOG.md missing expected header: {expected}")


def check_assets() -> None:
    required: list[str] = [
        "favicon.ico",
        "favicon-48x48.png",
        "favicon.svg",
        "apple-touch-icon.png",
        "icon-192.png",
        "icon-512.png",
        "og-image.png",
        "og-image-ru.png",
        "assets/station-mark.webp",
        "assets/hero-midi-ceramic.webp",
        "assets/hero-midi-dusk.webp",
    ] + [f"assets/models/{m['id']}.webp" for m in MODELS]
    missing = [rel for rel in required if not (SITE / rel).is_file()]
    if missing:
        raise SystemExit(f"Missing site assets: {', '.join(missing)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ")
    args: argparse.Namespace = parser.parse_args()

    check_changelog()
    check_assets()

    outputs: dict[Path, str] = {
        SITE / "index.html": render_html("en"),
        SITE / "ru" / "index.html": render_html("ru"),
        SITE / "404.html": render_404(),
        SITE / "sitemap.xml": render_sitemap(),
        SITE / "llms.txt": render_llms(),
        SITE / "index.md": render_md("en"),
        SITE / "ru" / "index.md": render_md("ru"),
        SITE / "site.webmanifest": render_manifest(),
    }

    mismatches: list[str] = []
    for path, content in outputs.items():
        if "\u202f" in content:
            raise SystemExit(f"Forbidden U+202F found in {path}")
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                mismatches.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    if mismatches:
        print("Out-of-date generated files:", ", ".join(mismatches), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
