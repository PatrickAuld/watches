# Watch face workflow

1. Create `faces/<slug>/watchface.xml` and `face.yaml`; add PNG/WebP/JPEG assets to `assets/` as needed. Android resource names use lowercase letters, digits, and underscores.
2. Run `python3 scripts/build-site.py` and serve `_site/`. The generated face catalog, web XML, and assets come from those canonical files.
3. Iterate with fixed times and ambient mode in the web preview. The browser is an approximation; confirm platform rendering on a real watch.
4. Push to `main`. For each face whose APK inputs (XML, assets, strings, picker preview, or the shared build) changed since its last release, CI builds the single `:watchface` module with `-PfaceSlug=<slug>`, runs Google's Watch Face Push validator, and publishes the resulting APK and validation token with its checksum.
5. Install the signed phone and watch companion APKs. On the phone, choose a face build and wait for the watch's install acknowledgement. For first activation, grant the permission in the watch companion app; later replacements of the active Push slot are immediate.

The build stages XML/assets in `watchface/build/generated/wff/res`. It never writes an Android copy into a face's source directory. Faces have no status: a face with `watchface.xml` is both previewed and released. A face directory with only `face.yaml` gets a site page and no release.

The legacy plans in `docs/archive/` and `docs/plans/` record earlier design choices; this file and the README describe the current workflow.
