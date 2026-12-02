from pathlib import Path

ROOT = Path(__file__).parent
APP = ROOT / "android/app/src/main/java/iq/aiden/app"


def test_repair_case_api_client_covers_backend_routes():
    api = (APP / "auth/RepairCaseApi.kt").read_text()
    backend = (ROOT / "backend/app/main.py").read_text()
    routes = [
        '"/v1/repair-cases?limit=50&offset=0"',
        '"/v1/repair-cases"',
        '"/v1/repair-cases/$id/dtcs"',
        '"/v1/repair-cases/$id/measurements"',
        '"/v1/repair-cases/$id/actions"',
        '"/v1/repair-cases/$id/verifications"',
        '"/v1/repair-cases/$id/transition"',
    ]
    for route in routes:
        assert route in api
    for route in [
        '@app.post("/v1/repair-cases", status_code=201)',
        '@app.get("/v1/repair-cases")',
        '@app.post("/v1/repair-cases/{case_id}/dtcs", status_code=201)',
        '@app.post("/v1/repair-cases/{case_id}/measurements", status_code=201)',
        '@app.post("/v1/repair-cases/{case_id}/actions", status_code=201)',
        '@app.post("/v1/repair-cases/{case_id}/verifications", status_code=201)',
        '@app.post("/v1/repair-cases/{case_id}/transition")',
    ]:
        assert route in backend


def test_dashboard_exposes_repair_case_screen_only_for_technician_admin():
    main = (APP / "MainActivity.kt").read_text()
    assert 'selectedModule = if (vehicleConfirmed) "REPAIR_CASES" else "VEHICLE_REQUIRED"' in main
    assert '"REPAIR_CASES" -> if (role.equals("technician"' in main
    assert "RepairCaseScreen(accessToken, make, model, year, engine, market" in main


def test_repair_case_screen_enforces_vehicle_and_workflow_actions():
    screen = (APP / "RepairCaseScreen.kt").read_text()
    for expected in ["فتح حالة إصلاح", "إضافة DTC", "حفظ القياس", "تسجيل الإصلاح", "تحقق ناجح", "إغلاق الحالة بعد نجاح التحقق"]:
        assert expected in screen
    assert 'current.status == "verification_pending"' in screen
    assert '"closed"' in screen


def test_api_client_uses_bearer_auth_and_https_config():
    api = (APP / "auth/RepairCaseApi.kt").read_text()
    assert 'ApiConfig.baseUrl()' in api
    assert '"Authorization", "Bearer $token"' in api


def test_android_repair_screen_loads_full_case_report():
    api = (APP / "auth/RepairCaseApi.kt").read_text()
    screen = (APP / "RepairCaseScreen.kt").read_text()
    assert '"/v1/repair-cases/$id/report"' in api
    assert 'عرض التقرير الفني الكامل' in screen
    for section in ['dtcs', 'measurements', 'actions', 'verifications']:
        assert f'optJSONArray("{section}")' in screen
