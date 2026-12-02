from pathlib import Path
import json
ROOT = Path(__file__).parent
base = ROOT / 'android'
checks = {
    'Gradle app module': (base / 'app/build.gradle.kts').exists(),
    'Android manifest': (base / 'app/src/main/AndroidManifest.xml').exists(),
    'Compose login UI': (base / 'app/src/main/java/iq/aiden/app/MainActivity.kt').exists(),
    'Auth API client': (base / 'app/src/main/java/iq/aiden/app/auth/AuthApi.kt').exists(),
    'Keystore token vault': (base / 'app/src/main/java/iq/aiden/app/auth/TokenVault.kt').exists(),
    'HTTPS enforced in client': 'startsWith("https://")' in (base / 'app/src/main/java/iq/aiden/app/auth/AuthApi.kt').read_text(),
    'No cleartext traffic': 'usesCleartextTraffic="false"' in (base / 'app/src/main/AndroidManifest.xml').read_text(),
    'No Android backup': 'allowBackup="false"' in (base / 'app/src/main/AndroidManifest.xml').read_text(),
    'Login endpoint matches backend': '"/v1/auth/login"' in (base / 'app/src/main/java/iq/aiden/app/auth/AuthApi.kt').read_text(),
    'Register endpoint matches backend': '"/v1/auth/register"' in (base / 'app/src/main/java/iq/aiden/app/auth/AuthApi.kt').read_text(),
}
api = json.loads((ROOT / 'backend/openapi.json').read_text())
checks['Backend login contract exists'] = 'post' in api['paths']['/v1/auth/login']
checks['Backend register contract exists'] = 'post' in api['paths']['/v1/auth/register']
for name, ok in checks.items(): print(('PASS' if ok else 'FAIL') + ' ' + name)
print(f'RESULT {sum(checks.values())}/{len(checks)}')
raise SystemExit(0 if all(checks.values()) else 1)
