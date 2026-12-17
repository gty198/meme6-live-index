# MEME6 实时指数

一个单文件静态网页，用于展示 MEME6 加权实时指数和成分币行情图表。

![MEME6 实时指数预览](assets/meme6-preview.jpg)
## 在线预览：
打开<https://gty198.github.io/meme6-live-index/>
## 功能

- 实时获取 Binance Vision K 线数据
- 支持多周期切换
- 图表顶部可切换 **MEME6 等权指数 / BTC/USDT / 恐慌指数 / ANT / AMD**：BTC 走同一套 K 线、MA、RSI、成交量与 AI 盯盘，头部显示币安 24h 涨跌幅；恐慌指数来自 alternative.me（Crypto Fear & Greed，0–100），日频读数按「昨值→今值」合成日 K，支持周线聚合，盘中周期自动禁用；ANT（`ANTHROPIC-USDT-SWAP` 永续）与 AMD（`XAMD-USDT` 代币化股票现货）直连 OKX 公共行情接口（带 CORS，无需本机桥），周期 1m–1w（8h 由 4H 两根合成，因为 OKX 的 bar 枚举没有 8H），30 秒轮询刷新（指数口径不受影响，后三者仅作对照视图）
- K 线、成交量、MA、RSI 指标展示
- 支持拖拽查看历史、滚轮缩放、双击回到最新
- AI 盯盘：本地指标引擎实时扫描均线排列/交叉、RSI 极值、量能放大、20 期高低点突破与单根急涨急跌，给出 −100~+100 强度评分和中文盯盘结论；可开启浏览器通知 + 提示音的异动提醒
- 大模型解读：默认走本机 Magpie 大模型路由（经 `meme6-ai-bridge.command` 转发，无需 API Key）；也可在 ⚙ 里填任意 OpenAI 兼容接口的 Base / 模型 / Key，Key 只存在本机 localStorage

## 接入本机 Magpie 大模型路由

1. 确认 Magpie 在跑（它监听 `127.0.0.1:3425`，提供 `/v1/chat/completions`、`/v1/models`）。
2. 双击 `meme6-ai-bridge.command`（或 `python3 meme6-ai-bridge.py`），保持窗口打开。桥监听 `127.0.0.1:3435`。
3. 打开页面 → AI 盯盘 → ⚙ → 点「用本机 Magpie」。面板会显示「已连接本机 Magpie 路由 · N 个模型」，模型框可用下拉切换。
4. 点「大模型解读」即可生成盯盘结论。

为什么要这一层桥：Magpie 只对「Settings → Network and sharing → Web pages」里登记的网页放行，未登记的 Origin 直接 403，且不返回 CORS 头；GitHub Pages 是 https 页面，访问 `http://127.0.0.1` 还要过私有网络预检。桥只监听回环地址、只转发 `/v1/*`、剥掉浏览器 Origin，不保存也不注入任何密钥。

模型留空时，页面会从本机 Magpie 已启用的模型中优先选择 `workbuddy-ai/deepseek-v4.1-flash`，其次是 `workbuddy-ai/hy4flash-free`。也可在 Magpie 设置里把 `https://gty198.github.io` 加入网页白名单，用网关密钥直连 `http://127.0.0.1:3425/v1`。

## 本地预览

```bash
python3 -m http.server 8000
```

打开 <http://localhost:8000/>。

## 文件

- `index.html`：GitHub Pages 入口文件
- `meme6-ai-bridge.py` / `meme6-ai-bridge.command`：本机 Magpie 转发桥（回环地址，仅转发 `/v1/*`）
- `meme-index.html`：原始页面文件
