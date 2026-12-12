"""Browser regression tests for the generated app and its standalone reports.

    pip install playwright
    python -m playwright install chromium
    python -m unittest discover -s tests -v

Set CHROMIUM_PATH to use an existing Chromium executable.
"""
import json
import os
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
MS = "ms_builder_state_v4"
HN = "hn_staging_state_v1"
SHELL = "neuro_app_v1"
OLD = "FICT-A-"
NEW_ID = "FICT-B-002"

# Saved by the December 11 formats. Include inactive drafts as well as a manually
# edited report, which takes precedence over the auto-generated guided report.
PATIENT = {"name": OLD + "Name", "id": OLD + "001", "date": "2026-03-04"}
DRAFTS = {
    MS: {
        "lang": "en", "activeTab": "general", "patientBarCollapsed": False,
        "patient": dict(PATIENT, prevBrain="2025-03-04", prevSpine="2024-03-04"),
        "template": "brain_spine_seg", "answers": {"otros": {"type": "free", "text": OLD + "finding"}},
        "sequences": {"brain_spine_seg": {"brain": {"sel": ["FLAIR"], "custom": OLD + "protocol"}}},
        "editableMode": True, "editedText": OLD + "edited",
        "general": {"template": "brain_std", "perTpl": {
            "brain_std": {"altLines": {}, "ph": {}, "alt": {}, "freeText": OLD + "general"},
            "brain_contraste": {"altLines": {}, "ph": {"p0_0": OLD + "hidden"}, "alt": {}, "freeText": None},
        }},
    },
    HN: {
        "lang": "en", "patientBarCollapsed": True, "patient": dict(PATIENT, modality="ct"),
        "site": "npc", "answers": {
            "npc": {"no_primary_visible": "no", "nodes_present": "no", "m_status": "m1",
                    "m_lesion_count": "gt3", "m_sites": OLD + "nodule"},
            "cutaneous": {"location": OLD + "skin", "tumor_size_mm": "15"},
        },
    },
    SHELL: {"lang": "en", "view": "cabeza-cuello"},
    "unrelated-setting": "keep-me",
}


class QuietHTTPHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class NewCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHTTPHandler, directory=ROOT))
        cls.origin = "http://127.0.0.1:" + str(server.server_port)
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        storage = [{"name": key, "value": json.dumps(value)} for key, value in DRAFTS.items()]
        self.context = self.browser.new_context(storage_state={
            "cookies": [], "origins": [{"origin": self.origin, "localStorage": storage}],
        })
        self.addCleanup(self.context.close)
        self.context.route("https://**/*", lambda route: route.abort())  # Skip web fonts.
        self.page = self.context.new_page()
        self.errors = []
        self.context.on("weberror", lambda error: self.errors.append(str(error.error)))

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open(self, path, page=None):
        (page or self.page).goto(self.origin + "/" + path)

    def state(self, key):
        if key in (MS, HN):
            return self.page.evaluate("(key) => CaseSession.read(key)", key)
        return self.page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", key)

    def respond(self, button, *, accept):
        messages = []

        def handle(dialog):
            messages.append(dialog.type)
            if accept:
                dialog.accept()
            else:
                dialog.dismiss()

        self.page.on("dialog", handle)
        try:
            button.click()
        finally:
            self.page.remove_listener("dialog", handle)
        self.assertEqual(messages, ["confirm"])

    def assert_clean_storage(self):
        for key in (MS, HN):
            state = self.state(key)
            self.assertEqual(state["lang"], "en")
            self.assertIs(state["patientBarCollapsed"], DRAFTS[key]["patientBarCollapsed"])
            # An unmounted tool may only have its saved preferences.
            self.assertFalse(state.get("answers"))
            self.assertFalse(any(state.get("patient", {}).values()))
            self.assertNotIn(OLD, json.dumps(state))
        ms = self.state(MS)
        self.assertFalse(ms.get("template"))
        self.assertFalse(ms.get("editableMode"))
        self.assertFalse(ms.get("editedText"))
        self.assertFalse(ms.get("sequences"))
        self.assertFalse(ms.get("general", {}).get("perTpl"))
        self.assertFalse(ms.get("general", {}).get("template"))
        self.assertFalse(self.state(HN).get("site"))
        self.assertEqual(self.state("unrelated-setting"), "keep-me")
        self.assertNotIn(OLD, self.page.evaluate("JSON.stringify(localStorage)"))

    def assert_clean_ms(self, ms):
        expect(ms.locator("#previewEdit")).to_have_value("")
        expect(ms.locator("#previewEdit")).to_be_hidden()
        expect(ms.locator("#genTplSelect")).to_have_value("")
        expect(ms.locator("#genSearch")).to_have_value("")
        for selector in ("#preview", "#genPreview", "#pbSummary"):
            expect(ms.locator(selector)).not_to_contain_text(OLD)
        for field in ("pName", "pId", "pDate", "pPrevBrain", "pPrevSpine"):
            expect(ms.locator("#" + field)).to_have_value("")

    def assert_clean_hn(self, hn):
        expect(hn.locator("#previewText .empty-landing")).to_have_count(1)
        expect(hn.locator("#tnmBlock")).to_have_text("")
        expect(hn.locator("#stageValue")).to_have_text("— no data —")
        expect(hn.locator("#reasoningList li")).to_have_count(0)
        expect(hn.locator("#stageBox")).to_be_hidden()
        for field in ("pName", "pId", "pDate", "pModality"):
            expect(hn.locator("#" + field)).to_have_value("")

    def assert_report_for_b(self, btn_download):
        with self.page.expect_download() as download:
            btn_download.click()
        report = download.value.path().read_text(encoding="utf-8")
        self.assertIn(NEW_ID, report)
        self.assertNotIn(OLD, report)

    def test_two_patients_from_blank_browser(self):
        # Reproduce the original workflow with the new case action.
        self.open("instrucciones.txt")
        self.page.evaluate("localStorage.clear()")
        self.open("index.html#informes")
        ms, hn = self.page.locator("#host-ms"), self.page.locator("#host-hn")
        self.page.locator("#sId").fill("DEMO-A")
        ms.locator('[data-tpl="brain_std_dx"]').click()
        ms.get_by_role("button", name="Grave (Fazekas 3)", exact=True).click()
        expect(ms.locator("#preview")).to_contain_text("Fazekas 3")
        self.page.locator('a[data-view="cabeza-cuello"]').click()
        hn.locator('[data-site="npc"]').click()
        hn.get_by_role("button", name="Pterigoideo medial", exact=True).click()
        expect(hn.locator("#tnmBlock")).to_contain_text("T2")

        self.respond(self.page.locator("#sNewCase"), accept=True)
        self.page.locator("#sId").fill("DEMO-B")
        self.page.reload()
        hn.locator('[data-site="npc"]').click()
        expect(hn.locator("#previewText")).to_contain_text("DEMO-B")
        expect(hn.locator("#previewText")).not_to_contain_text("pterigoideo medial")
        expect(hn.locator("#tnmBlock")).not_to_contain_text("T2")
        self.page.locator('a[data-view="informes"]').click()
        ms.locator('[data-tpl="brain_std_dx"]').click()
        expect(ms.locator("#preview")).to_contain_text("DEMO-B")
        expect(ms.locator("#preview")).not_to_contain_text("Fazekas 3")

    def test_correct_identifiers_of_existing_case(self):
        self.open("index.html#cabeza-cuello")
        hn = self.page.locator("#host-hn")
        expect(hn.locator("#previewText")).to_contain_text(OLD + "nodule")
        self.page.locator("#sId").fill("corrected-001")
        expect(hn.locator("#previewText")).to_contain_text("corrected-001")
        before = {key: self.state(key) for key in (MS, HN)}
        self.respond(self.page.locator("#sClear"), accept=False)
        self.assertEqual(before, {key: self.state(key) for key in (MS, HN)})
        self.respond(self.page.locator("#sClear"), accept=True)
        self.page.reload()
        for key, draft in before.items():
            draft["patient"].update(name="", id="")
            self.assertEqual(self.state(key), draft)
        expect(hn.locator("#previewText")).to_contain_text(OLD + "nodule")
        expect(hn.locator("#stageBox")).to_be_visible()
        expect(self.page.locator("#host-ms #previewEdit")).to_have_value(OLD + "edited")

    def test_standalone_correction_preserves_manual_report_body(self):
        self.open("ms_builder.html")
        self.page.locator("#tabEm").click()
        # Switch from the legacy free-text draft to a report with a generated header.
        toggle = self.page.locator("#btnEditToggle")
        toggle.click()
        expect(self.page.locator("#preview")).to_contain_text(OLD + "finding")
        toggle.click()
        editor = self.page.locator("#previewEdit")
        draft = editor.input_value() + "\nAdditional synthetic note"
        editor.fill(draft)
        self.page.locator("#pId").fill("corrected-001")
        expect(editor).to_have_value(draft.replace(PATIENT["id"], "corrected-001"))
        self.page.reload()
        expect(editor).to_have_value(draft.replace(PATIENT["id"], "corrected-001"))

    def test_standalone_hn_correction_preserves_staging(self):
        self.open("hn_staging.html")
        self.page.locator("#patientBarToggle").click()
        stage = self.page.locator("#stageValue").text_content()
        self.page.locator("#pId").fill("corrected-001")
        self.page.reload()
        expect(self.page.locator("#previewText")).to_contain_text("corrected-001")
        expect(self.page.locator("#previewText")).to_contain_text(OLD + "nodule")
        expect(self.page.locator("#stageValue")).to_have_text(stage)
        self.assertEqual(self.state(HN)["answers"], DRAFTS[HN]["answers"])

    def test_integrated_new_case_resets_both_tools(self):
        self.open("index.html#plantillas")
        ms, hn = self.page.locator("#host-ms"), self.page.locator("#host-hn")
        expect(ms.locator("#genPreview")).to_contain_text(OLD + "general")
        ms.locator("#genSearch").fill(OLD + "search")
        expect(hn.locator("#reasoningList li").first).to_be_attached()
        before = {key: self.state(key) for key in (MS, HN)}
        self.respond(self.page.locator("#sNewCase"), accept=False)
        self.assertEqual(before, {key: self.state(key) for key in (MS, HN)})
        expect(ms.locator("#genSearch")).to_have_value(OLD + "search")
        self.respond(self.page.locator("#sNewCase"), accept=True)
        self.assert_clean_ms(ms)
        self.assert_clean_hn(hn)
        self.assert_clean_storage()
        self.page.reload()
        self.assert_clean_storage()
        expect(self.page.locator("html")).to_have_attribute("lang", "en")
        expect(self.page.locator('a[data-view="plantillas"]')).to_have_class("on")
        self.page.locator("#sId").fill(NEW_ID)
        ms.locator("#genTplSelect").select_option("brain_contraste")
        self.assert_report_for_b(ms.locator("#genBtnDownload"))
        self.page.locator('a[data-view="informes"]').click()
        ms.locator('[data-tpl="brain_spine_seg"]').click()
        self.assert_report_for_b(ms.locator("#btnDownload"))
        self.page.locator('a[data-view="cabeza-cuello"]').click()
        hn.locator('[data-site="cutaneous"]').click()
        self.assert_report_for_b(hn.locator("#btnDownload"))

    def test_failed_storage_write_keeps_previous_case(self):
        self.open("index.html#cabeza-cuello")
        self.page.locator('.lang [data-lang="es"]').click()
        before = {key: self.state(key) for key in (MS, HN)}
        self.page.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException("Full", "QuotaExceededError"); };
        }""")
        dialogs = []

        def accept(dialog):
            dialogs.append((dialog.type, dialog.message))
            dialog.accept()

        self.page.on("dialog", accept)
        self.page.locator("#sNewCase").click()
        self.page.remove_listener("dialog", accept)
        self.assertEqual([kind for kind, _ in dialogs], ["confirm", "alert"])
        self.assertIn("caso", dialogs[1][1].lower())
        for reload_page in (False, True):
            with self.subTest(reload=reload_page):
                if reload_page:
                    self.page.reload()
                self.assertEqual(before, {key: self.state(key) for key in (MS, HN)})
                expect(self.page.locator("#sId")).to_have_value(PATIENT["id"])
                expect(self.page.locator("#host-hn #previewText")).to_contain_text(OLD + "nodule")
                expect(self.page.locator("#host-ms #previewEdit")).to_have_value(OLD + "edited")

    def test_late_write_from_suspended_tab_preserves_new_report(self):
        self.open("index.html#plantillas")
        stale = self.context.new_page()
        # Model a suspended background tab whose lifecycle notifications have not
        # yet run when its old editor first receives an input event.
        stale.add_init_script("""(() => {
            for (const type of ["storage", "focus", "pageshow"]) {
                window.addEventListener(type, e => e.stopImmediatePropagation(), true);
            }
        })()""")
        self.open("ms_builder.html", stale)
        textarea = "#genEditor textarea"
        expect(stale.locator(textarea)).to_have_value(OLD + "general")

        self.respond(self.page.locator("#sNewCase"), accept=True)
        self.page.locator("#sId").fill(NEW_ID)
        ms = self.page.locator("#host-ms")
        ms.locator("#genTplSelect").select_option("brain_std")
        self.respond(ms.locator('#genFreeToggle [data-mode="free"]'), accept=True)
        ms.locator(textarea).fill("Report for fictitious B")

        expect(stale.locator(textarea)).to_have_value(OLD + "general")
        stale.locator(textarea).fill(OLD + "late edit")
        expect(stale.locator(textarea)).to_have_value("Report for fictitious B")
        self.page.reload()
        expect(self.page.locator("#sId")).to_have_value(NEW_ID)
        expect(ms.locator(textarea)).to_have_value("Report for fictitious B")
        self.assertNotIn(OLD, self.page.evaluate("JSON.stringify(localStorage)"))

    def standalone_reset(self, filename, other_file):
        self.open(filename)
        other = self.context.new_page()
        self.open(other_file, other)
        # One tool is in another browser tab with the old case still in memory.
        self.page.locator("#btnNewCase").wait_for()
        before = {key: self.state(key) for key in (MS, HN)}
        self.respond(self.page.locator("#btnNewCase"), accept=False)
        self.assertEqual(before, {key: self.state(key) for key in (MS, HN)})
        self.respond(self.page.locator("#btnNewCase"), accept=True)
        expect(other.locator("#pId")).to_have_value("")
        ms, hn = (self.page, other) if filename == "ms_builder.html" else (other, self.page)
        self.assert_clean_ms(ms)
        self.assert_clean_hn(hn)
        self.assert_clean_storage()
        if not self.page.locator("#pId").is_visible():
            self.page.locator("#patientBarToggle").click()
        self.page.locator("#pId").fill(NEW_ID)
        other.reload()
        self.open("index.html#cabeza-cuello")
        expect(self.page.locator("#sId")).to_have_value(NEW_ID)
        expect(self.page.locator("#host-hn #previewText .empty-landing")).to_be_visible()
        ms = self.page.locator("#host-ms")
        expect(ms.locator("#previewEdit")).to_have_value("")
        expect(ms.locator("#genTplSelect")).to_have_value("")
        expect(ms.locator("#preview")).not_to_contain_text(OLD)

    def test_standalone_ms_new_case(self):
        self.standalone_reset("ms_builder.html", "hn_staging.html")

    def test_standalone_hn_new_case(self):
        self.standalone_reset("hn_staging.html", "ms_builder.html")


if __name__ == "__main__":
    unittest.main()
