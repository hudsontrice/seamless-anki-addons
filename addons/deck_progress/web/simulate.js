/* global pycmd */
(function () {
  "use strict";

  let root = null;
  let state = null;

  function escapeHtml(value) {
    const span = document.createElement("span");
    span.textContent = String(value == null ? "" : value);
    return span.innerHTML;
  }

  function number(value, digits) {
    return new Intl.NumberFormat(undefined, {
      maximumFractionDigits: digits == null ? 0 : digits,
    }).format(Number(value || 0));
  }

  function displayDate(value) {
    if (!value) {
      return "Not scheduled";
    }
    const parsed = new Date(value + "T12:00:00");
    return new Intl.DateTimeFormat(undefined, {
      month: "long",
      day: "numeric",
      year: parsed.getFullYear() !== new Date().getFullYear() ? "numeric" : undefined,
    }).format(parsed);
  }

  function shortDate(value) {
    const parsed = new Date(value + "T12:00:00");
    return new Intl.DateTimeFormat(undefined, {
      month: "short",
      day: "numeric",
    }).format(parsed);
  }

  function isoAtOffset(today, offset) {
    const parsed = new Date(today + "T12:00:00");
    parsed.setDate(parsed.getDate() + offset);
    return (
      parsed.getFullYear() +
      "-" +
      String(parsed.getMonth() + 1).padStart(2, "0") +
      "-" +
      String(parsed.getDate()).padStart(2, "0")
    );
  }

  function requiredPace(target) {
    if (!target || !state || !state.today) {
      return null;
    }
    const start = new Date(state.today + "T12:00:00");
    const finish = new Date(target + "T12:00:00");
    const days = Math.floor((finish - start) / 86400000) + 1;
    if (days <= 0) {
      return null;
    }
    const remaining = Number(state.remaining || 0);
    const introducedToday = Number(state.introduced_today || 0);
    let low = 0;
    let high = remaining + introducedToday;
    while (low < high) {
      const pace = Math.floor((low + high) / 2);
      const capacity =
        Math.max(0, pace - introducedToday) + Math.max(0, days - 1) * pace;
      if (capacity >= remaining) {
        high = pace;
      } else {
        low = pace + 1;
      }
    }
    return low;
  }

  function targetRangeDays() {
    if (!state || !state.target_date || !state.today) {
      return null;
    }
    const start = new Date(state.today + "T12:00:00");
    const finish = new Date(state.target_date + "T12:00:00");
    return Math.max(
      1,
      Math.min(730, Math.floor((finish - start) / 86400000) + 1),
    );
  }

  function summaryForDays(days) {
    const totals = (state.series.total || []).slice(0, days);
    const reviews = (state.series.reviews || []).slice(0, days);
    const minutes = (state.series.minutes || []).slice(0, days);
    const peak = Math.max(0, ...totals);
    const peakIndex = Math.max(0, totals.indexOf(peak));
    return {
      average: totals.length
        ? totals.reduce(function (sum, value) {
            return sum + Number(value || 0);
          }, 0) / totals.length
        : 0,
      peak: peak,
      peak_date: isoAtOffset(state.today, peakIndex),
      days_over_limit: reviews.filter(function (value) {
        return Number(value || 0) > Number(state.review_limit || 0);
      }).length,
      average_minutes: minutes.length
        ? minutes.reduce(function (sum, value) {
            return sum + Number(value || 0);
          }, 0) / minutes.length
        : 0,
    };
  }

  function rangeChoices() {
    return [
      { key: "30", days: 30, label: "30 days" },
      { key: "60", days: 60, label: "60 days" },
      { key: "90", days: 90, label: "90 days" },
      { key: "180", days: 180, label: "6 months" },
      { key: "target", days: targetRangeDays(), label: "Target date" },
    ];
  }

  function selectedRange() {
    const key = state.rangeKey || "30";
    return (
      rangeChoices().find(function (choice) {
        return choice.key === key;
      }) || rangeChoices()[0]
    );
  }

  function applyRange(key) {
    const choice = rangeChoices().find(function (item) {
      return item.key === key;
    });
    if (!choice || !choice.days) {
      return;
    }
    state.rangeKey = choice.key;
    pycmd("range:" + choice.key);
    if (choice.days > Number(state.available_days || 0)) {
      return;
    }
    state.days = choice.days;
    state.summary = summaryForDays(state.days);
    renderReady();
  }

  function rangeSelect() {
    const current = selectedRange();
    const options = rangeChoices()
      .map(function (choice) {
        return (
          '<option value="' +
          choice.key +
          '"' +
          (choice.key === current.key ? " selected" : "") +
          (choice.days ? "" : " disabled") +
          ">" +
          escapeHtml(choice.label) +
          "</option>"
        );
      })
      .join("");
    return (
      '<label class="range-label">Range' +
      '<select class="range-select" id="range-select" aria-label="Forecast range">' +
      options +
      "</select></label>"
    );
  }

  function chart() {
    const series = state.series;
    const days = Number(state.days);
    const totals = (series.total || []).slice(0, days);
    const reviews = (series.reviews || []).slice(0, days);
    const newCards = (series.new || []).slice(0, days);
    const minutes = (series.minutes || []).slice(0, days);
    const bucketSize = days > 90 ? 7 : 1;
    const points = [];
    for (let start = 0; start < totals.length; start += bucketSize) {
      const length = Math.min(bucketSize, totals.length - start);
      const average = function (values) {
        return (
          values
            .slice(start, start + length)
            .reduce(function (sum, value) {
              return sum + Number(value || 0);
            }, 0) / length
        );
      };
      const firstDay = isoAtOffset(state.today, start);
      const lastDay = isoAtOffset(state.today, start + length - 1);
      points.push({
        total: average(totals),
        review: average(reviews),
        fresh: average(newCards),
        minutes: average(minutes),
        label:
          length === 1
            ? shortDate(firstDay)
            : shortDate(firstDay) + "–" + shortDate(lastDay),
      });
    }
    const reviewLimit = Number(state.review_limit || 0);
    const dataMaximum = Math.max(
      1,
      ...points.map(function (point) {
        return point.total;
      }),
    );
    const showReviewLimit =
      reviewLimit > 0 && reviewLimit <= dataMaximum * 2;
    const scale = Math.max(
      1,
      dataMaximum * 1.1,
      showReviewLimit ? reviewLimit * 1.05 : 0,
    );
    const limitPosition = Math.min(100, (reviewLimit / scale) * 100);

    const bars = points
      .map(function (point) {
        const total = point.total;
        const review = point.review;
        const fresh = point.fresh;
        const detail =
          point.label +
          ": " +
          number(total, 1) +
          " cards (" +
          number(review, 1) +
          " reviews, " +
          number(fresh, 1) +
          " new)" +
          (point.minutes
            ? ", about " + number(point.minutes, 1) + " min"
            : "") +
          (bucketSize > 1 ? " daily average" : "");
        const accessibleDetail =
          detail +
          (review > reviewLimit ? ", over the review limit" : "");
        return (
          '<div class="chart-column" data-detail="' +
          escapeHtml(accessibleDetail) +
          '" data-over="' +
          (review > reviewLimit) +
          '">' +
          '<span class="bar bar-review" style="height:' +
          ((review / scale) * 100).toFixed(3) +
          '%"></span>' +
          '<span class="bar bar-new" style="height:' +
          ((fresh / scale) * 100).toFixed(3) +
          "%;bottom:" +
          ((review / scale) * 100).toFixed(3) +
          '%"></span>' +
          "</div>"
        );
      })
      .join("");

    return (
      '<div class="chart-shell" role="img" aria-label="Workload chart. ' +
      number(state.summary.days_over_limit) +
      ' days exceed the review limit.">' +
      (showReviewLimit
        ? '<div class="chart-limit" style="bottom:' +
          limitPosition.toFixed(3) +
          '%"><span>Review limit</span></div>'
        : "") +
      '<div class="chart-bars">' +
      bars +
      "</div>" +
      "</div>" +
      '<div class="chart-axis"><span>Today</span><span>' +
      escapeHtml(shortDate(isoAtOffset(state.today, days - 1))) +
      "</span></div>" +
      '<div class="chart-detail" aria-live="polite">&nbsp;</div>' +
      '<div class="chart-legend">' +
      '<span><i class="legend-review"></i>Reviews</span>' +
      '<span><i class="legend-new"></i>New cards</span>' +
      "</div>"
    );
  }

  function renderReady() {
    const current = selectedRange();
    if (current.days) {
      state.days = current.days;
      state.summary = summaryForDays(state.days);
    }
    const active = Number(state.active || 0);
    const introduced = Number(state.introduced || 0);
    const progress = active ? Math.min(100, (introduced / active) * 100) : 100;
    const peakDate = state.summary.peak_date
      ? shortDate(state.summary.peak_date)
      : "—";
    const pace = requiredPace(state.target_date);
    const targetHint = state.target_date
      ? pace == null
        ? "Choose today or a later date"
        : number(pace) + "/day required"
      : "";
    const warning =
      Number(state.summary.days_over_limit || 0) > 0
        ? '<p class="workload-warning" role="status">' +
          number(state.summary.days_over_limit) +
          " days may exceed the review limit.</p>"
        : "";
    const partial =
      state.mode === "estimated"
        ? '<p class="forecast-notice">' +
          (state.fsrs_enabled
            ? "Anki’s FSRS simulation could not run. Showing a Good-answer estimate."
            : "FSRS is off. Showing a Good-answer estimate from the current learning steps.") +
          "</p>"
        : "";

    root.innerHTML =
      '<header class="dialog-header">' +
      "<h1>" +
      escapeHtml(state.deck_name) +
      "</h1>" +
      rangeSelect() +
      "</header>" +
      '<section class="panel" aria-labelledby="progress-title">' +
      '<h2 id="progress-title">New cards</h2>' +
      '<table class="stats"><tbody>' +
      "<tr><th>Remaining</th><td>" +
      number(state.remaining) +
      "</td></tr>" +
      "<tr><th>Introduced</th><td>" +
      number(introduced) +
      " of " +
      number(active) +
      "</td></tr>" +
      "<tr><th>New cards/day</th><td>" +
      number(state.new_limit) +
      "</td></tr>" +
      "<tr><th>Introduced by</th><td>" +
      escapeHtml(displayDate(state.introduced_by)) +
      "</td></tr>" +
      "</tbody></table>" +
      '<div class="progress-track" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' +
      progress.toFixed(0) +
      '"><span style="width:' +
      progress.toFixed(2) +
      '%"></span></div>' +
      '<div class="setting-row"><span>Target date</span><span class="setting-control">' +
      (targetHint
        ? '<span class="setting-hint">' + escapeHtml(targetHint) + "</span>"
        : "") +
      '<button type="button" id="target-date">' +
      escapeHtml(
        state.target_date ? displayDate(state.target_date) : "Choose",
      ) +
      "</button>" +
      (state.target_date
        ? '<button type="button" id="clear-target">Clear</button>'
        : "") +
      "</span></div>" +
      '<label class="setting-row checkbox" for="include-suspended"><span>Include suspended cards</span><span class="setting-control">' +
      '<input id="include-suspended" type="checkbox"' +
      (state.include_suspended ? " checked" : "") +
      "></span></label>" +
      '<div class="setting-row"><span>Daily limits</span><span class="setting-control">' +
      '<button type="button" id="open-deck-options">Deck Options</button>' +
      "</span></div>" +
      "</section>" +
      '<section class="panel" aria-labelledby="workload-title">' +
      '<h2 id="workload-title">Upcoming workload</h2>' +
      "<p class=\"muted\">Assumes " +
      number(state.new_limit) +
      " new cards each day.</p>" +
      chart() +
      '<div class="summary-row">' +
      "<div><span>Daily average</span><strong>" +
      number(state.summary.average, 1) +
      "</strong></div>" +
      "<div><span>Peak</span><strong>" +
      number(state.summary.peak) +
      "</strong><span>" +
      escapeHtml(peakDate) +
      "</span></div>" +
      "<div><span>Average time</span><strong>" +
      (state.summary.average_minutes
        ? number(state.summary.average_minutes, 1) + " min"
        : "—") +
      "</strong></div>" +
      "<div><span>Review limit</span><strong>" +
      number(state.review_limit) +
      "</strong></div>" +
      "</div>" +
      warning +
      partial +
      '<p class="assumption">' +
      escapeHtml(state.assumption) +
      "</p>" +
      "</section>";

    root.querySelector("#range-select").addEventListener("change", function (event) {
      applyRange(event.target.value);
    });
    const chartDetail = root.querySelector(".chart-detail");
    root.querySelectorAll(".chart-column").forEach(function (column) {
      column.addEventListener("mouseenter", function () {
        chartDetail.textContent = column.dataset.detail;
      });
      column.addEventListener("mouseleave", function () {
        chartDetail.innerHTML = "&nbsp;";
      });
    });
    root
      .querySelector("#open-deck-options")
      .addEventListener("click", function () {
        pycmd("options");
      });
    root.querySelector("#target-date").addEventListener("click", function () {
      pycmd("choose_target");
    });
    const clearTarget = root.querySelector("#clear-target");
    if (clearTarget) {
      clearTarget.addEventListener("click", function () {
        pycmd("target:");
        updateTarget(null);
      });
    }
    root
      .querySelector("#include-suspended")
      .addEventListener("change", function (event) {
        pycmd("suspended:" + (event.target.checked ? "1" : "0"));
      });
  }

  function updateTarget(value) {
    if (!state) {
      return;
    }
    state.target_date = value || null;
    if (!state.target_date && state.rangeKey === "target") {
      applyRange("30");
      return;
    }
    if (state.status === "ready") {
      if (state.rangeKey === "target") {
        applyRange("target");
        return;
      }
      renderReady();
    }
  }

  function render() {
    root = document.getElementById("deck-progress");
    if (!root) {
      return;
    }
    state = window.SIMPLY_DECK_PROGRESS || { status: "loading" };
    if (!state.rangeKey) {
      state.rangeKey = "30";
    }
    if (state.status === "loading") {
      root.innerHTML =
        '<div class="deck-progress-loading" role="status">Calculating forecast…</div>';
      return;
    }
    if (state.status === "error") {
      root.innerHTML =
        '<div class="deck-progress-error" role="alert"><p>Forecast unavailable</p><p>' +
        escapeHtml(state.error || "The forecast could not be calculated.") +
        "</p></div>";
      return;
    }
    renderReady();
  }

  window.simplyDeckProgressRender = render;
  window.simplyDeckProgressUpdateTarget = updateTarget;

  function onReady() {
    root = document.getElementById("deck-progress");
    if (window.SIMPLY_DECK_PROGRESS) {
      render();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onReady);
  } else {
    onReady();
  }
})();
