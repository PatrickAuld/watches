package com.patrickauld.watches.phone.data

import java.io.ByteArrayInputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import org.junit.Assert.*
import org.junit.Test

class GitHubHttpClientTest {
    private val releases = "https://api.github.com/repos/PatrickAuld/watches/releases?per_page=30"
    private val asset = "https://api.github.com/repos/PatrickAuld/watches/releases/assets/123"

    @Test fun `release requests authenticate and disconnect`() {
        val response = Response(200, "[]")
        val client = client(response)
        assertEquals("[]", client.read(releases) { it.bufferedReader().readText() })
        assertEquals("Bearer test-token", response.getRequestProperty("Authorization"))
        assertEquals("application/vnd.github+json", response.getRequestProperty("Accept"))
        assertFalse(response.instanceFollowRedirects)
        assertTrue(response.disconnected)
    }

    @Test fun `private asset redirects never forward the credential`() {
        val redirect = Response(302, location = "https://release-assets.githubusercontent.com/github-production-release-asset/123?signature=opaque")
        val response = Response(200, "apk bytes")
        assertEquals("apk bytes", client(redirect, response).read(asset, asset = true) { it.bufferedReader().readText() })
        assertEquals("Bearer test-token", redirect.getRequestProperty("Authorization"))
        assertEquals("application/octet-stream", redirect.getRequestProperty("Accept"))
        assertNull(response.getRequestProperty("Authorization"))
        assertNull(response.getRequestProperty("X-GitHub-Api-Version"))
        assertTrue(redirect.disconnected)
        assertTrue(response.disconnected)
    }

    @Test fun `assets may stream directly from the API`() {
        val response = Response(200, "catalog JSON")
        assertEquals("catalog JSON", client(response).read(asset, asset = true) { it.bufferedReader().readText() })
        assertEquals("application/octet-stream", response.getRequestProperty("Accept"))
    }

    @Test fun `public requests do not send authorization`() {
        val response = Response(200, "[]")
        GitHubHttpClient("/repos/PatrickAuld/watches", { null }, { response }).read(releases) { it.readBytes() }
        assertNull(response.getRequestProperty("Authorization"))
    }

    @Test fun `unsafe redirects are blocked before opening a connection`() {
        for (location in listOf(
            "http://release-assets.githubusercontent.com/asset",
            "https://evil.example/asset",
            "https://release-assets.githubusercontent.com.evil.example/asset",
            "https://api.github.com/repos/other/private/releases/assets/1",
            "https://api.github.com/repos/PatrickAuld/watches/releases/../../secrets",
            "https://test-token@release-assets.githubusercontent.com/asset",
            "https://release-assets.githubusercontent.com:444/asset"
        )) {
            val redirect = Response(302, location = location)
            assertThrows(IllegalArgumentException::class.java) {
                client(redirect).read(asset, asset = true) { it.readBytes() }
            }
            assertTrue(redirect.disconnected)
        }
    }

    @Test fun `untrusted initial asset URLs are blocked`() {
        assertThrows(IllegalArgumentException::class.java) {
            client().read("https://evil.example/asset", asset = true) { it.readBytes() }
        }
    }

    @Test fun `auth errors explain recovery without reflecting response secrets`() {
        for (status in listOf(401, 403, 404)) {
            val response = Response(status, "test-token")
            val error = assertThrows(GitHubAccessException::class.java) {
                client(response).read(releases) { it.readBytes() }
            }
            assertFalse(error.message!!.contains("test-token"))
            assertTrue(response.disconnected)
        }
    }

    @Test fun `redirect loops stop and close every connection`() {
        val responses = Array(6) { Response(302, location = asset) }
        assertThrows(IOException::class.java) {
            client(*responses).read(asset, asset = true) { it.readBytes() }
        }
        assertTrue(responses.all { it.disconnected })
    }

    @Test fun `consumer failures disconnect the response`() {
        val response = Response(200)
        assertThrows(IOException::class.java) {
            client(response).read(releases) { throw IOException("disk full") }
        }
        assertTrue(response.disconnected)
    }

    private fun client(vararg responses: Response): GitHubHttpClient {
        val queue = ArrayDeque(responses.toList())
        return GitHubHttpClient("/repos/PatrickAuld/watches", { "test-token" }, {
            check(queue.isNotEmpty()) { "Unexpected connection to $it" }
            queue.removeFirst()
        })
    }

    private class Response(private val status: Int, private val body: String = "", private val location: String? = null) :
        HttpURLConnection(URL("https://api.github.com")) {
        var disconnected = false
        override fun getResponseCode() = status
        override fun getHeaderField(name: String?): String? = if (name == "Location") location else null
        override fun getInputStream() = ByteArrayInputStream(body.toByteArray())
        override fun connect() {}
        override fun disconnect() { disconnected = true }
        override fun usingProxy() = false
    }
}
