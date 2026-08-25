/* global pycmd */
(function () {
  /* Anki's refresh glyph, black fill so night-mode invert matches .gears. */
  const REBUILD_SVG =
    '<svg class="gears" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="16" height="16" aria-hidden="true">' +
    '<path fill="#000000" d="M18.004 13.502h10.741V2.672L18.004 13.502z"/>' +
    '<path fill="#000000" d="M24.912 19.779c-1.384 3.394-4.584 5.486-8.33 5.486-5.018 0-9.093-4.131-9.093-9.149 0-5.018 4.121-9.137 9.139-9.137 2.516 0 4.81 1.026 6.464 2.687l2.604-3.041C23.341 4.329 20.166 2.909 16.617 2.909 9.401 2.909 3.569 8.759 3.569 15.975c0 7.216 5.469 13.116 12.685 13.116 5.929 0 10.671-4.221 12.177-9.312h-3.519z"/>' +
    "</svg>";

  function readState() {
    if (window.SEAMLESS_FILTERED_DECK_REBUILD) {
      return window.SEAMLESS_FILTERED_DECK_REBUILD;
    }
    const el = document.getElementById("seamless-filtered-deck-data");
    if (!el) {
      return null;
    }
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return null;
    }
  }

  function ensureSlot(opts) {
    let slot = opts.querySelector(".opts-rebuild-slot");
    if (slot) {
      return slot;
    }
    slot = document.createElement("span");
    slot.className = "opts-rebuild-slot";
    opts.appendChild(slot);
    return slot;
  }

  function inject() {
    const state = readState();
    if (!state || !state.labels) {
      return;
    }
    const ids = new Set((state.ids || []).map(String));
    document.documentElement.classList.toggle(
      "seamless-filtered-rebuild-active",
      ids.size > 0,
    );
    if (!ids.size) {
      return;
    }
    document.querySelectorAll("tr.deck td.opts").forEach(ensureSlot);

    document.querySelectorAll("tr.deck").forEach(function (tr) {
      const did = tr.id;
      if (!did || !ids.has(String(did))) {
        return;
      }
      if (tr.querySelector("a.filtered-rebuild")) {
        return;
      }
      const opts = tr.querySelector("td.opts");
      if (!opts) {
        return;
      }
      const a = document.createElement("a");
      a.className = "filtered-rebuild";
      a.href = "#";
      a.title = state.labels.rebuild;
      a.setAttribute("aria-label", state.labels.rebuild);
      a.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        pycmd("seamlessFilteredDeckRebuild:" + did);
      });
      a.innerHTML = REBUILD_SVG;
      ensureSlot(opts).appendChild(a);
    });
  }

  window.seamlessFilteredDeckRebuildInject = inject;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inject);
  } else {
    inject();
  }
})();
