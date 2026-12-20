# MES Business Rules (how the shop-floor system decides things)

> **Source basis:** each rule below was checked against the MES application code (December 2026). Use these rules to explain *why* a job, count or report looks the way it does. For live figures always use the data tools; never compute a headline count from this text.

## 1. Job life cycle: when is a job complete (completed jobs)
* **A job is complete when it moves into Dispatched.** That moment is its completion date. Moving a job back out of Dispatched clears the completion date. Finishing production is not completion.
* **New jobs start unclassified.** A job must be set to In-house or Outsourced before it appears on a board. Unclassified jobs show on neither the Production WIP board nor the External WIP board.
* **Outsourced jobs follow their own external stage** on the External WIP board: Planned, Order Placed, Raw Material Sent, Pending Review, In Production, Supplier Quality Sign-off, In Transit, On Hold, then Incoming QC. For dashboard counts an outsourced job's external stage is used instead of its main status.
* **Job types:** Original, New Repeat (a paid re-order with its own target cost), and the quality types Rework, Repair and Remake (free remediation counted as cost of quality, with a failure category: Operator Error, Setting Error, Programming Issue, Incorrect Program Simulation, Machine Issue, Tooling, Material Defect, Design or Spec, Inspection Miss, Supplier or Other).

## 2. New order review (feasibility gate)
* Orders that arrive from the ERP start as **pending feasibility** and are locked: their jobs cannot be changed until the PO review and feasibility check is submitted and fully approved. Orders created by hand in MES are not gated.
* **Approval order:** the Project Engineer approves first and chooses any optional middle approvers. Middle approvers always go in this order: Production Supervisor, QC Engineer, QA Engineer, Logistics Coordinator. A middle approver may add steps that come after their own. The **Administrator always approves last**, and only that final approval unlocks the order. An Administrator may stand in for any earlier step.
* Status words: pending, submitted, approved.

## 3. Production due date
* The **Production Due Date** is an internal target for finishing production. It is separate from the customer due date.
* Production counts as finished when the job is marked Production Complete (the final count is entered) or a supervisor enters a Prod Complete Date.
* **The whole due day counts as on time.** A job is late only if production finished after the end of its due day.
* A job is **production overdue** when the due day has ended, production is not finished, and the job has not reached a post-production stage (In QC, QC, QC Rejected, Ready to Dispatch, Dispatched or Cancelled). A post-production job with no finish record shows "no record" rather than late.

## 4. Machine utilisation
* Machine hours come from operator timers on that machine. **Overlapping timers on the same machine are merged**, so a handover or a crew of several operators never counts the same hour twice. Adding up each timer's hours overstates utilisation and must not be done.
* Days are Indian calendar days (IST). Weeks start on Monday.
* **Capacity = the machine's hours per day (8 if not set) × working days.** Working days are Monday to Saturday unless the company settings say otherwise, minus holidays (recurring holidays repeat every year). Retired machines are left out.
* Today counts only the part of the day that has passed, so a morning view is not judged against a full day.

## 5. Shop-floor quantities and automatic NCRs
* When an operator stops a timer, the quantity entered is the **new parts made in that run** (including rejects), not the job total. Stopping time without recording parts is normal. The final whole-job count is a separate, deliberate step and may legitimately be lower than the order quantity.
* Adding up timer quantities is not a trusted physical count; several operators or setups can report the same pieces.
* **Rejected parts can raise an NCR automatically**, at clock-out or at the final count. Severity is set by the rejected quantity: **1 = Minor, 2 to 5 = Major, more than 5 = Critical**. For crew time tracking and intermediate QC the person chooses Yes or No to raising a new NCR; the rejection count is kept either way.
* NCRs default to **Internal** classification unless someone sets External. Manual entry or outsourced manufacturing does not by itself make an NCR External.

## 6. Quality control and release to dispatch
* **NCR status words:** open, investigating, action pending, closed. Open NCRs (open, investigating or action pending) **do not stop** a job from moving into QC or being inspected. They **do block release** to Ready to Dispatch or Dispatched until resolved.
* **QC board stages:** Waiting, In Inspection, Return to Production/External (intermediate checks), PDI Filing, In Review, On Hold, QC Rejected, Ready to Dispatch, Dispatched. QC owns both dispatch stages.
* A job reaches the QC board automatically when an in-house job moves to **In QC** (final QC) or an outsourced job moves to **Incoming QC**. The stage it came from is recorded so QC can return it there. Intermediate QC checks are requested separately and block advancement until QC clears them; intermediate approval is never final acceptance.
* **Inspection types:** first article, in process, final, receiving, supplier. Results: pending, in progress, passed, failed, conditional.
* **PDI (pre-delivery inspection) gate:** a job needs a latest PDI of **Pass**, or **Conditional with a concession note**, before release. A PDI may be deferred ("upload later"), but deferral only lets a job reach Ready to Dispatch. **Dispatched always needs a real passing PDI.**
* **Rework, Repair and Remake jobs** also need a passing post-rework verification inspection before dispatch.
* If an inspector corrects a saved QC entry so nothing is rejected, the automatic NCR is closed as raised in error (only if it was still open with no disposition).

## 7. Fulfillment and dispatch
* The fulfillment board shows only jobs in Ready to Dispatch or Dispatched, grouped by **project family** (the part of the job id before the first dash, for example 1031BA).
* A family can have any number of dispatch schedules (invoice number, date, carrier, tracking, shipping cost, duties), each shipping quantities from one or more child jobs.
* **A job moves itself from Ready to Dispatch to Dispatched** once its shipped quantity (plus shipped quantity of its Remake children) reaches the order quantity, but only if a passing PDI is on file. Otherwise it stays at Ready to Dispatch marked Packed.

## 8. Cost reports
* **Project Cost is a target-versus-actual machining view, not a sales view.** Target Cost = part target cost × quantity. Total Cost = external processing + machine + crew cost; raw material is shown in its own column and is not in Total Cost.
* **Cost Delta = Target Cost − Raw Material Cost − Total Cost.** Positive means under budget, negative means overspent. Jobs with no target show "No target set" and are left out of target totals.
* Rework, Repair and Remake jobs carry no target of their own; their cost rolls up into the parent job's **Quality Cost** column.
* **Raw material cost of a job** comes from the stock lots linked to it: material actually issued to the job first, otherwise linked-but-not-issued lots split evenly across their linked jobs. Hand-typed material fields are used only when the job is in manual override.

## 9. Tooling
* Cutting tools are tracked **by type and quantity**, not by serial number. Each type has counts for available, in use, at regrind, at repair and scrapped. The regrind count goes up when a tool **returns** from regrind, and regrind or repair cost is recorded on the return.
* Whether an assembly is **on a machine** is worked out from the machine's tool slots (loaded or unloaded), not stored on the assembly. An assembly not in a loaded slot is in its spare crib location.

## 10. CAPA
* A CAPA's effectiveness check date is set to **60 days after its target date** if not entered.
