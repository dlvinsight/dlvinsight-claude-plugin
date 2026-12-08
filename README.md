![DLV Insight logo](assets/icon.png)

# DLV Insight plugin for Claude

DLV Insight is a profit analytics platform for Amazon sellers. This plugin connects Claude to your DLV Insight account. Claude can then read your P&L per product, ads, inventory, Buy Box, listing changes and account health, and answer questions such as "why did my profit drop last week?".

The plugin contains two parts:

1. **The DLV Insight connector.** It is a remote MCP server at `https://app.dlvinsight.com/mcp`. All of its tools are read-only. They cannot change data in DLV Insight or on Amazon.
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
- **Local scripts.** Two skills contain a Python script (`scripts/profit_bridge.py`, `scripts/search_terms.py`). Claude runs a script only on your machine, on JSON from the tools. The scripts make no network calls and write no files.
- **No hooks.** The plugin installs no hooks and changes no Claude settings.

## Privacy

Read the [DLV Insight Privacy Policy](https://app.dlvinsight.com/static/saas_privacy_policy.html). It tells how DLV Insight collects, uses, stores and shares data, how long it keeps data, and how to contact us.

## Support

Send an email to info@dlvinsight.com, or open an issue in this repository.

Follow DLV Insight on [Facebook](https://facebook.com/dlvinsight), [LinkedIn](https://www.linkedin.com/company/145559512), [Telegram](https://t.me/dlvinsight), [YouTube](https://youtube.com/@dlvinsight) and [X](https://x.com/dlvinsight).

## License

Copyright DLV Insight. All rights reserved. You may install and use the plugin with your DLV Insight account. See [LICENSE](LICENSE).
