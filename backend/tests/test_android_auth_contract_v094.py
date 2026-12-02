"""Static contract checks keeping Android auth requests aligned with FastAPI."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
ANDROID_AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth/AuthApi.kt"
BACKEND_MAIN = ROOT / "backend/app/main.py"


def _android() -> str:
    return ANDROID_AUTH.read_text(encoding="utf-8")


def _backend() -> str:
    return BACKEND_MAIN.read_text(encoding="utf-8")


def _class_block(source: str, class_name: str, next_marker: str) -> str:
    start = source.index(f"class {class_name}")
    end = source.index(next_marker, start)
    return source[start:end]


def test_android_auth_paths_match_backend_routes():
    android = _android()
    backend = _backend()
    for route in ("register", "login", "refresh", "logout"):
        path = f"/v1/auth/{route}"
        assert path in android
        assert f'@app.post("{path}"' in backend


def test_android_login_request_and_response_match_backend_contract():
    android = _android()
    backend = _backend()
    login_request = _class_block(backend, "LoginRequest", "class RefreshRequest")
    assert '.put("identifier", identifier.trim())' in android
    assert '.put("password", password)' in android
    assert '.put("device_label", "Android AIDEN")' in android
    for field in ("identifier", "password", "device_label"):
        assert re.search(rf"\b{field}\s*:", login_request)
    assert 'response.getString("refresh_token")' in android
    assert 'response.getString("access_token")' in android
    assert 'user.optString("display_name")' in android
    assert 'user.optString("role")' in android
    assert '"display_name": user["display_name"]' in backend
    assert '"role": user["role"]' in backend


def test_android_registration_fields_match_backend_contract():
    android = _android()
    backend = _backend()
    register_request = _class_block(backend, "RegisterRequest", "class LoginRequest")
    for field in ("email", "display_name", "password"):
        assert f'.put("{field}",' in android
        assert re.search(rf"\b{field}\s*:", register_request)
    assert 'body.put("username", username.trim())' in android
    assert re.search(r"\busername\s*:", register_request)
    assert 'optString("message"' in android
    assert '"message": "تم إنشاء الحساب.' in backend


def test_android_refresh_retry_and_logout_contract_match_backend():
    android = _android()
    backend = _backend()
    refresh_request = _class_block(backend, "RefreshRequest", "class LogoutRequest")
    logout_request = _class_block(backend, "LogoutRequest", "class AdminRoleRequest")
    assert '.put("refresh_token", refreshToken)' in android
    assert '.put("idempotency_key", idempotencyKey)' in android
    assert re.search(r"\brefresh_token\s*:", refresh_request)
    assert re.search(r"\bidempotency_key\s*:", refresh_request)
    assert '.put("refresh_token", refreshToken)' in android
    assert re.search(r"\brefresh_token\s*:", logout_request)
    assert 'response.getString("refresh_token")' in android
    assert 'response.getString("access_token")' in android
