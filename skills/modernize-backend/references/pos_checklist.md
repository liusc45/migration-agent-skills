# Point-of-Sale (POS) Addendum

Use this section only when the system is a point of sale or a similarly
strict transactional storefront (multiple terminals, payments, inventory,
receipts, tax). It does **not** override Challenge: if the bottleneck is a
missing index or a cache, start there.

POS domain risk is usually the highest in the project. Prefer
`hybrid_strangler`: keep the current app on sales, payments, and inventory
until parity is proven. Use exact decimals (`rust_decimal` or the
equivalent — **never** IEEE `f64` as the source of truth for money).

## Offline first

- [ ] Each terminal can complete a sale when the network is down, queueing
      locally (often SQLite) and syncing on reconnect.
- [ ] Every sale has a terminal-generated UUID (or equivalent durable id).
- [ ] Conflict rules are written down *before* implementation (for example,
      two terminals selling the last unit of a SKU).

## Idempotency (never double-charge)

- [ ] Every payment and sale carries an idempotency key.
- [ ] The processor response is stored; retries return the same outcome.
- [ ] Chaos-test this by dropping the network mid-charge and retrying.

## Inventory concurrency

- [ ] Multiple terminals can hit the same SKU safely: `SELECT … FOR UPDATE`
      or optimistic locking with a `version` column.
- [ ] Stock decrements are atomic (`UPDATE … SET stock = stock - n WHERE
      stock >= n`) and the `0` rows case is handled.
- [ ] Stock is locked inside the sale transaction so concurrent sales
      cannot oversell: `SELECT … FOR UPDATE` on Postgres/MySQL, or
      `BEGIN IMMEDIATE` on SQLite.
- [ ] Load-test N terminals selling the same SKU at once.

## Hardware

- [ ] Barcode scanners (HID keyboard wedge or serial), cash drawer (usually
      a pulse through the receipt printer), and ESC/POS receipt printers
      over USB or serial.
- [ ] A local agent (often a small Axum or equivalent service) runs on the
      terminal. Rust crates such as `serialport` and `escpos` may help;
      **prove them on the real hardware**, not only in CI.
- [ ] The agent is in scope even if the cloud API stays on the old stack.

## Tax, receipts, and jurisdiction

- [ ] Rules vary by country and state. In Mexico this includes IVA, IEPS,
      CFDI 4.0, and invoicing through a PAC.
- [ ] The server recomputes every sale total, discount and tax from product
      prices and quantities; never trust totals or tax amounts sent by the
      client/terminal.
- [ ] Rounding must match the current system ticket-for-ticket.
- [ ] Property-test tax and discount calculations (`proptest`) with fixtures
      from production tickets.

## End-of-day close and reconciliation

- [ ] X and Z reports, cash / card / transfer totals, and processor
      settlement must match the current system to the cent.
- [ ] A mismatch on a close report is a rollback condition.

## Day-0 install, access and time zones

- [ ] A fresh install with an empty database can create and log in the first
      administrator (working Day-0 bootstrap).
- [ ] Every write (sales, voids, price/stock edits, suppliers, users) checks the
      cashier/admin role in the backend, not only by hiding buttons.
- [ ] Demoting or deactivating a user ends that user's open sessions.
- [ ] Login attempts are rate-limited.
- [ ] Daily/close reports use the store's business time zone; legacy local
      timestamps are converted to UTC once.

## Multi-terminal sessions

- [ ] Cashier login is per terminal; shifts and mid-shift cashier changes
      must not require closing the till unless the current product does.
- [ ] Idle lock and an audit log of who did what, on which terminal.

## Parity and rollback extras

- [ ] A/B compare tickets, tax lines, discounts, and close reports — not
      only HTTP JSON.
- [ ] Shadow traffic is useful for reads; for payments, use a sandbox and
      rehearsed fixtures, never live double-charges.
- [ ] Roll back on error-rate rise, close-report drift, or a single
      confirmed double-charge.
