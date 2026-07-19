# ADR-0004: Vite SPA over Next.js

Status: accepted · Date: 2026-07-19

## Context
The shell is an authenticated, map-heavy operations app. Offline/PWA support for
rural connectivity matters far more than SEO or server-side rendering. Deployment
must stay simple (static files behind any web server) and vendor-neutral.

## Decision
Vite + React + TypeScript SPA with react-router, TanStack Query, MapLibre GL, and
PWA foundations (service worker + IndexedDB in Phase 7). No SSR.

## Consequences
Static, CDN-or-edge-servable frontend; no Node server in production; simpler offline
story. We give up SSR/streaming — acceptable for an internal-style tool. Module
frontend contributions register at compile time (ADR-0008); the interface is shaped
so module federation could be added later without rewriting the shell.
