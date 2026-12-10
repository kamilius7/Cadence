/* ==========================================================================
   Cadence — dashboard behaviour (progressive enhancement)
   Everything works without JS (forms post, page re-renders); with JS we add
   optimistic check-ins, live rings, filters, dialogs and preferences.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  /* ---------------------------------------------------------------- toast */
  const toastEl = $(".toast");
  let toastTimer;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2600);
  }

  /* ---------------------------------------------------------------- prefs */
  const prefs = {
    theme: localStorage.getItem("cadence.theme") || "system",
    sound: localStorage.getItem("cadence.sound") === "1",
    motion: localStorage.getItem("cadence.motion") !== "0",
  };

  function applyTheme(mode) {
    prefs.theme = mode;
    localStorage.setItem("cadence.theme", mode);
    const dark =
      mode === "dark" ||
      (mode === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    $$("[data-theme-option]").forEach((b) =>
      b.classList.toggle("active", b.dataset.themeOption === mode)
    );
  }

  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
    if (prefs.theme === "system") applyTheme("system");
  });

  $("#theme-quick")?.addEventListener("click", () => {
    const dark = document.documentElement.dataset.theme === "dark";
    applyTheme(dark ? "light" : "dark");
    toast(dark ? "Hello, light." : "Soft dark, on.");
  });

  $$("[data-theme-option]").forEach((btn) =>
    btn.addEventListener("click", () => applyTheme(btn.dataset.themeOption))
  );

  function applyMotion() {
    document.body.classList.toggle("reduce-motion", !prefs.motion);
  }

  /* soft feedback tick — tiny WebAudio blip, no assets */
  let audioCtx;
  function tick() {
    if (!prefs.sound) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(660, audioCtx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(880, audioCtx.currentTime + 0.07);
      gain.gain.setValueAtTime(0.06, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.12);
      osc.connect(gain).connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.13);
    } catch (e) { /* audio unavailable */ }
  }

  /* settings switches */
  $$("[data-setting]").forEach((btn) => {
    const key = btn.dataset.setting;
    if (key === "sound") {
      btn.classList.toggle("active", prefs.sound);
      btn.setAttribute("aria-checked", String(prefs.sound));
    }
    if (key === "motion") {
      btn.classList.toggle("active", prefs.motion);
      btn.setAttribute("aria-checked", String(prefs.motion));
    }
    btn.addEventListener("click", () => {
      const on = !btn.classList.contains("active");
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-checked", String(on));
      if (key === "sound") {
        prefs.sound = on;
        localStorage.setItem("cadence.sound", on ? "1" : "0");
        if (on) tick();
      }
      if (key === "motion") {
        prefs.motion = on;
        localStorage.setItem("cadence.motion", on ? "1" : "0");
        applyMotion();
      }
    });
  });

  applyTheme(prefs.theme);
  applyMotion();

  /* ------------------------------------------------------------- dialogs */
  $$("[data-open-panel]").forEach((btn) =>
    btn.addEventListener("click", () => {
      const dialog = document.getElementById(btn.dataset.openPanel);
      if (dialog && !dialog.open) dialog.showModal();
    })
  );
  $$("[data-close-panel]").forEach((btn) =>
    btn.addEventListener("click", () => btn.closest("dialog")?.close())
  );
  $$("dialog.neo-dialog").forEach((dialog) =>
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    })
  );

  /* ---------------------------------------------------------------- time */
  function refreshTimeLeft() {
    const now = new Date();
    const midnight = new Date(now);
    midnight.setHours(24, 0, 0, 0);
    const mins = Math.max(0, Math.round((midnight - now) / 60000));
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    const label = h > 0 ? `${h}h ${m}m` : `${m}m`;
    $$("[data-today-left]").forEach((el) => {
      el.textContent = el.closest(".at-risk") ? label : label;
    });
    $$("[data-day-progress]").forEach((el) => {
      const dayMs = 24 * 60 * 60 * 1000;
      const elapsed = Math.min(1, (now - new Date(now).setHours(0, 0, 0, 0)) / dayMs);
      el.style.width = `${Math.round(elapsed * 100)}%`;
    });
  }
  refreshTimeLeft();
  setInterval(refreshTimeLeft, 30000);

  /* -------------------------------------------------------------- checkin */
  const csrf = () => $("[name=csrfmiddlewaretoken]")?.value || "";

  async function postJSON(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: {
        "X-CSRFToken": csrf(),
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(body || {}),
    });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || "Request failed");
    return res.json();
  }

  const STATE_LABEL = {
    done: "✓",
    "today-done": "✓",
    rest: "·",
  };

  function applyWeek(card, week) {
    week.forEach((day) => {
      const pill = card.querySelector(`[data-day][data-date="${day.date}"]`);
      if (!pill) return;
      pill.className = `day-pill state-${day.state}`;
      const glyph = pill.querySelector(".day-glyph");
      if (glyph) {
        glyph.textContent = STATE_LABEL[day.state] ?? day.day_num;
      }
      pill.disabled = !day.due || day.state === "future";
      pill.setAttribute(
        "aria-label",
        `${day.label} ${day.day_num} — ${
          STATE_LABEL[day.state]
            ? "completed, tap to undo"
            : day.state === "rest"
            ? "rest day"
            : day.state === "future"
            ? "upcoming"
            : "tap to mark done"
        }`
      );
    });
  }

  function applyProgress(progress) {
    $$("[data-done-count]").forEach((el) => (el.textContent = progress.done));
    $$("[data-ring-pct]").forEach((el) => (el.textContent = `${progress.percent}%`));
    $$("[data-ring] .ring-value").forEach((c) => {
      c.style.strokeDasharray = `${progress.percent} 100`;
    });
  }

  function applyBars(bars) {
    bars.forEach((bar) => {
      const el = $(`[data-bars] [data-bar-date="${bar.date}"] i`);
      if (el) el.style.height = `${bar.is_future ? 8 : Math.max(4, bar.percent)}%`;
    });
  }

  async function toggleCheckin(card, date, done) {
    const id = card.dataset.id;
    const pill = card.querySelector(`[data-day][data-date="${date}"]`);
    const wasDone = pill?.classList.contains("state-done") || pill?.classList.contains("state-today-done");
    const wantsDone = done !== undefined ? done : !wasDone;

    // optimistic flip
    if (pill) {
      pill.classList.toggle("state-done", wantsDone && !pill.classList.contains("state-today-open"));
      pill.classList.toggle("state-today-done", wantsDone);
      pill.classList.toggle("state-missed", !wantsDone);
    }
    if (wantsDone) { tick(); }

    try {
      const data = await postJSON(`/habits/${id}/checkin`, { date, done: wantsDone });
      const card2 = document.querySelector(`[data-habit-card][data-id="${data.habit_id}"]`) || card;
      applyWeek(card2, data.week);
      applyProgress(data.progress);
      applyBars(data.bars);

      const streakNum = card2.querySelector("[data-streak-num]");
      if (streakNum) streakNum.textContent = data.streak;

      const checkBtn = card2.querySelector("[data-check]");
      const isToday = date === checkBtn?.dataset.date || !date;
      if (checkBtn && (isToday || data.done_today !== undefined)) {
        checkBtn.classList.toggle("done", data.done_today);
        checkBtn.setAttribute("aria-pressed", String(data.done_today));
      }
      card2.classList.toggle("is-done", data.done_today);
      card2.classList.add("pulse");
      setTimeout(() => card2.classList.remove("pulse"), 650);

      toast(
        data.done
          ? `“${card2.dataset.name}” is in the rhythm.`
          : `“${card2.dataset.name}” reopened — no pressure.`
      );
    } catch (err) {
      // rollback
      if (pill) {
        pill.classList.toggle("state-done", wasDone);
        pill.classList.toggle("state-today-done", wasDone);
        pill.classList.toggle("state-missed", !wasDone);
      }
      toast(err.message || "Could not save that — try again.");
    }
  }

  /* delegated card interactions (works for AJAX-added cards too) */
  document.addEventListener("click", (e) => {
    const dayPill = e.target.closest("[data-day]");
    if (dayPill && !dayPill.disabled) {
      const card = dayPill.closest("[data-habit-card]");
      toggleCheckin(card, dayPill.dataset.date);
      return;
    }

    const checkBtn = e.target.closest("[data-check]");
    if (checkBtn && !checkBtn.disabled) {
      const card = checkBtn.closest("[data-habit-card]");
      const todayISO = new Date().toLocaleDateString("en-CA");
      toggleCheckin(card, card.querySelector(`[data-day][data-date="${todayISO}"]`)?.dataset.date || todayISO);
      return;
    }

    const goto = e.target.closest("[data-goto-habit]");
    if (goto) {
      const card = document.querySelector(`[data-habit-card][data-id="${goto.dataset.gotoHabit}"]`);
      if (card) {
        card.scrollIntoView({ behavior: prefs.motion ? "smooth" : "auto", block: "center" });
        card.classList.add("pulse");
        setTimeout(() => card.classList.remove("pulse"), 700);
        card.querySelector("[data-check]")?.focus({ preventScroll: true });
      }
      return;
    }

    /* two-step archive */
    const archiveBtn = e.target.closest("[data-archive]");
    if (archiveBtn) {
      const card = archiveBtn.closest("[data-habit-card]");
      if (!archiveBtn.classList.contains("armed")) {
        document.querySelectorAll("[data-archive].armed").forEach((b) => disarm(b));
        archiveBtn.classList.add("armed");
        archiveBtn.textContent = "Sure?";
        setTimeout(() => disarm(archiveBtn), 3200);
        return;
      }
      fetch(`/habits/${card.dataset.id}/archive`, {
        method: "POST",
        headers: { "X-CSRFToken": csrf() },
      })
        .then((r) => r.json())
        .then((data) => {
          if (!data.ok) throw new Error("Could not archive");
          card.style.opacity = "0";
          card.style.transform = "scale(0.96)";
          setTimeout(() => {
            card.remove();
            applyProgress(data.progress);
            toast(`“${card.dataset.name}” archived — find it in the admin.`);
          }, 220);
        })
        .catch((err) => toast(err.message));
      return;
    }
    document.querySelectorAll("[data-archive].armed").forEach((b) => disarm(b));
  });

  function disarm(btn) {
    btn.classList.remove("armed");
    btn.innerHTML =
      '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 4.5h11M4 4.5v8a1.5 1.5 0 0 0 1.5 1.5h5A1.5 1.5 0 0 0 12 12.5v-8M6.5 7.5v4M9.5 7.5v4M6.5 2.5h3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
  }

  /* -------------------------------------------------------------- filters */
  const filterState = { category: "all", time: "all" };

  function applyFilters() {
    let visible = 0;
    $$("[data-habit-card]").forEach((card) => {
      const okCat =
        filterState.category === "all" || card.dataset.category === filterState.category;
      const okTime = filterState.time === "all" || card.dataset.time === filterState.time;
      const show = okCat && okTime;
      card.classList.toggle("is-hidden", !show);
      if (show) visible += 1;
    });
    const emptyNote = $("[data-filter-empty]");
    if (emptyNote) emptyNote.hidden = visible !== 0;
    const emptyState = $("[data-empty]");
    if (emptyState) emptyState.hidden = visible !== 0 || $$("[data-habit-card]").length > 0;
  }

  $$("[data-filter-group]").forEach((group) => {
    group.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-filter]");
      if (!btn) return;
      group.querySelectorAll("[data-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      filterState[group.dataset.filterGroup] = btn.dataset.filter;
      applyFilters();
    });
  });

  /* ------------------------------------------------------------- composer */
  const form = $("#habit-form");
  const formId = $("[data-form-id]");
  const submitLabel = $("[data-submit-label]");
  const cancelEdit = $("[data-cancel-edit]");
  const composerEyebrow = $("[data-composer-eyebrow]");
  const composerTitle = $("[data-composer-title]");

  function setRadio(name, value) {
    $$(`[name="${name}"]`).forEach((r) => (r.checked = r.value === value));
  }

  function showWeekdayRow() {
    const row = $("[data-weekday-row]");
    if (!row) return;
    const freq = $('[name="frequency"]:checked')?.value;
    row.hidden = freq !== "custom";
  }

  $$("[data-freq]").forEach((r) => r.addEventListener("change", showWeekdayRow));

  function startEdit(card) {
    formId.value = card.dataset.id;
    $("#habit-name").value = card.dataset.name || "";
    $("#habit-desc").value = card.dataset.desc || "";
    setRadio("emoji", card.dataset.emoji || "✨");
    setRadio("category", card.dataset.category || "personal");
    setRadio("time_of_day", card.dataset.time || "anytime");
    setRadio("frequency", card.dataset.frequency || "daily");
    $$('[name="weekday"]').forEach((c) => {
      c.checked = (card.dataset.weekdays || "").split(",").includes(c.value);
    });
    showWeekdayRow();
    submitLabel.textContent = "Save changes";
    cancelEdit.hidden = false;
    composerEyebrow.textContent = "Editing a ritual";
    composerTitle.textContent = `Tune “${card.dataset.name}”.`;
    $("#composer").scrollIntoView({ behavior: prefs.motion ? "smooth" : "auto", block: "center" });
    $("#habit-name").focus({ preventScroll: true });
  }

  function resetForm() {
    form.reset();
    formId.value = "";
    submitLabel.textContent = "Add habit";
    cancelEdit.hidden = true;
    composerEyebrow.textContent = "A new ritual?";
    composerTitle.textContent = "Keep the list honest.";
    showWeekdayRow();
  }

  cancelEdit?.addEventListener("click", () => {
    resetForm();
    toast("Edit cancelled.");
  });

  document.addEventListener("click", (e) => {
    const editBtn = e.target.closest("[data-edit]");
    if (editBtn) startEdit(editBtn.closest("[data-habit-card]"));
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const data = new FormData(form);
    if (formId.value) data.set("habit_id", formId.value);
    const weekdayValues = data.getAll("weekday");
    data.set("weekdays", weekdayValues.join(","));

    const isEdit = Boolean(formId.value);
    const url = isEdit ? `/habits/${formId.value}/update` : "/habits/add";
    const btn = form.querySelector("[data-submit]");
    btn.disabled = true;

    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "X-CSRFToken": csrf(), Accept: "application/json" },
        body: data,
      });
      const payload = await res.json();
      if (!payload.ok) throw new Error(payload.error || "Could not save.");

      const grid = $("#habit-grid");
      const tmp = document.createElement("div");
      tmp.innerHTML = payload.card_html.trim();
      const newCard = tmp.firstElementChild;

      if (isEdit) {
        const old = document.querySelector(`[data-habit-card][data-id="${payload.habit_id}"]`);
        old?.replaceWith(newCard);
        toast("Ritual updated.");
      } else {
        grid.appendChild(newCard);
        const emptyState = $("[data-empty]");
        if (emptyState) emptyState.hidden = true;
        toast(`“${newCard.dataset.name}” added — welcome.`);
        newCard.scrollIntoView({ behavior: prefs.motion ? "smooth" : "auto", block: "nearest" });
        newCard.classList.add("pulse");
        setTimeout(() => newCard.classList.remove("pulse"), 650);
      }
      if (payload.progress) applyProgress(payload.progress);
      resetForm();
      applyFilters();
    } catch (err) {
      toast(err.message || "Could not save — check the fields.");
    } finally {
      btn.disabled = false;
    }
  });

  /* --------------------------------------------------------------- reseed */
  const reseedBtn = $("[data-reseed]");
  reseedBtn?.addEventListener("click", () => {
    if (!reseedBtn.classList.contains("armed")) {
      reseedBtn.classList.add("armed");
      reseedBtn.textContent = "This wipes your data — sure?";
      setTimeout(() => {
        reseedBtn.classList.remove("armed");
        reseedBtn.textContent = "Reset demo data";
      }, 3600);
      return;
    }
    fetch("/habits/reseed", {
      method: "POST",
      headers: { "X-CSRFToken": csrf() },
    })
      .then((r) => r.json())
      .then(() => {
        toast("Demo rhythm restored.");
        setTimeout(() => location.reload(), 600);
      })
      .catch(() => toast("Could not reset — try again."));
  });

  /* ------------------------------------------------------------ shortcuts */
  let chord = false;
  document.addEventListener("keydown", (e) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || "");
    if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "g") {
      chord = true;
      setTimeout(() => (chord = false), 900);
      return;
    }
    if (chord && e.key === "a") {
      chord = false;
      $("#composer")?.scrollIntoView({ behavior: prefs.motion ? "smooth" : "auto", block: "center" });
      $("#habit-name")?.focus({ preventScroll: true });
      return;
    }
    chord = false;
    if (e.key === "t") $("#theme-quick")?.click();
  });
})();
