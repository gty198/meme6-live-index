from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class StockViewContractTests(unittest.TestCase):
    def test_fourth_switch_button_targets_ant(self):
        self.assertIn('<button type="button" data-view="stock">ANT</button>', HTML)
        self.assertIn("stock:{ label:'美股', note:'ANT · Anthropic · NASDAQ' }", HTML)
        self.assertIn("const STOCK = { symbol:'ANT', name:'Anthropic', exchange:'NASDAQ', bridge:'http://127.0.0.1:3435' };", HTML)

    def test_quotes_come_through_the_local_bridge_because_of_cors(self):
        self.assertIn("async function fetchStock()", HTML)
        self.assertIn("fetch(`${STOCK.bridge}/stocks/chart?symbol=${STOCK.symbol}`", HTML)
        self.assertIn("美股行情需要本机桥：双击 meme6-ai-bridge.command 后刷新", HTML)

    def test_only_daily_bars_exist_for_a_freshly_listed_stock(self):
        self.assertIn("if (view === 'stock') return interval === '1d';", HTML)
        self.assertIn("if (!intervalAllowed(view, state.interval)) {", HTML)
        self.assertIn("美股目前只有日线数据", HTML)

    def test_headline_uses_last_sale_and_previous_close(self):
        self.assertIn("if (state.view === 'stock') {", HTML)
        self.assertIn("const prev = meta.prevClose;", HTML)
        self.assertIn("$('indexPrice').textContent = last.toFixed(2);", HTML)
        self.assertIn("`${STOCK.symbol} · ${STOCK.name} · ${STOCK.exchange}`", HTML)

    def test_chart_and_axis_use_two_decimals(self):
        self.assertIn("state.view === 'stock' ? v.toFixed(2)", HTML)

    def test_ai_watch_and_llm_understand_the_stock_view(self):
        self.assertIn("const unit = isFng ? '恐慌指数' : isStock ? STOCK.symbol : isBtc ? 'BTC' : '指数';", HTML)
        self.assertIn(": isStock ? '较昨收'", HTML)
        self.assertIn("'ANT (Anthropic, PBC Class A · NASDAQ)'", HTML)

    def test_bridge_exposes_a_validated_stock_route(self):
        bridge = (ROOT / "meme6-ai-bridge.py").read_text(encoding="utf-8")
        self.assertIn('if self.path.split("?")[0] == "/stocks/chart":', bridge)
        self.assertIn("def fetch_stock_chart(symbol: str) -> dict:", bridge)
        self.assertIn('SYMBOL_RE = re.compile(r"^[A-Z][A-Z0-9.\\-]{0,9}$")', bridge)
        self.assertIn('"candles": candles', bridge)

    def test_readme_documents_the_stock_view(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("ANT", readme)


if __name__ == "__main__":
    unittest.main()
