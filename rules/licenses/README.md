# 订阅的来源与许可

## AI 与抖音

ifonly-cccc 自 2027-01-01 起通过[生成脚本](../../scripts/build_app_rules.py)和[更新流程](../../.github/workflows/app-rules.yml)在两份上游清单中补充 macOS 应用包路径匹配。各份清单保留对应的上游许可，不附加仓库根目录的许可限制。

- `rules/AI.list` 使用 [VPSDance 的海外 AI 规则](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/loon/global.list)，Copyright (c) 2026 VPSDance，附 [MIT 许可原文](VPSDance-MIT.txt)及[上游参考来源](https://github.com/VPSDance/ai-proxy-rules#参考来源)。
- `rules/Douyin.list` 使用 [MetaCubeX 的抖音清单](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/douyin.list)，见[仓库许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)及 [GPL v3 全文](GPL-3.0-only.txt)。域名来自 [V2Fly 的抖音数据](https://github.com/v2fly/domain-list-community/blob/master/data/douyin)，附 [MIT 许可原文](v2fly-MIT.txt)。

## Meta

自 2027-01-02 起，ifonly-cccc 通过[生成脚本](../../scripts/build_meta.py)和[更新流程](../../.github/workflows/meta.yml)合并两份上游数据，独立发布 [Meta.list](../Meta.list)。各段保留对应许可，不附加仓库根目录的许可限制。

- 主清单来自 blackmatrix7 的 [Loon Facebook 规则](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Facebook/Facebook.list)，保留域名、关键词、AS32934 和带 `no-resolve` 的 IPv4 规则。见[上游来源](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Facebook/README.md)、[原仓库许可](https://github.com/blackmatrix7/ios_rule_script/blob/master/LICENSE)及 [GPL v2 全文](GPL-2.0.txt)。
- 补充域名来自 [V2Fly 的 Meta 分类](https://github.com/v2fly/domain-list-community/blob/master/data/meta)及其引用的 Facebook、Instagram、Messenger、Meta AI、Oculus、Threads、WhatsApp 等清单。仅补充未覆盖的域名，`full:` 条目保留精确匹配。Copyright (c) 2018-2019 V2Ray，附 [MIT 许可原文](v2fly-MIT.txt)。

## Telegram

`rules/Telegram.list` 自 2027-01-01 起由 ifonly-cccc 通过[脚本](../../scripts/build_telegram.py)和[工作流](../../.github/workflows/telegram.yml)分段汇集、去重。各段保留原始来源和各自许可，不附加仓库根目录的许可限制。

- IP 段根据 [Telegram 官方公开的网段](https://core.telegram.org/resources/cidr.txt)生成 Loon 规则，附加 `no-resolve`。
- MetaCubeX 段取自 [Telegram 域名](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/telegram.list)及 [GeoIP](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geoip/telegram.list) 中选定的补充网段，见[仓库许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)与 [GPL v3 全文](GPL-3.0-only.txt)。域名来源为 [V2Fly](https://github.com/v2fly/domain-list-community/blob/master/data/telegram)，附 [MIT 原文](v2fly-MIT.txt)。
- 兼容段取自 [LoonLiteRules](https://github.com/Loon0x00/LoonLiteRules/blob/main/proxy/Telegram.list)，原作者为 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Loon/Telegram)，附 [GPL v2 全文](GPL-2.0.txt)。只采用选定条目，将 Nicegram 关键词收窄为两个域名后缀。

## Streaming

`rules/Streaming.list` 分段收录三份独立清单，各段保留原作者和各自的许可，不附加仓库根目录的许可限制。

- YouTube 段使用 [LoonLiteRules 的 YouTube.list](https://github.com/Loon0x00/LoonLiteRules/blob/main/proxy/YouTube.list)，原作者为 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Loon/YouTube)，附[原仓库 GPL v2 许可](GPL-2.0.txt)。
- [Media Intl](https://github.com/elianokk/ruleset/blob/main/Loon/Media%20Intl.lsr) 段由 elianokk 维护，原创整理部分采用 [GPL-3.0-only](GPL-3.0-only.txt)。第三方数据沿用各自许可，参见[上游来源与署名](https://github.com/elianokk/ruleset/blob/main/NOTICE.md)和 [V2Fly MIT 原文](v2fly-MIT.txt)。
- [TikTok](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/classical/tiktok.list) 段取自 MetaCubeX/meta-rules-dat 的 classical 清单，附[仓库许可 GPL v3](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE) 和[本地副本](GPL-3.0-only.txt)。[上游配置](https://github.com/MetaCubeX/meta-rules-dat/blob/master/configs/geosite.yaml) 使用 [V2Fly 域名数据](https://github.com/v2fly/domain-list-community/blob/master/data/tiktok)，附 [MIT 原文](v2fly-MIT.txt)。
- ifonly-cccc 自 2027-01-01 起通过[生成脚本](../../scripts/build_streaming.py)和[更新流程](../../.github/workflows/streaming.yml)汇集三段。前两段按原顺序删除完全重复的规则，TikTok 段仅追加未覆盖的域名。文件头 `Modified` 标明最近一次内容变更的 UTC 日期。

## Payment

合并生成的 `rules/Payment.list` 单独按 [GPL-3.0-only](GPL-3.0-only.txt) 提供，不附加仓库根目录的许可限制。仓库内的其他文件沿用各自的许可。

- 上游为 elianokk 维护的 [Payments Intl](https://github.com/elianokk/ruleset/blob/main/Loon/Payments%20Intl.lsr)。第三方数据沿用各自的许可，参见[上游来源与署名](https://github.com/elianokk/ruleset/blob/main/NOTICE.md)、[V2Fly MIT 原文](v2fly-MIT.txt)及[服务地址来源](https://github.com/elianokk/ruleset/blob/main/docs/IP-SOURCES.md)。
- ifonly-cccc 自 2027-01-01 起合并 [PayPal 与 Apple Pay 补充规则](../PayPal-ApplePay.list)，去除重复匹配，排除 `alipayplus.com`、`alipaymo.com` 及其子域。文件头的 `Modified` 记录最近一次生成变更的 UTC 日期。
- [生成脚本](../../scripts/build_payment.py)与[更新流程](../../.github/workflows/payment.yml)公开可查。合并订阅是可直接阅读、编辑的 Loon 规则文本。
