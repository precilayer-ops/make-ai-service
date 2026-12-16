# NDCS Instance Lead Times & Expedite Overrides

* **NDCS Rapid (Tier 1) Finish Constraints (`ndcs-make-local`):** Surface finishes and heat treatments currently have `None` configured on Tier 1 Rapid add-on days (`cnc_sf_lead_time1` / `cnc_ht_lead_time1`). Rapid finishing requests require Engineering review or Standard/Economy turnaround (`+4` to `+20` business days).
* **Material Base Rapid Eligibility:** Automatic Rapid material turnaround applies only to `AL 6061-T6` (`3d`), `AL 6061` (`3d`), `AL 2014` (`4d`), and standard catalog metals configured for `10d`.
* **Primary Shipping Zone Transit:** Zone 1 (US) adds **+1 business day**; Zone 2 (EU / UK) adds **+2 business days**.
* **Daily PO Confirmation Cutoff (EST / CET):** `[PENDING OPS VERIFICATION: EST / CET daily cutoff hour]`
