from pathlib import Path

ROOT = Path(__file__).parent
APP = ROOT / "android/app/src/main/java/iq/aiden/app"


def test_report_endpoint_is_authenticated_and_checks_case_access_first():
    backend = (ROOT / "backend/app/main.py").read_text()
    start = backend.index('@app.get("/v1/repair-cases/{case_id}/report")')
    end = backend.index('@app.post("/v1/repair-cases/{case_id}/dtcs"', start)
    route = backend[start:end]
    assert 'principal = authorize(authorization, request)' in route
    assert '_repair_case_access(conn, case_id, principal)' in route
    assert '_rc_report, conn, case_id' in route


def test_android_report_client_and_screen_cover_all_sections():
    api = (APP / "auth/RepairCaseApi.kt").read_text()
    screen = (APP / "RepairCaseScreen.kt").read_text()
    assert '"/v1/repair-cases/$id/report"' in api
    assert 'api.report(token, current.id)' in screen
    for section in ("dtcs", "measurements", "actions", "verifications"):
        assert f'optJSONArray("{section}")' in screen
