/* global pycmd */
(function () {
  const LABEL_ID = "simply-flag-label";

  function readState() {
    if (window.SIMPLY_FLAG_LABELS && typeof window.SIMPLY_FLAG_LABELS === "object") {
      return window.SIMPLY_FLAG_LABELS;
    }
    const el = document.getElementById("simply-flag-labels-data");
    if (!el) {
      return { labels: {}, queries: {} };
    }
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return { labels: {}, queries: {} };
    }
  }

  function flagFromIcon(icon) {
    if (!icon || icon.hasAttribute("hidden")) {
      return 0;
    }
    const color = String(icon.style.color || "");
    const match = color.match(/--flag-([1-7])/);
    return match ? Number(match[1]) : 0;
  }

  function ensureLabel() {
    let el = document.getElementById(LABEL_ID);
    if (el) {
      return el;
    }
    el = document.createElement("div");
    el.id = LABEL_ID;
    el.hidden = true;
    el.setAttribute("aria-live", "polite");
    document.body.appendChild(el);
    return el;
  }

  function draw(flag) {
    const state = readState();
    const labels = state.labels || {};
    const queries = state.queries || {};
    const key = String(flag);
    const word = labels[key] || "";
    const el = ensureLabel();
    if (!word) {
      el.hidden = true;
      el.textContent = "";
      el.removeAttribute("title");
      return;
    }
    el.hidden = false;
    el.textContent = word;
    el.style.color = `var(--flag-${flag})`;
    el.title = queries[key] || `flag:${flag}`;
  }

  function wrapDrawFlag() {
    const orig = window._drawFlag;
    if (typeof orig !== "function" || orig.__simplyFlagLabels) {
      return typeof orig === "function" && orig.__simplyFlagLabels;
    }
    function wrapped(flag) {
      orig(flag);
      draw(Number(flag) || 0);
    }
    wrapped.__simplyFlagLabels = true;
    window._drawFlag = wrapped;
    return true;
  }

  window.simplyFlagLabelsDraw = draw;

  function install(attempt) {
    wrapDrawFlag();
    const icon = document.getElementById("_flag");
    if (icon) {
      draw(flagFromIcon(icon));
    }
    if (
      typeof window._drawFlag === "function" &&
      window._drawFlag.__simplyFlagLabels
    ) {
      return;
    }
    if (attempt < 20) {
      setTimeout(function () {
        install(attempt + 1);
      }, 50);
    }
  }

  install(0);
})();
