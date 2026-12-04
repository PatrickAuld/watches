package com.patrickauld.watches.phone.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.window.SecureFlagPolicy
import com.patrickauld.watches.phone.data.GitHubTokenStore
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun GitHubAccessDialog(store: GitHubTokenStore, onChanged: () -> Unit, onDismiss: () -> Unit) {
    // Never prefill, log, or put the credential into saved instance state.
    var token by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val uriHandler = LocalUriHandler.current
    fun updateCredential(remove: Boolean) {
        busy = true
        scope.launch {
            try {
                withContext(Dispatchers.IO) {
                    if (remove) store.clear() else store.save(token)
                }
                token = ""
                onChanged()
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                error = "Could not update the credential. Check the token and try again."
            } finally {
                busy = false
            }
        }
    }
    AlertDialog(
        onDismissRequest = { if (!busy) onDismiss() },
        properties = DialogProperties(securePolicy = SecureFlagPolicy.SecureOn),
        title = { Text("GitHub access") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text("Private releases require a fine-grained personal access token. Select only PatrickAuld/watches and grant Contents: read access, with an expiration date.")
                TextButton(onClick = { uriHandler.openUri("https://github.com/settings/personal-access-tokens/new") }) {
                    Text("Create token on GitHub")
                }
                Text(if (store.hasToken()) "A token is saved on this phone. Enter a new one to replace it." else "No token saved. Public releases work without one.")
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = token,
                    onValueChange = { token = it },
                    label = { Text("Personal access token") },
                    visualTransformation = PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
                    singleLine = true,
                    enabled = !busy
                )
                Text("Encrypted on this phone using Android Keystore. Sent only to GitHub's API; excluded from backups.", style = MaterialTheme.typography.bodySmall)
                error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                if (store.hasToken()) TextButton(enabled = !busy, onClick = { updateCredential(remove = true) }) {
                    Text("Remove saved token")
                }
            }
        },
        confirmButton = {
            Button(enabled = !busy && token.isNotBlank(), onClick = { updateCredential(remove = false) }) { Text("Save and refresh") }
        },
        dismissButton = { TextButton(enabled = !busy, onClick = onDismiss) { Text("Cancel") } }
    )
}
