# POC-05 · Vite proxy 能把 `/api/ask` 透传到 8000，且前端能按 `chart.type` 出图

> 2026-12-01。时间盒内完成。本记录写完不再修改。

## 假设（要证伪什么）

「一个最小 Vue3 + Vite 工程，`server.proxy` 把 `/api` 透传到 `127.0.0.1:8000` 后，浏览器里能拿到真实 `POST /api/ask` 的 12 键响应，并按 `chart.type` 分别渲染出 ECharts 折线/柱状、大数字、表格。」

反例：proxy 只对 GET 生效、POST 被吞；或 ECharts 在 Vite 打包后拿不到 `canvas`；或 `chart.x`/`chart.y` 是中文列名而 `columns[].name` 对不上导致取不到数据。

## 做法

- 与 `AGENTS.md` §4 的一致性说明：本实验按 **walking skeleton** 口径，代码直接落 `frontend/`（不是 `spike/`），因为 P7 要的就是这套工程，再在 `spike/` 写一遍等于写两次。
- 工程：`frontend/` 下最小 Vue3 + Vite，**不引入 UI 框架**，不写路由、不写状态管理。
  - `package.json`：`vue@^3.5.46`、`echarts@^6.1.0`、`vite@^8.4.0`、`@vitejs/plugin-vue@^6.0.11`。
  - `vite.config.js`：`server.port = 5173`、`server.proxy['/api'] = { target: 'http://127.0.0.1:8000', changeOrigin: true }`。
  - `index.html`、`src/main.js`、`src/App.vue`（单文件承载全部四件事，POC 阶段不拆组件）。
- `App.vue` 的四条渲染分支：
  1. 输入问句 → 点「提问」→ `fetch('/api/ask', {method:'POST'})`；
  2. 表格：无条件渲染 `columns`/`rows`（`columns[].label` 作表头）；
  3. 图表：`bar`/`line` 用 ECharts（x 取 `chart.x` 列的 `String()`，y 取 `chart.y` 列的 `Number()`）；`metric` 显示大数字；`table` 只显示表格；**未知类型降级为表格**（不画图）；
  4. 元信息：`brief`、`assumed`、`elapsed_ms`、`row_count`、`truncated`、`chart.type`，外加「调试区」展示原始 `sql` 与原始响应 JSON。
- 列名解析：`colIndex(name)` 同时匹配 `columns[].name` 与 `columns[].label`，避免中文标签与字段名不一致时取不到列。

## 命令与输出（证据，必须真实粘贴）

### 1. 工具链

```
$ node --version
v26.5.1

$ npm --version
11.17.0
```

### 2. 后端基线（确认 8000 是活的，且本实验没动它）

```
$ curl -s http://127.0.0.1:8000/api/health
{"db":true,"model":true,"demo_data":false}
```

### 3. 安装依赖

```
$ cd frontend && npm install
added 39 packages, and audited 40 packages in 2m

9 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
```

### 4. 构建（硬证据）

```
$ cd frontend && rm -rf dist && npm run build

> qa-system-frontend@0.0.0 build
> vite build

vite v8.4.0 building client environment for production...
transforming...
✓ 604 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                     0.41 kB │ gzip:   0.31 kB
dist/assets/index--OZDIc2I.css      2.06 kB │ gzip:   0.74 kB
dist/assets/index-Bvx9x7Dw.js   1,188.36 kB │ gzip: 398.50 kB

[plugin builtin:vite-reporter]
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 765ms
```

> 500 kB 警告来自 ECharts 全量引入，**不是错误**，`exit code: 0`。P7 若要压体积再改按需引入。

### 5. dev server 起来

```
$ cd frontend && npm run dev -- --host 127.0.0.1

> qa-system-frontend@0.0.0 dev
> vite --host 127.0.0.1

  VITE v8.4.0  ready in 1862 ms

  ➜  Local:   http://127.0.0.1:5173/
```

### 6. proxy 验证（本实验的核心判据）

```
$ curl -s http://127.0.0.1:5173/api/health
{"db":true,"model":true,"demo_data":false}

$ curl -s -X POST http://127.0.0.1:5173/api/ask -H 'Content-Type: application/json' -d '{"question":"最近 7 天每天的检索次数"}'
{"ok":true,"sql":"SELECT DATE(s.search_time) AS 日期, COUNT(*) AS 检索次数 FROM search_log AS s WHERE DATE(s.search_time) BETWEEN DATE_SUB(CURRENT_DATE, INTERVAL '6' DAY) AND CURRENT_DATE GROUP BY DATE(s.search_time) ORDER BY 日期 LIMIT 1000","columns":[{"name":"日期","label":"日期","type":"date"},{"name":"检索次数","label":"检索次数","type":"number"}],"rows":[["2026-11-25",145],["2026-11-26",146],["2026-11-27",145],["2026-11-28",144],["2026-11-29",144],["2026-11-30",143],["2026-12-01",142]],"row_count":7,"truncated":false,"chart":{"type":"line","x":"日期","y":"检索次数"},"brief":"近 7 天（含今天）每天检索次数","assumed":[],"elapsed_ms":54,"tokens":{"input":0,"output":0},"retried":false}
```

`ok:true`、`chart.type=line`、`row_count=7` —— **POST 经 proxy 通了**，不是 GET 才通。

另两句经 proxy 也通（`ok` / `row_count` / `chart.type`）：

```
2024 年下载量前 10 的文献        → ok=True rows=7 chart={'type': 'bar',  'x': '标题', 'y': '下载量'}
按学科统计文献数量和平均下载量   → ok=True rows=8 chart={'type': 'bar',  'x': '学科', 'y': '文献数量'}
```

### 7. 浏览器实测（证明「出图」而不只是「接口通」）

Playwright 打开 `http://127.0.0.1:5173/`，点「提问」，页面实际渲染：

- 元信息条：`brief: 近 7 天（含今天）每天检索次数` / `assumed: （无）` / `elapsed_ms: 71` / `row_count: 7` / `truncated: false` / `chart.type: line`，`x= 日期`、`y= 检索次数`；
- ECharts 折线图：7 个日期点 `2026-11-25 … 2026-12-01`，y 轴 0–150，数值 145/146/145/144/144/143/142；
- 表格：表头 `日期 | 检索次数`，7 行；
- 调试区：原始 `sql` 与原始响应 JSON 均可见。

控制台唯一报错是 `favicon.ico` 404（未放图标），**与渲染无关**。

四条 `chart.type` 分支用桩响应逐条验证（`window.fetch` 临时替换，不动后端）：

```
metric → chartTag="chart.type：metric y=总数"  hasCanvas=false hasMetric=true  metricText="40"  tableRows=1
table  → chartTag="chart.type：table"          hasCanvas=false hasMetric=false               tableRows=2
pie    → chartTag="chart.type：pie x=c y=c"    hasCanvas=false hasMetric=false               tableRows=1   ← 未知类型降级为表格
```

即：`metric` 出大数字、`table` 只出表格、未知类型（`pie`）不画图只出表格，符合技术文档 §4.5「未知类型降级 `table`」。

### 8. 收工

dev server 已停（`job_kill`），8000 端口后端未动，`curl -s http://127.0.0.1:8000/api/health` 仍返回 `{"db":true,"model":true,"demo_data":false}`。

`node_modules/` 与 `dist/` 已被仓库既有 `.gitignore` 忽略：

```
$ git check-ignore -v frontend/node_modules frontend/dist
.gitignore:14:node_modules/	frontend/node_modules
.gitignore:15:dist/	frontend/dist
```

## 结论

- [x] 能
- [ ] 不能

依据：`npm run build` 退出码 0 且产出 `dist/assets/index-Bvx9x7Dw.js`；`curl -X POST http://127.0.0.1:5173/api/ask` 返回 `ok:true` 且 `chart.type=line`（**POST 经 proxy 通**，不是只有 GET 通）；浏览器实测折线图 7 点、表格 7 行、调试区有 SQL；`metric`/`table`/未知类型三条分支各自行为正确。

## 若不通过

不适用（结论为「能」）。

## 回流（交人决定，不要自己改文档）

1. **技术文档 §5 模块树写的是 `vite.config.ts` + `components/{AskForm,ResultTable,ChartCard,DebugBar}.vue` + `api/client.ts` + `types.ts`（TS 五文件）**，本 POC 落的是 `vite.config.js` + 单文件 `App.vue`（JS）。POC 阶段按「最小工程」口径没拆组件、没上 TS。**P7 是否要按 §5 拆成 4 组件 + TS，需要人定**——若坚持 TS，则 P7 要重写一遍而不是增量改。
2. **技术文档 §5 未写 `frontend/package.json` 的依赖版本**，本 POC 实测可用组合为 `vue 3.5.46 / vite 8.4.0 / @vitejs/plugin-vue 6.0.11 / echarts 6.1.0`（Node 26.5.1）。建议回填到 §2.3 环境表，否则换机器按「最新版」装可能踩 Vite 大版本差异。
3. **ECharts 全量引入使产物 1,188 kB（gzip 398 kB）**，构建有 500 kB 警告。演示本机无所谓，但若 §9 有体积/首屏要求，P7 需改按需引入（`echarts/core` + 只注册 `LineChart`/`BarChart`）。技术文档目前没写这条约束。
4. **`chart.x`/`chart.y` 与 `columns[].name` 的对应关系文档没写明**（是匹配 `name` 还是 `label`）。本 POC 两者都匹配才稳。建议 §4.5 补一句「`chart.x`/`chart.y` 取 `columns[].name`」，前端就不必做双匹配。
