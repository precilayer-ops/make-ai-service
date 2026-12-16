# Make AI Service - Business Rules & Operational Workflows

This document outlines the core business logic, status definitions, multi-instance rules, and analytical calculation criteria for the Make AI Service.

---

## 1. Core Business Definitions & KPIs

### A. Confirmed Orders vs. Quotes (ERP)
* **Quotation (RFQ):** Any document in `quotes` where `myorders` is `False`, `None`, or omitted.
* **Confirmed Sales Order:** Any document in `quotes` where `myorders == True`.
* **Annual Confirmed Revenue:** Sum of `price1` across all `quotes` with `myorders == True` filtered by the requested calendar year.
* **Quotation Conversion Rate:**
  $$\text{Conversion Rate} = \left(\frac{\text{Count of Confirmed Orders}}{\text{Total RFQs Received}}\right) \times 100\%$$

### B. Purchase Orders & Open Supplier Orders (Supply Chain)
* **Total Purchase Orders:** Total documents in `purchaseorders`.
* **Open Supplier Orders:** Any PO currently in an active lifecycle state:
  * `Awaiting PO Acceptance`
  * `Order Processing`
  * `Shipped`
* **Closed / Inactive POs:**
  * `Completed` (Received and QA-accepted)
  * `Cancelled` / `Draft`
* **Billed PO Indicator:** A Purchase Order is considered **Billed** if at least one approved bill exists in `bills` referencing its `purchaseOrderId`.
* **Total PO Spend:** Sum of `totalAmount` across all Purchase Orders.

### C. Customer Order Rankings
* When ranking top customers or identifying who placed the most orders:
  1. Group confirmed quotes (`myorders == True`) by `userId`.
  2. Rank primarily by `order_count` descending, then by `total_spent` descending.
  3. Resolve `userId` against `users` (`firstName`, `lastName`, `email`) and `companies` (`companyName`).

---

## 2. Multi-Tenancy & Instance Conventions

| Attribute | PIPL (`PIPL_MAKE`) | NDCS (`NDCS_MAKE`) |
| :--- | :--- | :--- |
| **Primary Domain** | `precilayer.com` | `ndcs.com` |
| **Service Port** | 4006 | 4007 |
| **ERP Database** | `pipl-make-local` | `ndcs-make-local` |
| **SC Database** | `pipl-sc-local` | `ndcs-sc-local` |
| **Default Currency** | USD (`$`) / INR (`₹`) | USD (`$`) / EUR (`€`) |
| **Branding Rules** | Strictly PIPL / Precilayer | Strictly NDCS |

---

## 3. Data Querying Safety & Guardrails

1. **Strict 100% Read-Only Enforcement:**
   * All analytical queries across ERP, SC, and MES databases must execute strictly as read operations (`find`, `aggregate`, `count_documents`).
   * No data mutation (`insert`, `update`, `delete`, `drop`) is permitted under any circumstance.
2. **Secondary Preferred Routing:**
   * High-volume aggregation queries route to secondary replicas (`readPreference="secondaryPreferred"`) to prevent production write latency.
3. **Database Routing Dispatcher:**
   * If an entity relates to vendors, purchase orders, supplier bills, or supplier RFQs, queries must be dispatched to the **Supply Chain database** (`pipl-sc-local` / `ndcs-sc-local`).
   * If an entity relates to customer sales, quotes, invoices, or customer companies, queries must be dispatched to the **ERP database** (`pipl-make-local` / `ndcs-make-local`).
