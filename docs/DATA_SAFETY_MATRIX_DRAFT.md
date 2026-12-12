# Google Play Data safety — evidence-based draft

This is a working inventory from the current repository, not a completed Play Console declaration. Re-check the release build, hosting configuration, SDKs and actual network traffic before submitting.

| Data category | Current code behavior | Purpose | Outstanding verification |
|---|---|---|---|
| Email address | Collected at registration/sign-in; stored in backend database | Account management | Verify hosting/database retention and deletion |
| Name / other personal info | Display name collected and stored | Account display | Confirm whether optional and how retained |
| Authentication information | Password-derived PBKDF2 hash and salt stored; plaintext password is not intentionally stored | Authentication | Penetration test, password reset, breach controls |
| Health information / user-generated content | User-selected support area, self-rating and free-text journal note stored | Personal journal and descriptive summaries | These entries may contain health information; prohibit identifiers and document purpose/retention |
| User-generated content sent to AI | Chat prompt is transmitted to backend and, when configured, OpenAI API | Educational response | Confirm OpenAI terms, data processing/retention settings and disclosure |
| Camera / photos / videos | Camera permission and optional live preview; current code does not save or upload frames/video | Live preview only | Verify with network inspection and release-device testing; no audio permission is requested |
| Device identifiers / location / contacts | No corresponding feature or API use found in current app code | None identified | Recheck resolved dependencies and release manifest |

## Data-sharing and security notes

- Backend hosting provider is not selected or deployed yet; its exact role and region must be added.
- OpenAI receives chat prompt text when the assistant is enabled. Do not claim that prompts are never shared with third parties.
- Production release builds must use the HTTPS API URL. Debug-only cleartext is isolated to the debug manifest.
- The API offers in-app account deletion for account and journal rows in the live application database. Backup, log and third-party processor retention are separate and currently not fully defined.
- No analytics or advertising SDK was found in the current declared Flutter dependencies. Re-check the final dependency graph before making that declaration.

## Before completing Play Console

1. Capture release network traffic and verify all SDK/endpoint behavior.
2. Identify the backend hosting provider, region, processors and backup retention.
3. Confirm OpenAI contractual terms and retention configuration.
4. Decide whether journal notes are treated as health data and accurately declare them.
5. Publish the final privacy policy and external account-deletion request URL.
6. Complete Play Console Data safety and Health apps declarations using the actual production release.
