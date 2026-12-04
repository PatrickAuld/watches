package com.patrickauld.watches.phone.data

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.io.File
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** The encrypted token never leaves app storage; its key cannot leave Android Keystore. */
class GitHubTokenStore(context: Context) {
    private val tokenFile = File(context.noBackupFilesDir, "github-token")

    @Synchronized
    fun read(): String? {
        if (!tokenFile.exists()) return null
        try {
            val parts = tokenFile.readText().split(":")
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)))
            return cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)).toString(Charsets.UTF_8)
        } catch (_: Exception) {
            throw GitHubAccessException("GitHub credential could not be unlocked. Remove it and add a new token.")
        }
    }

    fun hasToken(): Boolean = tokenFile.exists()

    @Synchronized
    fun save(value: String) {
        val token = value.trim()
        require(token.isNotEmpty() && token.none { it.isWhitespace() || it.isISOControl() }) {
            "Enter a GitHub personal access token without spaces."
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(token.toByteArray(Charsets.UTF_8))
        val content = Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + ":" +
            Base64.encodeToString(encrypted, Base64.NO_WRAP)
        val pending = File(tokenFile.parentFile, "github-token.tmp")
        try {
            pending.writeText(content)
            check(pending.renameTo(tokenFile)) { "Could not save GitHub credential." }
        } finally {
            pending.delete()
        }
    }

    @Synchronized
    fun clear() {
        check(!tokenFile.exists() || tokenFile.delete()) { "Could not remove GitHub credential." }
    }

    private fun key(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (keyStore.getKey(KEY_ALIAS, null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .build())
            generateKey()
        }
    }

    private companion object {
        const val KEY_ALIAS = "watches-github-token"
    }
}
