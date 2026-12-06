---
format: wayfinder-design/2
map: billing
status: cleared
revision: 2
changed: [Services, Contracts, Increments]
v2-from: 2
---

# Billing

## Destination

Invoices go out priced, reminders follow, and customers can see their invoices.

- B1: An invoice can be stored and found again
- B2: A customer can list their invoices

## Decisions

- Build the store first, as a proving path (scratch:wayfinder/billing/03-invoice-store.md)
- Build the rest by layers (scratch:wayfinder/billing/05-layers.md)

## Services

| Service | Layer | Encapsulates | Introduced in | Calls |
|---------|-------|--------------|---------------|-------|
| Clock | Utility | what time it is | I3 | none |
| AuditLog | Utility | where audit lines go | I5 | Clock |
| OrderAccess | ResourceAccess | | | none |
| InvoiceAccess | ResourceAccess | where invoices are stored | I2 | none |
| PricingEngine | Engine | how a price is set | I7 | InvoiceAccess, Clock |
| InvoiceManager | Manager | how an invoice is raised | I9 | InvoiceAccess, PricingEngine, AuditLog |
| ReminderManager | Manager | when a reminder goes out | I10 | InvoiceAccess, Clock |
| PortalClient | Client | | | InvoiceManager |

## Contracts

| Service | Contract | Operation | Input | Output | Type pair |
|---------|----------|-----------|-------|--------|-----------|
| Clock | Time | now | | Instant | |
| AuditLog | Audit | record | AuditLine | Receipt | |
| InvoiceAccess | InvoiceStore | store_invoice | InvoiceSpec | | Spec |
| InvoiceAccess | InvoiceStore | find_invoices | InvoiceSpec | InvoiceRows | Spec→Rows |
| PricingEngine | Pricing | price | InvoiceFacts | PricePlan | Facts→Plan |
| InvoiceManager | Invoicing | raise_invoice | DeliveryCommand | InvoiceResult | Command→Result |
| ReminderManager | Reminding | send_reminders | ReminderCommand | ReminderResult | Command→Result |

## Increments

| ID | Increment | Kind | Pulse | Touches | Depends on | Order | Decided by | Published |
|----|-----------|------|-------|---------|------------|-------|------------|-----------|
| I1 | Order import: orders are read | | | OrderAccess | | 1 | scratch:wayfinder/billing/02-orders.md | r1 |
| I2 | Invoice store: invoices can be saved and found | vertical (B1) | | InvoiceAccess | | 2 | scratch:wayfinder/billing/03-invoice-store.md | r2 |
| I3 | Clock: rows read the time | | Utilities | Clock | I1, I2 | 3 | scratch:wayfinder/billing/05-layers.md | r2 |
| I4 | Utilities complete: the clock is integrated | foundation → I5 | Utilities | | I3 | 4 | scratch:wayfinder/billing/05-layers.md | r2 |
| I5 | Audit log: actions are recorded | | Utilities 2 | AuditLog | I4 | 5 | scratch:wayfinder/billing/05-layers.md | r2 |
| I6 | Utilities 2 complete: the audit log is integrated | foundation → I7 | Utilities 2 | | I5 | 6 | scratch:wayfinder/billing/05-layers.md | r2 |
| I7 | Pricing: an invoice gets its price | | Engines | PricingEngine | I6 | 7 | scratch:wayfinder/billing/05-layers.md | r2 |
| I8 | Engines complete: pricing is integrated | foundation → I9, I10 | Engines | | I7 | 8 | scratch:wayfinder/billing/05-layers.md | r2 |
| I9 | Invoicing: invoices are raised and priced | | Managers | InvoiceManager | I8 | 9 | scratch:wayfinder/billing/05-layers.md | r2 |
| I10 | Reminders: overdue invoices get a reminder | | Managers | ReminderManager | I8 | 10 | scratch:wayfinder/billing/05-layers.md | r2 |
| I11 | Managers complete: invoicing and reminders are integrated | foundation → I12 | Managers | | I9, I10 | 11 | scratch:wayfinder/billing/05-layers.md | r2 |
| I12 | Portal: the portal shows invoices | | Clients | PortalClient | I11 | 12 | scratch:wayfinder/billing/05-layers.md | r2 |
| I13 | Clients complete: the portal is integrated | foundation → I14 | Clients | | I12 | 13 | scratch:wayfinder/billing/05-layers.md | r2 |
| I14 | Invoice list: customers list their invoices | vertical (B2) | Behaviours | | I13 | 14 | scratch:wayfinder/billing/05-layers.md | r2 |

## Rules and planning assumptions

- Rule: at most 2 changed services (new or modified) per increment.
- Rule: build by layers, in pulses in this order: Utilities and build infrastructure, Resources, ResourceAccess, Engines, Managers, Clients, then Behaviours.
- Proving path: invoicing, I2
- Assumption: at most 2 concurrent runners, one reviewer.
