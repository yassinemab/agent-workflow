# Daily reminder emails: spec

Status: approved 2026-11-20

## Goal
Customers with an overdue invoice get the reminder text from `reminder_text` by email once a day, so accountants stop sending reminders by hand.

## Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|------------|
| AC1 | an invoice 5 days overdue | the daily job runs | one email with `reminder_text`'s text goes to the invoice's email address | a test named `test_overdue_invoice_gets_one_email` |
| AC2 | the daily job already ran today | it runs again | **Must not:** send a second email for the same invoice that day | a test named `test_second_run_sends_no_duplicate` |
| AC3 | the email provider times out | the daily job runs | the invoice is retried on the next run, and no other invoice is skipped | a test named `test_provider_timeout_is_retried_next_run` |

## Design
_Not designed yet._
