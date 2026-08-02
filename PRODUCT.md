# Product

## Register

product

## Users

Infrastructure and IT operations engineers use this local lab to validate AI-agent administration workflows before any production SaaS access is considered. They need to recognize familiar vendor navigation, locate operational objects quickly, execute synthetic scenarios, and distinguish simulated state from a live tenant at every step.

## Product Purpose

Nexus Admin Twin Lab provides a safe, localhost-only simulation plane for Okta, Freshservice, Microsoft 365, Entra, Intune, Purview, and Cato administration. Success means an operator can exercise representative vendor workflows through recognizable UI and public-spec-compatible APIs, collect evidence, and test failure behavior without production credentials, tenant data, or vendor calls.

## Brand Personality

Credible, familiar, operational. The interface should feel calm under incident-response conditions, precise enough for administrators, and clearly synthetic without looking like a generic demo dashboard.

## Anti-references

- One generic admin shell recolored seven times
- Marketing-style SaaS dashboards with decorative gradients, oversized metrics, or excessive cards
- Pixel-perfect impersonation that could be mistaken for a real tenant
- Invented navigation or controls that conflict with the vendor's established administration patterns
- Low-density layouts that hide operational data behind presentation

## Design Principles

1. Preserve vendor muscle memory: navigation hierarchy, page framing, tables, filters, and action placement should reflect each vendor family.
2. Keep the safety boundary undeniable: Public-Spec, Synthetic, and LIVE TENANT: NO remain visible without dominating the workflow.
3. Optimize for operational scanning: dense but legible data, clear status vocabulary, and predictable controls take priority over decoration.
4. Match behavior as well as appearance: filters, selection, refresh, details, and empty/error states should respond like administration tools.
5. Share accessibility and engineering primitives while allowing each vendor surface to have its own shell and visual grammar.

## Accessibility & Inclusion

Target WCAG 2.2 AA. All workflows must remain keyboard-operable, focus-visible, readable at 200% zoom, and usable without color as the sole status signal. Respect reduced-motion preferences and maintain at least 4.5:1 contrast for normal text.
