from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class OkxViewsContractTests(unittest.TestCase):
    def test_switch_offers_both_okx_markets(self):
        self.assertIn('<button type="button" data-view="ant">ANT</button>', HTML)
        self.assertIn('<button type="button" data-view="amd">AMD</button>', HTML)
        self.assertIn("ant:{ label:'ANT', note:'ANTHROPIC-USDT-SWAP · OKX 永续' }", HTML)
        self.assertIn("amd:{ label:'AMD', note:'XAMD-USDT · OKX 代币化股票' }", HTML)

    def test_markets_are_declared_once_in_a_table(self):
        self.assertIn("const OKX_MARKETS = {", HTML)
        self.assertIn("ant: { label:'ANT', instId:'ANTHROPIC-USDT-SWAP'", HTML)
        self.assertIn("amd: { label:'AMD', instId:'XAMD-USDT'", HTML)
        self.assertIn("const okxMarket = view => OKX_MARKETS[view] || null;", HTML)

    def test_candles_come_from_the_okx_public_api(self):
        self.assertIn("const OKX_API = 'https://www.okx.com';", HTML)
        self.assertIn("/api/v5/market/candles?instId=${market.instId}&bar=${bar}&limit=300", HTML)
        self.assertIn("/api/v5/market/ticker?instId=${market.instId}", HTML)

    def test_okx_bar_names_are_mapped_from_site_intervals(self):
        self.assertIn("const OKX_BARS = { '1m':'1m', '5m':'5m', '15m':'15m', '1h':'1H', '4h':'4H', '1d':'1D', '1w':'1W' };", HTML)
        self.assertIn("const bar = synth8h ? '4H' : (OKX_BARS[interval] || '1D');", HTML)

    def test_okx_rows_are_parsed_oldest_first(self):
        self.assertIn(".slice().reverse().map(k => ({ t:+k[0], o:+k[1], h:+k[2], l:+k[3], c:+k[4], v:+k[6] }))", HTML)

    def test_eight_hour_bucket_is_synthesised_from_four_hour_bars(self):
        """OKX 的 bar 枚举没有 8H，直接请求会返回 51000，所以用两根 4H 合成。"""
        self.assertIn("const synth8h = interval === '8h';", HTML)
        self.assertIn("if (synth8h) candles = mergeCandles(candles, 8 * 3600 * 1000);", HTML)
        self.assertIn("function mergeCandles(candles, bucketMs)", HTML)

    def test_no_bridge_is_needed_for_okx_markets(self):
        self.assertNotIn("/stocks/chart", HTML)
        bridge = (ROOT / "meme6-ai-bridge.py").read_text(encoding="utf-8")
        self.assertNotIn("/stocks/chart", bridge)
        self.assertNotIn("nasdaq", bridge.lower())

    def test_headline_uses_the_okx_ticker_and_market_metadata(self):
        self.assertIn("const market = okxMarket(state.view);", HTML)
        self.assertIn("const ticker = state.okxMeta?.ticker || {};", HTML)
        self.assertIn("const open24 = Number(ticker.open24h);", HTML)
        self.assertIn("`${market.instId} · ${market.venue}`", HTML)

    def test_chart_refreshes_by_polling(self):
        self.assertIn("function startOkxPoll()", HTML)
        self.assertIn("}, 30000);", HTML)
        self.assertIn("if (state.okxTimer) { clearInterval(state.okxTimer); state.okxTimer = null; }", HTML)

    def test_volume_unit_follows_the_market(self):
        self.assertIn("volUnit:'ANT'", HTML)
        self.assertIn("volUnit:'USDT'", HTML)
        self.assertIn("okxMarket(state.view)?.volUnit || 'USDT'", HTML)

    def test_ai_watch_and_llm_use_the_market_label(self):
        self.assertIn("const unit = isFng ? '恐慌指数' : market ? market.label : isBtc ? 'BTC' : '指数';", HTML)
        self.assertIn("`${market.label} (${market.instId} · ${market.venue})`", HTML)
        self.assertIn("pct: num(changePct * 100)", HTML)

    def test_readme_documents_both_markets(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("XAMD-USDT", readme)
        self.assertIn("ANTHROPIC-USDT-SWAP", readme)


if __name__ == "__main__":
    unittest.main()
