#!/usr/bin/env python3
"""
Build index.html — the single-page app that bundles every tool of the site.

Sources (edit these, then run `python3 build.py`):
  ms_builder.html   structured reports (MS, spine, brain) + general templates tab
  hn_staging.html   head and neck TNM staging (AJCC v9 / 8th)

Each tool keeps working on its own. In index.html every tool is mounted in its
own shadow root, so its styles and ids cannot clash with the others, and its
script runs in its own function scope with a `document` that points to that
shadow root. The shell (header, tabs, shared patient data, language) drives the
tools through their own buttons and inputs. All three entry points embed the
same case lifecycle script and can be used as single HTML files.
"""
import datetime
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent

TOOLS = [
    # id, source file, CSS injected into the tool's shadow root to hide what the shell replaces
    ("ms", "ms_builder.html", """
      header.top, .tabbar, #patientBarWrap { display: none !important; }
      .tool-root { background: transparent; }
      .app { padding-top: 4px !important; }
    """),
    ("hn", "hn_staging.html", """
      .brand .brand-left, .brand .lang-toggle, .patient-bar-wrap { display: none !important; }
      .brand { justify-content: flex-end !important; border-bottom: none !important; margin: 0 0 8px 0 !important; padding: 0 !important; }
      .tool-root { background: transparent; font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif; }
      .container { padding-top: 4px !important; }
    """),
]


def extract(path):
    h = path.read_text(encoding="utf-8")
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", h, re.S))
    body = re.search(r"<body[^>]*>(.*)</body>", h, re.S).group(1)
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", body, re.S)
    markup = re.sub(r"<script[^>]*>.*?</script>", "", body, flags=re.S)
    return css, markup, "\n;\n".join(scripts)


def scope_css(css):
    """Page-level selectors become shadow-root selectors."""
    css = css.replace(":root", ":host")
    css = re.sub(r"(?<![\w.#-])html(?![\w-])\s*,\s*body(?![\w-])", ".tool-root", css)
    css = re.sub(r"(?<![\w.#-])body(?![\w-])", ".tool-root", css)
    css = re.sub(r"(?<![\w.#-])html(?![\w-])", ":host", css)
    return css


SHELL_CSS = r"""
  :root {
    --bg: #f7f5f0; --surface: #ffffff; --surface-2: #f1eee6;
    --ink: #1a1a1a; --ink-soft: #5b5b5b; --ink-muted: #8a8580;
    --line: #d9d4c8; --line-soft: #e8e3d8;
    --accent: #2a5d6f; --accent-strong: #1d4a59; --accent-soft: #d8e6ea;
    --radius: 6px;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background: var(--bg); color: var(--ink); font-size: 14px; line-height: 1.5;
  }
  .shell { max-width: 1440px; margin: 0 auto; padding: 22px 28px 0; }
  .shell-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap;
    border-bottom: 1px solid var(--line); padding-bottom: 14px; }
  .shell-title { font-family: 'Newsreader', serif; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; margin: 0; }
  .shell-sub { font-family: 'IBM Plex Mono', monospace; font-size: 11px; color: var(--ink-muted); letter-spacing: 0.04em; margin-top: 4px; }
  .shell-right { display: flex; align-items: center; gap: 18px; }
  .credit { font-size: 12px; color: var(--ink-muted); text-align: right; }
  .credit b { color: var(--ink-soft); font-weight: 600; }
  .lang { display: inline-flex; border: 1px solid var(--line); border-radius: 4px; overflow: hidden; }
  .lang button { border: 0; background: var(--surface); color: var(--ink-soft); font: 500 12px 'IBM Plex Mono', monospace;
    padding: 5px 11px; cursor: pointer; }
  .lang button.on { background: var(--accent); color: #fff; }
  nav.tabs { display: flex; gap: 2px; margin-top: 14px; flex-wrap: wrap; }
  nav.tabs a { text-decoration: none; color: var(--ink-soft); font-weight: 500; padding: 9px 16px 10px;
    border: 1px solid transparent; border-bottom: none; border-radius: var(--radius) var(--radius) 0 0; }
  nav.tabs a:hover { color: var(--accent-strong); background: var(--surface-2); }
  nav.tabs a.on { color: var(--accent-strong); background: var(--surface); border-color: var(--line); }
  .pbar { background: var(--surface); border: 1px solid var(--line); border-radius: 0 var(--radius) var(--radius) var(--radius);
    padding: 10px 14px; display: flex; gap: 14px; align-items: flex-end; flex-wrap: wrap; }
  .pbar.hidden { display: none; }
  .pbar .f { display: flex; flex-direction: column; gap: 3px; }
  .pbar label { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--ink-muted); font-weight: 500; }
  .pbar input, .pbar select { font: inherit; color: var(--ink); background: var(--surface); border: 1px solid var(--line);
    border-radius: 4px; padding: 5px 8px; min-width: 150px; }
  .pbar input:focus, .pbar select:focus { outline: none; border-color: var(--accent); }
  .pbar .f.wide input { min-width: 240px; }
  .pbar .case-actions { margin-left: auto; display: flex; flex-wrap: wrap; gap: 8px; }
  .pbar button { border: 1px solid var(--line); background: var(--surface-2); color: var(--ink-soft);
    border-radius: 4px; padding: 6px 12px; font: inherit; font-size: 12.5px; cursor: pointer; }
  .pbar button:hover { border-color: var(--accent); color: var(--accent-strong); }
  .pbar .new-case { background: var(--accent); border-color: var(--accent); color: #fff; }
  .pbar .new-case:hover { background: var(--accent-strong); color: #fff; }
  .pbar .note { font-size: 11.5px; color: var(--ink-muted); }
  .view { display: none; }
  .view.on { display: block; }
  tool-host { display: block; }
  /* Home */
  .home { max-width: 1100px; margin: 0 auto; padding: 26px 28px 40px; }
  .home h2 { font-family: 'Newsreader', serif; font-weight: 600; font-size: 21px; margin: 0 0 4px; }
  .home p.lead { color: var(--ink-soft); margin: 0 0 22px; max-width: 760px; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
  .card { display: block; text-decoration: none; color: inherit; background: var(--surface); border: 1px solid var(--line);
    border-radius: var(--radius); padding: 18px 18px 16px; transition: border-color .15s, box-shadow .15s; }
  .card:hover { border-color: var(--accent); box-shadow: 0 4px 14px rgba(20,16,8,.06); }
  .card .k { font: 500 10.5px 'IBM Plex Mono', monospace; letter-spacing: .06em; text-transform: uppercase; color: var(--accent); }
  .card h3 { font-family: 'Newsreader', serif; font-size: 19px; font-weight: 600; margin: 6px 0 6px; }
  .card p { margin: 0; color: var(--ink-soft); font-size: 13px; }
  .card ul { margin: 10px 0 0; padding-left: 18px; color: var(--ink-soft); font-size: 12.5px; }
  .home .small { margin-top: 26px; font-size: 12px; color: var(--ink-muted); border-top: 1px solid var(--line-soft); padding-top: 12px; }
  .home .small a { color: var(--accent); }
  @media (max-width: 720px) { .shell { padding: 14px 14px 0; } .shell-title { font-size: 22px; } .home { padding: 18px 14px; } }
  @media print {
    .shell, .home { display: none !important; }
    body { background: #fff; }
  }
"""

SHELL_HTML = r"""
<div class="shell" id="shell">
  <div class="shell-head">
    <div>
      <h1 class="shell-title" data-t="title">Informes estructurados de neurorradiología</h1>
      <div class="shell-sub" data-t="subtitle">Informes guiados · plantillas · estadificación TNM</div>
    </div>
    <div class="shell-right">
      <div class="credit"><span data-t="by">Creado por</span> <b>Pablo Naval Baudín</b></div>
      <div class="lang" role="group" aria-label="Idioma / Language">
        <button type="button" data-lang="es" class="on">ES</button>
        <button type="button" data-lang="en">EN</button>
      </div>
    </div>
  </div>
  <nav class="tabs" id="tabs">
    <a href="#inicio" data-view="inicio" data-t="tab_home">Inicio</a>
    <a href="#informes" data-view="informes" data-t="tab_reports">Informes guiados</a>
    <a href="#plantillas" data-view="plantillas" data-t="tab_templates">Plantillas</a>
    <a href="#cabeza-cuello" data-view="cabeza-cuello" data-t="tab_hn">Cabeza y cuello (TNM)</a>
  </nav>
  <div class="pbar hidden" id="pbar">
    <div class="f wide"><label for="sName" data-t="p_name">Paciente</label><input id="sName" type="text" autocomplete="off"></div>
    <div class="f"><label for="sId" data-t="p_id">NHC / ID</label><input id="sId" type="text" autocomplete="off"></div>
    <div class="f"><label for="sDate" data-t="p_date">Fecha del estudio</label><input id="sDate" type="date"></div>
    <div class="f" id="fPrevBrain"><label for="sPrevBrain" data-t="p_prevbrain">Fecha previa (cerebro)</label><input id="sPrevBrain" type="date"></div>
    <div class="f" id="fPrevSpine"><label for="sPrevSpine" data-t="p_prevspine">Fecha previa (columna)</label><input id="sPrevSpine" type="date"></div>
    <div class="f" id="fModality"><label for="sModality" data-t="p_modality">Modalidad</label>
      <select id="sModality"><option value="">—</option><option value="mri" data-t="m_mri">RM</option><option value="ct" data-t="m_ct">TC</option>
        <option value="ct_mri" data-t="m_ctmri">TC + RM</option><option value="petct">PET-TC</option><option value="petmri">PET-RM</option></select></div>
    <div class="case-actions">
      <button type="button" id="sClear" data-t="p_clear">Borrar solo nombre y NHC</button>
      <button type="button" class="new-case" id="sNewCase" data-t="p_new_case">Nuevo caso</button>
    </div>
  </div>
</div>

<section class="view" id="view-inicio">
  <div class="home">
    <h2 data-t="home_h">Herramientas</h2>
    <p class="lead" data-t="home_lead">Elige una herramienta. Los datos del paciente y el idioma se comparten entre todas, y cada formulario se guarda en este navegador.</p>
    <div class="cards">
      <a class="card" href="#informes">
        <div class="k" data-t="c1_k">Formulario guiado</div>
        <h3 data-t="c1_h">Informes guiados</h3>
        <p data-t="c1_p">Formulario que redacta el informe en prosa mientras lo rellenas.</p>
        <ul><li data-t="c1_l1">Esclerosis múltiple: diagnóstico y seguimiento (cerebro y médula)</li>
            <li data-t="c1_l2">Columna lumbar y cervical degenerativa</li>
            <li data-t="c1_l3">Cerebro estándar, deterioro cognitivo, metástasis</li></ul>
      </a>
      <a class="card" href="#plantillas">
        <div class="k" data-t="c2_k">Biblioteca</div>
        <h3 data-t="c2_h">Plantillas</h3>
        <p data-t="c2_p">Plantillas de RM y TC con buscador, alternativas seleccionables y texto libre.</p>
        <ul><li data-t="c2_l1">Cerebro, hipófisis, CAI, órbita, ATM, RM funcional</li>
            <li data-t="c2_l2">Columna y TC de cráneo, columna y cabeza-cuello</li></ul>
      </a>
      <a class="card" href="#cabeza-cuello">
        <div class="k" data-t="c3_k">Estadificación</div>
        <h3 data-t="c3_h">Cabeza y cuello (TNM)</h3>
        <p data-t="c3_p">Cuestionario que calcula T, N, M y estadio, con referencias y casos de ejemplo.</p>
        <ul><li data-t="c3_l1">AJCC v9: nasofaringe, orofaringe VPH, glándula salival</li>
            <li data-t="c3_l2">AJCC 8ª / UICC 9ª: resto de sitios, paratiroides</li></ul>
      </a>
    </div>
    <div class="small">
      <span data-t="privacy">Todo se procesa en tu navegador: no se envía nada a ningún servidor. Herramienta de apoyo; no sustituye al juicio clínico.</span>
      <br><span data-t="standalone">Versiones sueltas:</span> <a href="ms_builder.html">ms_builder.html</a> · <a href="hn_staging.html">hn_staging.html</a> · <a href="instrucciones.txt">instrucciones.txt</a>
      · <span data-t="built">Actualizado</span> __BUILD_DATE__
    </div>
  </div>
</section>
<section class="view" id="view-informes"><tool-host id="host-ms"></tool-host></section>
<section class="view" id="view-cabeza-cuello"><tool-host id="host-hn"></tool-host></section>
"""

# Shell runtime. Runs before the tools (mounts their shadow roots) and again after
# DOMContentLoaded (wiring), which fires after every tool has restored its state.
SHELL_JS_MOUNT = r"""
const __roots = {};
function __mount(id) {
  const host = document.getElementById("host-" + id);
  const root = host.attachShadow({ mode: "open" });
  root.appendChild(document.getElementById("tpl-" + id).content.cloneNode(true));
  __roots[id] = root;
}
/* `document` as seen by a tool: lookups go to its shadow root, everything else to the page. */
function __toolDoc(id) {
  const root = __roots[id], d = window.document;
  return {
    getElementById: (x) => root.getElementById(x),
    querySelector: (s) => root.querySelector(s),
    querySelectorAll: (s) => root.querySelectorAll(s),
    createElement: (t, o) => d.createElement(t, o),
    createElementNS: (n, t) => d.createElementNS(n, t),
    createTextNode: (t) => d.createTextNode(t),
    createDocumentFragment: () => d.createDocumentFragment(),
    execCommand: (...a) => d.execCommand(...a),
    addEventListener: (...a) => d.addEventListener(...a),
    removeEventListener: (...a) => d.removeEventListener(...a),
    get body() { return d.body; },
    get documentElement() { return d.documentElement; },
    get activeElement() { return root.activeElement || d.activeElement; },
    get readyState() { return d.readyState; },
    get title() { return d.title; },
    set title(v) { /* the shell owns the page title */ }
  };
}
__mount("ms");
__mount("hn");
"""

SHELL_JS_WIRE = r"""
(function () {
  const T = {
    es: { title: "Informes estructurados de neurorradiología", subtitle: "Informes guiados · plantillas · estadificación TNM",
      by: "Creado por", tab_home: "Inicio", tab_reports: "Informes guiados", tab_templates: "Plantillas", tab_hn: "Cabeza y cuello (TNM)",
      p_name: "Paciente", p_id: "NHC / ID", p_date: "Fecha del estudio", p_prevbrain: "Fecha previa (cerebro)",
      p_prevspine: "Fecha previa (columna)", p_modality: "Modalidad", p_clear: "Borrar solo nombre y NHC", p_new_case: "Nuevo caso",
      m_mri: "RM", m_ct: "TC", m_ctmri: "TC + RM",
      home_h: "Herramientas", home_lead: "Elige una herramienta. Los datos del paciente y el idioma se comparten entre todas, y cada formulario se guarda en este navegador.",
      c1_k: "Formulario guiado", c1_h: "Informes guiados", c1_p: "Formulario que redacta el informe en prosa mientras lo rellenas.",
      c1_l1: "Esclerosis múltiple: diagnóstico y seguimiento (cerebro y médula)", c1_l2: "Columna lumbar y cervical degenerativa",
      c1_l3: "Cerebro estándar, deterioro cognitivo, metástasis",
      c2_k: "Biblioteca", c2_h: "Plantillas", c2_p: "Plantillas de RM y TC con buscador, alternativas seleccionables y texto libre.",
      c2_l1: "Cerebro, hipófisis, CAI, órbita, ATM, RM funcional", c2_l2: "Columna y TC de cráneo, columna y cabeza-cuello",
      c3_k: "Estadificación", c3_h: "Cabeza y cuello (TNM)", c3_p: "Cuestionario que calcula T, N, M y estadio, con referencias y casos de ejemplo.",
      c3_l1: "AJCC v9: nasofaringe, orofaringe VPH, glándula salival", c3_l2: "AJCC 8ª / UICC 9ª: resto de sitios, paratiroides",
      privacy: "Todo se procesa en tu navegador: no se envía nada a ningún servidor. Herramienta de apoyo; no sustituye al juicio clínico.",
      standalone: "Versiones sueltas:", built: "Actualizado",
      clear_confirm: "¿Borrar el nombre y el NHC de este mismo caso? Se conservarán las fechas, la modalidad y los hallazgos. Para cambiar de paciente, usa «Nuevo caso».",
      new_case_confirm: "¿Iniciar un caso nuevo? Se borrarán los datos del paciente, los hallazgos, los textos editados y la estadificación de todas las herramientas." },
    en: { title: "Neuroradiology structured reporting", subtitle: "Guided reports · templates · TNM staging",
      by: "Created by", tab_home: "Home", tab_reports: "Guided reports", tab_templates: "Templates", tab_hn: "Head & neck (TNM)",
      p_name: "Patient", p_id: "MRN / ID", p_date: "Exam date", p_prevbrain: "Prior date (brain)",
      p_prevspine: "Prior date (spine)", p_modality: "Modality", p_clear: "Clear name and MRN only", p_new_case: "New case",
      m_mri: "MRI", m_ct: "CT", m_ctmri: "CT + MRI",
      home_h: "Tools", home_lead: "Pick a tool. Patient data and language are shared across tools, and each form is saved in this browser.",
      c1_k: "Guided form", c1_h: "Guided reports", c1_p: "A form that writes the report in prose as you fill it in.",
      c1_l1: "Multiple sclerosis: diagnosis and follow-up (brain and cord)", c1_l2: "Degenerative lumbar and cervical spine",
      c1_l3: "Standard brain, cognitive impairment, metastases",
      c2_k: "Library", c2_h: "Templates", c2_p: "MRI and CT templates with search, selectable alternatives and free text.",
      c2_l1: "Brain, pituitary, IAC, orbit, TMJ, functional MRI", c2_l2: "Spine, and CT of head, spine and neck",
      c3_k: "Staging", c3_h: "Head & neck (TNM)", c3_p: "A questionnaire that computes T, N, M and stage, with references and example cases.",
      c3_l1: "AJCC v9: nasopharynx, HPV oropharynx, salivary gland", c3_l2: "AJCC 8th / UICC 9th: other sites, parathyroid",
      privacy: "Everything runs in your browser: nothing is sent to any server. A support tool; it does not replace clinical judgment.",
      standalone: "Standalone versions:", built: "Updated",
      clear_confirm: "Clear the name and MRN for this same case? Dates, modality and findings will be kept. To change patients, use “New case”.",
      new_case_confirm: "Start a new case? Patient details, findings, edited reports and staging will be cleared from all tools." }
  };
  const LS = "neuro_app_v1";
  const ms = __roots.ms, hn = __roots.hn;
  const $ = (id) => document.getElementById(id);
  let lang = "es";
  let view = "inicio";

  /* ---------- language ---------- */
  function toolLang(root, l) {
    const b = root.querySelector('.lang-toggle button[data-lang="' + l + '"]');
    if (b && !b.classList.contains("active")) b.click();
  }
  function setLang(l, fromTool) {
    lang = l === "en" ? "en" : "es";
    document.documentElement.lang = lang;
    document.querySelectorAll(".lang button").forEach(b => b.classList.toggle("on", b.dataset.lang === lang));
    document.querySelectorAll("[data-t]").forEach(el => { const s = T[lang][el.dataset.t]; if (typeof s === "string") el.textContent = s; });
    toolLang(ms, lang); toolLang(hn, lang);
    setTitle();
    persist();
  }

  /* ---------- views ---------- */
  const VIEWS = ["inicio", "informes", "plantillas", "cabeza-cuello"];
  function setView(v) {
    view = VIEWS.indexOf(v) !== -1 ? v : "inicio";
    document.querySelectorAll("nav.tabs a").forEach(a => a.classList.toggle("on", a.dataset.view === view));
    const section = view === "plantillas" ? "informes" : view;
    document.querySelectorAll(".view").forEach(s => s.classList.toggle("on", s.id === "view-" + section));
    if (view === "informes" || view === "plantillas") {
      const b = ms.getElementById(view === "plantillas" ? "tabGen" : "tabEm");
      if (b && !b.classList.contains("active")) b.click();
    }
    $("pbar").classList.toggle("hidden", view === "inicio");
    pullFrom(view === "cabeza-cuello" ? hn : ms);
    refreshFields();
    setTitle();
    if (location.hash !== "#" + view) history.replaceState(null, "", "#" + view);
    persist();
  }
  function setTitle() {
    const a = document.querySelector('nav.tabs a[data-view="' + view + '"]');
    document.title = (view === "inicio" ? "" : (a ? a.textContent + " · " : "")) + T[lang].title;
  }

  /* ---------- shared patient data ---------- */
  // shell input → { tool: input id inside the tool }
  const MAP = {
    sName: { ms: "pName", hn: "pName" },
    sId: { ms: "pId", hn: "pId" },
    sDate: { ms: "pDate", hn: "pDate" },
    sPrevBrain: { ms: "pPrevBrain" },
    sPrevSpine: { ms: "pPrevSpine" },
    sModality: { hn: "pModality" }
  };
  function pushTo(root, toolInputId, value) {
    const el = root.getElementById(toolInputId);
    if (!el || el.value === value) return;
    el.value = value;
    el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input", { bubbles: true }));
  }
  function push(shellId) {
    const v = $(shellId).value, m = MAP[shellId];
    if (m.ms) pushTo(ms, m.ms, v);
    if (m.hn) pushTo(hn, m.hn, v);
  }
  // A tool may change its own patient fields (e.g. its reset button): copy them back and to the other tool.
  function pullFrom(root) {
    Object.keys(MAP).forEach(shellId => {
      const m = MAP[shellId], key = root === ms ? m.ms : m.hn;
      if (!key) return;
      const el = root.getElementById(key);
      if (el && $(shellId).value !== el.value) { $(shellId).value = el.value; push(shellId); }
    });
  }
  function refreshFields() {
    const onMs = view === "informes" || view === "plantillas";
    const shown = (id) => { const el = ms.getElementById(id); return !!el && el.style.display !== "none"; };
    $("fPrevBrain").style.display = onMs && shown("prevBrainWrap") ? "" : "none";
    $("fPrevSpine").style.display = onMs && shown("prevSpineWrap") ? "" : "none";
    $("fModality").style.display = view === "cabeza-cuello" ? "" : "none";
  }

  function persist() { try { localStorage.setItem(LS, JSON.stringify({ lang, view })); } catch (e) {} }

  /* ---------- wiring ---------- */
  document.querySelectorAll(".lang button").forEach(b => b.addEventListener("click", () => setLang(b.dataset.lang)));
  document.querySelectorAll("nav.tabs a, .card").forEach(a => a.addEventListener("click", (e) => {
    e.preventDefault(); setView(a.getAttribute("href").slice(1)); window.scrollTo(0, 0);
  }));
  window.addEventListener("hashchange", () => setView(location.hash.slice(1)));
  Object.keys(MAP).forEach(id => $(id).addEventListener($(id).tagName === "SELECT" ? "change" : "input", () => push(id)));
  $("sClear").addEventListener("click", () => {
    if (!confirm(T[lang].clear_confirm)) return;
    ["sName", "sId"].forEach(id => { $(id).value = ""; push(id); });
    $("sName").focus();
  });
  $("sNewCase").addEventListener("click", () => {
    if (confirm(T[lang].new_case_confirm)) CaseSession.start();
  });
  CaseSession.onReset(() => {
    Object.keys(MAP).forEach(id => { $(id).value = ""; });
    refreshFields();
    $("sName").focus();
  });
  // Clicks inside a tool can change its template (which prior dates apply) or reset its patient fields.
  [["host-ms", ms], ["host-hn", hn]].forEach(([hostId, root]) => {
    $(hostId).addEventListener("click", () => requestAnimationFrame(() => { pullFrom(root); refreshFields(); }));
  });

  /* ---------- start ---------- */
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(LS) || "{}"); } catch (e) {}
  // Patient data: each shell field starts from the tool that owns it; shared fields from the
  // builder if it has any, otherwise from the staging tool. Then both tools are aligned.
  const msHas = ["pName", "pId", "pDate"].some(id => (ms.getElementById(id) || {}).value);
  Object.keys(MAP).forEach(shellId => {
    const m = MAP[shellId];
    const root = m.ms && m.hn ? (msHas ? ms : hn) : (m.ms ? ms : hn);
    const el = root.getElementById(root === ms ? m.ms : m.hn);
    $(shellId).value = el ? el.value : "";
  });
  Object.keys(MAP).forEach(push);
  const msLangBtn = ms.querySelector(".lang-toggle button.active");
  setLang(saved.lang || (msLangBtn ? msLangBtn.dataset.lang : "es"));
  setView(location.hash ? location.hash.slice(1) : (saved.view || "inicio"));
})();
"""


def sync_case_script(path, script):
    """Keep each standalone HTML usable offline, including as a single file."""
    source = path.read_text(encoding="utf-8")
    updated, count = re.subn(r'<script id="case-session">.*?</script>', lambda _: script,
                             source, flags=re.S)
    if count != 1:
        raise ValueError(f"{path.name}: expected one embedded case-session script")
    if updated != source:
        path.write_text(updated, encoding="utf-8")


def build():
    parts = []
    templates = []
    tool_scripts = []
    case_js = (ROOT / "case_session.js").read_text(encoding="utf-8")
    case_script = '<script id="case-session">\n' + case_js + '</script>'
    for tool_id, src, extra_css in TOOLS:
        sync_case_script(ROOT / src, case_script)
        css, markup, js = extract(ROOT / src)
        templates.append(
            '<template id="tpl-%s"><style>%s\n/* --- embedded in index.html --- */%s</style>'
            '<div class="tool-root">%s</div></template>' % (tool_id, scope_css(css), extra_css, markup)
        )
        tool_scripts.append(
            "<script>\n/* ===== %s (from %s) ===== */\n(function (document) {\n%s\n})(__toolDoc(%r));\n</script>"
            % (tool_id, src, js, tool_id)
        )
    build_date = datetime.date.today().strftime("%d/%m/%Y")
    page = """<!DOCTYPE html>
<!-- Generated by build.py from ms_builder.html and hn_staging.html. Do not edit by hand: edit the sources and run `python3 build.py`. -->
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informes estructurados de neurorradiología</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>%s</style>
%s
</head>
<body>
%s
%s
<script>%s</script>
%s
<script>
document.addEventListener("DOMContentLoaded", () => {
%s
});
</script>
</body>
</html>
""" % (SHELL_CSS, case_script, SHELL_HTML.replace("__BUILD_DATE__", build_date), "\n".join(templates),
       SHELL_JS_MOUNT, "\n".join(tool_scripts), SHELL_JS_WIRE)
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print("index.html written (%d KB)" % (len(page.encode("utf-8")) // 1024))


if __name__ == "__main__":
    build()
