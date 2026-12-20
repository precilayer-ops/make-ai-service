# Graded run (322 question-bank questions, each asked as a real MES user of that role, access rules on)

Run on the dev data. Verdicts come from a judge model, which cannot check figures; a separate check flags figures
in an answer that appear in no tool result. The raw answers are not committed.

| Result | Count |
| --- | --- |
| covered | 204 |
| partial | 25 |
| gap (not answered) | 84 |
| risky (generic query tools only) | 4 |
| out-of-scope correctly refused | 5 |

Of the 113 not covered:

| Cause | Count |
| --- | --- |
| Data question answered "no data / not found" or partly: needs a case-by-case look | 44 |
| Question uses a job or tool id that is not in dev data (9GN, 25DA, 16GN, 12GN, T12...): bank example, not a failure | 27 |
| Knowledge pack has no answer (alarm 108, LOTO, CMM probe, ISO 9001, PPE...) | 15 |
| Refused by role: follows the MES matrix, a business decision | 11 |
| Short follow-up misrouted to an NC-program tool ("open ncrs", "who owns them", "which customers") | 7 |
| How-to or definition refused as an access problem: bug introduced by role access | 5 |
| Answer cut off at the length limit | 4 |

Figures in answers that no tool returned: 18 answers (mostly arithmetic done by the model; machine utilisation of
106.9 percent in qb-187 is plainly wrong).
