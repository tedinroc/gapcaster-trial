/* Interface language (site v6, 2 December 2026): Traditional Chinese (default) or English.
 * No network. Loaded in <head> (before the page draws), so the right language shows at once.
 *
 * - The language comes from the address (?lang=en or ?lang=zh, or the same in the part after "#"),
 *   then from this browser's last choice (localStorage "gc-lang", read and written inside try/catch:
 *   private windows and blocked storage simply fall back to Chinese), then Chinese.
 * - <html lang> is set to "en" or "zh-Hant-TW". site.css hides [data-l="zh"] blocks in English and
 *   [data-l="en"] blocks in Chinese, so whole passages are written twice in the page itself.
 * - Short strings: an element with data-en="..." gets that text in English (its Chinese stays in the
 *   page source); data-en-label="..." does the same for aria-label.
 * - The language switch is a real link (a[data-lang-switch]) to this same page with ?lang=..., keeping
 *   everything after "#" (the participant's code), so answers saved on this device stay.
 * - Links to other pages of the site carry ?lang=en while English is chosen.
 * window.GC_LANG = {en: true|false, code: "en"|"zh-TW", t(zh, en)} for the page scripts.
 */
(function () {
  "use strict";
  var KEY = "gc-lang";

  function fromAddress() {
    var parts = [window.location.search.replace(/^\?/, ""), window.location.hash.replace(/^#/, "")];
    var found = "";
    parts.forEach(function (src) {
      src.split("&").forEach(function (pair) {
        var i = pair.indexOf("=");
        if (i > 0 && pair.slice(0, i).toLowerCase() === "lang") {
          var v = pair.slice(i + 1).toLowerCase();
          if (v === "en" || v === "zh") found = v;
        }
      });
    });
    return found;
  }
  var asked = fromAddress();
  var stored = "";
  try { stored = window.localStorage.getItem(KEY) || ""; } catch (e) { stored = ""; }
  var lang = asked || (stored === "en" ? "en" : "zh");
  if (asked) {
    try { window.localStorage.setItem(KEY, asked); } catch (e) { /* storage blocked: the address still says it */ }
  }
  var en = lang === "en";
  var root = document.documentElement;
  root.setAttribute("lang", en ? "en" : "zh-Hant-TW");

  window.GC_LANG = {
    en: en,
    code: en ? "en" : "zh-TW",
    t: function (zh, english) { return en ? english : zh; },
    // A link to another page of the site, in the chosen language.
    link: function (href) { return en ? withLang(href) : href; }
  };

  function withLang(href) {
    if (!href || /^(?:[a-z]+:|\/\/|#)/i.test(href) || href.indexOf("?") >= 0) return href;
    var i = href.indexOf("#");
    var path = i < 0 ? href : href.slice(0, i);
    // The review pages (review/) are GapCaster's own Chinese pages: their address is left as it is.
    if (!/\.html$|\/$/.test(path) || path.indexOf("review/") >= 0) return href;
    return path + "?lang=en" + (i < 0 ? "" : href.slice(i));
  }

  function switchHref(to) {
    var path = window.location.pathname.split("/").pop() || "index.html";
    // Keep the other query parameters (none are used today) and the whole hash.
    var q = window.location.search.replace(/^\?/, "").split("&").filter(function (p) {
      return p && p.toLowerCase().indexOf("lang=") !== 0;
    });
    q.push("lang=" + to);
    return path + "?" + q.join("&") + window.location.hash;
  }

  function apply() {
    var i, el, nodes;
    if (en) {
      nodes = document.querySelectorAll("[data-en]");
      for (i = 0; i < nodes.length; i++) {
        el = nodes[i];
        el.textContent = el.getAttribute("data-en");
      }
      nodes = document.querySelectorAll("[data-en-label]");
      for (i = 0; i < nodes.length; i++) nodes[i].setAttribute("aria-label", nodes[i].getAttribute("data-en-label"));
      var t = root.getAttribute("data-title-en");
      if (t) document.title = t;
    }
    nodes = document.querySelectorAll("a[data-lang-switch]");
    for (i = 0; i < nodes.length; i++) {
      el = nodes[i];
      var to = en ? "zh" : "en";
      el.setAttribute("href", switchHref(to));
      el.setAttribute("hreflang", en ? "zh-Hant-TW" : "en");
      el.setAttribute("lang", en ? "zh-Hant-TW" : "en");
      el.textContent = en ? "中文" : "English";
      el.setAttribute("aria-label", en ? "中文（切換成中文）" : "English (switch to English)");
    }
    // Keep the skip link from changing the address is common.js's job; here only the language.
    if (en) {
      document.addEventListener("click", function (ev) {
        var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
        if (!a || a.hasAttribute("data-lang-switch")) return;
        var href = a.getAttribute("href");
        var next = withLang(href);
        if (next !== href) a.setAttribute("href", next);
      }, true);
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", apply);
  else apply();
})();
