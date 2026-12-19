# Module: Milestones & Admin Comments (PLSW-54, PLSW-76)

## Key Files
- **Backend:**
  - `models/MilestoneModel.js` (includes `completionComment`, `completionDate`, `assignedEmail`, `criticality`, `isShowToPo`)
  - `models/CheckoutModel.js` (`adminComments[]` includes `assignedEmail` and `milestoneId` ref `milestone`)
  - `controllers/admin/salesOrderController.js` (`addMilestone`, `editMilestone`, `completeMilestone`, `cancelMilestone`, `deleteMilestone`, `getMilestones`, `getMilestoneAnalyticsController`)
  - `helpers/milestoneHelper.js` (`getMilestoneAnalytics`)
- **Frontend:**
  - `src/components/AdminCommentsSection/AdminCommentsSection.jsx`
  - `src/Admin/MilestoneAnalyticsDashboard.jsx`
  - `src/Admin/Orders/MilestoneModal.js`, `MilestoneSection.js`, `MilestoneFormModal.jsx`, `MilestoneGanttChart.js`
  - `src/components/HoverInfo/HoverInfo.js` (click trigger with `MessageCircleMore` icon)
  - `src/api/customer/salesOrder/commonSalesOrderApi.js`

## Behavior & Known Traps
1. **Cross-component sync:** `AdminCommentsSection.jsx` and `MilestoneSection.js` coordinate via `window.dispatchEvent(new window.Event("milestone-updated"))`.
2. **Array return on creation:** `addMilestone` returns `{ success: true, data: sortedMilestones }`. Frontends must NOT assume `data[0]` is the created milestone (see [issues-and-fixes.md](../issues-and-fixes.md#2-comment-to-milestone-assignment-links-wrong-milestone-plsw-76--pr-1850)).
3. **Analytics date filter mismatch:** `helpers/milestoneHelper.js` currently filters on `matchStage.createdAt` (changed from `endDate` in PR #1280), whereas `MilestoneAnalyticsDashboard.jsx` describes the Date Range picker as filtering milestone deadlines.
