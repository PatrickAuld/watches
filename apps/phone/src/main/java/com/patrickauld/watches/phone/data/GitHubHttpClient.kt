package com.patrickauld.watches.phone.data

import java.io.IOException
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL

class GitHubAccessException(message: String) : IOException(message)

internal class GitHubHttpClient(
    private val repositoryPath: String,
    private val tokenProvider: () -> String?,
    private val connectionFactory: (URL) -> HttpURLConnection = { it.openConnection() as HttpURLConnection }
) {
    fun <T> read(url: String, asset: Boolean = false, consume: (InputStream) -> T): T {
        var destination = URL(url)
        require(isRepositoryApi(destination)) { "Unexpected GitHub API URL" }
        // Read once per request. Never copy Authorization headers onto asset storage redirects.
        val token = tokenProvider()
        repeat(6) {
            require(destination.protocol == "https" && destination.userInfo == null &&
                destination.port in listOf(-1, 443) &&
                (isRepositoryApi(destination) || (asset && destination.host in ASSET_HOSTS))) {
                "Unexpected GitHub asset redirect"
            }
            val connection = connectionFactory(destination)
            try {
                connection.instanceFollowRedirects = false
                connection.connectTimeout = 15_000
                connection.readTimeout = 30_000
                connection.useCaches = false
                connection.setRequestProperty("Accept", if (asset) "application/octet-stream" else "application/vnd.github+json")
                connection.setRequestProperty("User-Agent", "Watches-Android")
                if (isRepositoryApi(destination)) {
                    connection.setRequestProperty("X-GitHub-Api-Version", "2022-11-28")
                    if (!token.isNullOrBlank()) connection.setRequestProperty("Authorization", "Bearer $token")
                }
                when (val status = connection.responseCode) {
                    HttpURLConnection.HTTP_OK -> return connection.inputStream.use(consume)
                    301, 302, 303, 307, 308 -> {
                        val location = connection.getHeaderField("Location")
                            ?: throw IOException("GitHub returned a redirect without a destination.")
                        destination = URL(destination, location)
                    }
                    401 -> throw GitHubAccessException("GitHub rejected the token. Replace it in GitHub access.")
                    403 -> throw GitHubAccessException("GitHub access denied or rate limited. Check token permissions, expiry, and repository approval.")
                    404 -> throw GitHubAccessException("GitHub repository or asset not found. For a private repository, add a token with Contents: read access to PatrickAuld/watches.")
                    else -> throw IOException("GitHub request failed (HTTP $status). Try again later.")
                }
            } finally {
                connection.disconnect()
            }
        }
        throw IOException("Too many GitHub redirects.")
    }

    private fun isRepositoryApi(url: URL): Boolean =
        url.protocol == "https" && url.host == "api.github.com" && url.userInfo == null &&
            url.port in listOf(-1, 443) &&
            (url.path == "$repositoryPath/releases" ||
                url.path.matches(Regex(Regex.escape("$repositoryPath/releases/assets/") + "[1-9][0-9]*")))

    private companion object {
        val ASSET_HOSTS = setOf("release-assets.githubusercontent.com", "objects.githubusercontent.com", "github-releases.githubusercontent.com")
    }
}
