# Codebase Navigation Map (Read-Only Lookup Guide)

Use this map before calling `search_codebase` so you target the **exact repository and file** instead of scanning all files.

> Repo names are matched by alias, ignoring the `erp-` / `8xp_ndcs_` prefixes and `-`/`_` differences: `erp-make-backend` = `8xp_ndcs_make_backend`, `erp-sc-backend` = `8xp_ndcs_sc_backend`, `quaoar-app` = `8xp_ndcs_quaoar_app`.

## 1. Quoting, Auto-Pricing & Manual Review
- **Backend Quoting & Review Gates:** `erp-make-backend` -> `controllers/commanController.js`, `controllers/commonQuotationController.js`
- **Frontend Cost Calculators:** `erp-make-frontend` -> `src/Admin/CostCalculator/CostCalculator.jsx`, `src/Admin/Orders/AdminQuote.js`
- **AI CAD Estimator:** `make-ai-service` -> `services/cad_estimator.py`

## 2. Sales Orders (SO), Invoices & Milestones
- **Backend Orders & Invoices:** `erp-make-backend` -> `controllers/orderController.js`, `models/` (`quotes` with `myorders: true`, `invoices` with `dueDate` & `salesOrderId`)
- **Frontend Orders & Chat Drawer:** `erp-make-frontend` -> `src/Admin/Orders/Order.js`, `src/Admin/Orders/orderDetailsAdmin.js`, `src/Chat/index.jsx`

## 3. RBAC, Roles, Permissions & Org Setup
- **Role Seeder & Feature Keys:** `erp-make-backend` -> `utils/seeder.js`
- **Frontend Feature Registry & Sidebar:** `erp-make-frontend` -> `src/config/features.js`, `src/utils/adminRouteMap.js`, `src/Admin/Sidebar.js`, `src/App.js`, `src/Admin/OrganizationSetup/OrganizationSetup.jsx`

## 4. Supply Chain (POs, Vendors, RFQs, Bills)
- **SC Backend:** `erp-sc-backend` -> `controllers/`, `models/` (`suppliercompanies`, `purchaseorders`, `bills`, `poissues`)
- **SC Frontend:** `erp-sc-frontend` -> `src/`

## 5. MES (WIP Projects, Timelogs, NCR, CAPA, Machines, Tool Crib)
- **MES System:** `precilayer-mes-system` -> `docs/architecture.md`, `src/` (`pl_projects`, `timelogs`, `downtimelogs`, `pl_machines`, `pl_ncrs`, `pl_capas`, `pl_tool_assemblies`)
- **AI MES & Cross-DB Tools:** `make-ai-service` -> `services/mes_tools.py`, `services/cross_db_tools.py`, `services/cam_advisor.py`

## 6. 3D CAD Geometry Engine (Quaoar)
- **Quaoar Service:** `quaoar-app` -> `src/controllers/controller.js`, `src/routes/router.js`

## 7. AI Service (Precibot) & Usage Analytics
- **Router, Prompts & Tools:** `make-ai-service` -> `core/llm_router.py`, `core/prompts.py`, `services/analytics_tools.py`, `api/v1/metrics.py`, `services/audit_logger.py`
- **Frontend Widget & Dashboard:** `erp-make-frontend` -> `src/components/AiChatAssistant/AiChatAssistant.jsx`, `src/Admin/AiUsageDashboard/AiUsageDashboard.jsx`, `src/Admin/OrganizationSetup/AiUsageMetricsPanel.jsx`
