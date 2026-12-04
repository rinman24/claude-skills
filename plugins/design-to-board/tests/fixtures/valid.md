---
format: wayfinder-design/2
map: billing
status: cleared
revision: 2
changed: [Increments]
---

# Billing

## Destination

Invoices go out on delivery, and customers can see them.

- B1: A delivered order produces an invoice
- B2: A customer can list their invoices

## Decisions

- An invoice is raised on delivery, not on order (scratch:wayfinder/billing/03-invoice-trigger.md)
- Customers read invoices through the portal (scratch:wayfinder/billing/04-portal.md)

## Services

| Service | Layer | Encapsulates | Introduced in | Calls |
|---------|-------|--------------|---------------|-------|
| InvoiceManager | Manager | how an invoice is raised | I1 | InvoiceAccess, OrderAccess, Clock |
| InvoiceAccess | ResourceAccess | where invoices are stored | I1 | none |
| OrderAccess | ResourceAccess | | | none |
| PortalClient | Client | | | InvoiceManager |
| Clock | Utility | | | |

## Contracts

| Service | Contract | Operation | Input | Output | Type pair |
|---------|----------|-----------|-------|--------|-----------|
| InvoiceManager | Invoicing | raise_invoice | DeliveryCommand | InvoiceResult | Command→Result |
| InvoiceManager | Invoicing | list_invoices | InvoiceQuery | InvoiceListResult | Query→Result |
| InvoiceAccess | InvoiceStore | store_invoice | InvoiceSpec | | Spec |
| InvoiceAccess | InvoiceStore | find_invoices | InvoiceSpec | InvoiceRows | Spec→Rows |

## Increments

| ID | Increment | Kind | Pulse | Touches | Depends on | Order | Decided by | Published |
|----|-----------|------|-------|---------|------------|-------|------------|-----------|
| I1 | Invoice store: invoices can be saved and read | foundation → I2, I3 | | InvoiceManager, InvoiceAccess | | 1 | scratch:wayfinder/billing/03-invoice-trigger.md | r1 |
| I2 | Raise on order: an order raises an invoice | vertical (B1) | | InvoiceManager, OrderAccess | I1 | 2 | scratch:wayfinder/billing/03-invoice-trigger.md | r1, withdrawn r2 |
| I3 | Invoice list: customers list their invoices | vertical (B2) | | InvoiceAccess, PortalClient | I1 | 3 | scratch:wayfinder/billing/04-portal.md | r1 |
| I4 | Raise on delivery: a delivery raises an invoice | vertical (B1) | | InvoiceManager, OrderAccess | I1 | 2 | scratch:wayfinder/billing/03-invoice-trigger.md | r2 |

## Rules and planning assumptions

- Rule: at most 2 changed services (new or modified) per increment.
- Rule: an Engine may call ResourceAccess. The Manager owns the unit of work; an Engine reads and writes through ResourceAccess inside it and never opens or commits one.
- Rule: build by layers, in pulses in this order: Utilities and build infrastructure, Resources, ResourceAccess, Engines, Managers, Clients, then Behaviours. Utilities and Managers may take more than one pulse, numbered (`Managers 2`), when a service calls a same-layer service new in this map. Within a pulse, one service per increment and no `Depends on` between increments. Each layer pulse closes with its pulse milestone, and every increment in the next pulse depends only on that pulse milestone. Behaviours holds one `vertical (B<n>)` row per behaviour the proving path doesn't carry.
- Proving path: invoicing, I1–I4
- Assumption: at most 2 concurrent runners, one reviewer.
