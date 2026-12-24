# aitvanhf.cv · 工具核查 + 羊毛站

Cloudflare Worker `aitvanhf-site` 托管（免费计划），路由 `aitvanhf.cv/*` 与
`www.aitvanhf.cv/*`。www 由 Worker 301 跳根域名，canonical 统一
`https://aitvanhf.cv`。

## 结构（2026-12-21 SEO 改造后）
- `data.json`：唯一内容源。tools / deals 数组，每条含 slug、name、
  seo_title、desc、free/cond、warn、date，可选 pain、url。
- `build.py`：从 data.json 生成全部页面与 Worker 脚本。
  - `dist/`：生成物预览（首页服务端直出卡片、`/tools/<slug>`、
    `/deals/<slug>` 独立页、`robots.txt`、`sitemap.xml`、`rss.xml`、
    `og.svg`、404 页）。每页含 title/description/canonical/OG/Twitter
    meta 与 JSON-LD（WebSite / Article+FAQPage+BreadcrumbList）。
  - `worker.js`：内嵌全部页面路由表；未知路径返回 404，尾斜杠 301
    去斜杠，www 301 跳根域名。
- `index.html`：v1 单文件版，保留作历史，不再部署。
- `PROMO.md`：首发推广文案稿（未发布）。

## 加条目 / 更新内容
1. 在 `data.json` 的 tools 或 deals 里加一条（slug 用小写连字符）。
   每条必须带核查日期；未核实项写进 warn，禁止把官方声称写成实测；
   seo_title 按搜索意图写，如「X 免费吗？要绑卡吗？国内能用吗｜核查」。
2. 本地预览：`python3 build.py`，看 `dist/`。
3. 部署：`python3 build.py --deploy`
   （经 Cloudflare 连接器 PUT 更新 Worker `aitvanhf-site`，代码以
   gzip+base64 传输以避开单参数长度上限；不改路由与 DNS）。
4. 验证：`/`、新条目页、`/robots.txt`、`/sitemap.xml`、`/rss.xml`、
   任意不存在路径应 404、www 应 301 到根域名。本地 curl 走代理偶发
   000，多重试几次交叉验证。

## 内容维护规矩
- 每日福利巡逻（deals-daily-patrol）产出经确认后追加到 deals，
  过期条目删除或标注已结束。
- 头条/小红书核查过的工具同步追加到 tools。

## 待办
- Google Search Console / Bing 站长提交：需 Ethan 登录生成验证码；
  DNS TXT 验证记录可代加（只加不删）。
- Email Routing（hi@aitvanhf.cv）：需 Ethan 确认目标邮箱后开通。

## 状态
- 2026-12-20：v1 建成（7 工具 + 3 福利），21:41 上线 Worker。
- 2026-12-21：SEO 改造上线——独立工具/羊毛页、服务端直出首页、
  robots/sitemap/RSS/OG/JSON-LD、www 301、真 404；逐 URL 验证通过。
  首发推广文案见 PROMO.md（未在任何平台发布）。
- 2026-12-21：新增 /factcheck 中文事实核查工具验证落地页（factcheck.html，build.py 注入路由+sitemap）：价值主张/痛点/三步用法/示例报告/定价假设（免费/¥29/¥99，标注内测不收费）/mailto 内测申请；演示为纯前端断言抽取（数字/日期/百分比/引用/绝对化表述），文本不上传。已部署并验证 /factcheck 200、首页 200、404 正常。注：hi@aitvanhf.cv Email Routing 尚未开通，mailto 留资需先开通转发才收得到。
- 2026-12-21：首页新增「事实核查工具（内测）」入口卡片（搜索框下方，链 /factcheck），已部署验证首页/factcheck/robots/sitemap/rss 200、未知路径 404。hi@ Email Routing 已开通并测试通过（转发 Gmail）。
- 2026-12-21：SEO 内链优化上线——每篇工具/羊毛文章文末加「这篇是怎么核查的」自然入口链 /factcheck，全站页脚加核查工具链接，相关核查改为同栏目3+跨栏目2；/factcheck 补 og:image/Twitter/RSS alternate 与 JSON-LD（SoftwareApplication+FAQPage+Breadcrumb，报价0=内测免费）及可见 FAQ 与核查案例内链。实测全站 12 页+robots/sitemap/rss/og 200、未知路径 404、www 301。
- 2026-12-23：新增 Keenable 核查页 /tools/keenable-free（每月10万次免费、不绑卡、隐私邮箱坑）并部署验证 200、sitemap/首页内链含新页；同批构建保留 /css-transitions 路由。
- 2026-12-23：新增 /css-transitions CSS 过渡动画生成器（css-transitions.html，build.py 注入路由+sitemap，首页加 feature 入口卡）：8 种原创过渡效果（卡片缩放/弹窗淡入上浮/下拉展开/按钮悬停/图片遮罩/列表滑入/标签页切换/骨架屏闪烁），实时预览+时长/缓动（含自定义 cubic-bezier）/延迟调节+一键复制，纯前端零外部请求。灵感来自 GitHub Trending 的 transitions.dev，未复制其代码/文案/命名。Ethan 批准的新词站测试：判定线为上线 7 天点击不过 500 就关（约 2026-12-30 复查）。已部署验证 /css-transitions 200、首页/factcheck/sitemap 200、未知路径 404、www 301。

- 2026-12-23：/css-transitions 升级版上线（Ethan 反馈与参考站差距大）：效果 8→24 种（入场5/悬停5/展开切换5/列表加载5/反馈4，全部原创实现，未复制 transitions.dev 代码/文案/命名/素材），画廊式布局+真实组件预览（卡片/菜单/弹窗/抽屉/列表/开关等）、搜索+分类筛选、粘性参数面板、深色视觉重做。已部署验证 /css-transitions、首页、/factcheck、sitemap 200，未知路径 404。7 天判定线不变（约 2026-12-30 复查）。
- 2026-12-23：/css-transitions 视觉重做（Ethan 反馈 AI 味太浓）：去掉深色渐变光晕/玻璃拟态/渐变标题按钮/大圆角悬停上浮，改为编辑排版+瑞士风格——纸面浅底 #fafafa、近黑正文、克莱因蓝 #002FA7 单强调色、发丝线分隔、直角卡片网格、等宽字体标签与数字、点阵预览区、黑底代码区。24 效果/搜索/筛选/参数/复制逻辑未动，生成代码配色同步改为克莱因蓝。已部署验证四页 200。

## IndexNow（2026-12-23 装好）
- Key：`d6f1b15ed6a94bcd373a357b85203afe`（公开验证文件，非秘密）
- Key 文件：https://aitvanhf.cv/d6f1b15ed6a94bcd373a357b85203afe.txt
  （build.py 注入路由，内容即 key 本身）
- 首次推送：2026-12-23 提交 sitemap 全部 14 个 URL，
  POST https://api.indexnow.org/indexnow 返回 HTTP 202（已接受）。
  覆盖 Bing/Yandex 等 IndexNow 参与方；Google 不参与 IndexNow，
  Google 收录仍需 Search Console 提交。
- 新页面上线后复用推送（提交全部 sitemap URL 即可，重复提交无害）：
  ```bash
  KEY=d6f1b15ed6a94bcd373a357b85203afe
  URLS=$(curl -s https://aitvanhf.cv/sitemap.xml | grep -o '<loc>[^<]*</loc>' | sed 's/<[^>]*>//g')
  python3 -c "
  import json,sys
  urls=[l.strip() for l in sys.stdin if l.strip()]
  key='$KEY'
  print(json.dumps({'host':'aitvanhf.cv','key':key,'keyLocation':f'https://aitvanhf.cv/{key}.txt','urlList':urls}))
  " <<< "$URLS" > /tmp/indexnow.json
  curl -s -w '\nHTTP %{http_code}\n' -X POST https://api.indexnow.org/indexnow \
    -H 'Content-Type: application/json; charset=utf-8' --data @/tmp/indexnow.json
  ```
  返回 200/202 即成功。

## 全站风格规范（2026-12-23 统一改版）
编辑排版 / 瑞士国际主义，与 /css-transitions 一致。共享样式唯一落点：
`style.css`（build.py 注入 `/style.css` 路由，全部页面 `<link>` 引用；
页面专属样式只写在该页 `<style>` 里并使用共享变量，不得另起配色）。
- 色值：纸面底 `#fafafa`、正文近黑 `#141414`、次级 `#5c5c5c`、弱化 `#8a8a8a`、
  发丝线 `#dcdcdc`、强线 `#141414`、唯一强调色克莱因蓝 `#002fa7`（hover `#00247d`）、
  预览/浅灰底 `#f1f1ee`、代码区黑底 `#141414`。零渐变。
- 字体：系统无衬线栈（-apple-system / PingFang SC / Microsoft YaHei）；
  标签、数字、面包屑用等宽栈（ui-monospace / Menlo / Consolas），小字大写加字距。
- 标题：粗黑体（800）、紧字距（-0.03em）、大字号 clamp；章节标题 22px + 2px 黑色下线，
  副注用等宽小字。
- 组件：直角（border-radius:0）、发丝线拼接卡片网格（无间距、无阴影）、
  筛选为连排分段控件（选中黑白反转）、搜索框直角黑边、标签直角等宽小字
  （free=克莱因蓝描边、warn=黑描边、hi=蓝底白字）、按钮克莱因蓝实底直角、
  feature 入口白底黑边+左侧 4px 蓝线、详情 box 白底+顶部 4px 黑线。
- 顶栏全站统一：左 `AITVANHF.CV` 等宽品牌字，右导航（首页/事实核查工具/CSS 过渡生成器/RSS），
  底部 1px 黑线；页脚统一（build.py 的 FOOTER，独立页照此结构）。
- 禁止：玻璃拟态、渐变光晕、渐变标题/按钮、大圆角、悬停上浮、大阴影、多色点缀。
- 移动端 ≤560px 单列；`prefers-reduced-motion` 关闭过渡/动画；纯前端零外部请求。
- 新页面照此：引用 `/style.css` + 顶栏/页脚结构 + 上述组件类名即可。
- 2026-12-23 改版范围：首页、/factcheck、8 工具页、3 福利页、404、og.svg 全部套用；
  /css-transitions 接入共享样式（其页内样式后置覆盖，外观不变）。
  首页 feature 卡文案顺手修正为 24 种效果。部署时连接器超时但实际已生效，
  逐页验证 19 路由 200、未知路径 404、www 301、无旧深色残留。
- 2026-12-23：SEO P1 上线（Ethan 批准，wang ethan 侧提出）：新增 /about（定位/核查方法/更新机制，联系 hi@aitvanhf.cv）与 /llms.txt，about 入 sitemap（lastmod 2026-12-23）与全站顶栏/页脚内链（factcheck/css-transitions 同步）；Worker 加 Cache API 边缘缓存（此前响应不进边缘缓存、命中 0%），HTML 改 max-age=300+s-maxage=3600+stale-while-revalidate，非 HTML max-age=3600+s-maxage=86400——注意部署后旧 HTML 边缘缓存最长约 1 小时才刷新。部署连接器超时但实际生效，传播期 /about 曾短暂 404，稳定后实测 about/llms.txt/首页/factcheck/css-transitions/sitemap 200、未知路径真 404。
- 2026-12-23：SEO P2 上线（Ethan 批准，署名核查员老E）：/factcheck、/tools/gemini-api-free、/tools/keenable-free 三页扩为实测长文模板（结论→步骤→实测记录→额度/限制→同类对比→未核实项→FAQ→更新日志）。tools 长文走 data.json 可选 long 字段 + build.py 模板渲染（author/updated 字段驱动署名与 sitemap lastmod）；factcheck.html 手工扩长文，演示/定价假设/mailto 内测入口保留。无真实截图处用文字实测记录并如实说明，Keenable fetch、Gemini 国内直连等未实测项明确标注。部署成功，验证三页/首页/about/llms.txt 200、未知路径 404、sitemap 含三页（边缘缓存传播期新旧交替，约 1 小时内刷新）；IndexNow 推送 sitemap 15 URL 返回 HTTP 200。
- 2026-12-23：新增 /privacy 隐私政策页（Ethan 批准，为后续申请 AdSense 做准备；未申请、未加广告代码）：build.py privacy() 照 about 方式实现，进 sitemap（lastmod 2026-12-23）、全站页脚与 factcheck/css-transitions 页脚加链接、llms.txt 加入口。内容如实写现状：无账号系统、factcheck 演示与 CSS 生成器纯前端不上传、无自有统计/追踪脚本、不主动设 Cookie（已核代码：无 analytics/cookie/localStorage/fetch 上报）；Cloudflare 托管日志说明；Cookie/广告披露写明目前未投放、未来如启用 AdSense 则 Google 及第三方供应商用 Cookie（含 DoubleClick）投放、可经 adssettings.google.com 与 aboutads.info 停用。部署成功，验证 /privacy 200 含披露、首页页脚含链接、sitemap 含 /privacy、未知路径真 404、P1/P2 页面无回退；IndexNow 推送 /privacy 返回 HTTP 200。
- 2026-12-23：剩余 9 薄页全部扩为长文（Ethan 批准，为申请 AdSense 做准备；未申请、未加广告代码）：tools 的 bentopdf/layerpx/vocci/immich/mimik/neoread 与 deals 的 ola-cv-free-domain/cloudflare-free/daily-deals-patrol 均加 long 字段+author 核查员老E+updated 2026-12-23，build.py 模板小节标题改「核查 / 实测情况」以区分核查与实测。事实逐页核官方来源（BentoPDF 官方站/README、LayerPx 官方定价口径、Vocci 官方定价页、Immich 官方文档、Mimik 官方站、NeoRead 官方仓库、ola.cv 官方定价页、Cloudflare 官方限额）；ola.cv/Cloudflare/BentoPDF 用真实记录，其余明说未亲自实测，未核实项逐条标注（ola 优惠码当前有效性未重新实测、Vocci 中文转写未实测等）。daily-deals-patrol 扩为栏目说明。条目 url 改为官方入口。部署成功，9 页线上 200 含署名（3 页边缘缓存旧版经单 URL purge 后刷新），首页/privacy/factcheck 200、未知路径真 404、sitemap 16 URL；IndexNow 推送 9 URL 返回 HTTP 200。
- 2026-12-23：/css-transitions 扩为长文（Ethan 批准扩厚薄页，为申请 AdSense 做准备；未申请、未加广告代码）：生成器下方加结论→怎么用→实测情况→限制明细→同类对比→未核实项→FAQ（6 条）→更新日志，署名核查员老E，标题改长尾问法「CSS 过渡生成器免费吗？要登录吗？代码能直接用吗？」，JSON-LD 补 author/dateModified 且 FAQ 与可见一致。如实写本站自有工具身份，不编造用户数/点击；限制写明只生成 CSS 不生成 JS、通用类名冲突、max-height/标签宽度/steps 假设值、生成代码不含 prefers-reduced-motion；浏览器逐版本兼容、真机、框架接法、使用量标未核实。生成器 24 效果/搜索/筛选/参数/复制逻辑未动（JS 语法检查通过）。
- 2026-12-23：英文版试点上线（Ethan 批准，英文署名 LaoE, the Fact-Checker）：/en 子目录 6 页——英文首页、/en/factcheck、/en/tools/gemini-api-free、/en/tools/keenable-free、/en/about、/en/privacy。英文内容数据在 data-en.json（卡片译文全站条目 + 两篇长文全译，结论/步骤/实测/限制/对比/未核实/FAQ/更新日志齐全，未核实标注保留）；build.py 模板层实现 lang/hreflang（仅 6 组配对页双向 zh-CN/en + x-default 指中文版，未配对中文页不加）与语言切换（有对应页链对应页，否则链对方首页）；factcheck 英文版为手工页 factcheck-en.html（演示界面英文、抽取逻辑不变、示例稿保留中文）。英文首页无英文版条目链回中文页并标 (Chinese)。sitemap 22 URL（含 xhtml hreflang alternates），llms.txt 加英文入口。/en 为 canonical，/en/ 按现站规则 301 去斜杠。部署成功，6 英文页线上 200 lang=en hreflang 互链正确（2 页部署传播期曾短暂 404、sitemap 旧缓存经单 URL purge 刷新），中文首页/factcheck/privacy/about 无回退，未知路径真 404；IndexNow 推送 6 英文 URL 返回 HTTP 200。试点跑 2-4 周看 GSC 英文曝光点击再决定扩全站。
- 2026-12-24：启用 Cloudflare Web Analytics（Ethan 批准）。核查发现 RUM 后台本就为 on、auto_install=true（2026-12-20 建站时创建），但自动注入对 Worker 直出 HTML 不生效，线上页面一直无 beacon；改为 build.py 在构建时把官方 beacon 脚本注入全部 23 个 HTML 页（含英文版与 404），并把 auto_install 关掉防重复计数（手动模式，RUM 仍 on）。/privacy 与 /en/privacy 同步更新（2026-12-24 生效）：写明无 Cookie/localStorage 聚合统计、用途与不含工具输入文本；css-transitions 页内「无统计/零外部请求」旧说法一并修正。部署成功，线上 /、/css-transitions、/factcheck、/en、/privacy、/en/privacy 均 200 且含 beacon，未知路径真 404。部署前后台基线（GraphQL，UTC 日，含爬虫/测试/资源请求，仅对照）：12-20 请求 203/页面浏览 193，12-21 请求 2935/浏览 250，12-22 请求 270/浏览 181，12-23 请求 896/浏览 479；12-20~23 路径请求 / 619、/factcheck 71、/css-transitions 47。判定线（CSS 500 点击、factcheck 300 访问）自 2026-12-24 起以 Web Analytics 页面浏览为准，部署前数字不可比。
