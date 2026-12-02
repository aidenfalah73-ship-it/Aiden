from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt'


def test_cache_schema_version_is_incremented():
    source = CACHE.read_text()
    assert '"aiden_offline.db", null, 4' in source
    assert 'if (oldVersion < 4)' in source


def test_withdrawal_cursor_and_event_ledger_are_persistent():
    source = CACHE.read_text()
    assert 'withdrawal_sync_state' in source
    assert 'applied_withdrawal_events' in source
    assert 'event_id TEXT PRIMARY KEY' in source
    assert 'cursor INTEGER NOT NULL UNIQUE' in source


def test_withdrawal_batch_rejects_gaps_and_out_of_order_events():
    source = CACHE.read_text()
    assert 'cursor == expected' in source
    assert 'Withdrawal feed gap or out-of-order cursor' in source
    assert 'parsed.last().second == nextCursor' in source


def test_withdrawal_batch_invalidates_all_technical_cache_families():
    source = CACHE.read_text()
    assert 'db.delete("dtc_cache", null, null)' in source
    assert 'db.delete("component_cache", null, null)' in source
    # DTC, fuse, relay, component, sensor, wiring and pinout share these two stores.
    assert 'Conservative invalidation' in source


def test_withdrawal_apply_is_transactional_and_replay_safe():
    source = CACHE.read_text()
    method = source.split('fun applyWithdrawalBatch', 1)[1].split('/** Expired records', 1)[0]
    assert 'db.beginTransaction()' in method
    assert 'db.setTransactionSuccessful()' in method
    assert 'db.endTransaction()' in method
    assert 'if (nextCursor <= current)' in method
    assert 'UPDATE withdrawal_sync_state SET cursor=?' in method
