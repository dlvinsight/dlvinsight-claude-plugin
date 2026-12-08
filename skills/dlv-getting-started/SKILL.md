---
name: dlv-getting-started
description: "Sets up DLV Insight for a new user and walks them to their first answer: sign in, create the organization, connect the Amazon seller account, upload COGS, define product categories, then a first look at profit and the skills to use next. Use when the user is new to DLV Insight, says 'get me started', 'set up DLV', 'what do I still need to set up', or when another DLV tool answers that there is no subscription or no organization."
---

# DLV Insight Getting Started

Take a new user from sign-in to a first useful answer. Check what is set up with `get_setup_status`, send the user to the one page that does the next step, and check again when they come back. The connector reads data. It changes nothing. The setup itself happens in the DLV Insight app.

## Voice

- One step at a time. Say what to do now, give the link, and say why it matters in one sentence.
- Plain language, no filler, no em dashes.
- Never ask the user to paste costs, passwords or keys into the chat. Costs go into the app's COGS import.

## Step 1. Sign in

Call `get_setup_status`.

- If the tool is missing or answers that the user is not signed in: with the DLV Insight plugin in Claude Code, tell the user to run `/mcp`, select `dlvinsight` and sign in. In claude.ai or Claude Desktop, tell them to add the DLV Insight connector (Settings → Connectors → Add custom connector, URL `https://app.dlvinsight.com/mcp`) and sign in. A new user can create an account on the same sign-in page. Then call `get_setup_status` again.
- If it answers "not provisioned yet": the account was created seconds ago. Wait a moment and call it again once.
- If it answers that the user belongs to several organizations: use the one the user named. If nobody named one, ask which. Pass `organization` on every later call.

## Step 2. Follow the status

Read `status` and act on the first case that applies:

| `status` | What to do |
|---|---|
| `no_organization` | Send the user to `links.create_organization` to create their organization. Then check again. |
| `connect_amazon` | Send the user to `links.connect_amazon`. Say that Amazon asks them to approve access in Seller Central, and that the free trial starts with this first connection. After they connect, say that the first data arrives within a few hours and the full history takes longer. |
| `setup_open` | Go through `next_steps` in order (Step 3). |
| `ready` | Go to Step 4. |

If `plan.has_access` is false, the other DLV Insight tools refuse to answer. Send an admin to `links.billing` and stop after the setup steps.

If `role` is `member`, say that an admin of the organization does the tasks the member cannot see, and give the admin the same links.

## Step 3. The open tasks

Take the tasks in `next_steps` in the order given (level 1 first). For each one, give its `title`, the `why` in one sentence, and the `link`. Do at most 3 at a time, then ask the user to come back when they are done.

Two tasks need more help:

- **COGS** (`product_costs`): send the user to `links.import_cogs`. There they can type unit costs in the table or upload a CSV. Say that without a cost per SKU the profit of that SKU is too high. `cogs_coverage_pct` tells how many sold SKUs have a cost. Under 100, name the gap. If the user has the costs in a spreadsheet, tell them to export it as CSV and upload it there.
- **Categories** (`attribute_definitions`, then `attribute_values`): send the user to `links.categories`. First they define their own columns (for example category, size, colour), then they enter the values per product, in the table or from a CSV. The reports then group by these columns.

A task with `changes_amazon: true` opens a page that can change data on Amazon. Say so before the user opens it.

`locked` tasks belong to modules the organization has not enabled. Mention them only if the user asks.

When the user comes back, call `get_setup_status` again and continue with what is still open.

## Step 4. The first answer

When `status` is `ready` (or the level 1 tasks are done and the user wants to start):

1. `list_seller_accounts` → name the connected accounts and marketplaces.
2. `get_profit_summary` for the last 30 days → net sales, net profit and margin in one sentence. Say that the last 3 days are provisional.
3. Tell the user which skills they can use now, each with one example question:
   - `dlv-profit-diagnosis`: "Why did my profit drop last month?"
   - `dlv-ppc-audit`: "Which search terms should I negate?"
   - `dlv-anomaly-sweep`: "Anything critical today?"
   - `dlv-account-health`: "Is my account ok today?"
   - `dlv-customer-value`: "Do customers come back for this product?"

   A tool that answers "no access" belongs to a module the organization has not enabled. Leave out the skills that depend on it.

## Answer format

```
**Next step: <title>** → <link>
<why, one sentence>

Done: <n of m setup tasks>. Then: <the next 1-2 tasks, one line each>.
```

At the end of the setup, give the first answer of Step 4 instead.
