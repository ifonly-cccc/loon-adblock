# Loon 插件与分流规则

[![支付规则更新状态](https://img.shields.io/github/actions/workflow/status/ifonly-cccc/loon-adblock/payment.yml?label=Payment&logo=github)](https://github.com/ifonly-cccc/loon-adblock/actions/workflows/payment.yml)
[![AI 和抖音规则更新状态](https://img.shields.io/github/actions/workflow/status/ifonly-cccc/loon-adblock/app-rules.yml?label=AI%20%26%20Douyin&logo=github)](https://github.com/ifonly-cccc/loon-adblock/actions/workflows/app-rules.yml)
[![Meta 规则更新状态](https://img.shields.io/github/actions/workflow/status/ifonly-cccc/loon-adblock/meta.yml?label=Meta&logo=github)](https://github.com/ifonly-cccc/loon-adblock/actions/workflows/meta.yml)
[![Telegram 规则更新状态](https://img.shields.io/github/actions/workflow/status/ifonly-cccc/loon-adblock/telegram.yml?label=Telegram&logo=github)](https://github.com/ifonly-cccc/loon-adblock/actions/workflows/telegram.yml)
[![流媒体规则更新状态](https://img.shields.io/github/actions/workflow/status/ifonly-cccc/loon-adblock/streaming.yml?label=Streaming&logo=github)](https://github.com/ifonly-cccc/loon-adblock/actions/workflows/streaming.yml)

[应用插件](#应用插件)用于过滤广告和调整界面。[分流规则](#分流规则)可为不同服务分别选择网络出口。两类功能均可单独使用。

在 iPhone 上点「安装」或「订阅」导入 Loon，长按「地址」可复制链接。点名称可查看源码。

## 应用插件

| 应&nbsp;用&nbsp;·&nbsp;安&nbsp;装 | 功能与影响 |
| :---: | --- |
| **[Keep](KeepQuiet.lpx)**<br>[安装][keep] · [地址][keep-url] | 过滤开屏广告和「AI 洞察」。底栏只留「运动」和「我的」。常用项目中有健身房训练时，启动后默认选中它。 |
| **[瑞幸咖啡](LuckinQuiet.lpx)**<br>[安装][luckin] · [地址][luckin-url] | 过滤开屏广告及首页、菜单的营销弹窗，保留轮播和点单入口。插件限制两个共享解析地址的 443 端口，**可能影响其他 App**。 |
| **[自如](ZiroomQuiet.lpx)**<br>[安装][ziroom] · [地址][ziroom-url] | 拦截开屏和整租、合租搜索广告请求，停止直播预览。卡片仍在，**手动观看同一直播流也会受影响**。 |
| **[哔哩哔哩](BiliDynamic-Jacob.lpx)**<br>[安装][bili] · [地址][bili-url] | 当 [Jacob](https://github.com/ifflagged/Romeo/blob/main/Modules/Loon/Jacob.lpx) 只保留「首页、我的」时，补回「动态」。将补丁排在 **Jacob 下方**，同时启用两者。 |

这些插件使用 HTTPS 复写。开启 Loon 的「复写」和 MitM，安装并信任本机 Loon 生成的 CA 证书，再完全退出目标 App 并重新打开。

## 分流规则

iPhone 和 Mac 均可使用。切换到**分流模式**，在 Loon 的「规则」中为各订阅选择策略，无需开启 MitM。

| 规&nbsp;则&nbsp;·&nbsp;订&nbsp;阅 | 覆盖范围 |
| :---: | --- |
| **[Payment](rules/Payment.list)**<br>[订阅][payment] · [地址][payment-url] | PayPal、Apple Pay 网页支付与扫码、Stripe、Adyen、Visa、Mastercard 等 |
| **[AI](rules/AI.list)**<br>[订阅][ai] · [地址][ai-url] | ChatGPT、Gemini、Claude、Copilot、Cursor 等。Mac 还可按应用包路径匹配 ChatGPT、Gemini、Antigravity 和 Muse。 |
| **[Meta](rules/Meta.list)**<br>[订阅][meta] · [地址][meta-url] | Facebook、Instagram、WhatsApp、Messenger、Threads、Meta AI 和 Muse。包含 Graph 接口、媒体 CDN 及 Meta 服务使用的 IPv4 和 IPv6 网段。 |
| **[Telegram](rules/Telegram.list)**<br>[订阅][telegram] · [地址][telegram-url] | Telegram 官方网段、网页、短链接、媒体 CDN 和部分第三方客户端。Fragment、TON 和 TON Center 也跟随此出口。 |
| **[Douyin 抖音](rules/Douyin.list)**<br>[订阅][douyin] · [地址][douyin-url] | 国内抖音、抖音电商与支付、火山版和汽水音乐。Mac 还可匹配抖音应用包路径。TikTok 收录在 Streaming 中。 |
| **[Xiaohongshu 小红书](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/xiaohongshu.list)**<br>[订阅][xiaohongshu] · [地址][xiaohongshu-url] | 小红书主站、分享短链接、图片和视频 CDN，也包含 RedNote 和点点 AI。由 MetaCubeX 直接提供。 |
| **[Streaming](rules/Streaming.list)**<br>[订阅][streaming] · [地址][streaming-url] | YouTube、TikTok、Netflix、Disney+、Prime Video、Apple TV+、Spotify 等 |

**Mac 和 iPhone 共用订阅地址。** AI 和抖音先匹配域名等网络规则。Mac 还会检查[进程规则](https://nsloon.app/docs/Rule/process_rule)，应用包名称和大小写须与规则一致。iPhone 忽略进程规则。

**Muse** 会同时访问 `meta.ai`、`meta.com` 和 `facebook.com`。要让这些请求使用同一出口，请为 AI 和 Meta 选择相同策略，并将两份订阅放在通用代理规则之前。

<details>
<summary>哪些服务可能受到其他规则影响？</summary>

- **共享域名** `js.stripe.com` 同时匹配 Payment 和 AI。若要让共享域名跟随某项服务，将对应的订阅放在其他匹配项之前。
- **Meta** 其他应用使用 Facebook 登录或访问相同的 Graph 接口时也会命中。仅在名称中含有 `facebook` 或 `fbcdn` 的域名不再自动归入 Meta。为兼容直接按 IP 连接的请求，恢复了 [WhatsApp 历史地址](rules/licenses/README.md#meta)。当前用途尚未完全确认，地址若已重新分配，其他服务也可能命中。遇到误匹配可单独停用 Meta，保留 AI。
- **支付** 按 `paypal` 关键词匹配时，中国区入口和域名含该词的第三方网站也会命中。发卡行验证页、钱包加卡和商户自有收银台可能走其他出口。
- **流媒体** 包含共享域名，例如 `buy.itunes.apple.com` 和提供部分 Google 图片的 `ggpht.com`。YouTube 规则不再整域匹配 `gvt1.com`、`gvt2.com` 和 `video.google.com`。实际可播放内容取决于平台、账号和出口。

</details>

## 常见问题

**点击后没有打开 Loon？** 用 Safari 打开[本页](https://github.com/ifonly-cccc/loon-adblock#readme)重试，或复制表中的「地址」，在 Loon 的「插件」或「规则」中手动添加。参见 [Loon 导入说明](https://nsloon.app/docs/Scheme/)。

**插件没有生效？** 确认插件已启用，并检查是否有其他插件改写同一请求。可查看 [Keep](docs/Keep.md)、[瑞幸咖啡](docs/瑞幸咖啡.md)、[自如](docs/自如.md) 和 [哔哩哔哩](docs/哔哩哔哩.md) 的使用说明，或查阅[去广告经验](去广告经验.md)。

**分流不符合预期？** 先看请求命中的规则和来源，再检查订阅顺序、策略和更新状态。遇到漏分流、误匹配或上游停止维护时，参见[分流规则复核](分流规则复核.md)。

**如何更新？** 在 Loon 中刷新已添加的远程插件或规则订阅。GitHub Actions 每天检查本仓库六份分流订阅的上游变化，内容有变更时自动发布。小红书订阅直接从 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) 获取更新。

**上游重新加入已排除的规则怎么办？** Meta、Telegram 和 Streaming 每次更新都应用[本地增补与排除](分流规则复核.md#持续引用与本地调整)。上游已经覆盖的规则只保留一份，已排除的条目不会随同步重新加入，其他符合条件的新规则照常发布。原订阅地址保持不变。

## 来源与许可

本仓库原创内容采用 [MITNC-1.0](LICENSE)。Payment、AI、Meta、Telegram、抖音和 Streaming 使用各自的许可，详见[规则来源与许可](rules/licenses/README.md)。

[keep]: https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Frefs%2Fheads%2Fmain%2FKeepQuiet.lpx
[keep-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/refs/heads/main/KeepQuiet.lpx

[luckin]: https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Frefs%2Fheads%2Fmain%2FLuckinQuiet.lpx
[luckin-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/refs/heads/main/LuckinQuiet.lpx

[ziroom]: https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Frefs%2Fheads%2Fmain%2FZiroomQuiet.lpx
[ziroom-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/refs/heads/main/ZiroomQuiet.lpx

[bili]: https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Frefs%2Fheads%2Fmain%2FBiliDynamic-Jacob.lpx
[bili-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/refs/heads/main/BiliDynamic-Jacob.lpx

[payment]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FPayment.list
[payment-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/Payment.list

[ai]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FAI.list
[ai-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/AI.list

[meta]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FMeta.list
[meta-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/Meta.list

[telegram]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FTelegram.list
[telegram-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/Telegram.list

[douyin]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FDouyin.list
[douyin-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/Douyin.list

[xiaohongshu]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2FMetaCubeX%2Fmeta-rules-dat%2Fmeta%2Fgeo%2Fgeosite%2Fclassical%2Fxiaohongshu.list
[xiaohongshu-url]: https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/classical/xiaohongshu.list

[streaming]: https://www.nsloon.com/openloon/import?rules=https%3A%2F%2Fraw.githubusercontent.com%2Fifonly-cccc%2Floon-adblock%2Fmain%2Frules%2FStreaming.list
[streaming-url]: https://raw.githubusercontent.com/ifonly-cccc/loon-adblock/main/rules/Streaming.list
