# MEME6 实时指数

一个单文件静态网页，用于展示 MEME6 加权实时指数和成分币行情图表。

![MEME6 实时指数预览](assets/meme6-preview.jpg)
## 在线预览：
打开<https://gty198.github.io/meme6-live-index/>
## 功能

- 实时获取 Binance Vision K 线数据
- 支持多周期切换
- K 线、成交量、MA、RSI 指标展示
- 支持拖拽查看历史、滚轮缩放、双击回到最新
- AI 盯盘：本地指标引擎实时扫描均线排列/交叉、RSI 极值、量能放大、20 期高低点突破与单根急涨急跌，给出 −100~+100 强度评分和中文盯盘结论；可开启浏览器通知 + 提示音的异动提醒
- 大模型解读（可选）：在面板 ⚙ 里填入任意 OpenAI 兼容接口的 Base / 模型 / Key，点「大模型解读」生成自然语言盯盘结论；Key 只存在本机 localStorage，不写入页面

## 本地预览

```bash
python3 -m http.server 8000
```

打开 <http://localhost:8000/>。

## 文件

- `index.html`：GitHub Pages 入口文件
- `meme-index.html`：原始页面文件
