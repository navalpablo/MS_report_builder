// Inlined by build.py so each HTML file also works on its own.
const CaseSession = (() => {
  const markerKey = "neuro_case_v1";
  const preferenceKeys = {
    ms_builder_state_v4: ["lang", "activeTab", "patientBarCollapsed"],
    hn_staging_state_v1: ["lang", "patientBarCollapsed"]
  };
  const resetTools = new Map();
  const afterReset = [];
  let current;
  let reloading = false;

  function loadMarker() {
    const raw = localStorage.getItem(markerKey);
    if (raw === null) return { id: null, preferences: {} }; // Existing installations.
    const marker = JSON.parse(raw);
    if (typeof marker.id !== "string" || !marker.id) throw new Error("Invalid case marker");
    return marker;
  }
  try { current = loadMarker(); } catch (_) { /* Storage may be unavailable. */ }

  function draftKey(key, marker) {
    return marker.id === null ? key : key + ".case." + marker.id;
  }
  function readDraft(key, marker) {
    const raw = localStorage.getItem(draftKey(key, marker));
    if (raw) {
      try { return JSON.parse(raw); } catch (_) { /* Unreadable draft. */ }
    }
    return marker.preferences?.[key] || null;
  }
  function reloadCurrent() {
    if (!reloading) {
      reloading = true;
      location.reload();
    }
    return false;
  }
  function isCurrent() {
    try {
      if (!current || reloading) return false;
      if (loadMarker().id === current.id) return true;
      // Another open copy has started a case. Mount its latest draft, including any
      // answers already entered there; resetting here would destroy those answers.
      return reloadCurrent();
    } catch (_) { /* Do not write a draft if its case cannot be verified. */ }
    return false;
  }
  function read(key) {
    try { return isCurrent() ? readDraft(key, current) : null; } catch (_) { return null; }
  }
  function save(key, state) {
    if (!isCurrent()) return;
    const path = draftKey(key, current);
    try {
      localStorage.setItem(path, JSON.stringify(state));
      // A late write can only touch the old case's key. Remove it if a reset raced us.
      if (loadMarker().id !== current.id) {
        localStorage.removeItem(path);
        isCurrent();
      }
    } catch (_) { /* Forms can also be edited in memory. */ }
  }
  function start() {
    if (reloading) return false;
    const previous = current;
    try {
      const marker = loadMarker();
      if (!previous || marker.id !== previous.id) return reloadCurrent();
      const preferences = {};
      for (const [key, names] of Object.entries(preferenceKeys)) {
        const draft = readDraft(key, previous) || {};
        preferences[key] = {};
        for (const name of names) {
          if (Object.hasOwn(draft, name)) preferences[key][name] = draft[name];
        }
      }
      const id = crypto.getRandomValues(new Uint32Array(4)).join("-");
      const next = { id, preferences };
      // One durable write switches both tools, including unmounted tools and legacy
      // drafts. A crash here can never restore the previous case as the new one.
      localStorage.setItem(markerKey, JSON.stringify(next));
      current = next;
    } catch (_) {
      alert(document.documentElement.lang === "en"
        ? "Could not start a new case. Check that browser storage is available and try again."
        : "No se ha podido iniciar un caso nuevo. Comprueba que el almacenamiento del navegador esté disponible y vuelve a intentarlo.");
      return false;
    }

    for (const key of Object.keys(preferenceKeys)) {
      try { localStorage.removeItem(draftKey(key, previous)); } catch (_) { /* Already isolated. */ }
    }
    try {
      resetTools.forEach(reset => reset());
      afterReset.forEach(notify => notify());
    } catch (_) {
      // The switch is already durable. Discard the partially reset DOM and block
      // saves until the new page has restored the current case.
      return reloadCurrent();
    }
    return true;
  }

  window.addEventListener("storage", event => {
    if (event.key === markerKey || event.key === null) isCurrent();
  });
  window.addEventListener("pageshow", isCurrent); // Includes back/forward cache restores.
  window.addEventListener("focus", isCurrent);
  return {
    register(key, reset) { resetTools.set(key, reset); },
    onReset(notify) { afterReset.push(notify); },
    read, save, isCurrent, start
  };
})();
