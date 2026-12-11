# Validated release contract

Each signed GitHub Release contains `catalog.json`, `phone-debug.apk`, `watch-debug.apk`, and one APK per changed face. A companion-only release has an empty `faces` array. The phone app finds face APKs by the exact filename in the release catalog and keeps older builds from earlier releases.

For each face with canonical XML, the workflow compares the current checkout with the catalog's `commitSha` from the newest numbered release containing that face's APK. It packages faces with changes to their XML, assets, strings, preview image, or shared APK build inputs. `face.yaml` and `notes.md` only feed the site, so editing them never releases a face. A face gets its first release when no published APK exists for it. Companion inputs are compared with the last release containing both companion APKs. If neither the faces nor the companions need a build, CI skips publishing a GitHub Release. The GitHub Actions run number supplies the tag, APK filename, and `versionCode`.

```json
{
  "schemaVersion": 1,
  "commitSha": "full Git SHA",
  "timestamp": "ISO 8601 UTC",
  "faces": [{
    "slug": "sundial",
    "name": "Sundial",
    "apk": "sundial-42.apk",
    "packageName": "com.patrickauld.watches.companion.watchfacepush.sundial",
    "sha256": "hex digest of the exact APK bytes",
    "validationToken": "token returned by Google's official validator",
    "versionCode": 42,
    "versionName": "0.1.42"
  }]
}
```

The validator runs on the finished signed APK. Publishing fails if validation fails or produces no token. The phone verifies the digest after download and the watch verifies it again after transfer. The watch reports the installed package and version; only that acknowledgement counts as success.

Old releases without `catalog.json` are ignored. A future schema version must preserve existing fields or teach the phone app how to read the new contract.
