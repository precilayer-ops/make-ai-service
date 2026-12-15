# Make AI Service - Data Dictionary

This document serves as the ground-truth schema registry and relational reference for the ERP, Supply Chain (SC), and MES databases used across PIPL and NDCS deployments.

---

## 1. Multi-Database Architecture

| Subsystem | Primary Database (PIPL) | Primary Database (NDCS) | Key Domain Responsibility | Port |
| :--- | :--- | :--- | :--- | :--- |
| **MAKE (ERP)** | `pipl-make-local` | `ndcs-make-local` | Customer Quotes, Confirmed Sales Orders, Invoices, Customers, Material Library (Read-Only) | 7000 / 4006 |
| **Supply Chain (SC)** | `pipl-sc-local` | `ndcs-sc-local` | Vendor Purchase Orders (POs), Supplier Companies, Bills, Supplier RFQ Offers (Read-Only) | 7001 / 4006 |
| **MES** | `precilayer-manage-local` | `precilayer-mes-dev` | Shop-Floor WIP (`pl_projects`), Machines (`pl_machines`), `timelogs`, `downtimelogs`, `pl_ncrs`, `pl_capas`, Raw Stock & Tooling (Read-Only) | N/A |
| **AI Microservice** | `pipl-ai-service-local` | `ndcs-ai-service-local`| Chat conversations, messages, file metadata, usage analytics | 4006 / 4007 |

---

## 2. ERP Database Collections (`pipl-make-local` / `ndcs-make-local`)

### `quotes` (Customer RFQs and Confirmed Sales Orders)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `RefId` (String): Unique quote identifier (e.g., `Q_17AC-V-0`, `14GN-V-1`).
  * `myorders` (Boolean): **True** = Confirmed Customer Sales Order; **False/None** = Unconverted RFQ/Draft Quote.
  * `price1` (Number): Total quoted / order price in the active instance currency (e.g., USD / INR).
  * `userId` (ObjectId): References `users._id` (the client buyer who placed the order).
  * `status` (String): Current RFQ/Order status (`draft`, `sent`, `confirmed`, `in_production`, `completed`, `cancelled`).
  * `isSent` (Boolean): True if quotation has been dispatched to client.
  * `isCancelled` (Boolean): True if quote or order was cancelled.
  * `createdAt` (ISODate): Creation timestamp.
  * `partsData` (Array): Array of part specifications, quantities, Quaoar CAD dimensions (`XDimensionValue`, `YDimensionValue`, `ZDimensionValue`, `partVolume`), `stagingPartsDataId` (references `staging_part_datas._id`), `selectedFile` (`originalname`, `bucket`, `key`, `location`), and `s3QrFileUrl`.

### `staging_part_datas` (Quaoar B-Rep CAD Geometry & DFM Cache)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `name` (String): Internal STEP B-Rep solid name (not always equal to uploaded filename).
  * `file`, `refId_version_filename` (String): Quaoar reference/file identifiers.
  * `bboxDx_mm`, `bboxDy_mm`, `bboxDz_mm` (Number): Axis-aligned bounding box dimensions in mm.
  * `totalVolume_mm3`, `bounding_box_volume_mm3` (Number): Exact B-Rep part volume and bounding box volume in $\text{mm}^3$.
  * `numFaces` (Number): Total B-Rep faces.
  * `dfm_thicknessAnalysis_minThickness` (Number): Minimum detected wall thickness in mm.
  * `dfm_faceAccessibility_numInaccessibleFaces` (Number): Count of undercut/inaccessible 3-axis faces.

### `organizationsetups` (Tenant & Currency Master)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `organizationName` (String): Operating entity name (e.g., `Precilayer India Private Limited`).
  * `organizationCurrency` (String): Active ERP billing currency code (`INR`, `USD`).
  * `organizationCurrencySymbol` (String): Authoritative display symbol (`₹`, `$`).
  * `enableAiServices` (Boolean): Master feature flag for AI Assistant visibility.

### `invoices` (Customer Billing)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `invoiceNumber` (String): Official invoice reference (e.g., `INV-2026-001`).
  * `invoiceTotalAmount` (Number): Total invoiced monetary value.
  * `status` (String): Invoice state (`draft`, `sent`, `paid`, `overdue`, `cancelled`).
  * `isPaid` (Boolean): Payment confirmation flag.
  * `userId` (ObjectId): References `users._id`.
  * `createdAt` (ISODate): Billing date.

### `users` (System & Client Users)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `firstName`, `lastName` (String): User's legal/display name.
  * `email` (String): Login and notification email.
  * `userType` (String): Role (`admin`, `user`, `subcontractor`, `sales`).
  * `companySiteId` (ObjectId): References `companies._id`.

### `companies` (Customer Accounts)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `companyName` (String): Registered company name (e.g., `Mr. Ankit Test`, `Dainsta`).
  * `country` (String): ISO country or country name.
  * `currency` (String): Billing currency preference (`USD`, `INR`, `EUR`).
  * `status` (String): Account status (`active`, `pending`, `suspended`).

### `cnc_materials` (Raw Material Catalog)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `cnc_material` (String): Commercial alloy/grade (e.g., `Aluminum 6061-T6`, `Stainless Steel 304`).
  * `cnc_grade` (String): Alloy specification/temper code.
  * `cnc_material_density_gms_cm3` (Number): Material density in $\text{g/cm}^3$.
  * `cnc_material_per_kg_cost1`, `cnc_material_per_kg_cost2`, `cnc_material_per_kg_cost3` (Number): Base raw material cost tiers per kilogram in active instance currency.
  * `cnc_material_desc` (String): Engineering notes and machinability description.

---

## 3. Supply Chain Database Collections (`pipl-sc-local` / `ndcs-sc-local`)

### `purchaseorders` (Supplier Purchase Orders)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `pORefId` (String): Official PO tracking number (e.g., `S-PLS-11-14GN-V-1_2`, `S-PIPL_SUP-2-8GN-V-1_1`).
  * `supplierId` (ObjectId): References `suppliercompanies._id`.
  * `totalAmount` (Number): Contracted purchase order value paid to the vendor.
  * `status` (String): Order lifecycle state:
    * `Draft`: PO drafted, not yet released to vendor.
    * `Awaiting PO Acceptance`: Dispatched to vendor portal; waiting for vendor signoff.
    * `Order Processing`: Vendor accepted; parts actively being manufactured.
    * `Shipped`: Vendor marked batch shipped with tracking details.
    * `Delivered`: Goods physically received at factory/warehouse dock.
    * `Completed`: Goods accepted through incoming QA inspection.
  * `shippedDate` (ISODate): Date vendor dispatched shipment.
  * `deliveryDate` (ISODate): Estimated or actual delivery timestamp.
  * `createdAt` (ISODate): PO issuance timestamp.

### `suppliercompanies` (Approved Vendor & Subcontractor Registry)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `companyName` (String): Registered vendor business name (e.g., `Sujeet Suppliers`, `supplier-company`).
  * `supplierRefId` (String): Short code or internal vendor code.
  * `capabilities` (Array): Manufacturing processes (e.g. `CNC Machining`, `Sheet Metal`, `Anodizing`).
  * `rating` (Number): Performance/quality rating score.
  * `status` (String): Onboarding state (`approved`, `pending`, `blacklisted`).

### `bills` (Vendor Invoices / Bills)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `billNumber` (String): Vendor billing invoice number (e.g., `S-PLS-11-14GN-V-1_2-B-1`).
  * `purchaseOrderId` (ObjectId): References `purchaseorders._id`.
  * `billTotalAmount` (Number): Billed amount submitted by the supplier.
  * `status` (String): Bill approval state (`pending for approval`, `approved`, `rejected`, `paid`).

### `poissues` (PO Discrepancy & Quality Reports)
* **Primary Key:** `_id` (ObjectId)
* **Key Fields:**
  * `purchaseOrderId` (ObjectId): References `purchaseorders._id`.
  * `issueType` (String): Category (`Quality/Dimensional`, `Material Spec`, `Late Delivery`, `Packaging`).
  * `status` (String): Resolution state (`Open`, `In Review`, `Resolved`, `Closed`).

---

## 4. Cross-System Foreign Key Relationships

```text
[ERP Client User] users._id ──< [Customer Company] companies._id
      │
      └──< [Customer Sales Orders] quotes.userId (where myorders == True)
                │
                └──< [Customer Invoices] invoices.userId

[SC Supplier Company] suppliercompanies._id
      │
      └──< [Supplier Purchase Orders] purchaseorders.supplierId
                │
                ├──< [Supplier Bills] bills.purchaseOrderId
                │
                └──< [PO Issues] poissues.purchaseOrderId
```
