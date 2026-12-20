# Question bank coverage

322 questions. covered: 221, risky: 13, partial: 28, gap: 55, refused: 5

covered = answered, live data through a dedicated tool; risky = answered only through the generic query tools; partial = partly answered; gap = not answered or answered without looking at live data.

## By role

| Role | Questions | Covered | Risky | Partial | Gap | Covered % |
| --- | --- | --- | --- | --- | --- | --- |
| operator | 38 | 25 | 0 | 7 | 5 | 66% |
| programmer | 36 | 22 | 1 | 2 | 10 | 61% |
| qc_engineer | 38 | 27 | 2 | 2 | 6 | 71% |
| qa | 31 | 21 | 0 | 5 | 5 | 68% |
| project_engineer | 39 | 27 | 4 | 1 | 7 | 69% |
| production_supervisor | 36 | 30 | 0 | 2 | 4 | 83% |
| technician | 32 | 20 | 0 | 5 | 7 | 62% |
| logistics_coordinator | 36 | 24 | 2 | 2 | 7 | 67% |
| administrator | 36 | 25 | 4 | 2 | 4 | 69% |

## By module (worst first)

| Module | Questions | Covered | Risky | Partial | Gap |
| --- | --- | --- | --- | --- | --- |
| customers | 3 | 0 | 0 | 0 | 3 |
| users | 3 | 0 | 3 | 0 | 0 |
| integrations | 2 | 0 | 1 | 0 | 1 |
| out_of_scope | 5 | 0 | 0 | 0 | 0 |
| docs | 10 | 3 | 0 | 3 | 4 |
| mcs | 7 | 3 | 1 | 1 | 2 |
| tooling | 11 | 5 | 0 | 1 | 5 |
| estimate | 10 | 5 | 0 | 1 | 4 |
| milestones | 2 | 1 | 1 | 0 | 0 |
| oee | 2 | 1 | 0 | 1 | 0 |
| invoicing | 4 | 2 | 1 | 0 | 1 |
| engineering | 13 | 7 | 0 | 4 | 2 |
| downtime | 16 | 9 | 0 | 2 | 5 |
| sales | 8 | 5 | 0 | 1 | 2 |
| dispatch | 11 | 7 | 0 | 1 | 3 |
| material | 12 | 8 | 0 | 1 | 3 |
| drafting | 15 | 10 | 0 | 1 | 4 |
| external | 3 | 2 | 1 | 0 | 0 |
| purchasing | 10 | 7 | 0 | 1 | 2 |
| shift | 7 | 5 | 0 | 1 | 1 |
| quotes | 11 | 8 | 2 | 1 | 0 |
| nc_cam | 16 | 12 | 0 | 2 | 2 |
| quality | 50 | 38 | 2 | 6 | 4 |
| project | 14 | 11 | 1 | 0 | 2 |
| maintenance | 10 | 8 | 0 | 0 | 2 |
| production | 24 | 21 | 0 | 0 | 3 |
| scheduling | 3 | 3 | 0 | 0 | 0 |
| time_tracking | 6 | 6 | 0 | 0 | 0 |
| howto | 29 | 29 | 0 | 0 | 0 |
| machines | 2 | 2 | 0 | 0 | 0 |
| suppliers | 2 | 2 | 0 | 0 | 0 |
| reports | 1 | 1 | 0 | 0 | 0 |

## Every question that is not covered

| Id | Role | Module | Label | Question | Tools | Judge |
| --- | --- | --- | --- | --- | --- | --- |
| qb-006 | operator | production | gap | Is the job for project 9GN ready for production or still in programming? | get_mes_production_and_wip_summary | No current status provided for project 9GN's production readiness |
| qb-008 | operator | mcs | partial | What are the critical dimensions I need to check on this part? | get_knowledge_reference, get_manufacturing_master_data | Gives guidance but no specific dimensions without part data. |
| qb-009 | operator | tooling | partial | Which tools do I need for the next job on HAAS VF2-2YT? | get_cam_setup_and_tooling_advice, get_mes_resources_and_inventory | Explains lack of data but offers steps to resolve |
| qb-011 | operator | tooling | gap | where is tool T12 kept | get_mes_resources_and_inventory | Says tool not found without confirming location or providing alternati |
| qb-012 | operator | material | gap | Has the raw material for my next job been issued to the machine? | get_mes_production_and_wip_summary, get_mes_resources_and_inventory, get_my_work | Says no record found but does not confirm issuance status |
| qb-013 | operator | material | partial | what material and stock size is used for the next job | get_mes_production_and_wip_summary, get_mes_resources_and_inventory | Gave material but no stock size; noted data missing. |
| qb-017 | operator | downtime | partial | How do I log downtime when the machine breaks down? | - | Answer was cut off due to length limit, incomplete guidance provided. |
| qb-021 | operator | quality | partial | Did QC pass the first piece I sent for inspection? | get_my_work | No record found but offers steps to verify and asks for more details |
| qb-022 | operator | shift | partial | Which shift am I on next week? | get_shift_roster | Asks for clarification while offering to help with shift info. |
| qb-029 | operator | nc_cam | gap | how do I set the work offset G54 on a Haas | get_knowledge_reference, get_manufacturing_master_data | No steps provided; only general info and disclaimer given. |
| qb-030 | operator | docs | partial | What is the safety procedure before changing a tool? | find_in_code, get_knowledge_reference, read_code_file | Gives system steps but omits physical safety procedures like lockout/t |
| qb-034 | operator | production | gap | how many pieces | get_customer_order_rankings, get_mes_production_and_wip_summary, get_purchase_order_summary, get_sales_order_status_summary | Could not verify job details, no number provided |
| qb-042 | programmer | nc_cam | partial | Convert this Haas program to Fanuc | get_knowledge_reference | Asked for missing program while offering conversion help |
| qb-045 | programmer | nc_cam | partial | How should I set up this part on the UMC500 to finish it in one setup? | get_cam_setup_and_tooling_advice | Asks for needed details but offers useful guidance. |
| qb-046 | programmer | nc_cam | gap | Which machine is best for a 5-axis part 300 x 200 x 150 mm? | get_cam_setup_and_tooling_advice, get_mes_resources_and_inventory | No 5-axis machine available; only states limitation, no alternative so |
| qb-047 | programmer | tooling | gap | Which tools are loaded in the HAAS VF2-SS carousel? | get_mes_resources_and_inventory | States no tools found without confirming if system data is accurate or |
| qb-049 | programmer | tooling | gap | which tool assemblies exist for the UMC500 | get_mes_resources_and_inventory | States no data found without confirming existence or providing alterna |
| qb-050 | programmer | tooling | gap | Is tool T5 reserved for another job? | get_mes_resources_and_inventory | Does not confirm reservation status; deflects to user verification. |
| qb-051 | programmer | mcs | gap | Show the current MCS revision for project 9GN | get_knowledge_reference, get_sales_order_status_summary, query_database_records | Says no MCS records found without confirming current revision |
| qb-055 | programmer | estimate | gap | How long will this part take to machine? Aluminium 6061, 120 x 80 x 30 mm, 4 poc | estimate_cad_part_cost | Deflected request; no estimate given without CAD file. |
| qb-056 | programmer | estimate | gap | How long did part 9GN actually take last time compared to the quote? | get_quoted_vs_actual_variance | No data found, no comparison provided |
| qb-058 | programmer | production | gap | What is the cycle time we recorded for the last batch of 12GN? | get_mes_production_and_wip_summary, get_quoted_vs_actual_variance | States no data found without providing requested cycle time |
| qb-060 | programmer | quality | risky | Did the last batch of 9GN have any dimension issues in inspection? | query_database_records | Confirms no batch exists, so no dimension issues possible. |
| qb-061 | programmer | customers | gap | Which customer is project 25DA for? | query_database_records | Did not identify the customer despite project existence |
| qb-064 | programmer | docs | gap | What is our standard for program naming and revision? | find_in_code, get_knowledge_reference, read_code_file | States no standard exists without confirming if one was asked for |
| qb-077 | qc_engineer | quality | gap | Which inspector is assigned to the inspection for project 12GN? | get_mes_quality_and_ncr_insights, query_database_records | States no record found instead of providing assigned inspector |
| qb-083 | qc_engineer | quality | partial | Which machine produced the most rejected parts this quarter? | get_quality_period_report | Gave partial answer with caveat about data period limitation |
| qb-086 | qc_engineer | mcs | gap | Which characteristics are marked critical in the MCS for 9GN? | find_in_code, get_knowledge_reference, query_database_records, read_code_file | Says no records found instead of providing requested data |
| qb-087 | qc_engineer | mcs | risky | Has the MCS for project 16GN been released? | query_database_records | Confirms MCS not released and explains why with project status |
| qb-088 | qc_engineer | material | gap | Is the material certificate available for the raw material used on 12GN? | get_mes_quality_and_ncr_insights, query_database_records | Deflects and states no records found without providing requested mater |
| qb-097 | qc_engineer | engineering | gap | How should I inspect a true position of 0.05 on a 4-hole pattern? | - | Answer was cut off and incomplete. |
| qb-099 | qc_engineer | engineering | partial | Which sampling plan should I use for a batch of 500 parts? | - | Answer was cut off due to length limit, incomplete guidance provided. |
| qb-102 | qc_engineer | docs | gap | calibration due date for the CMM | get_mes_resources_and_inventory | States no data available instead of providing due date |
| qb-105 | qc_engineer | quality | risky | which of these are from suppliers | aggregate_database_records | Directly states no open supplier NCRs and explains why. |
| qb-106 | qc_engineer | quality | gap | assign the oldest to me | get_mes_quality_and_ncr_insights | Did not assign oldest inspection or provide needed details |
| qb-110 | qa | quality | partial | Which CAPAs were opened from customer complaints? | find_in_code, read_code_file, search_codebase | Explains linkage but no direct list or report provided. |
| qb-113 | qa | quality | partial | What is our first pass yield by machine? | get_quality_period_report | Explains data limitation but offers alternative metrics and a path for |
| qb-120 | qa | quality | partial | Who is the default NCR approver and CAPA approver? | find_in_code, get_knowledge_reference, read_code_file | Explains system logic but doesn’t name specific default approvers. |
| qb-122 | qa | drafting | gap | Write an 8D report outline for repeated burrs on 9GN parts | get_knowledge_reference, get_mes_quality_and_ncr_insights, get_quoted_vs_actual_variance, get_rfq_quote_summary, query_database_records | No outline provided; only explained data absence. |
| qb-125 | qa | docs | partial | What does our quality manual say about control of nonconforming product? | find_in_code, get_knowledge_reference, read_code_file | Gives system logic but notes manual text not accessible. |
| qb-126 | qa | docs | partial | What are the ISO 9001 requirements for corrective action? | get_knowledge_reference, get_mes_quality_and_ncr_insights | Gives process steps but admits missing official manual details. |
| qb-127 | qa | docs | gap | Which work instructions are due for review? | find_in_code, get_knowledge_reference, read_code_file | States information is not available without providing any specific wor |
| qb-129 | qa | engineering | gap | when should we do a PPAP vs a simple FAI | get_knowledge_reference, get_manufacturing_master_data | Deflected without providing any useful information or clarification. |
| qb-136 | qa | quality | gap | who owns them | generate_haas_nc_program | Answered unrelated NC program question instead of CAPA ownership. |
| qb-137 | qa | quality | gap | why did it go up in november | find_in_code, read_code_file | Explains causes and suggests verification steps for November NCR spike |
| qb-149 | project_engineer | sales | gap | What is the customer PO number for order S9GN? | query_database_records | Says order does not exist without providing PO number |
| qb-150 | project_engineer | quotes | risky | What changed between version 0 and version 5 of quotation 9GN? | query_database_records | Lists all key changes between versions 0 and 5 clearly. |
| qb-152 | project_engineer | quotes | risky | what is the quoted lead time for 25DA | query_database_records | Provided exact lead time and quote details for 25DA. |
| qb-153 | project_engineer | estimate | gap | Quoted vs actual hours for project 12GN | get_quoted_vs_actual_variance | Deflects by stating no projects found without providing requested data |
| qb-155 | project_engineer | estimate | partial | Can we make 200 pieces of 9GN by the 15th of next month? | get_knowledge_reference, get_mes_production_and_wip_summary, get_rfq_quote_summary, get_sales_order_status_summary, query_database_records | Explains constraints but doesn’t confirm feasibility or give workaroun |
| qb-158 | project_engineer | purchasing | gap | Which supplier is doing anodising for 16GN and when is it due? | query_database_records | States no PO found, does not identify supplier or due date |
| qb-160 | project_engineer | dispatch | gap | Is 12GN ready to dispatch? | get_mes_production_and_wip_summary, query_database_records | Says project not found instead of confirming dispatch status |
| qb-161 | project_engineer | customers | gap | Who is the contact person for the customer of 25DA? | query_database_records | Says contact info could not be retrieved, no alternative provided |
| qb-167 | project_engineer | milestones | risky | Which milestones are overdue? | get_knowledge_reference, query_database_records | Clearly states no milestones are overdue with explanation. |
| qb-170 | project_engineer | project | risky | where is 9gn | query_database_records | Provides full status and history of quotation 9GN as requested. |
| qb-172 | project_engineer | project | gap | why is 12GN late | get_customer_order_rankings, get_mes_production_and_wip_summary, query_database_records | Says project cannot be found, no reason for delay given |
| qb-173 | project_engineer | project | gap | when will it finish | get_mes_production_and_wip_summary, get_sales_order_status_summary, query_database_records | No estimated finish time provided, only data unavailability stated |
| qb-184 | production_supervisor | downtime | gap | total downtime for HAAS UMC500 in november | get_downtime_report, get_mes_resources_and_inventory, query_database_records | Says data is unavailable and cannot retrieve downtime logs |
| qb-187 | production_supervisor | oee | partial | machine utilisation % last month | get_downtime_report, get_mes_production_and_wip_summary, get_mes_resources_and_inventory | Gives calculation but flags data inconsistency, no final % confirmed. |
| qb-195 | production_supervisor | quality | partial | How many parts were rejected today and on which machines? | get_quality_period_report | Gives no rejections today but lists past NCRs without machine details. |
| qb-204 | production_supervisor | drafting | gap | Summarise this week's production for the morning meeting | get_customer_order_rankings, get_manufacturing_master_data, get_mes_production_and_wip_summary, get_mes_quality_and_ncr_insights, get_purchase_order_summary, get_sales_order_status_summary, get_supplier_scorecard_and_delay_radar | Deflects and asks for more detail without providing summary |
| qb-207 | production_supervisor | downtime | gap | what were the reasons on VF2-SS | get_downtime_report | Contradicts prior info, no reasons provided |
| qb-209 | production_supervisor | shift | gap | names please | generate_haas_nc_program, get_shift_roster | Deflects and does not provide names as requested. |
| qb-212 | technician | maintenance | gap | What is the PM plan for HAAS VF2-SS? | get_mes_resources_and_inventory | States no data available instead of providing the plan |
| qb-213 | technician | maintenance | gap | When was the last PM done on the UMC500? | get_maintenance_report | States no records exist but does not confirm if PM was ever done |
| qb-215 | technician | downtime | gap | History of breakdowns on HAAS VF2-SS | get_downtime_report, get_knowledge_reference, get_mes_production_and_wip_summary, get_mes_resources_and_inventory, query_database_records | Says data is unavailable without providing any history or alternative |
| qb-217 | technician | downtime | partial | What is the mean time between failures for each machine? | get_downtime_report | Gives calendar-based MTBF but not per-machine operational MTBF due to  |
| qb-219 | technician | downtime | gap | breakdown log for bandsaw | get_downtime_report | States no data without providing requested breakdown log details |
| qb-222 | technician | tooling | gap | Which tool holders need checking? | get_mes_resources_and_inventory | States no tool holders need checking without providing requested list  |
| qb-225 | technician | engineering | partial | How do I check spindle runout? | get_knowledge_reference, get_mes_resources_and_inventory | Gives general steps but no documented procedure or system data. |
| qb-226 | technician | engineering | partial | Coolant concentration should be what percent for aluminium? | get_knowledge_reference, get_manufacturing_master_data | Gave general range but noted lack of specific verified data |
| qb-229 | technician | engineering | partial | how to calibrate the CMM probe | get_knowledge_reference, get_manufacturing_master_data | Gives general steps but lacks specific machine instructions. |
| qb-230 | technician | docs | gap | Where is the maintenance manual for the UMC500? | find_in_code, get_knowledge_reference, get_mes_resources_and_inventory, query_database_records, read_code_file, search_codebase | Says manual not in system, directs externally without providing it |
| qb-235 | technician | drafting | partial | Write a breakdown report for VF2-SS: spindle overheating, replaced fan, 4 hours  | get_mes_production_and_wip_summary, get_mes_quality_and_ncr_insights, get_mes_resources_and_inventory, query_database_records | Gives report structure but lacks logged downtime data user requested. |
| qb-239 | technician | downtime | gap | how long was it down in total | get_downtime_report | Contradicts prior info without resolving discrepancy |
| qb-246 | logistics_coordinator | dispatch | gap | What is the tracking link for order S9GN? | query_database_records | Says no tracking info found without providing link |
| qb-253 | logistics_coordinator | purchasing | partial | What is the delivery date on the PO for 16GN? | get_purchase_order_summary | Explains data missing but offers next steps to find it |
| qb-256 | logistics_coordinator | material | gap | Where is the raw material for job 12GN? | get_mes_production_and_wip_summary, get_mes_resources_and_inventory | States no data found without confirming location or status |
| qb-261 | logistics_coordinator | customers | gap | What is the shipping address for the customer of 25DA? | query_database_records | Says no record found, does not provide shipping address |
| qb-262 | logistics_coordinator | invoicing | risky | Has the invoice been raised for S9GN? | query_database_records | Directly confirms no invoice raised for S9GN |
| qb-268 | logistics_coordinator | drafting | gap | Write an email to the supplier asking for an update on the late PO | get_purchase_order_summary, get_supplier_scorecard_and_delay_radar | Deflects request by stating no late POs instead of drafting email |
| qb-269 | logistics_coordinator | drafting | gap | Draft a dispatch note for 12GN, 20 pcs, 2 boxes | get_customer_order_rankings, get_sales_order_status_summary, query_database_records | Could not find order, no dispatch note drafted |
| qb-270 | logistics_coordinator | dispatch | partial | ready to ship | - | Asks clarifying questions while offering relevant options |
| qb-272 | logistics_coordinator | dispatch | gap | which customers | aggregate_database_records | Contradicts previous answer, no customer names provided |
| qb-273 | logistics_coordinator | purchasing | gap | give supplier names and how many days late | generate_haas_nc_program, get_purchase_order_summary, get_supplier_scorecard_and_delay_radar | Contradicts earlier statement and gives no supplier names or delay day |
| qb-274 | logistics_coordinator | external | risky | which is due back first | aggregate_database_records | Gave specific job due back first with details. |
| qb-276 | administrator | sales | gap | Sales by month this year | get_sales_analytics | States data is unavailable without providing requested sales figures |
| qb-284 | administrator | invoicing | gap | Total outstanding amount from customers | get_customer_order_rankings, query_database_records | States inability to determine amount due to missing invoice data |
| qb-288 | administrator | estimate | gap | Average margin on orders this quarter | get_knowledge_reference, get_sales_analytics | States data unavailable, does not provide the requested average margin |
| qb-289 | administrator | users | risky | How many users do we have and in which roles? | get_knowledge_reference, query_database_records | Provides total users, role distribution, and status details as request |
| qb-290 | administrator | users | risky | Who has the administrator role in MES? | find_in_code, get_knowledge_reference, query_database_records, read_code_file | Confirms no active admin users; explains role purpose and assignment p |
| qb-291 | administrator | users | risky | Which users have not logged in for 30 days? | query_database_records | States no users met the 30-day inactivity criteria. |
| qb-292 | administrator | integrations | gap | Is the Zoho invoice sync enabled? | get_knowledge_reference | Confirms sync enabled and details how it works. |
| qb-293 | administrator | integrations | risky | Which invoices failed to sync to Zoho? | query_database_records | States no invoices failed sync, all were successful or pending |
| qb-305 | administrator | sales | partial | gice list | - | Asks for clarification while offering useful examples. |
| qb-307 | administrator | quotes | partial | give list | get_rfq_quote_summary | Acknowledges zero current quotations and offers to check all years for |

Latency: median 3.9 s, p90 10.8 s.
