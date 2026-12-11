# Watches

Design Wear OS 6 watch faces in one XML file per face, preview that same XML on the web, then package and send validated APKs to a Pixel Watch from an Android phone.

## Author a face

```text
faces/<slug>/
  watchface.xml    Canonical WFF v4 source
  assets/          Android drawable resources referenced by the XML
  face.yaml        Name and design context
  notes.md         Design history
```

The browser and Android build read `watchface.xml` directly. Faces have no status: every face with a `watchface.xml` appears in the preview, and CI packages and publishes a face only when its APK inputs change. No per-face Gradle module or manually edited face list is needed.

```bash
python3 scripts/build-site.py
python3 -m http.server --directory _site 8000
# open http://localhost:8000
python3 scripts/build-site.py --check
./gradlew :watchface:assembleDebug -PfaceSlug=sundial
```

The preview vendors wff-web 0.2.0 from [PatrickAuld/wff_web](https://github.com/PatrickAuld/wff_web) at commit `9201d2af6749cd39230c777e7e822da5c199cbae`. It simulates the face, while the official validator and a physical watch establish platform compatibility. Some WFF features are not implemented in the browser renderer.

## Install on a watch

The [phone and watch apps](apps/) are a paired Android app. Once the paired apps are published, install Watches from Google Play on your phone and select your Pixel Watch from the device selector. The phone also has a **Set up watch companion** link. Subsequent face releases need no APK handling on either device. The phone fetches the latest validated GitHub Release catalog, downloads the exact selected face APK, checks its SHA-256, sends it over the Wear Data Layer, and waits for confirmation from Watch Face Push on the watch. Open the watch app to grant activation permission before selecting **Set as active** on the phone. The platform allows the app to claim an active face once; if you later switch to another developer's face, select this face manually in the watch picker.

For the private personal repository, open **GitHub access** on the phone. Create a fine-grained personal access token owned by the repository owner, select only `PatrickAuld/watches`, grant **Contents: Read-only**, and choose an expiration date. Paste it into the phone app and tap **Save and refresh**. If GitHub requires organization approval, approve the token there first. Do not put a token in Gradle properties, source code, CI artifacts, or an APK.

The phone encrypts the token using an Android Keystore key and stores only ciphertext in storage excluded from backup. Automatic updates use the same saved credential. Replace an expired token in **GitHub access**; **Remove saved token** restores unauthenticated access. Removing it does not revoke it on GitHub: revoke it in GitHub settings if needed. After reinstalling or moving to another phone, enter a new token.

Catalogs and APKs use the [GitHub release asset API](https://docs.github.com/en/rest/releases/assets#get-a-release-asset) with `Accept: application/octet-stream`; private `browser_download_url` links are not used. Authorization is sent only to this repository's release endpoints on `api.github.com`, and is omitted when GitHub redirects an asset to its download storage. Downloads still undergo the catalog's SHA-256 verification before watch transfer.

The phone's **Automatic updates** switch defaults on and checks the installed face twice daily and sends a newer validated build when the watch is connected and charging. It updates the current face only; selecting another design is always a deliberate action.

Wear OS 6 (API 36) is required for WFF v4 and Watch Face Push. The build uses a single Push slot, replacing the app's previous face when another is selected.

## Publishing

CI builds the paired apps and validates every face with canonical XML. An immutable GitHub Release is published when these four repository secrets are configured:

- `WATCHES_KEYSTORE_B64`: base64 encoded stable Android keystore
- `WATCHES_KEYSTORE_PASSWORD`
- `WATCHES_KEY_ALIAS`
- `WATCHES_KEY_PASSWORD`

Use a key you retain for watch faces; changing it breaks updates of existing face installs. CI also uses it for the personal debug phone and watch APKs; without it, CI still builds and validates but does not publish. Play-distributed companion apps use the separate Play app-signing key. The [artifact contract](docs/artifact-metadata-contract.md) describes `catalog.json`. See [workflow details](docs/workflow.md).

### Publish the paired apps on Google Play

The `Publish paired apps to Google Play` workflow uploads signed phone and Wear OS bundles to their respective tracks in one edit through the Google Play Developer API. Changes to the companion apps, their build configuration, or their publisher on `main` automatically submit both bundles to internal testing. Enroll your Google account as an internal tester for both form factors and turn on Play auto-update on both devices. Face-only changes continue through GitHub Releases. Pushing a tag such as `phone-v0.1.0` submits a production release. `workflow_dispatch` can upload to `internal`, `alpha`, `beta`, or `production`. Production tags use a 100% rollout unless the `PLAY_PRODUCTION_ROLLOUT` repository variable is set to `10`, `25`, `50`, or `100`.

Complete these Play Console steps once before running the workflow:

1. Create the Play app with package name `com.patrickauld.watches.companion`, complete identity verification and the store listing, and upload the initial app bundle from Play Console. The Publishing API requires an existing app with an uploaded artifact and cannot submit required legal consents. Because this package has already been distributed outside Play, check Android developer verification in Play Console. If it asks you to prove ownership, select the eligible certificate for the stable `WATCHES_KEYSTORE` signer, copy its snippet, and use the `Prepare Android package ownership proof` workflow to build a signed APK for upload.
2. Add Wear OS as a form factor in Play Console, configure its listing and enable the intended track on both form factors (including a closed track named `alpha` if used). Enroll in Play App Signing. The Play-installed phone and watch builds share a package name and must have the same app signature for Wear Data Layer communication. Google may manage that app-signing key; it can differ from the watch-face signing key. Personal debug APKs signed with `WATCHES_KEYSTORE` cannot update Play-signed installations with a different certificate; uninstall the old app before switching.
3. Complete the Play policy forms, including the privacy policy at `https://patrickauld.github.io/watches/privacy.html`, Data safety, content rating, target audience, and ads declarations. The phone app links to the published policy from its face list.
4. If the developer account is a personal account created after November 13, 2023, run a closed test with at least 12 testers opted in for 14 continuous days and apply for production access.

Configure Google Play API access with a Google Cloud project, the Google Play Developer API, and a service account granted app-release permissions in Play Console. Set up GitHub Workload Identity Federation restricted to this repository and the release workflow. Add these repository variables:

- `PLAY_WIF_PROVIDER`: full Workload Identity Provider resource name
- `PLAY_SERVICE_ACCOUNT`: service-account email
- `PLAY_PRODUCTION_ROLLOUT`: optional default rollout percentage for production tags

Generate a separate upload keystore, register its certificate as the app's upload key in Play Console (App integrity), and add these repository secrets:

- `PLAY_UPLOAD_KEYSTORE_B64`: base64-encoded Play upload keystore
- `PLAY_UPLOAD_KEYSTORE_PASSWORD`
- `PLAY_UPLOAD_KEY_ALIAS`
- `PLAY_UPLOAD_KEY_PASSWORD`

The secret `PLAY_UPLOAD_KEYSTORE_B64` is the base64 encoding of the keystore file. Keep the keystore and passwords backed up securely. The upload key signs the `.aab`; Google Play signs delivered APKs with the app-signing key. Keep the upload key separate from `WATCHES_KEYSTORE`. The workflow generates a monotonic `versionCode` from the GitHub Actions run number and attempt. It publishes release notes from the workflow input or the version name by default.
