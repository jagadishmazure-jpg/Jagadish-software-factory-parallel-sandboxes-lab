# Security notes

- Offline by design: no network calls, no keys, no real tickets or data.
- All companies, people and tickets in this lab are fictional.
- Webhook handling verifies an HMAC signature before anything else,
  de-duplicates by delivery id, and rejects forged or replayed work.
- Sandboxes reject cross-task access, path escape, secret-looking
  environment values, and network use unless explicitly allowed.
- The merge gate has no bypass path; requesting one is a rejection.
