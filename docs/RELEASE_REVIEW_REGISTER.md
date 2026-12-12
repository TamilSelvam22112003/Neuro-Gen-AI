# Pre-release review register

Status is intentionally marked NOT COMPLETED until evidence is recorded. A code review is not a clinical validation or regulatory approval.

## Security / privacy

- [ ] Replace prototype SQLite deployment with a managed persistent database and encrypted backups.
- [ ] Implement verified email, password reset, session revocation and user-facing account/data deletion.
- [ ] Implement server-side rate limits, abuse controls and account enumeration protection.
- [ ] Remove wildcard CORS and configure only required origins.
- [ ] Verify HTTPS-only production traffic; debug cleartext must remain debug-only.
- [ ] Verify OpenAI data processing terms, retention settings and disclosure.
- [ ] Complete threat model, dependency scan, container scan, API security test and independent penetration test.
- [ ] Verify backup restore and deletion across backups/processors.
- [ ] Publish final privacy policy and complete Play Data safety declarations from observed network/data flows.

## Accessibility

- [ ] Test TalkBack semantics, focus order, labels and touch target sizes.
- [ ] Test text scaling up to 200%, contrast, keyboard/switch access and reduced motion.
- [ ] Test landscape, small screens, error states and offline/slow network behavior.
- [ ] Add automated accessibility checks and record manual device results.

## Clinical safety

- [ ] Obtain review by appropriately qualified clinicians with relevant expertise.
- [ ] Verify all educational content and AI safety instructions, including emergency escalation.
- [ ] Confirm no diagnostic, screening, predictive, treatment or clinical-improvement claims.
- [ ] Verify camera flow never records, uploads, tracks eyes/faces or infers a condition.
- [ ] Define intended users, excluded users, foreseeable misuse, complaint handling and incident response.
- [ ] Obtain applicable India legal/regulatory review before any clinical or patient-facing claims, including the DPDP Act 2023 and DPDP Rules 2025, child-data/consent requirements and phased commencement.
- [ ] Do not describe the app as clinically validated or approved unless formal evidence and approvals exist.

## Play Console

- [ ] Confirm permanent application ID and app title.
- [ ] Complete App access instructions, Data safety, Health apps declaration and content rating.
- [ ] Complete target audience and Families-policy assessment.
- [ ] Add public privacy policy and support contact.
- [ ] Upload signed AAB to internal testing; test on physical devices.
- [ ] Run closed test with required opted-in testers and collect feedback.
- [ ] Apply for production access when eligible; submit production release for Google review.
