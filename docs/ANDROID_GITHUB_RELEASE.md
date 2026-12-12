# Distribute the Android app through GitHub Releases

This project does not require a Google Play developer account. A signed APK can be published as a GitHub Release and downloaded by Android users.

## One-time owner setup: Android APK signing key

The Play Store is not involved, but Android still requires a signature. Create one long-lived upload/release key on a trusted computer. Keep the keystore and passwords private and backed up offline. **Do not regenerate this key for later releases:** Android will reject an update if it is signed with a different key.

Run the following in a terminal with JDK 17 or later. Replace the alias and distinguished name if desired. Enter strong passwords when prompted; do not put passwords in shell history.

```bash
keytool -genkeypair -v \
  -keystore neuro-gen-ai-release.jks \
  -alias neurogenai-release \
  -keyalg RSA -keysize 3072 -validity 10000
```

Encode the keystore as Base64.

Linux:
```bash
base64 -w 0 neuro-gen-ai-release.jks > neuro-gen-ai-release.jks.base64
```

macOS:
```bash
base64 neuro-gen-ai-release.jks | tr -d '\\n' > neuro-gen-ai-release.jks.base64
```

In GitHub, open **Settings → Secrets and variables → Actions → New repository secret** and create:

| Secret | Value |
|---|---|
| `ANDROID_UPLOAD_KEYSTORE_BASE64` | Entire contents of the Base64 file |
| `ANDROID_UPLOAD_STORE_PASSWORD` | Keystore password |
| `ANDROID_UPLOAD_KEY_ALIAS` | `neurogenai-release` (or the alias you chose) |
| `ANDROID_UPLOAD_KEY_PASSWORD` | Key password |

Delete the temporary Base64 file securely after adding the secret. Never commit either file, paste the keystore/passwords into issues or chat, or add them to a workflow log.

## Configure the production API endpoint

In **Settings → Secrets and variables → Actions → Variables**, add:

- Name: `PRODUCTION_API_URL`
- Value: the deployed API base URL, for example `https://api.example.org` (no trailing slash required).

The release workflow intentionally stops if this is missing or is not HTTPS. Do not use the emulator URL `http://10.0.2.2:8000` in a public APK.

## Publish a release

After the backend is deployed and tested, create and push a semantic-version tag from a reviewed commit:

```bash
git checkout main
git pull
git tag v0.1.0
git push origin v0.1.0
```

The `Android GitHub APK release` workflow builds a signed release APK, verifies its signature, calculates a SHA-256 checksum and publishes both files under the repository's **Releases** page. It also retains a build artifact in Actions.

Do not publish a tag until the API endpoint, privacy notice, support contact and release review are complete. Revoke/rotate credentials if they are ever exposed. The signing key is not a Play App Signing key; it is the long-term key used to sign APK updates distributed by this repository.
