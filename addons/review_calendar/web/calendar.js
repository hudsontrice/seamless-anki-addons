/* global pycmd */
(function () {
  "use strict";

  const WEEKDAYS = ["S", "M", "T", "W", "T", "F", "S"];
  const WEEKDAY_FULL = [
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
  ];
  const THEMES = [
    { id: "blue", colors: ["#bfdbfe", "#60a5fa", "#3b82f6", "#1d4ed8"] },
    { id: "green", colors: ["#bbf7d0", "#4ade80", "#22c55e", "#15803d"] },
    { id: "teal", colors: ["#99f6e4", "#2dd4bf", "#14b8a6", "#0f766e"] },
    { id: "orange", colors: ["#fed7aa", "#fb923c", "#f97316", "#c2410c"] },
    { id: "rose", colors: ["#fecdd3", "#fb7185", "#f43f5e", "#be123c"] },
    { id: "purple", colors: ["#e9d5ff", "#c084fc", "#a855f7", "#7e22ce"] },
  ];
  let settingsMenuOpen = false;
  let openThemeMenu = "";

  function readState() {
    if (window.SIMPLY_REVIEW_CALENDAR) {
      return window.SIMPLY_REVIEW_CALENDAR;
    }
    const el = document.getElementById("simply-review-calendar-data");
    if (!el) {
      return null;
    }
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return null;
    }
  }

  function escapeHtml(value) {
    const span = document.createElement("span");
    span.textContent = String(value == null ? "" : value);
    return span.innerHTML;
  }

  function number(value) {
    return new Intl.NumberFormat(undefined).format(Number(value || 0));
  }

  function displayDate(iso) {
    const parsed = new Date(iso + "T12:00:00");
    return new Intl.DateTimeFormat(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
    }).format(parsed);
  }

  function shortMonth(iso) {
    const parsed = new Date(iso + "T12:00:00");
    return new Intl.DateTimeFormat(undefined, { month: "short" }).format(parsed);
  }

  function yearOf(iso) {
    return Number(iso.slice(0, 4));
  }

  function monthIndex(iso) {
    return yearOf(iso) * 12 + Number(iso.slice(5, 7));
  }

  function shortYear(iso) {
    return "ʼ" + String(yearOf(iso)).slice(-2);
  }

  function intensity(count, maxCount) {
    if (count <= 0 || maxCount <= 0) {
      return 0;
    }
    const ratio = count / maxCount;
    if (ratio <= 0.25) return 1;
    if (ratio <= 0.5) return 2;
    if (ratio <= 0.75) return 3;
    return 4;
  }

  function weekdayIndex(iso) {
    return new Date(iso + "T12:00:00").getDay();
  }

  function buildWeeks(days, weekStart) {
    if (!days.length) {
      return [];
    }
    const startPad = (weekdayIndex(days[0].date) - weekStart + 7) % 7;
    const cells = [];
    for (let i = 0; i < startPad; i++) {
      cells.push(null);
    }
    days.forEach(function (day) {
      cells.push(day);
    });
    while (cells.length % 7) {
      cells.push(null);
    }
    const weeks = [];
    for (let i = 0; i < cells.length; i += 7) {
      weeks.push(cells.slice(i, i + 7));
    }
    return weeks;
  }

  function firstDay(week) {
    return week.find(function (day) {
      return day;
    });
  }

  function monthLabels(weeks) {
    const labels = [];
    let previousMonth = "";
    let previousYear = null;
    weeks.forEach(function (week) {
      const first = firstDay(week);
      if (!first) {
        labels.push({ text: "", yearMark: "" });
        return;
      }
      const label = shortMonth(first.date);
      const year = yearOf(first.date);
      if (label === previousMonth && year === previousYear) {
        labels.push({ text: "", yearMark: "" });
        return;
      }
      const yearChanged = previousYear !== null && year !== previousYear;
      labels.push({
        text: label,
        yearMark: yearChanged ? shortYear(first.date) : "",
      });
      previousMonth = label;
      previousYear = year;
    });
    const minGap = 3;
    let lastLabeled = -minGap;
    return labels.map(function (entry, index) {
      if (!entry.text) {
        return entry;
      }
      if (index - lastLabeled < minGap && !entry.yearMark) {
        return { text: "", yearMark: "" };
      }
      lastLabeled = index;
      return entry;
    });
  }

  function weekStartsNewYear(weeks) {
    return weeks.map(function (week, index) {
      if (index === 0) {
        return false;
      }
      const day = firstDay(week);
      const prev = firstDay(weeks[index - 1]);
      if (!day || !prev) {
        return false;
      }
      return yearOf(day.date) !== yearOf(prev.date);
    });
  }

  function themeById(id) {
    for (let i = 0; i < THEMES.length; i++) {
      if (THEMES[i].id === id) {
        return THEMES[i];
      }
    }
    return THEMES[0];
  }

  function renderSwatches(colors) {
    return (
      '<span class="simply-rc-swatches" aria-hidden="true">' +
      colors
        .map(function (color) {
          return '<i style="background:' + color + '"></i>';
        })
        .join("") +
      "</span>"
    );
  }

  function renderStat(label, value) {
    return (
      '<div class="simply-rc-stat"><span>' +
      escapeHtml(label) +
      "</span><strong>" +
      value +
      "</strong></div>"
    );
  }

  function renderStats(stats) {
    return (
      '<div class="simply-rc-stats">' +
      renderStat(
        "Current streak",
        number(stats.streak_current) +
          " day" +
          (stats.streak_current === 1 ? "" : "s"),
      ) +
      renderStat(
        "Longest streak",
        number(stats.streak_longest) +
          " day" +
          (stats.streak_longest === 1 ? "" : "s"),
      ) +
      renderStat("Days learned", number(stats.percent_active) + "%") +
      renderStat("Daily average", number(stats.daily_average)) +
      "</div>"
    );
  }

  function renderThemePicker(state, key, label, fallback) {
    const current = themeById(state[key] || fallback);
    const isOpen = openThemeMenu === key;
    const options = THEMES.map(function (theme) {
      return (
        '<button type="button" class="simply-rc-theme-option' +
        (theme.id === current.id ? " is-active" : "") +
        '" role="option" data-config="' +
        key +
        '" data-value="' +
        theme.id +
        '" aria-selected="' +
        (theme.id === current.id ? "true" : "false") +
        '">' +
        renderSwatches(theme.colors) +
        "</button>"
      );
    }).join("");
    return (
      '<div class="simply-rc-theme-picker' +
      (isOpen ? " is-open" : "") +
      '" data-theme-key="' +
      key +
      '">' +
      '<button type="button" class="simply-rc-theme-toggle" aria-haspopup="listbox" aria-expanded="' +
      (isOpen ? "true" : "false") +
      '" title="' +
      escapeHtml(label) +
      '">' +
      '<span class="simply-rc-theme-label">' +
      escapeHtml(label) +
      "</span>" +
      renderSwatches(current.colors) +
      '<span class="simply-rc-theme-caret">▾</span>' +
      "</button>" +
      '<div class="simply-rc-theme-menu" role="listbox"' +
      (isOpen ? "" : " hidden") +
      ">" +
      options +
      "</div></div>"
    );
  }

  function renderSettings(state) {
    const rangeMode = state.range_mode === "year" ? "year" : "rolling";
    return (
      '<div class="simply-rc-settings' +
      (settingsMenuOpen ? " is-open" : "") +
      '">' +
      '<span class="simply-rc-settings-toggle" role="button" tabindex="0" aria-expanded="' +
      (settingsMenuOpen ? "true" : "false") +
      '" aria-label="Calendar display options" title="Display options">' +
      '<img src="/_anki/imgs/gears.svg" class="gears" alt="">' +
      "</span>" +
      '<div class="simply-rc-settings-menu"' +
      (settingsMenuOpen ? "" : " hidden") +
      ">" +
      '<div class="simply-rc-settings-group">Display</div>' +
      '<label><input type="checkbox" data-config="show_months"' +
      (state.show_months ? " checked" : "") +
      "> Months</label>" +
      '<label><input type="checkbox" data-config="show_weekdays"' +
      (state.show_weekdays ? " checked" : "") +
      "> Weekdays</label>" +
      '<label><input type="checkbox" data-config="show_stats"' +
      (state.show_stats ? " checked" : "") +
      "> Stats</label>" +
      '<div class="simply-rc-settings-group">Range</div>' +
      '<label><input type="radio" name="simply-rc-range" data-config="range_mode" value="rolling"' +
      (rangeMode === "rolling" ? " checked" : "") +
      "> Rolling</label>" +
      '<label><input type="radio" name="simply-rc-range" data-config="range_mode" value="year"' +
      (rangeMode === "year" ? " checked" : "") +
      "> Year</label>" +
      '<div class="simply-rc-settings-group">Appearance</div>' +
      '<label><input type="checkbox" data-config="alternate_months"' +
      (state.alternate_months ? " checked" : "") +
      "> Alternating months</label>" +
      '<label><input type="checkbox" data-config="show_simulate_target"' +
      (state.show_simulate_target ? " checked" : "") +
      "> Simulate target</label>" +
      renderThemePicker(state, "color_theme", "Reviews", "blue") +
      renderThemePicker(state, "due_theme", "Due", "orange") +
      "</div></div>"
    );
  }

  function bindSettings(root, state) {
    const settings = root.querySelector(".simply-rc-settings");
    const toggle = root.querySelector(".simply-rc-settings-toggle");
    const menu = root.querySelector(".simply-rc-settings-menu");

    function syncThemeMenus() {
      root.querySelectorAll(".simply-rc-theme-picker").forEach(function (picker) {
        const isOpen = openThemeMenu === picker.dataset.themeKey;
        const pickerMenu = picker.querySelector(".simply-rc-theme-menu");
        const pickerToggle = picker.querySelector(".simply-rc-theme-toggle");
        picker.classList.toggle("is-open", isOpen);
        if (pickerMenu) {
          if (isOpen) {
            pickerMenu.removeAttribute("hidden");
          } else {
            pickerMenu.setAttribute("hidden", "");
          }
        }
        if (pickerToggle) {
          pickerToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
        }
      });
    }

    function setMenuOpen(open) {
      settingsMenuOpen = open;
      if (!open) {
        openThemeMenu = "";
      }
      if (open) {
        settings.classList.add("is-open");
        menu.removeAttribute("hidden");
      } else {
        settings.classList.remove("is-open");
        menu.setAttribute("hidden", "");
        syncThemeMenus();
      }
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }

    function setThemeMenuOpen(key, open) {
      openThemeMenu = open ? key : "";
      syncThemeMenus();
    }

    toggle.addEventListener("click", function (event) {
      event.stopPropagation();
      setMenuOpen(menu.hasAttribute("hidden"));
    });
    toggle.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        event.stopPropagation();
        setMenuOpen(menu.hasAttribute("hidden"));
      }
    });

    root.querySelectorAll(".simply-rc-theme-toggle").forEach(function (themeToggle) {
      themeToggle.addEventListener("click", function (event) {
        event.stopPropagation();
        const picker = themeToggle.closest(".simply-rc-theme-picker");
        const key = picker && picker.dataset.themeKey;
        if (!key) {
          return;
        }
        setThemeMenuOpen(key, openThemeMenu !== key);
      });
    });

    root.querySelectorAll(".simply-rc-settings-menu input").forEach(function (input) {
      input.addEventListener("change", function () {
        const key = input.dataset.config;
        let value;
        if (input.type === "radio") {
          value = input.value;
          state[key] = value;
        } else {
          value = input.checked ? "1" : "0";
          state[key] = input.checked;
        }
        settingsMenuOpen = true;
        window.SIMPLY_REVIEW_CALENDAR = state;
        pycmd("simplyReviewCalendarConfig:" + key + "=" + value);
        if (key === "range_mode" || key === "show_simulate_target") {
          return;
        }
        renderReady(root, state);
      });
    });

    root.querySelectorAll(".simply-rc-theme-option").forEach(function (button) {
      button.addEventListener("click", function (event) {
        event.stopPropagation();
        const key = button.dataset.config;
        const value = button.dataset.value;
        if (!key || !value) {
          return;
        }
        state[key] = value;
        settingsMenuOpen = true;
        openThemeMenu = "";
        window.SIMPLY_REVIEW_CALENDAR = state;
        pycmd("simplyReviewCalendarConfig:" + key + "=" + value);
        renderReady(root, state);
      });
    });

    if (!root.dataset.settingsOutsideBound) {
      root.dataset.settingsOutsideBound = "1";
      document.addEventListener("click", function (event) {
        const liveRoot = document.getElementById("simply-review-calendar");
        if (!liveRoot) {
          return;
        }
        const liveSettings = liveRoot.querySelector(".simply-rc-settings");
        if (!liveSettings || !liveSettings.classList.contains("is-open")) {
          return;
        }
        if (liveSettings.contains(event.target)) {
          return;
        }
        settingsMenuOpen = false;
        openThemeMenu = "";
        liveSettings.classList.remove("is-open");
        const liveMenu = liveSettings.querySelector(".simply-rc-settings-menu");
        const liveToggle = liveSettings.querySelector(".simply-rc-settings-toggle");
        if (liveMenu) {
          liveMenu.setAttribute("hidden", "");
        }
        if (liveToggle) {
          liveToggle.setAttribute("aria-expanded", "false");
        }
        liveSettings.querySelectorAll(".simply-rc-theme-picker").forEach(function (picker) {
          picker.classList.remove("is-open");
          const pickerMenu = picker.querySelector(".simply-rc-theme-menu");
          const pickerToggle = picker.querySelector(".simply-rc-theme-toggle");
          if (pickerMenu) {
            pickerMenu.setAttribute("hidden", "");
          }
          if (pickerToggle) {
            pickerToggle.setAttribute("aria-expanded", "false");
          }
        });
      });
    }
  }

  function renderReady(root, state) {
    const weekStart = Number(state.week_start || 1) % 7;
    const showMonths = !!state.show_months;
    const showWeekdays = !!state.show_weekdays;
    const showStats = !!state.show_stats;
    const alternateMonths = !!state.alternate_months;
    const theme = themeById(state.color_theme || "blue");
    const dueTheme = themeById(state.due_theme || "orange");
    const weeks = buildWeeks(state.days || [], weekStart);
    const labels = monthLabels(weeks);
    const yearStarts = weekStartsNewYear(weeks);
    const maxCount = Math.max(1, Number(state.max_count || 1));
    const weekdayOrder = [];
    for (let i = 0; i < 7; i++) {
      weekdayOrder.push((weekStart + i) % 7);
    }

    const weekdayHtml = showWeekdays
      ? weekdayOrder
          .map(function (day) {
            const clickable = [0, 1, 5, 6].indexOf(day) >= 0;
            return (
              '<span class="simply-rc-weekday' +
              (clickable ? " is-clickable" : "") +
              '"' +
              (clickable ? ' role="button" tabindex="0" data-week-start="' + day + '"' : "") +
              ' title="' +
              WEEKDAY_FULL[day] +
              (clickable ? " — set week start" : "") +
              '">' +
              WEEKDAYS[day] +
              "</span>"
            );
          })
          .join("")
      : "";

    const monthsHtml = showMonths
      ? labels
          .map(function (entry, index) {
            const classes = [];
            if (entry.text) {
              classes.push("has-label");
            }
            if (entry.yearMark || yearStarts[index]) {
              classes.push("has-year");
            }
            return (
              '<span' +
              (classes.length ? ' class="' + classes.join(" ") + '"' : "") +
              ">" +
              escapeHtml(entry.text) +
              (entry.yearMark
                ? '<i class="simply-rc-year">' +
                  escapeHtml(entry.yearMark) +
                  "</i>"
                : "") +
              "</span>"
            );
          })
          .join("")
      : "";

    const weeksHtml = weeks
      .map(function (week, weekIndex) {
        return (
          '<div class="simply-rc-week' +
          (yearStarts[weekIndex] ? " year-start" : "") +
          '">' +
          week
            .map(function (day) {
              if (!day) {
                return '<span class="simply-rc-day is-empty"></span>';
              }
              const level = intensity(day.count, maxCount);
              const future = day.kind === "due" || day.offset > 0;
              const targetDates = state.simulate_targets || [];
              const isTarget =
                !!state.show_simulate_target &&
                targetDates.indexOf(day.date) >= 0;
              const parity = monthIndex(day.date) % 2 === 0 ? "month-a" : "month-b";
              const unit = future ? " due" : " reviewed";
              const title =
                displayDate(day.date) +
                ": " +
                number(day.count) +
                unit +
                (isTarget ? " · Simulate target" : "");
              const clickable =
                state.open_browser_on_click && day.count > 0 && day.offset <= 0;
              return (
                '<span class="simply-rc-day level-' +
                level +
                " " +
                parity +
                (future ? " is-future" : "") +
                (day.offset === 0 ? " is-today" : "") +
                (isTarget ? " is-target" : "") +
                (clickable ? " is-clickable" : "") +
                '"' +
                (clickable ? ' role="button" tabindex="0" data-offset="' + day.offset + '"' : "") +
                ' data-detail="' +
                escapeHtml(title) +
                '" title="' +
                escapeHtml(title) +
                '"></span>'
              );
            })
            .join("") +
          "</div>"
        );
      })
      .join("");

    const gridClasses =
      "simply-rc-grid" +
      (showMonths ? "" : " hide-months") +
      (showWeekdays ? "" : " hide-weekdays");

    root.innerHTML =
      '<div class="simply-rc-panel' +
      (alternateMonths ? " alt-months" : "") +
      '" data-theme="' +
      escapeHtml(theme.id) +
      '" data-due-theme="' +
      escapeHtml(dueTheme.id) +
      '">' +
      renderSettings(state) +
      '<p class="simply-rc-detail" aria-live="polite"></p>' +
      '<div class="' +
      gridClasses +
      '" role="img" aria-label="Review calendar">' +
      (showWeekdays
        ? '<div class="simply-rc-weekdays">' + weekdayHtml + "</div>"
        : "") +
      (showMonths
        ? '<div class="simply-rc-months">' + monthsHtml + "</div>"
        : "") +
      '<div class="simply-rc-weeks">' +
      weeksHtml +
      "</div>" +
      "</div>" +
      '<div class="simply-rc-footer' +
      (showStats ? " has-stats" : "") +
      '">' +
      (showStats ? renderStats(state.stats || {}) : "") +
      '<div class="simply-rc-legend">' +
      "<span>Less</span>" +
      '<i class="level-0"></i><i class="level-1"></i><i class="level-2"></i>' +
      '<i class="level-3"></i><i class="level-4"></i>' +
      "<span>More</span>" +
      "</div>" +
      "</div>" +
      "</div>";

    const detail = root.querySelector(".simply-rc-detail");
    root.querySelectorAll(".simply-rc-day.is-clickable").forEach(function (el) {
      el.addEventListener("mouseenter", function () {
        detail.textContent = el.dataset.detail;
      });
      el.addEventListener("mouseleave", function () {
        detail.textContent = "";
      });
      function browse() {
        pycmd("simplyReviewCalendarBrowse:" + el.dataset.offset);
      }
      el.addEventListener("click", browse);
      el.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          browse();
        }
      });
    });
    root.querySelectorAll(".simply-rc-day[data-detail]").forEach(function (el) {
      if (el.classList.contains("is-clickable")) {
        return;
      }
      el.addEventListener("mouseenter", function () {
        detail.textContent = el.dataset.detail;
      });
      el.addEventListener("mouseleave", function () {
        detail.textContent = "";
      });
    });
    root.querySelectorAll(".simply-rc-weekday.is-clickable").forEach(function (el) {
      function setWeekStart() {
        pycmd("simplyReviewCalendarWeek:" + el.dataset.weekStart);
      }
      el.addEventListener("click", setWeekStart);
      el.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          setWeekStart();
        }
      });
    });

    bindSettings(root, state);
  }

  function render() {
    const root = document.getElementById("simply-review-calendar");
    if (!root) {
      return;
    }
    const state = readState() || { status: "loading" };
    if (state.status === "loading") {
      // Keep an already-painted grid stable while a refresh reloads data.
      if (!root.querySelector(".simply-rc-weeks")) {
        root.innerHTML =
          '<div class="simply-rc-panel">' +
          (settingsMenuOpen ? renderSettings(state) : "") +
          '<div class="simply-rc-loading">Loading calendar…</div>' +
          "</div>";
      }
      if (!root.dataset.loadRequested) {
        root.dataset.loadRequested = "1";
        pycmd(
          "simplyReviewCalendarLoad:" + (root.dataset.view || "deckbrowser"),
        );
      }
      return;
    }
    root.dataset.loadRequested = "";
    if (state.status === "error") {
      root.innerHTML =
        '<div class="simply-rc-error">Calendar unavailable: ' +
        escapeHtml(state.error || "unknown error") +
        "</div>";
      return;
    }
    renderReady(root, state);
  }

  window.simplyReviewCalendarRender = render;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", render);
  } else {
    render();
  }
})();
