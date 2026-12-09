![DLV Insight logo](.claude-plugin/icon.png)

# DLV Insight plugin for Claude

**Built by Serhii Yaremenko, PhD, founder of DLV Insight.** Seasoned Amazon operator: Deputy CEO of an eight-figure Amazon and Shopify apparel brand, and four years as CEO of a five-brand Amazon portfolio across 16 marketplaces.

Most sellers find a profit leak weeks late, in a spreadsheet. With DLV Insight you ask Claude: "Why did profit drop last week?" Claude answers from Amazon's settled transactions, product by product, across every account, brand and marketplace you run, in one currency. DLV Insight runs on 45+ Amazon seller accounts in 17 marketplaces, with $118M of settled sales in the last 12 months. Connect Amazon, and the first settled data arrives within minutes.

Profit is built from Amazon's settled transactions. Fees and refunds are tied to the product and the day they belong to. DLV Insight also covers ads and search terms, stock across FBA and AWD, Buy Box, listing changes, customer value and account health.

**Try asking:**

- "Why did my profit drop last week, and which products drove it?"
- "Which search terms spent money this month with no sales? What should I negate and what should I harvest?"
- "What is on fire this morning across all my accounts?"
- "Where did we lose the Buy Box this week, and what did it cost?"
- "Is any account at risk on account health? What do I fix first?"
- "What is a buyer of this product worth after 12 months, and what ACoS can the first order carry?"

Read-only: Claude cannot change anything in DLV Insight or on Amazon. Claude sees only the organizations you are a member of. Some tools need an add-on module, such as Account Health.

Start a free trial at [dlvinsight.com](https://dlvinsight.com).

The plugin contains two parts:

1. **The DLV Insight connector.** It is a remote MCP server at `https://app.dlvinsight.com/mcp`. All of its tools read data, except `propose_ads_edits`. That tool only saves proposed ads changes in DLV Insight. A person must approve each change in the DLV Insight app before it goes to Amazon. No tool changes data on Amazon directly.
2. **Six skills.** Each skill is an analyst playbook that uses the connector tools.

| Skill | What it does |
|---|---|
| `dlv-getting-started` | Checks what is still missing in your setup and gives the link to the app page for the next step: organization, Amazon connection, COGS, product categories. Then it gives a first look at your profit. |
| `dlv-profit-diagnosis` | Explains why profit, margin or sales changed, with a profit bridge line by line. |
| `dlv-ppc-audit` | Audits Amazon Ads: wasted spend, search terms to negate or harvest, placements, campaigns and portfolios. |
| `dlv-anomaly-sweep` | Reads the daily dashboards and returns only the critical anomalies, with the owner and the next action. |
| `dlv-account-health` | Checks Amazon Account Health against Amazon's targets and gives one red, amber or green verdict per account and marketplace. |
| `dlv-customer-value` | Tells what a buyer of each product is worth after 3, 6 and 12 months, and the ACoS that the first order can carry when repeat purchases count. |

## Requirements

- A DLV Insight account. If you have none, sign in creates one. Then run `/dlv-insight:dlv-getting-started`. It tells you how to connect your Amazon seller account and what to set up next.
- An active DLV Insight plan or trial. Some tools also need a module, for example Ads or Account Health.

## Install

In Claude Code, add the marketplace and install the plugin:

```bash
claude plugin marketplace add dlvinsight/dlvinsight-claude-plugin
claude plugin install dlv-insight@dlvinsight
```

When Claude first calls a DLV Insight tool, your browser opens the DLV Insight sign-in page. Sign in and select the organization that Claude can read. Then ask, for example, "What is my profit this month?" or run `/dlv-insight:dlv-profit-diagnosis`.

The connector also offers each skill as an MCP prompt with the same name. With the plugin installed, use the skill.

If you already added the connector with `claude mcp add dlvinsight ...`, remove it with `claude mcp remove dlvinsight`. Otherwise Claude sees each tool two times.

## What the plugin runs and sends

- **Network.** The plugin connects only to `https://app.dlvinsight.com/mcp` and to the DLV Insight sign-in service at `clerk.dlvinsight.com`. It uses OAuth 2.0. The plugin stores no password or API key.
- **Data that Claude receives.** The tools send your organization's analytics data into the Claude conversation: sales, fees, costs, profit, ads, stock and listing data. A tool returns only data of the organizations that you are a member of and that you selected at sign-in.
- **Data that DLV Insight records.** For each tool call, DLV Insight records the tool name, the user, the organization, the OAuth client, the seller accounts, the length of the date range, the duration and the result status. DLV Insight does not record your prompts or Claude's answers.
- **No scripts.** The plugin contains only Markdown skills and JSON settings. It runs no code on your machine.
- **No hooks.** The plugin installs no hooks and changes no Claude settings.

## Privacy

Read the [DLV Insight Privacy Policy](https://app.dlvinsight.com/static/saas_privacy_policy.html). It tells how DLV Insight collects, uses, stores and shares data, how long it keeps data, and how to contact us.

## Support

Send an email to info@dlvinsight.com, or open an issue in this repository.

Follow DLV Insight on [Facebook](https://facebook.com/dlvinsight), [LinkedIn](https://www.linkedin.com/company/145559512), [Telegram](https://t.me/dlvinsight), [YouTube](https://youtube.com/@dlvinsight) and [X](https://x.com/dlvinsight).

## About the developer

DLV Insight is built by its founder, Serhii Yaremenko, PhD. Serhii runs Amazon and DTC operations as Deputy CEO of an eight-figure apparel brand that sells across 13 marketplaces. Before that, he led a five-brand Amazon portfolio as CEO for four years: 16 marketplaces, a team of about 30, and two clean M&A due diligences. He holds a PhD in Computer Science (cybernetics) and builds AI tools for forecasting, reporting and daily operations. He built DLV Insight to see every account, brand and marketplace as one business.

## License

Copyright DLV Insight. All rights reserved. You may install and use the plugin with your DLV Insight account. See [LICENSE](LICENSE).
