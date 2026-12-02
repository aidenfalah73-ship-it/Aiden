from pathlib import Path

ROOT = Path(__file__).resolve().parent
api = (ROOT / 'android/app/src/main/java/iq/aiden/app/auth/WiringApi.kt').read_text()
ui = (ROOT / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text()
backend = (ROOT / 'backend/app/main.py').read_text()
gradle = (ROOT / 'android/app/build.gradle.kts').read_text()
checks = {
    'diagram source document number returned': 's.document_number AS source_document_number' in backend,
    'pin source revision and publication date returned': 's.publication_date AS source_publication_date' in backend,
    'Android diagram metadata parsed': 'sourceDocumentNumber: String' in api and 'source_document_revision' in api,
    'Android UI displays diagram provenance': 'diagramProvenance' in ui,
    'Android UI displays pin provenance': 'pinProvenance' in ui,
    'version metadata updated': 'versionCode = 42' in gradle and 'versionName = "0.42.0"' in gradle,
}
for name, ok in checks.items(): print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
