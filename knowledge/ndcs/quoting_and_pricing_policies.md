# NDCS Commercial & Quoting Policy Overrides

* **Operating Entity:** **Dainsta / NDCS** (`organizationCurrency: eur`, symbol `€`; multi-currency US/EU buyer pricing in `USD` / `EUR`).
* **Instant Auto-Quote Ceiling (`NDCS` in `commanController.js`):** Hides auto-price (`isPriceHide = true`) whenever parts count `> 10`, total batch weight `> 20 kg`, total quote price `>= 2,000`, or any line qty `>= 10`.
* **CNC Tolerance Classes Active in `ndcs-make-local`:** `Fine - ISO2768` (`+20%`, 2D drawing required), `Medium - ISO2768` (`+1%`), `Ω Tolerances (as per 2D print)` (`+1%`, 2D drawing required), `Not Applicable` (`+1%`).
* **General Terms of Sale Framing (`Terms.js`):** Invoices due within **30 days** from invoice date unless prepayment/credit check requires advance payment (Section 5.1); **2% per month** overdue interest (Section 5.7); **7 working days** delivery inspection claim window and **10 working days** return window (Sections 8.4–8.5).
