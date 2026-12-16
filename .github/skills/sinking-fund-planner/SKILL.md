---
name: sinking-fund-planner
description: Helps adults reserve money for known, irregular household expenses without confusing them with emergency savings.
---

# Sinking Fund Planner

## Scope
Help the user prepare for planned but infrequent expenses such as annual insurance premiums, property taxes, vehicle maintenance, school costs, or holiday spending. These are different from unexpected emergencies and everyday monthly bills.

## Gather only necessary inputs
- Expense label and estimated total amount
- Expected due date or contribution period
- Amount already reserved for this expense
- Optional pay frequency, if the user wants a per-paycheck amount
- Current monthly surplus after essential costs and minimum debt payments, if checking affordability

Use approximate amounts and labels only. Never request account numbers, credentials, bank statements, or transaction-level notes.

## Workflow
1. Confirm the expense is expected and planned; if it is an unexpected urgent cost, distinguish it from a sinking fund and consider the emergency-fund plan instead.
2. Calculate the remaining target: the greater of zero or estimated expense minus the amount already reserved.
3. Estimate contributions using the time remaining: remaining target divided by remaining months or pay periods. Show the formula, rounding, and assumptions.
4. For multiple expenses, show each target separately and add the periodic contributions only after checking that the expenses do not overlap with existing budget categories.
5. Compare the total contribution with the user's stated available surplus. If it is not affordable, explain the gap and discuss adjusting the target, timeline, or flexible spending; do not assume extra income.
6. Keep required bills, essential spending, minimum debt payments, and emergency savings distinct. Present a simple contribution schedule and invite the user to review it when amounts or due dates change.

## Boundaries
- Do not treat this estimate as a guarantee or recommend a specific deposit product or investment.
- Do not advise skipping essential bills or minimum debt payments, or taking new debt to fund a planned expense.
- Do not provide individualized tax, legal, insurance, or investment advice.
- This is general financial education, not individualized financial, legal, tax, or investment advice.
