# AI Deal Checker · AI 羊毛核查

每天 X 上都有「免费领 $200/月 Ultra」「靠 AI 半年赚 51 万」这类帖子。
这个工具帮你先过一遍：提取宣称、检查链接是不是官方、标出红旗，
生成一份按 **真假 / 真实成本 / 到期日 / 坑** 组织的核查报告骨架，
你再对着官方来源补完结论，就能发布或决定要不要申请。

> A zero-dependency CLI that fact-checks viral "free AI deal" posts:
> extracts claims, verifies link domains, flags red flags, and drafts a
> structured report (truth / real cost / expiry / pitfalls).

## 快速开始

零依赖，Python 3.9+：

```bash
# 核查一条 X 帖子
python3 dealcheck.py https://x.com/choopyplug1/status/2135763941234258252

# 核查一段文本
python3 dealcheck.py --text "Grok Ultra free for 6 months nopayai.web.app/grokbot"

# 输出 JSON，方便接自己的流水线
python3 dealcheck.py --json https://x.com/<user>/status/<id>
```

## 它查什么

| 检查项 | 说明 |
|---|---|
| 宣称提取 | 金额、时长、免费字眼，逐条列出待核对 |
| 链接域名 | 对照已知官方域名名单；`*.web.app`、`*.pages.dev` 等免费托管个人站直接标红 |
| 红旗规则 | 免费+大额金额、免费+时长、非官方落地页、倒计时/名额催促话术、无链接喊免费 |
| 评分 | 100 分起扣，<60 分基本是拼凑夸大或引流 |

工具只做初筛，**不下最终结论**——最终真假必须对官方页面核实，
报告模板里留了「真假 / 真实成本 / 到期日 / 坑」四栏给你填。

## 已核查案例

`examples/cases.json` 是案例库，每条都对过官方来源，例如：

- **大陆身份证注册 Wise 开美元 ACH + 港币账户详情**（2026-12-31）：核心结论真实且已实测开通，美元详情为 Lead Bank 的 Checking 账户，港币详情经星展香港下发；必须用身份证不能用护照，大陆居住地无卡，激活充值是自己的余额不是费用。
- **ChatGPT Business 首月 $0**（2026-12-25）：优惠码当天真实可用，但不是人人可领的官方圣诞福利；绑卡自动续费 $25/席/月，领完立刻取消可能失去剩余优惠时间。
- **edu.kg 教育邮箱领 Azure 学生版**（2026-12-24）：邮箱能收验证码，不等于能过学生认证，微软认学校域名名单不认后缀。
- **Laurea 教育邮箱解锁 GitHub 教育优惠**（2026-12-24）：学校是真的，捷径是假的；GitHub 要在读证明，开放课程报名还卡在芬兰强认证。
- **Grok Ultra 免费 6 个月**（2026-12-24）：标题把 Grok for Builders 的免费 Ultra
  和 Grok for Startups 额度的 6 个月过期时长拼在了一起；GrokBot 实际只有 7 天试用。
- **Claude 半年赚 51 万美元**（2026-12-23）：营收冒充利润，周期约 8 个月非半年。
- **MacStadium 免费 Mac**（2026-12-23）：活动真实但申请和候补都已关闭。
- **Inferway 免费 token**（2026-12-23）：帖子说每天 200 万，控制台实为 150 万。
- **Keenable $400/月免费搜索**（2026-12-22）：真实足额，不绑卡可用。
- **NALA 转 £51 得 £20**（2026-12-22）：官方门槛 £100 且地区不符。
- **低价日本家宽 IP**（2026-12-11）：交付后被标机房/代理，退款被拒。
- **5ber eSIM 适配卡**（2026-12-03）：厂商已停运，买到也用不了。
- **阿里云免费 ECS/百炼**（2026-12-12）：封顶抵扣加限量 token，无免费海外大模型。

案例库已脱敏：不含任何账号、密钥、密码或个人标识。

## 核查方法论

1. 先读原帖全文，不看二手转述；
2. 链接域名是不是官方的？非官方聚合页的说法一律回官方验证；
3. 金额分清标价 / 营收 / 利润 / 到手，时长分清对应哪个活动；
4. 到期日、自动续费、绑卡要求以官方条款为准，不以帖子为准；
5. 说错了公开更正。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
