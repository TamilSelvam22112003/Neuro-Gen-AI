#!/usr/bin/env python3
"""Patch the Flutter-generated Android Gradle project for API 36 and secret-based signing.

The Android platform directory is generated in CI. This script intentionally does not
write keystores or passwords into source control; CI creates android/key.properties
from GitHub Actions secrets on the ephemeral runner.
"""
from pathlib import Path
import re
import sys

app = Path("android/app")
groovy = app / "build.gradle"
kotlin = app / "build.gradle.kts"
gradle = groovy if groovy.exists() else kotlin if kotlin.exists() else None
if gradle is None:
    raise SystemExit("Could not find generated android/app/build.gradle(.kts).")

text = gradle.read_text()
is_kotlin = gradle.suffix == ".kts"

if is_kotlin:
    if "import java.util.Properties" not in text:
        text = "import java.util.Properties\nimport java.io.FileInputStream\n\n" + text
    if "val keystorePropertiesFile" not in text:
        text = text.replace(
            "android {",
            'val keystoreProperties = Properties()\n'
            'val keystorePropertiesFile = rootProject.file("key.properties")\n'
            'if (keystorePropertiesFile.exists()) {\n'
            '    keystoreProperties.load(FileInputStream(keystorePropertiesFile))\n'
            '}\n\nandroid {',
            1,
        )
    text = re.sub(r"compileSdk\s*=\s*flutter\.compileSdkVersion", "compileSdk = 36", text)
    text = re.sub(r"targetSdk\s*=\s*flutter\.targetSdkVersion", "targetSdk = 36", text)
    if "create(\"release\")" not in text:
        text = text.replace(
            "signingConfigs {",
            'signingConfigs {\n'
            '        if (keystorePropertiesFile.exists()) {\n'
            '            create("release") {\n'
            '                keyAlias = keystoreProperties["keyAlias"] as String\n'
            '                keyPassword = keystoreProperties["keyPassword"] as String\n'
            '                storeFile = file(keystoreProperties["storeFile"] as String)\n'
            '                storePassword = keystoreProperties["storePassword"] as String\n'
            '            }\n'
            '        }',
            1,
        )
    # Flutter templates normally have a release build type. Bind it to the upload key only
    # when the ephemeral key.properties file exists.
    release_match = re.search(r"(release\s*\{)", text)
    if not release_match:
        raise SystemExit("Could not locate release build type in Kotlin Gradle file.")
    pos = release_match.end()
    if "signingConfigs.getByName(\"release\")" not in text:
        text = text[:pos] + '\n            if (keystorePropertiesFile.exists()) { signingConfig = signingConfigs.getByName("release") }' + text[pos:]
    text = re.sub(r"signingConfig\s*=\s*signingConfigs\.getByName\(\"debug\"\)", "", text)
else:
    if "def keystorePropertiesFile" not in text:
        text = text.replace(
            "android {",
            "def keystoreProperties = new Properties()\n"
            "def keystorePropertiesFile = rootProject.file('key.properties')\n"
            "if (keystorePropertiesFile.exists()) { keystoreProperties.load(new FileInputStream(keystorePropertiesFile)) }\n\n"
            "android {",
            1,
        )
    text = re.sub(r"compileSdk\s+flutter\.compileSdkVersion", "compileSdk 36", text)
    text = re.sub(r"targetSdk\s+flutter\.targetSdkVersion", "targetSdk 36", text)
    if "signingConfigs {" not in text:
        text = text.replace(
            "buildTypes {",
            "if (keystorePropertiesFile.exists()) {\n"
            "        signingConfigs {\n"
            "            release {\n"
            "                keyAlias keystoreProperties['keyAlias']\n"
            "                keyPassword keystoreProperties['keyPassword']\n"
            "                storeFile file(keystoreProperties['storeFile'])\n"
            "                storePassword keystoreProperties['storePassword']\n"
            "            }\n"
            "        }\n"
            "    }\n\n    buildTypes {",
            1,
        )
    release_match = re.search(r"(release\s*\{)", text)
    if not release_match:
        raise SystemExit("Could not locate release build type in Groovy Gradle file.")
    pos = release_match.end()
    if "signingConfig signingConfigs.release" not in text:
        text = text[:pos] + "\n            if (keystorePropertiesFile.exists()) { signingConfig signingConfigs.release }" + text[pos:]
    text = re.sub(r"signingConfig\s+signingConfigs\.debug", "", text)

if "compileSdk = 36" not in text and not re.search(r"compileSdk\s+36", text):
    raise SystemExit("Failed to set compileSdk 36; template changed.")
if "targetSdk = 36" not in text and not re.search(r"targetSdk\s+36", text):
    raise SystemExit("Failed to set targetSdk 36; template changed.")
gradle.write_text(text)
print(f"Configured {gradle} for compileSdk/targetSdk 36 and optional key.properties signing.")
