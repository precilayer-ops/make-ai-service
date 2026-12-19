# MAKE (ERP) - overview

## MAKE (ERP) - entity index

| Entity | Fields | API endpoints | UI files |
| --- | --- | --- | --- |
| Address | 12 | 31 | 12 |
| billingAddress | 12 | 9 | 0 |
| BulkPricing | 3 | 0 | 0 |
| Certification | 4 | 1 | 4 |
| checkout | 39 | 46 | 0 |
| cnc_certification | 4 | 6 | 0 |
| cnc_heat_treatment | 12 | 1 | 0 |
| cnc_internal_corner | 2 | 4 | 0 |
| cnc_machine | 25 | 7 | 0 |
| cnc_material | 20 | 7 | 0 |
| cnc_material_machine_mrr | 4 | 2 | 0 |
| cnc_part_marking | 5 | 4 | 0 |
| cnc_review_my_design | 2 | 4 | 0 |
| cnc_surface_finish | 13 | 4 | 0 |
| cnc_tolerance | 3 | 4 | 0 |
| Company | 26 | 21 | 5 |
| currencyexchangerate | 7 | 1 | 1 |
| currencymaster | 13 | 6 | 2 |
| feature_axisbores_table | 12 | 4 | 0 |
| feature_holes_table | 20 | 4 | 0 |
| feature_shafts_table | 5 | 4 | 0 |
| holes | 3 | 0 | 0 |
| HsnSacModel | 4 | 6 | 0 |
| Invoice | 47 | 32 | 5 |
| InvoiceCounter | 2 | 1 | 0 |
| issue | 9 | 13 | 2 |
| MakeEmail | 4 | 2 | 0 |
| master_part_data_cnc | 100 | 5 | 0 |
| master_parts_data_threeD | 58 | 4 | 0 |
| mastercncmaterial | 1 | 0 | 0 |
| milestone | 9 | 7 | 5 |
| NvGrooves_table | 10 | 4 | 0 |
| organizationAddress | 11 | 6 | 1 |
| organizationSetup | 18 | 5 | 1 |
| Otp | 3 | 2 | 0 |
| purchaseOrderIssue | 1 | 4 | 1 |
| QouteCounter | 2 | 0 | 0 |
| qualityRelatedIssue | 1 | 4 | 0 |
| quotes | 77 | 39 | 4 |
| Role | 3 | 4 | 0 |
| sales_order_expense | 9 | 4 | 1 |
| semantic_codes_warning | 5 | 4 | 0 |
| shipping_rates | 1 | 2 | 1 |
| ShipSagarWebhookEvent | 5 | 1 | 0 |
| staging_part_data | 65 | 3 | 0 |
| StripeEvent | 9 | 0 | 0 |
| threeD_certification | 4 | 3 | 1 |
| threeDLeadTime | 2 | 3 | 0 |
| threeDMaterial | 9 | 6 | 1 |
| threeDMetalCC | 5 | 2 | 0 |
| threeDPostProcessing | 7 | 6 | 0 |
| threeDTechnology | 3 | 5 | 0 |
| transactions | 6 | 1 | 0 |
| User | 34 | 60 | 14 |
| ZohoSettings | 5 | 4 | 0 |
| ZohoWebhookEvent | 10 | 1 | 0 |

## MAKE (ERP) - pages

- `*` -> NotFoundComponent
- `/` -> CreateInstantQuotation
- `/:id/verifyEmail` -> NewPassword
- `/Sustainability-CSR` -> CSR
- `/admin` -> AdminPrivateRoute
- `/create-instant-quotation-iframe` -> CreateInstantQuotationIFrame
- `/dashboard` -> PrivateRoute
- `/dashboard` -> Dashboard
- `/dashboard/option` -> OptionDashboard
- `/dashboard/option-one` -> OptionOneSelection
- `/get-instant-quote/checkout/:_id` -> StepThree
- `/knowledge` -> FileFormatSupport
- `/login` -> Login
- `/modal` -> AddressModal
- `/my-orders` -> MyOrders
- `/order-details/:_id` -> OrderDetails
- `/payment-cancelled` -> PaymentCancelled
- `/payment-success/:sessionId` -> PaymentSuccess
- `/payments/:_id` -> Payments
- `/privacy-policy` -> Privacy
- `/profile` -> Profile
- `/project-name` -> ProjectName
- `/projects` -> Projects
- `/projects/casting` -> CastingProjects
- `/projects/cnc-machining` -> CNCMachiningProjects
- `/projects/complete-assembly` -> CompleteAssemblyProjects
- `/projects/packaging` -> PackagingProjects
- `/projects/three-d-printing` -> ThreeDProjects
- `/quote-versions/:RefId` -> QuoteVersion
- `/saved-quote` -> Myquotes
- `/terms-of-service` -> Terms
- `cost-calculator` -> CostCalculator
- `email-tracking` -> PermissionsRouteGuard
