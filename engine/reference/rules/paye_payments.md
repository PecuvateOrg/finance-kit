# PAYE payments — when and how an employer pays HMRC

Sources: [Pay employers' PAYE](https://www.gov.uk/pay-paye-tax), [Employment Allowance](https://www.gov.uk/claim-employment-allowance). Checked 2026-11-22; review by 2027-04-06. Numbers live in `paye_payments.json` (the only copy).

## The payment
- The bill is what the payroll reported (FPS), less anything claimed on an EPS (Employment Allowance, statutory pay recovery). It covers income tax, employee and employer National Insurance, and student loan deductions.
- A **tax month runs 6th to 5th**: month 01 = 6 April to 5 May, month 07 = 6 October to 5 November.
- **Monthly payers:** pay by the **22nd of the next tax month** (electronic), or a cheque must reach HMRC by the 19th.
- **Quarterly payers:** quarters end 5 July, 5 October, 5 January and 5 April; pay by the 22nd after each. Returns (FPS/EPS) are still sent every payday and month — only the payment is quarterly.
- Quarterly is for small employers. The usual test is average monthly payments under £1,500. ⚠️ Not re-checked on 2026-11-22 (the GOV.UK page didn't load); confirm before advising a switch. HMRC's own account page shows which way an employer pays: **its due date wins over any date worked out here.**
- Late payment: interest, and penalties can apply. When no employees were paid in a tax month, send an EPS "no payment due" by the 19th of the following month.

## The reference
- 13-character Accounts Office reference on time. For an early or late payment, add 4 digits: the last 2 digits of the tax year, then the period. Monthly = the tax month (01–12). Quarterly = the month the quarter ends (03, 06, 09, 12). Example: month 7 of 2026/27 → `2707`.

## Employment Allowance and the bill
- Up to £10,500 a tax year, taken off **employer** National Insurance only, until it is used up or the year ends. Claimed by setting the Employment Allowance indicator to Yes on the next EPS. Eligibility: `payroll_year_end.md`.
- A claim reduces bills that are still unpaid. Claim it before the next payment falls due, and the payment can be smaller. Read HMRC's account page again after the EPS is accepted to see the new figure.

## Seen in practice
- When payroll moves from a bureau to in-house, the bureau's last quoted bill can differ from HMRC's account in both amount and due date (seen in 2026: a monthly date and amount quoted, while HMRC's account showed a lower amount at the quarterly date). Take the figure and date from HMRC's account page, not from the bureau or the payroll software.
