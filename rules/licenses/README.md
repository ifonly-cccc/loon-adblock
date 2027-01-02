# 订阅的来源与许可

## AI 与抖音

ifonly-cccc 自 2027-01-01 起通过[生成脚本](../../scripts/build_app_rules.py)和[更新流程](../../.github/workflows/app-rules.yml)在两份上游清单中补充 macOS 应用包路径匹配。各份清单保留对应的上游许可，不附加仓库根目录的许可限制。

- `rules/AI.list` 使用 [VPSDance 的海外 AI 规则](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/loon/global.list)，Copyright (c) 2026 VPSDance，附 [MIT 许可原文](VPSDance-MIT.txt)及[上游参考来源](https://github.com/VPSDance/ai-proxy-rules#参考来源)。
- `rules/Douyin.list` 使用 [MetaCubeX 的抖音清单](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/douyin.list)，见[仓库许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)及 [GPL v3 全文](GPL-3.0-only.txt)。域名来自 [V2Fly 的抖音数据](https://github.com/v2fly/domain-list-community/blob/master/data/douyin)，附 [MIT 许可原文](v2fly-MIT.txt)。

## 持续跟踪的补充清单

Meta、Telegram 和 Streaming 每天从 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 的 `master` 分支读取下表中的 Loon 文件，按 [GPL v2 原文](GPL-2.0.txt)保留独立来源段。该仓库于 2026 年 11 月 28 日归档，当前只读。保留引用用于兼容历史规则及跟踪可能恢复的更新。日常新增主要来自各节列出的活跃主源。相同数据不再通过 LoonLiteRules 等镜像重复获取。

| 订阅 | 补充清单与原始出处 | 本仓库的采用范围 |
| --- | --- | --- |
| Meta | [Facebook.list](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Facebook/Facebook.list) · [来源](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Facebook/README.md) | 精确域名、域名后缀及[已复核的兼容地址](../overrides/Meta.json)。`fbcdn-a.akamaihd.net` 只匹配该主机。排除停放域名、通用反向解析域名、独立项目及下文列出的第三方网段 |
| Telegram | [Telegram.list](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Telegram/Telegram.list) · [来源](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Telegram/README.md) | 仅补充域名。[客户端接口](../overrides/Telegram.json)按精确主机匹配，排除 `nicegram.app` 和[已停放的 telegramdownload.com](https://dns.google/resolve?name=telegramdownload.com&type=NS) |
| Streaming | [YouTube.list](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/YouTube/YouTube.list) · [来源](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/YouTube/README.md) | 仅补充尚未覆盖的域名。按[本地清单](../overrides/Streaming.json)过滤通用 Google 服务，保留独立核实的专用网段与 iOS 客户端规则 |

各段保留原作者署名和许可。由 ifonly-cccc 自 2027-01-02 起对上述清单筛选、收窄和去重。补充源的通用关键词、整个 ASN、宽泛客户端标识和未经复核的网段均不自动引入。补充段为空表示该版本没有额外覆盖。详见[持续引用与本地调整](../../分流规则复核.md#持续引用与本地调整)。

## Meta

[Meta.list](../Meta.list) 由 ifonly-cccc 自 2027-01-02 起通过[生成脚本](../../scripts/build_meta.py)和[更新流程](../../.github/workflows/meta.yml)维护。各段按各自许可提供，不附加仓库根目录的许可限制。

- **域名** 使用 [V2Fly 的 Meta 分类](https://github.com/v2fly/domain-list-community/blob/master/data/meta)及其引用的清单。保留精确主机，删除已被父域覆盖的重复项。Copyright (c) 2018-2019 V2Ray，附 [MIT 许可原文](v2fly-MIT.txt)。
- **补充与排除** 根据权威 DNS 补充 [fbaddins.com](https://dns.google/resolve?name=fbaddins.com&type=NS)、[instagr.am](https://dns.google/resolve?name=instagr.am&type=NS) 和 [whatsapp.biz](https://dns.google/resolve?name=whatsapp.biz&type=NS)。排除已由[独立基金会维护的 React](https://react.dev/blog/2026/02/24/the-react-foundation) 及已转向 [Parse Platform](https://parseplatform.org/) 的项目入口。
- **网段** 使用 ipverse 的 [AS32934](https://github.com/ipverse/as-ip-blocks/blob/master/as/32934/aggregated.json) 和 [AS63293](https://github.com/ipverse/as-ip-blocks/blob/master/as/63293/aggregated.json) 公告前缀，按 [CC0 1.0](https://github.com/ipverse/as-ip-blocks/blob/master/LICENSE) 提供。按地址族生成带 `no-resolve` 的 IPv4 和 IPv6 规则。
- **WhatsApp 历史兼容地址** 按原范围恢复 15 条，共 140 个 IPv4 地址。历史资料仅供复核，当前租户尚未确认。生成脚本保留原范围并与最新公告去重，不自动引入其他云地址。
  - 8 条 AWS 规则均为单地址，见 [Conners Hua 2019 年的 WhatsApp 分组](https://github.com/GoodHolidays/ConnersHua/blob/daf5dd11deb83c7a2939821c1f2461bab2093e35/Clash/Pro.yaml#L1595-L1604)，附 [MIT 许可](ConnersHua-MIT.txt)。
  - 7 条 IBM SoftLayer 规则均在 [OONI 保存的 2016 年 WhatsApp 官方地址表](https://github.com/ooni/probe-legacy/blob/e9f6699df43358ea98b8b5f34883e325b392b6f2/ooni/nettests/blocking/whatsapp.py#L18-L104)范围内，见 [OONI 许可](https://github.com/ooni/probe-legacy/blob/e9f6699df43358ea98b8b5f34883e325b392b6f2/LICENSE)。其中 `169.45.248.118/32` 依照上述 Conners Hua 清单只保留单个地址。
- **排除范围** 按 [Google 官方方法](https://docs.cloud.google.com/vpc/docs/access-apis-external-ip?hl=en)对照地址表，`108.177.8.0/21` 属于 Google 服务范围，与云客户可分配地址无交集。`119.235.224.0/24`、`119.235.232.0/24` 和 `119.235.236.0/23` 与 [LINE 清单](https://github.com/ACL4SSR/ACL4SSR/blob/a901ebd628df86146e4cea79a458b13c1c824843/Clash/Ruleset/Line.list#L12-L15)、[APNIC 登记](https://rdap.apnic.net/autnum/38631)和 [AS38631 公告](https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS38631)一致。整段归入 Meta 会覆盖这些服务的流量。

## Telegram

`rules/Telegram.list` 自 2027-01-01 起由 ifonly-cccc 通过[脚本](../../scripts/build_telegram.py)和[工作流](../../.github/workflows/telegram.yml)分段汇集、去重。各段保留原始来源和各自许可，不附加仓库根目录的许可限制。

- IP 段根据 [Telegram 官方公开的网段](https://core.telegram.org/resources/cidr.txt)生成 Loon 规则，附加 `no-resolve`。
- MetaCubeX 段取自 [Telegram 域名](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/telegram.list)及 [GeoIP](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geoip/telegram.list) 中选定的补充网段，见[仓库许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)与 [GPL v3 全文](GPL-3.0-only.txt)。域名来源为 [V2Fly](https://github.com/v2fly/domain-list-community/blob/master/data/telegram)，附 [MIT 原文](v2fly-MIT.txt)。
- [RIPE 登记信息](https://rdap.db.ripe.net/ip/109.239.140.0)用于核对 Telegram Messenger 获分配的 `109.239.140.0/24`，只收录该网段。
- 客户端补充依据 [Telegram iOS 的 Telegraph 链接处理](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/submodules/UrlHandling/Sources/UrlHandling.swift#L21-L25)、[Swiftgram 配置](https://github.com/Swiftgram/Telegram-iOS/blob/ce4d535ae715c7c700b109d4f44d0cf528c10276/Swiftgram/SGConfig/Sources/File.swift#L5)、[iMe 接口资料](https://files.rks.global/telegram_alt_test_en.pdf#page=11)及 [Nicegram 官方入口](https://github.com/nicegram/Wiki/blob/e3a7aab2547701bb6ed63f35f33dac7857c04e00/reference/official-links.md#L21-L34)。保留 `nicegram.me`，以 `nicegram.cloud` 替换[注册局暂停解析的域名](https://pubapi.registry.google/rdap/domain/nicegram.app) `nicegram.app`。第三方兼容域名 `mbrx.app` 可对照 [Repcz 的 Telegram 清单](https://github.com/Repcz/Tool/blob/X/Surge/Custom/Telegram.list)及其 [MIT 许可](https://github.com/Repcz/Tool/blob/X/LICENSE)。

## Streaming

[Streaming.list](../Streaming.list) 分段汇集流媒体域名、专用网段与客户端标识，各段保留原作者和各自的许可，不附加仓库根目录的许可限制。

- **YouTube 域名** 使用 [MetaCubeX 的 YouTube 清单](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/youtube.list)，源于 [V2Fly](https://github.com/v2fly/domain-list-community/blob/master/data/youtube)，许可同下方 TikTok 段。去掉 [Google Play 也使用的更新域名](https://support.google.com/work/android/answer/10513641?hl=en)和通用视频搜索入口，iOS 客户端按应用标识和版本分隔符匹配。
- **YouTube 网段** 依据 [ARIN 对 YouTube LLC 的登记](https://rdap.arin.net/registry/entity/YL-29)，从 [ipverse 的 AS15169 公告](https://github.com/ipverse/as-ip-blocks/blob/master/as/15169/aggregated.json)中仅选取三段 YouTube 专用地址，附加 `no-resolve`。数据采用 [CC0 1.0](https://github.com/ipverse/as-ip-blocks/blob/master/LICENSE)。
- [Media Intl](https://github.com/elianokk/ruleset/blob/main/Loon/Media%20Intl.lsr) 段由 elianokk 维护，原创整理部分采用 [GPL-3.0-only](GPL-3.0-only.txt)。第三方数据沿用各自许可，参见[上游来源与署名](https://github.com/elianokk/ruleset/blob/main/NOTICE.md)和 [V2Fly MIT 原文](v2fly-MIT.txt)。
- [TikTok](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/tiktok.list) 段取自 MetaCubeX/meta-rules-dat 的 classical 清单，附[仓库许可 GPL v3](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE) 和[本地副本](GPL-3.0-only.txt)。[上游配置](https://github.com/MetaCubeX/meta-rules-dat/blob/master/configs/geosite.yaml) 使用 [V2Fly 域名数据](https://github.com/v2fly/domain-list-community/blob/master/data/tiktok)，附 [MIT 原文](v2fly-MIT.txt)。
- ifonly-cccc 自 2027-01-01 起通过[生成脚本](../../scripts/build_streaming.py)和[更新流程](../../.github/workflows/streaming.yml)自动合并。域名按精确主机和后缀覆盖范围跨来源去重。文件头 `Modified` 标明最近一次内容变更的 UTC 日期。

## Payment

合并生成的 `rules/Payment.list` 单独按 [GPL-3.0-only](GPL-3.0-only.txt) 提供，不附加仓库根目录的许可限制。仓库内的其他文件沿用各自的许可。

- 上游为 elianokk 维护的 [Payments Intl](https://github.com/elianokk/ruleset/blob/main/Loon/Payments%20Intl.lsr)。第三方数据沿用各自的许可，参见[上游来源与署名](https://github.com/elianokk/ruleset/blob/main/NOTICE.md)、[V2Fly MIT 原文](v2fly-MIT.txt)及[服务地址来源](https://github.com/elianokk/ruleset/blob/main/docs/IP-SOURCES.md)。
- ifonly-cccc 自 2027-01-01 起合并 [PayPal 与 Apple Pay 补充规则](../PayPal-ApplePay.list)，去除重复匹配，排除 `alipayplus.com`、`alipaymo.com` 及其子域。文件头的 `Modified` 记录最近一次生成变更的 UTC 日期。
- [生成脚本](../../scripts/build_payment.py)与[更新流程](../../.github/workflows/payment.yml)公开可查。合并订阅是可直接阅读、编辑的 Loon 规则文本。
