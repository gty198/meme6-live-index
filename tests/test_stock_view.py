from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class AntOkxViewContractTests(unittest.TestCase):
    def test_fourth_switch_button_targets_ant(self):
        self.assertIn('<button type="button" data-view="stock">ANT</button>', HTML)
        self.assertIn("stock:{ label:'ANT', note:'ANT · ANTHROPIC-USDT-SWAP · OKX 永续' }", HTML)

    def test_candles_come_from_the_okx_public_api(self):
        self.assertIn("const STOCK = { symbol:'ANT', instId:'ANTHROPIC-USDT-SWAP'", HTML)
        self.assertIn("api:'https://www.okx.com'", HTML)
        self.assertIn("/api/v5/market/candles?instId=${STOCK.instId}&bar=${bar}&limit=300", HTML)
        self.assertIn("/api/v5/market/ticker?instId=${STOCK.instId}", HTML)

    def test_okx_bar_names_are_mapped_from_site_intervals(self):
        self.assertIn("const OKX_BARS = { '1m':'1m', '5m':'5m', '15m':'15m', '1h':'1H', '4h':'4H', '1d':'1D', '1w':'1W' };", HTML)
        self.assertIn("const bar = synth8h ? '4H' : (OKX_BARS[interval] || '1D');", HTML)

    def test_okx_rows_are_parsed_oldest_first(self):
        self.assertIn(".slice().reverse().map(k => ({ t:+k[0], o:+k[1], h:+k[2], l:+k[3], c:+k[4], v:+k[6] }))", HTML)

    def test_eight_hour_bucket_is_synthesised_from_four_hour_bars(self):
        """OKX 的 bar 枚举没有 8H，直接请求会返回 51000，所以用两根 4H 合成。"""
        self.assertIn("const synth8h = interval === '8h';", HTML)
        self.assertIn("const bar = synth8h ? '4H' : (OKX_BARS[interval] || '1D');", HTML)
        self.assertIn("if (synth8h) candles = mergeCandles(candles, 8 * 3600 * 1000);", HTML)
        self.assertIn("function mergeCandles(candles, bucketMs)", HTML)
        self.assertIn("const bucket = Math.floor(c.t / bucketMs) * bucketMs", HTML)

    def test_no_bridge_is_needed_for_ant(self):
        self.assertNotIn("STOCK.bridge", HTML)
        self.assertNotIn("/stocks/chart", HTML)
        bridge = (ROOT / "meme6-ai-bridge.py").read_text(encoding="utf-8")
        self.assertNotIn("/stocks/chart", bridge)
        self.assertNotIn("nasdaq", bridge.lower())

    def test_headline_uses_the_okx_24h_open(self):
        self.assertIn("const ticker = state.stockMeta?.ticker || {};", HTML)
        self.assertIn("const open24 = Number(ticker.open24h);", HTML)
        self.assertIn("`${STOCK.symbol} · ${STOCK.instId} · ${STOCK.venue}`", HTML)

    def test_chart_refreshes_by_polling(self):
        self.assertIn("function startStockPoll()", HTML)
        self.assertIn("}, 30000);", HTML)
        self.assertIn("if (state.stockTimer) { clearInterval(state.stockTimer); state.stockTimer = null; }", HTML)

    def test_chart_and_axis_use_two_decimals(self):
        self.assertIn("state.view === 'stock' ? v.toFixed(2)", HTML)

    def test_ai_watch_and_llm_understand_the_ant_perp(self):
        self.assertIn("const unit = isFng ? '恐慌指数' : isStock ? STOCK.symbol : isBtc ? 'BTC' : '指数';", HTML)
        self.assertIn("'ANT (ANTHROPIC-USDT-SWAP · OKX perpetual)'", HTML)
        self.assertIn("state.view==='stock'?'ANT':'USDT'", HTML)
        # 百分比要按百分数发给模型，否则 0.033 会被读成 0.033%。
        self.assertIn("pct: num(changePct * 100)", HTML)

    def test_readme_documents_the_okx_source(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("OKX", readme)
        self.assertIn("ANTHROPIC-USDT-SWAP", readme)


if __name__ == "__main__":
    unittest.main()
