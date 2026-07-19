# ADR-0006: Events — transactional outbox in PostgreSQL, Redis Streams transport

Status: accepted · Date: 2026-07-19

## Context
Modules must communicate through versioned events, not shared tables. Kafka is
overkill for the initial scale and hostile to low-connectivity deployments.

## Decision
- Producers write domain state + event envelope to `core.event_outbox` in the same
  transaction.
- A worker-side dispatcher publishes pending outbox rows to the transport and marks
  them dispatched (at-least-once).
- Transport is Redis Streams behind an `EventTransport` interface; consumers track
  processed `event_id`s in per-consumer inbox tables (idempotency).
- Envelope and payloads are versioned (`schema_version`) in `packages/event-contracts`.

## Consequences
No lost events on crash between commit and publish; consumers tolerate redelivery;
the transport can become Kafka/NATS later by implementing one interface. Costs: an
outbox sweeper to operate and eventual (not immediate) delivery.
