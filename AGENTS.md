# Watches development

Work directly on `main` by default; Patrick explicitly prefers this repository workflow. WFF v4 XML under `faces/<slug>/watchface.xml` is the sole face definition. Each face has `face.yaml` and optional `assets/`; do not create a separate browser implementation or copy XML into tracked Android resources.

For a new face, create its canonical XML, metadata, and notes. The preview and release scripts discover it automatically. The site has a gallery at the root and one linkable page per face at `faces/<slug>/` (templates in `preview/templates/`); every `faces/<slug>/face.yaml` gets a page, even before it has XML. The gallery lists faces newest first by the git commit that first added `face.yaml` (so the Pages deploy checks out full history), Faces have no status: do not add a `status` field, draft/promoted labels, or badges. Every face with `watchface.xml` is shown on the site. CI releases a face only when it has no published APK yet or its APK inputs (`watchface.xml`, `assets/`, `strings.xml`, `preview.png`, or the shared watch face build) changed since its last release; `face.yaml` and `notes.md` edits never trigger a release. Editable faces (with `UserConfigurations`) must ship a 450×450 `preview.png` picker thumbnail rendered from the canonical XML; with the shared placeholder, long-pressing them on a Pixel Watch hangs at "Starting". `build-site.py --check` enforces this for every editable face. Target Pixel Watch, WFF v4, resource-only face APKs.

Commands:

```bash
python3 scripts/build-site.py --check
python3 scripts/build-site.py
python3 -m http.server --directory _site 8000
./gradlew :watchface:assembleDebug -PfaceSlug=sundial
./gradlew :apps:phone:assembleDebug :apps:watch:assembleDebug
```

GitHub Actions validates face APKs using the official Watch Face Push validator, publishes a catalog only with stable signing secrets, and deploys the generated preview site. The paired phone/watch apps use one package identity and one signing key. A phone send is not a successful install until the watch reports the result.

Screenshots or mockups marked broken are evidence of a regression, not a design target. Record durable design feedback in the face's `notes.md`.
