"""Shared HighLevel (GHL) helpers for the GHL apps: webhook verification and replay protection, owner-bound token sealing,
OAuth token calls, a small HTTP server base, static legal pages and the scheduler tick core.

Repository and client level only: routes, controllers, services, stores and texts stay in each app.
Stdlib plus `cryptography` (imported lazily, so importing this package never needs it)."""
