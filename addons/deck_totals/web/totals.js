/* global pycmd */
(function () {
  function readState() {
    if (window.SEAMLESS_DECK_TOTALS) {
      return window.SEAMLESS_DECK_TOTALS;
    }
    const el = document.getElementById("seamless-deck-totals-data");
    if (!el) {
      return null;
    }
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return null;
    }
  }

  function fmt(n) {
    return Number(n).toLocaleString();
  }

  function headerRow() {
    return document.querySelector("table tr");
  }

  function totalHeaderIndex(row, label) {
    if (!row) return -1;
    return [...row.children].findIndex(function (cell) {
      // Reusing an existing Total column is deliberate compatibility behavior.
      return (
        cell.classList.contains("deck-totals-header") ||
        (cell.classList.contains("count") &&
          (cell.textContent.trim() === label ||
            cell.textContent.trim() === "Total"))
      );
    });
  }

  function ensureHeader(state) {
    const row = headerRow();
    if (!row) return -1;
    let idx = totalHeaderIndex(row, state.labels.total);
    if (idx >= 0) {
      row.children[idx].classList.add("deck-totals-header");
      row.children[idx].dataset.seamlessDeckTotals = "true";
      row.children[idx].title = state.labels.description;
      return idx;
    }
    const th = document.createElement("th");
    th.className = "count deck-totals-header";
    th.dataset.seamlessDeckTotals = "true";
    th.textContent = state.labels.total;
    th.title = state.labels.description;
    const countHeaders = row.querySelectorAll("th.count");
    if (countHeaders.length) {
      countHeaders[countHeaders.length - 1].after(th);
    } else {
      row.appendChild(th);
    }
    return totalHeaderIndex(row, state.labels.total);
  }

  function fillCell(td, did, state) {
    td.classList.add("deck-totals-cell", "count");
    const hasValue = Object.prototype.hasOwnProperty.call(state.totals, did);
    const value = hasValue ? state.totals[did] : undefined;

    if (value === undefined) {
      const status = document.createElement("span");
      status.className = "zero-count deck-totals-status";
      const failed = state.status === "error";
      status.textContent = failed ? "—" : "…";
      status.title = failed ? state.labels.unavailable : state.labels.loading;
      td.replaceChildren(status);
      return;
    }

    if (value === null) {
      const unavailable = document.createElement("span");
      unavailable.className = "zero-count deck-totals-status";
      unavailable.textContent = "—";
      unavailable.title = state.labels.unavailable;
      td.replaceChildren(unavailable);
      return;
    }

    const cls = value ? "review-count" : "zero-count";
    const text = value ? fmt(value) : "0";
    const browsable = state.browsable.includes(String(did));
    if (!state.clickable || !browsable) {
      const span = document.createElement("span");
      span.className = cls;
      span.textContent = text;
      td.replaceChildren(span);
      return;
    }

    const link = document.createElement("a");
    link.className = cls;
    link.href = "#";
    link.dataset.did = String(did);
    link.textContent = text;
    link.setAttribute(
      "aria-label",
      state.labels.open.replace("{count}", text),
    );
    link.addEventListener("click", function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      pycmd("seamlessDeckTotalsBrowse:" + did);
    });
    td.replaceChildren(link);
  }

  function inject() {
    const state = readState();
    if (!state || !state.labels) {
      return;
    }
    const idx = ensureHeader(state);
    document.querySelectorAll("tr.deck").forEach(function (tr) {
      const did = tr.id;
      if (!did) return;
      let td = idx >= 0 ? tr.children[idx] : null;
      const isOpts =
        td &&
        (td.classList.contains("opts") || td.querySelector(".gears"));
      if (!td || isOpts) {
        td = document.createElement("td");
        const opts = tr.querySelector("td.opts");
        if (opts) {
          tr.insertBefore(td, opts);
        } else {
          tr.appendChild(td);
        }
      }
      fillCell(td, did, state);
    });
  }

  window.seamlessDeckTotalsInject = inject;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inject);
  } else {
    inject();
  }
})();
