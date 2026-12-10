from pathlib import Path
import re
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class AiWatchPanelContractTests(unittest.TestCase):
    def test_panel_exposes_the_watch_surface(self):
        for element_id in (
            "aiPanel", "aiBadge", "aiScore", "aiSummary", "aiSignals",
            "aiStamp", "aiAlertBtn", "aiRefreshBtn", "aiLlmBtn",
            "aiSettings", "aiLog",
        ):
            self.assertIn(f'id="{element_id}"', HTML, element_id)

    def test_panel_sits_inside_the_sidebar_before_components(self):
        aside = HTML.index("<aside>")
        panel = HTML.index('id="aiPanel"')
        coins = HTML.index('<div class="aside-title"><h2>指数成分</h2>')
        self.assertLess(aside, panel)
        self.assertLess(panel, coins)

    def test_engine_reads_the_shared_index_candles(self):
        self.assertIn("function aiSnapshot()", HTML)
        self.assertIn("const all = state.candles;", HTML)
        self.assertIn("function aiSignals(f)", HTML)
        self.assertIn("function aiRun(force)", HTML)
        self.assertIn("AI_VERDICTS", HTML)
        for signal in ("ma19", "ma60", "align", "cross519", "rsi-hi", "rsi-lo", "vol", "brk-hi", "brk-lo", "impulse"):
            self.assertIn(f"'{signal}'", HTML, signal)

    def test_watch_runs_when_quotes_or_bars_update(self):
        self.assertIn("renderCoins(); draw(); aiSchedule();", HTML)
        self.assertIn("$('indexChange').className='change '+(change>=0?'up':'down');\n    aiSchedule();", HTML)
        self.assertIn("aiReset(`正在载入 ${VIEWS[state.view].label} ${labels[interval]} 行情，等待样本…`);", HTML)
        self.assertIn("initAi();", HTML)

    def test_alerts_are_opt_in_and_never_fire_on_first_scan(self):
        self.assertIn("AI.alertsOn = aiStore.alerts;", HTML)
        self.assertIn("Notification.requestPermission()", HTML)
        self.assertIn("if (!AI.warm) {", HTML)
        self.assertIn("if (AI.log[0]?.text !== startText) aiPush(startText, false);", HTML)

    def test_llm_key_is_user_supplied_and_stored_locally(self):
        self.assertIn("const AI_STORE_KEY = 'meme6.ai.settings';", HTML)
        self.assertIn("localStorage.setItem(AI_STORE_KEY", HTML)
        self.assertIn("type=\"password\"", HTML)
        # No credential may be baked into the published page.
        self.assertNotRegex(HTML, r"sk-[A-Za-z0-9]{16,}")
        self.assertNotIn("Bearer sk-", HTML)
        self.assertNotIn("apiKey:", HTML)

    def test_page_stays_a_single_static_file(self):
        self.assertNotIn("<script src=", HTML)
        self.assertNotIn("cdn.jsdelivr", HTML)
        self.assertEqual(HTML.count("<script>"), 1)

    def test_llm_call_is_bounded_and_escaped(self):
        self.assertIn("max_tokens: 320", HTML)
        self.assertIn("$('aiLlmText').textContent = text;", HTML)
        self.assertIn("const esc = s =>", HTML)
        self.assertIn("const body = brief(await res.text());", HTML)

    def test_collapsed_sections_actually_hide(self):
        """display:grid on .ai-settings would otherwise defeat the hidden attribute."""
        self.assertIn(
            ".ai-settings[hidden], .ai-llm[hidden], .ai-log-wrap[hidden], .ai-hint[hidden] { display: none; }",
            HTML,
        )
        self.assertIn('id="aiSettings" hidden', HTML)
        self.assertIn('id="aiLlm" hidden', HTML)

    def test_readme_documents_the_feature(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("AI 盯盘", readme)


if __name__ == "__main__":
    unittest.main()
