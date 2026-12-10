from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class FearGreedViewContractTests(unittest.TestCase):
    def test_third_switch_button_exists(self):
        self.assertIn('<button type="button" data-view="fng">恐慌</button>', HTML)
        self.assertIn("fng:{ label:'恐慌指数'", HTML)

    def test_data_comes_from_alternative_me_without_a_key(self):
        self.assertIn("const FNG_API = 'https://api.alternative.me/fng/';", HTML)
        self.assertIn("fetch(`${FNG_API}?limit=0&format=json`, { cache: 'no-store' })", HTML)
        self.assertNotIn("apikey", HTML.lower())
        self.assertNotIn("x-api-key", HTML.lower())

    def test_daily_readings_are_turned_into_candles(self):
        self.assertIn("function fngToCandles(rows)", HTML)
        self.assertIn("const prev = i ? clean[i - 1].v : d.v;", HTML)
        self.assertIn("return { t: d.t, o: prev, c: d.v, h: Math.max(prev, d.v), l: Math.min(prev, d.v), v: 0 };", HTML)

    def test_weekly_view_aggregates_daily_values(self):
        self.assertIn("function fngToWeekly(candles)", HTML)
        self.assertIn("const key = Math.floor(c.t / 604800000)", HTML)
        self.assertIn("state.raw.set('FNG', interval === '1w' ? fngToWeekly(daily) : daily);", HTML)

    def test_intraday_intervals_are_disabled_for_a_daily_index(self):
        self.assertIn("function syncRangeButtons()", HTML)
        self.assertIn("b.disabled = state.view === 'fng' && !daily;", HTML)
        self.assertIn("if (view === 'fng' && state.interval !== '1d' && state.interval !== '1w')", HTML)

    def test_volume_panel_is_hidden_because_the_index_has_no_volume(self):
        self.assertIn("const showVolume=state.view!=='fng';", HTML)
        self.assertIn("if(showVolume){", HTML)

    def test_sentiment_zones_and_headline(self):
        self.assertIn("const fngClass = v => v < 25 ? '极度恐慌' : v < 50 ? '恐慌' : v < 75 ? '贪婪' : '极度贪婪';", HTML)
        self.assertIn("const FNG_ZONES = [{ v: 25, label: '恐慌' }", HTML)
        self.assertIn("$('indexPrice').textContent = last.c.toFixed(0);", HTML)
        self.assertIn("Crypto Fear & Greed · ' + fngClass(last.c)", HTML)

    def test_watch_signals_read_as_sentiment_not_price(self):
        self.assertIn("add('fng-fear', '情绪'", HTML)
        self.assertIn("add('fng-greed', '情绪'", HTML)
        self.assertIn("if (!isFng && Number.isFinite(f.volRatio)", HTML)
        self.assertIn("if (!isFng && Number.isFinite(f.ret1)", HTML)
        self.assertIn("if (!isFng && Number.isFinite(f.atrPct)", HTML)

    def test_ai_summary_reports_points_not_percent(self):
        self.assertIn("const changeText = isFng ? (Number.isFinite(delta) ? `${delta >= 0 ? '+' : ''}${delta.toFixed(0)} 点` : '—') : pctText(ratio);", HTML)
        self.assertIn("const windowLabel = isFng ? (state.interval === '1w' ? '较上周' : '较昨日')", HTML)
        self.assertIn("近 3 ${state.interval === '1w' ? '周' : '日'}", HTML)

    def test_sentiment_index_is_not_described_with_price_metrics(self):
        self.assertIn("kind: 'sentiment index 0-100 (no volume, no ATR)'", HTML)
        self.assertIn("...(isFng ? { kind:", HTML)
        self.assertIn("<span>变化 <b", HTML)
        self.assertIn("const isFng=state.view==='fng';", HTML)

    def test_llm_prompt_knows_the_index_is_a_sentiment_gauge(self):
        self.assertIn("如果 symbol 是 Crypto Fear & Greed Index，它是一个 0-100 的情绪指标", HTML)


if __name__ == "__main__":
    unittest.main()
