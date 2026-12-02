from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"
MAIN = ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt"
GRADLE = ROOT / "android/app/build.gradle.kts"


def test_workmanager_dependency_and_release_metadata_are_updated():
    gradle = GRADLE.read_text(encoding="utf-8")
    assert 'implementation("androidx.work:work-runtime-ktx:2.12.0")' in gradle
    assert "versionCode = 66" in gradle
    assert 'versionName = "0.66.0"' in gradle


def test_periodic_work_is_unique_network_constrained_and_bounded():
    source = (AUTH / "WithdrawalSyncScheduler.kt").read_text(encoding="utf-8")
    assert 'UNIQUE_WORK_NAME = "aiden_catalog_withdrawal_sync"' in source
    assert "PeriodicWorkRequestBuilder<WithdrawalSyncWorker>(REPEAT_HOURS, TimeUnit.HOURS)" in source
    assert "private const val REPEAT_HOURS = 6L" in source
    assert "setRequiredNetworkType(NetworkType.CONNECTED)" in source
    assert "ExistingPeriodicWorkPolicy.KEEP" in source
    assert "BackoffPolicy.EXPONENTIAL" in source
    assert "cancelUniqueWork(UNIQUE_WORK_NAME)" in source


def test_worker_rotates_refresh_token_before_fetching_withdrawal_feed():
    source = (AUTH / "WithdrawalSyncWorker.kt").read_text(encoding="utf-8")
    assert "vault.withSessionLock" in source
    assert "authApi.refresh(currentRefreshToken)" in source
    assert source.index("vault.save(refreshed.refreshToken)") < source.index("WithdrawalSyncClient(applicationContext).synchronize(accessToken)")
    assert "Result.retry()" in source
    assert "error.status == 401 || error.status == 403" in source
    assert "WithdrawalSyncScheduler.cancel(applicationContext)" in source


def test_refresh_endpoint_is_exposed_by_auth_client_and_server():
    auth = (AUTH / "AuthApi.kt").read_text(encoding="utf-8")
    backend = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
    assert 'request("/v1/auth/refresh"' in auth
    assert '@app.post("/v1/auth/refresh")' in backend
    assert '"refresh_token":raw_refresh' in backend


def test_refresh_retry_uses_stable_idempotency_key_and_backend_recovery():
    auth = (AUTH / "AuthApi.kt").read_text(encoding="utf-8")
    backend = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
    migration = (ROOT / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8")
    assert '"idempotency_key", idempotencyKey' in auth
    assert 'MessageDigest.getInstance("SHA-256")' in auth
    assert "auth_refresh_recovery" in backend
    assert "AESGCM" in backend
    assert "now + 86400" in backend
    assert "encrypted_response BLOB NOT NULL" in migration


def test_login_startup_and_logout_manage_unique_periodic_work():
    main = MAIN.read_text(encoding="utf-8")
    assert "if (!vault.read().isNullOrBlank()) WithdrawalSyncScheduler.schedule(this)" in main
    assert "WithdrawalSyncScheduler.schedule(this@MainActivity)" in main
    assert "WithdrawalSyncScheduler.cancel(applicationContext)" in main
    assert "vault.withSessionLock" in main


def test_workmanager_sources_compile_against_android_api_stubs():
    kotlinc = shutil.which("kotlinc")
    if not kotlinc:
        import pytest
        pytest.skip("kotlinc is not installed in this environment")

    files = {
        "android_content.kt": r'''package android.content
interface SharedPreferences {
    fun getString(key: String, defValue: String?): String?
    fun edit(): Editor
    interface Editor { fun putString(key: String, value: String?): Editor; fun remove(key: String): Editor; fun apply() }
}
open class Context {
    val applicationContext: Context get() = this
    fun getSharedPreferences(name: String, mode: Int): SharedPreferences = TODO()
    companion object { const val MODE_PRIVATE = 0 }
}''',
        "android_keystore.kt": r'''package android.security.keystore
import java.security.spec.AlgorithmParameterSpec
object KeyProperties {
    const val KEY_ALGORITHM_AES = "AES"
    const val PURPOSE_ENCRYPT = 1
    const val PURPOSE_DECRYPT = 2
    const val BLOCK_MODE_GCM = "GCM"
    const val ENCRYPTION_PADDING_NONE = "NoPadding"
}
class KeyGenParameterSpec : AlgorithmParameterSpec {
    class Builder(alias: String, purposes: Int) {
        fun setBlockModes(vararg modes: String) = this
        fun setEncryptionPaddings(vararg paddings: String) = this
        fun setRandomizedEncryptionRequired(value: Boolean) = this
        fun build() = KeyGenParameterSpec()
    }
}''',
        "android_base64.kt": r'''package android.util
object Base64 {
    const val NO_WRAP = 2
    fun encodeToString(data: ByteArray, flags: Int): String = ""
    fun decode(data: String?, flags: Int): ByteArray = byteArrayOf()
}''',
        "json.kt": r'''package org.json
class JSONArray {
    fun length(): Int = 0
    fun optJSONObject(index: Int): JSONObject? = null
}
class JSONObject {
    constructor()
    constructor(raw: String)
    fun put(name: String, value: Any?): JSONObject = this
    fun getJSONObject(name: String): JSONObject = JSONObject()
    fun getString(name: String): String = ""
    fun optString(name: String): String = ""
    fun optString(name: String, fallback: String): String = fallback
    fun optJSONArray(name: String): JSONArray? = null
    fun optLong(name: String, fallback: Long): Long = fallback
    fun optBoolean(name: String, fallback: Boolean): Boolean = fallback
}''',
        "work.kt": r'''package androidx.work
import android.content.Context
import java.util.concurrent.TimeUnit
enum class BackoffPolicy { EXPONENTIAL }
enum class NetworkType { CONNECTED }
enum class ExistingPeriodicWorkPolicy { KEEP }
class WorkerParameters
class Data
class Constraints {
    class Builder {
        fun setRequiredNetworkType(type: NetworkType) = this
        fun build() = Constraints()
    }
}
class PeriodicWorkRequest
class PeriodicWorkRequestBuilder<T : Worker>(interval: Long, unit: TimeUnit) {
    fun setConstraints(value: Constraints) = this
    fun setBackoffCriteria(policy: BackoffPolicy, delay: Long, unit: TimeUnit) = this
    fun addTag(tag: String) = this
    fun build() = PeriodicWorkRequest()
}
class WorkManager {
    companion object { fun getInstance(context: Context) = WorkManager() }
    fun enqueueUniquePeriodicWork(name: String, policy: ExistingPeriodicWorkPolicy, request: PeriodicWorkRequest) {}
    fun cancelUniqueWork(name: String) {}
}
open class Worker(val appContext: Context, params: WorkerParameters) {
    val applicationContext: Context get() = appContext
    val isStopped: Boolean get() = false
    open fun doWork(): Result = Result.success()
    class Result {
        companion object {
            fun success(data: Data? = null) = Result()
            fun retry() = Result()
            fun failure() = Result()
        }
    }
}
fun workDataOf(vararg pairs: Pair<String, Any?>): Data = Data()''',
        "aiden_stubs.kt": r'''package iq.aiden.app.auth
import android.content.Context
import java.io.IOException
class ApiConfigurationException(message: String) : IOException(message)
object ApiConfig { fun baseUrl(): String = "https://unit.test" }
class WithdrawalSyncResult(val appliedEvents: Int, val cursor: Long, val recoveredFromCursorConflict: Boolean)
class WithdrawalSyncClient(context: Context) {
    fun synchronize(token: String) = WithdrawalSyncResult(0, 0, false)
}''',
    }

    with tempfile.TemporaryDirectory(prefix="aiden-v065-kotlin-") as tmp:
        tmp_path = Path(tmp)
        source_files = []
        for name, content in files.items():
            path = tmp_path / name
            path.write_text(textwrap.dedent(content), encoding="utf-8")
            source_files.append(str(path))
        actual = [
            AUTH / "AuthApi.kt",
            AUTH / "TokenVault.kt",
            AUTH / "WithdrawalSyncScheduler.kt",
            AUTH / "WithdrawalSyncWorker.kt",
        ]
        jar = tmp_path / "worker-check.jar"
        result = subprocess.run(
            [kotlinc, *source_files, *map(str, actual), "-d", str(jar)],
            text=True,
            capture_output=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stdout + "\n" + result.stderr
        assert jar.exists() and jar.stat().st_size > 0
