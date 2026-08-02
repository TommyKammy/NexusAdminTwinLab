# Vendor UI Fidelity Baseline

Date: 2026-08-02

This document records the public visual references and the implementation rules used by the Nexus Admin Twin Lab vendor administration surfaces. The goal is recognizable administration behavior and information architecture, not trademark or pixel-perfect impersonation.

## Reassessment of the first redesign

The first redesign separated the products primarily through color, branding text, and sidebar themes. That was insufficient. The page skeleton remained almost identical across every surface: a wide product sidebar, a four-metric strip, a generic title area, and a generic table. This made each page recognizable as Nexus Admin Twin Lab before it was recognizable as the target vendor.

## Fidelity targets

| Surface | Public reference | Distinctive structure to reproduce | First-redesign gap |
|---|---|---|---|
| Okta | [Administrator Dashboard](https://help.okta.com/oie/en-us/content/topics/dashboard/dashboard.htm), [Manage users](https://help.okta.com/en-us/content/topics/users-groups-profiles/usgp-people.htm) | White global header; Okta wordmark area; centered global search; white expandable navigation; page-local actions; search and status filters above the People table | Dark blue sidebar, persistent metric strip, and oversized lab banner did not resemble the current People page |
| Freshservice | [View and manage tickets list](https://msp.support.freshservice.com/support/solutions/articles/50000011282-view-and-manage-tickets-list), [Understanding ticket views](https://support.freshservice.com/support/solutions/articles/50000000126-understanding-ticket-views) | Narrow dark icon rail; white utility header; list-view selector; sort/export/filter controls; dense ticket table; right-side filter panel | Wide labeled navigation and dashboard cards displaced the ticket workspace |
| Microsoft 365 | [Admin center overview](https://learn.microsoft.com/en-us/microsoft-365/admin/admin-overview/admin-center-overview?view=o365-worldwide) | Black suite bar; light navigation; page command bar; task cards on Home; action-heavy Active users list | Shared cards appeared on every page and list actions were missing |
| Microsoft Entra | [Entra admin center](https://learn.microsoft.com/en-us/entra/fundamentals/entra-admin-center) | Product-oriented left navigation; black suite bar and global search; tenant summary and shortcuts on Home; blade-like list pages and command bars | Looked like a recolored Microsoft 365 list instead of an Entra blade |
| Microsoft Intune | [Admin center walkthrough](https://learn.microsoft.com/en-us/intune/fundamentals/tutorial-admin-center-walkthrough) | Light navigation, page-local command bar, device/compliance visual summaries, slide-out-pane vocabulary | Device rows lacked filters, commands, and compliance summary treatment |
| Microsoft Purview | [Audit solution overview](https://learn.microsoft.com/en-us/purview/audit-solutions-overview) | Solution-oriented navigation; teal accent; command bar; search-job workspace with state and scope fields | Generic split panel did not look like a Purview solution page |
| Cato | [Overview Dashboard](https://support.catonetworks.com/hc/en-us/articles/28315079624221-Using-the-Overview-Dashboard), [Upgraded CMA experience](https://support.catonetworks.com/hc/en-us/articles/36200305479837-Using-the-Upgraded-CMA-Admin-Experience-May-2026) | White analytics canvas; green accent; use-case selector; left navigation; time filter; widget sections; dense charts, topology, and drill-down tables | Dark navy/orange shell and generic metric/table page conflicted with the current CMA visual language |

## Shared safety boundary

The lab must remain unmistakably synthetic without inserting a large, vendor-inaccurate banner into the primary workflow. Each surface therefore uses a compact persistent `Synthetic lab` indicator in the utility area and a narrow public-spec notice below the page commands. `LIVE TENANT: NO` remains available in the navigation footer.

## Acceptance rules

- Each surface must remain usable at 1440px and mobile widths.
- All current route, DOM ID, navigation-name, API, and interaction contracts remain compatible with browser tests.
- A user should identify the target vendor family from the shell and page structure even when accent colors and product names are ignored.
- Pages that represent lists must include the vendor-appropriate local command and filtering affordances.
- Dashboard-like pages must use vendor-appropriate widgets or topology, not the shared four-card strip.
