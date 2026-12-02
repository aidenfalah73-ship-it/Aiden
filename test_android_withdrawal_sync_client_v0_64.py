from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / 'android/app/src/main/java/iq/aiden/app/auth'
CLIENT = AUTH / 'WithdrawalSyncClient.kt'
CACHE = AUTH / 'DtcOfflineCache.kt'
ACTIVITY = ROOT / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt'


def test_sync_client_uses_authenticated_withdrawal_feed():
    source = CLIENT.read_text()
    assert '"$base/v1/catalog/withdrawals?after_cursor=$afterCursor&limit=100"' in source
    assert 'Authorization", "Bearer $token"' in source
    assert 'connection.requestMethod = "GET"' in source


def test_sync_client_pages_until_server_says_complete():
    source = CLIENT.read_text()
    assert 'while (true)' in source
    assert 'if (!hasMore) return WithdrawalSyncResult' in source
    assert 'Empty withdrawal page has inconsistent pagination' in source


def test_http_409_runs_explicit_full_resynchronization():
    client = CLIENT.read_text()
    cache = CACHE.read_text()
    assert 'if (response.first == 409)' in client
    assert 'cache.resetForWithdrawalResync()' in client
    method = cache.split('fun resetForWithdrawalResync()', 1)[1].split('/** Expired records', 1)[0]
    assert 'db.delete("dtc_cache"' in method
    assert 'db.delete("component_cache"' in method
    assert 'db.delete("applied_withdrawal_events"' in method
    assert 'SET cursor=0' in method
    assert 'db.beginTransaction()' in method and 'db.setTransactionSuccessful()' in method


def test_dashboard_runs_withdrawal_sync_before_vehicle_options():
    source = ACTIVITY.read_text()
    effect = source.split('LaunchedEffect(accessToken)', 1)[1].split('fun resolveSelectedVehicle', 1)[0]
    assert 'withdrawalSyncClient.synchronize(accessToken)' in effect
    assert effect.index('withdrawalSyncClient.synchronize') < effect.index('reloadOptions(')
    assert 'لا تعتمد البيانات المحفوظة دون اتصال حتى نجاح المزامنة' in effect


def test_sync_failure_does_not_advance_local_cursor():
    source = CLIENT.read_text()
    assert 'cache.applyWithdrawalBatch(events, nextCursor)' in source
    assert 'catch' not in source.split('fun synchronize', 1)[1].split('private fun requestPage', 1)[0]
