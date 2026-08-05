# Okta Twin Known Gaps

- Public specifications are the source of truth; no live tenant has been used.
- The Admin Console reproduces information architecture and testable interactions, not vendor pixels or assets.
- Only Nexus use-case endpoints are implemented; complete IAM policy, authenticator, and IGA behavior is out of scope.
- Commands without a backed Nexus use case are disabled and labelled as presentation-only in Wave 1.
- Event Hook retry timing uses a deterministic lab delay because the public concept documentation specifies the retry count and condition, but not a stable exact delay.
