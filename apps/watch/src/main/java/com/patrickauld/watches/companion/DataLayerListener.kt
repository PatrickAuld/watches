package com.patrickauld.watches.companion

import android.content.Context
import android.os.BatteryManager
import android.util.Log
import com.google.android.gms.wearable.ChannelClient
import com.google.android.gms.wearable.MessageEvent
import com.google.android.gms.wearable.Wearable
import com.google.android.gms.wearable.WearableListenerService
import com.patrickauld.watches.shared.DataLayerPaths
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withTimeout
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap

class DataLayerListener : WearableListenerService() {
    private val handler by lazy { WatchRequests(applicationContext) }

    override fun onChannelOpened(channel: ChannelClient.Channel) = handler.receive(channel)
    override fun onMessageReceived(event: MessageEvent) = handler.dispatch(event)
}

// Play services may unbind between the channel and the install message, or while
// Watch Face Push is running. Keep the work and rendezvous independent of the service.
private class WatchRequests(private val context: Context) {
    private companion object {
        val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
        val transfers = ConcurrentHashMap<String, CompletableDeferred<File>>()
    }

    private val installer = WatchFaceInstaller(context)

    private fun transfer(id: String): CompletableDeferred<File> =
        transfers.computeIfAbsent(id) { CompletableDeferred() }

    fun receive(channel: ChannelClient.Channel) {
        if (!channel.path.startsWith(DataLayerPaths.CHANNEL_WATCHFACE_APK)) return
        val id = channel.path.removePrefix(DataLayerPaths.CHANNEL_WATCHFACE_APK)
        if (!Regex("[0-9a-f-]{36}").matches(id)) return
        val pending = transfer(id)
        scope.launch {
            val file = File(context.filesDir, "watchfaces/$id.apk")
            try {
                file.parentFile?.mkdirs()
                Wearable.getChannelClient(context).getInputStream(channel).await().use { input ->
                    file.outputStream().use { output -> input.copyTo(output) }
                }
                if (!pending.complete(file)) file.delete()
            } catch (error: Exception) {
                file.delete()
                pending.completeExceptionally(error)
            }
            // The phone may disconnect before sending the install message.
            delay(150_000)
            if (transfers.remove(id, pending)) file.delete()
        }
    }

    fun dispatch(event: MessageEvent) {
        when (event.path) {
            DataLayerPaths.MESSAGE_REQUEST_INSTALL -> scope.launch { install(event) }
            DataLayerPaths.MESSAGE_REQUEST_ACTIVATE -> scope.launch { activate(event) }
            DataLayerPaths.MESSAGE_REQUEST_STATE -> scope.launch { state(event) }
        }
    }

    private suspend fun install(event: MessageEvent) {
        val request = JSONObject(String(event.data))
        val id = request.getString("id")
        val pending = transfer(id)
        var file: File? = null
        try {
            val apkFile = withTimeout(120_000) { pending.await() }
            check(transfers.remove(id, pending)) { "Watch face transfer expired" }
            file = apkFile
            val digest = MessageDigest.getInstance("SHA-256").digest(apkFile.readBytes())
                .joinToString("") { "%02x".format(it) }
            require(digest.equals(request.getString("sha256"), ignoreCase = true)) { "APK checksum mismatch" }
            val outcome = installer.installOrUpdate(apkFile.absolutePath, request.getString("validationToken"),
                request.getString("packageName"),
                if (request.has("expectedInstalledVersion")) request.getLong("expectedInstalledVersion") else null
            ).getOrThrow()
            require(outcome.packageName == request.getString("packageName")) { "Installed package mismatch" }
            respond(event.sourceNodeId, id, "install", "success", JSONObject().apply {
                put("packageName", outcome.packageName)
                put("versionCode", outcome.versionCode)
                put("isActive", outcome.wasActive)
            })
        } catch (error: Exception) {
            respond(event.sourceNodeId, id, "install", "error", JSONObject().put("message", error.message ?: "Install failed"))
        } finally {
            pending.cancel()
            if (pending.isCancelled) transfers.remove(id, pending)
            file?.delete()
        }
    }

    private suspend fun activate(event: MessageEvent) {
        val request = JSONObject(String(event.data))
        val id = request.getString("id")
        try {
            val packageName = request.getString("packageName")
            installer.setActive(packageName).getOrThrow()
            respond(event.sourceNodeId, id, "activate", "success", JSONObject().put("packageName", packageName))
        } catch (error: Exception) {
            respond(event.sourceNodeId, id, "activate", "error", JSONObject().put("message", error.message ?: "Activation failed"))
        }
    }

    private suspend fun state(event: MessageEvent) {
        val request = JSONObject(String(event.data))
        val id = request.getString("id")
        try {
            val faces = JSONArray()
            installer.listInstalled().getOrThrow().forEach { face ->
                faces.put(JSONObject().apply {
                    put("packageName", face.packageName)
                    put("versionCode", face.versionCode)
                    put("isActive", face.isActive)
                })
            }
            val charging = (context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager).isCharging
            respond(event.sourceNodeId, id, "state", "success", JSONObject().put("faces", faces).put("charging", charging))
        } catch (error: Exception) {
            respond(event.sourceNodeId, id, "state", "error", JSONObject().put("message", error.message ?: "State unavailable"))
        }
    }

    private suspend fun respond(nodeId: String, id: String, action: String, status: String, data: JSONObject) {
        val response = data.put("id", id).put("action", action).put("status", status)
        try {
            Wearable.getMessageClient(context)
                .sendMessage(nodeId, DataLayerPaths.MESSAGE_INSTALL_STATUS, response.toString().toByteArray()).await()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            // A lost connection cannot be reported over the same connection.
            Log.w("AuldWatches", "Could not deliver $action result", error)
        }
    }
}
