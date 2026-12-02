package iq.aiden.app.auth

import android.content.Context
import androidx.work.Worker
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import java.io.IOException

/**
 * Background sync worker. It rotates the encrypted refresh token before using the
 * short-lived access token, so the task can run after the Activity has been closed.
 */
class WithdrawalSyncWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : Worker(appContext, workerParams) {
    override fun doWork(): Result {
        val vault = TokenVault(applicationContext)
        val authApi = AuthApi()

        val accessToken = try {
            vault.withSessionLock {
                val currentRefreshToken = vault.read()
                if (currentRefreshToken.isNullOrBlank()) {
                    null
                } else {
                    val refreshed = authApi.refresh(currentRefreshToken)
                    // Persist rotation immediately; a later retry must never replay the old token.
                    vault.save(refreshed.refreshToken)
                    refreshed.accessToken
                }
            }
        } catch (error: ApiFailure) {
            return handleApiFailure(error, vault)
        } catch (_: ApiConfigurationException) {
            return Result.failure()
        } catch (_: IOException) {
            return Result.retry()
        } catch (_: Exception) {
            return Result.retry()
        }

        if (accessToken.isNullOrBlank()) {
            WithdrawalSyncScheduler.cancel(applicationContext)
            return Result.success()
        }
        if (isStopped) return Result.success()

        return try {
            val sync = WithdrawalSyncClient(applicationContext).synchronize(accessToken)
            Result.success(workDataOf(
                "applied_events" to sync.appliedEvents,
                "withdrawal_cursor" to sync.cursor,
                "recovered_cursor_conflict" to sync.recoveredFromCursorConflict
            ))
        } catch (error: ApiFailure) {
            handleApiFailure(error, vault)
        } catch (_: ApiConfigurationException) {
            Result.failure()
        } catch (_: IOException) {
            Result.retry()
        } catch (_: Exception) {
            Result.retry()
        }
    }

    private fun handleApiFailure(error: ApiFailure, vault: TokenVault): Result {
        return when {
            error.status == 401 || error.status == 403 -> {
                // Invalid/revoked account credentials must not be retried indefinitely.
                vault.withSessionLock { vault.clear() }
                WithdrawalSyncScheduler.cancel(applicationContext)
                Result.success()
            }
            error.status == 408 || error.status == 429 || error.status >= 500 -> Result.retry()
            else -> Result.failure()
        }
    }
}
