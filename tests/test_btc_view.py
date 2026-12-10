from pathlib import Path
import re
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class BtcChartViewContractTests(unittest.TestCase):
    def test_switch_offers_index_and_btc(self):
        self.assertIn('class="view-switch"', HTML)
        self.assertIn('<button type="button" data-view="index" class="active">MEME6</button>', HTML)
        self.assertIn('<button type="button" data-view="btc">BTC</button>', HTML)
        self.assertIn('id="viewNote"', HTML)

    def test_btc_klines_come_from_the_same_public_endpoint(self):
        self.assertIn("const BTC = { symbol:'BTC', pair:'BTCUSDT' };", HTML)
        self.assertRegex(HTML, r"api/v3/klines\?symbol=\$\{asset\.pair\}&interval=\$\{interval\}&limit=300")
        self.assertIn("state.raw.set(BTC.pair, await fetchKlines(BTC, interval));", HTML)

    def test_btc_view_subscribes_to_its_own_streams(self):
        self.assertIn("`${BTC.pair.toLowerCase()}@kline_${state.interval}`", HTML)
        self.assertIn("`${BTC.pair.toLowerCase()}@miniTicker`", HTML)
        self.assertIn("if (quote.s === BTC.pair && +quote.o > 0) state.btcOpen = +quote.o;", HTML)

    def test_headline_and_chart_formatting_follow_the_view(self):
        self.assertIn("function updateHeadline() {", HTML)
        self.assertIn("if (state.view === 'btc') {", HTML)
        self.assertIn("state.btcOpen", HTML)
        self.assertIn("const fmtChart = v => state.view === 'fng'", HTML)
        self.assertIn("const fmtAxis = v => state.view === 'fng'", HTML)

    def test_view_choice_is_remembered(self):
        self.assertIn("localStorage.setItem('meme6.view', view)", HTML)
        self.assertIn("const savedView = localStorage.getItem('meme6.view');", HTML)

    def test_index_methodology_is_unchanged_by_the_btc_view(self):
        """BTC is a benchmark view, not a seventh constituent."""
        self.assertEqual(HTML.count("logo:'assets/logos/"), 6)
        self.assertIn("各 16.67%", HTML)
        self.assertIn("对六个 USDT 交易对进行等权几何合成", HTML)
        self.assertNotIn("['BTCUSDT',", HTML)

    def test_ai_readout_switches_wording_with_the_view(self):
        self.assertIn("const unit = isFng ? '恐慌指数' : isBtc ? 'BTC' : '指数';", HTML)
        self.assertIn("window: isBtc ? '24h' : 'since base 100'", HTML)
        self.assertIn("symbol: isFng ? 'Crypto Fear & Greed Index (0-100)' : isBtc ? 'BTC/USDT' : 'MEME6 等权指数'", HTML)


if __name__ == "__main__":
    unittest.main()
