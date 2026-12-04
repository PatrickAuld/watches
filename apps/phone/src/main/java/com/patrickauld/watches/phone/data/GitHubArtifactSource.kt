package com.patrickauld.watches.phone.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest

class GitHubArtifactSource(
    private val owner: String = "PatrickAuld",
    private val repo: String = "watches",
    tokenProvider: () -> String? = { null }
) {
    private val client = GitHubHttpClient("/repos/$owner/$repo", tokenProvider)

    suspend fun fetchAvailableBuilds(): List<AvailableBuild> = withContext(Dispatchers.IO) {
        val body = client.read("https://api.github.com/repos/$owner/$repo/releases?per_page=30") {
            it.bufferedReader().readText()
        }
        val releases = JSONArray(body)
        val builds = mutableListOf<AvailableBuild>()
        for (i in 0 until releases.length()) {
            val release = releases.getJSONObject(i)
            if (release.optBoolean("draft")) continue
            val assets = release.getJSONArray("assets")
            val urls = (0 until assets.length()).associate { index ->
                val asset = assets.getJSONObject(index)
                asset.getString("name") to "https://api.github.com/repos/$owner/$repo/releases/assets/${asset.getLong("id")}"
            }
            val catalogUrl = urls["catalog.json"] ?: continue
            val catalog = JSONObject(client.read(catalogUrl, asset = true) { it.bufferedReader().readText() })
            val entries = catalog.getJSONArray("faces")
            for (j in 0 until entries.length()) {
                val face = entries.getJSONObject(j)
                val filename = face.getString("apk")
                val apkUrl = urls[filename] ?: continue
                builds += AvailableBuild(
                    slug = face.getString("slug"),
                    name = face.getString("name"),
                    commitSha = catalog.getString("commitSha"),
                    versionName = face.getString("versionName"),
                    versionCode = face.getInt("versionCode"),
                    timestamp = catalog.getString("timestamp"),
                    apkDownloadUrl = apkUrl,
                    packageName = face.getString("packageName"),
                    sha256 = face.getString("sha256"),
                    validationToken = face.getString("validationToken"),
                    releaseTag = release.getString("tag_name")
                )
            }
        }
        builds
    }

    suspend fun downloadApk(build: AvailableBuild, targetDir: File): File = withContext(Dispatchers.IO) {
        require(build.slug.matches(Regex("[a-z0-9]+(?:-[a-z0-9]+)*"))) { "Invalid face slug" }
        targetDir.mkdirs()
        val targetFile = File.createTempFile("face-", ".apk", targetDir)
        try {
            client.read(build.apkDownloadUrl, asset = true) { input ->
                targetFile.outputStream().use { output -> input.copyTo(output) }
            }
            val checksum = MessageDigest.getInstance("SHA-256")
                .digest(targetFile.readBytes()).joinToString("") { "%02x".format(it) }
            require(checksum.equals(build.sha256, ignoreCase = true)) { "Downloaded APK checksum mismatch" }
            targetFile
        } catch (error: Exception) {
            targetFile.delete()
            throw error
        }
    }


}

data class AvailableBuild(
    val slug: String,
    val name: String,
    val commitSha: String,
    val versionName: String,
    val versionCode: Int,
    val timestamp: String,
    val apkDownloadUrl: String,
    val packageName: String,
    val sha256: String,
    val validationToken: String,
    val releaseTag: String
)
