# Neuro-Gen AI — Privacy Policy (DRAFT; NOT READY TO PUBLISH)

**Effective date:** [DATE]  
**Data controller / publisher:** [LEGAL NAME]  
**Contact:** [PRIVACY CONTACT EMAIL]  
**Public website:** [WEBSITE / PRIVACY URL]

This draft describes the current prototype architecture and contains placeholders. It must be reviewed and completed by the app owner and qualified privacy counsel before publication. Do not submit it to Google Play or represent it as final while placeholders or unverified practices remain.

## Scope and intended use

Neuro-Gen AI is a caregiver-support prototype offering educational information and a personal check-in journal. It is not a medical device, does not diagnose neurological or developmental conditions, and does not provide treatment instructions. It is not intended for emergency use. Do not enter identifiable child or patient health information.

## Information the prototype may process

- Account information: email address and display name.
- Authentication data: password-derived hash and salt; plaintext passwords are not intended to be stored.
- Journal information: user-selected support area, a 1–5 self-rating, free-text note and timestamp.
- Assistant prompts: text a user submits to the educational AI assistant.
- Camera access: only when the user explicitly starts the optional live preview. The current app code does not record or upload camera video or images. This must be verified on each release.

## How information is used

Account information is used for registration and sign-in. Journal entries are used to display the user's own history and descriptive summaries. Assistant prompts are sent to the configured AI provider to generate educational responses when that integration is enabled. The assistant must not diagnose, prescribe or recommend an individualized treatment plan.

## Service providers and sharing

When AI is enabled, prompt text is transmitted to OpenAI's API. The app owner must review the provider's current contractual terms, data processing terms, retention settings and permitted use before launch. The final policy must name all processors, hosting providers, analytics/crash-reporting SDKs and other recipients actually used. No analytics or advertising sharing should be claimed unless implemented and disclosed.

## Retention and deletion

The app now provides an in-app account deletion action that deletes the account and its journal rows from the application database. This does not by itself establish deletion from hosting backups, logs or third-party processors. Before launch, the owner must define and publish verified retention periods and deletion procedures for backups and processor-held data, and test the complete workflow.

## Security

The prototype is not production-hardened. A production service must use HTTPS, managed secrets, encrypted storage, least-privilege access, monitored backups, rate limiting, vulnerability management and incident response. The final policy must describe only controls that are actually deployed.

## Children and guardian consent

A checkbox in the prototype is not identity or guardian verification. The app must not be marketed to children or collect children's personal or health data until the owner has completed applicable child-safety, guardian-consent, legal and Google Play Families-policy reviews.

## User rights and contact

[INSERT VERIFIED PROCESS FOR ACCESS, CORRECTION, DELETION, WITHDRAWAL OF CONSENT AND GRIEVANCES, INCLUDING RESPONSE TIMES AND THE RESPONSIBLE CONTACT.]

## Changes

[DESCRIBE HOW POLICY CHANGES WILL BE NOTIFIED AND HOW THE EFFECTIVE DATE WILL BE UPDATED.]
