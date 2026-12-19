# Metric definitions (how each figure is calculated)

Reviewed against the tool code in `services/`. When a user asks "how is X calculated", answer from this sheet. If the code changes, update the matching entry in the same change.

## Overdue sales orders (invoices past due)
- Counts invoices whose due date is earlier than today and whose status is not one of: paid, completed, delivered, cancelled, closed.
- The list is sorted by oldest due date first. It shows at most 25 rows, but the count covers all of them.
- It is based on the invoice due date, not on the order's delivery date.

## Overdue supplier purchase orders
- A purchase order is "overdue open" when it has a delivery date in the past, has no shipped date, and its status is not completed, closed, delivered or cancelled.
- A purchase order is "shipped late" when the shipped date is later than the delivery date. Days late = shipped date minus delivery date, in whole days.
- Days overdue for open orders = today minus delivery date, in whole days.

## Quote-to-order conversion rate
- Quotes are grouped by the month they were created. For a chosen year:
  conversion rate % = quotes with "confirmed order" set / all quotes created in that period x 100, rounded to 1 decimal.
- The tool counts every quote created in the period, including cancelled ones. The business rule sheet describes excluding cancelled quotes. The two can give different numbers; say which basis you used.

## Quoted price and margin (estimates)
- Unit price = unit cost x (1 + margin% / 100). The margin percentage is applied as a markup on cost.
- With the default of 25%, the price is 1.25 x cost, so the real gross margin on the price is 20%, not 25%. State this if the user asks for "margin".
- Unit cost includes material, machining time, setup and programming spread over the batch size, tool wear, threading and surface finish.
- Setup and programming cost are divided by the batch quantity, so larger batches lower the unit price.

## Work in progress (WIP) on the shop floor
- Projects (jobs) are counted by their current status. The tool also lists total quantity per status.
- Downtime is summed per reason from the downtime log, largest total minutes first (top 8).
- WIP means jobs that are not finished; the exact status names come from the live data, so list them from the tool result rather than assuming.

## Figures that are NOT defined in the system
- On-time delivery %, margin on actual orders, and win rate by customer are not calculated by any tool. If asked, say there is no built-in definition and offer the closest figure (for example late-shipped purchase orders, or the conversion rate above).
