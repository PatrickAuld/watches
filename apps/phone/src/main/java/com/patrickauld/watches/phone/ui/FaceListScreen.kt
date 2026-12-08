package com.patrickauld.watches.phone.ui

import android.content.pm.ApplicationInfo
import androidx.compose.ui.platform.LocalContext
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.TextButton
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import com.patrickauld.watches.phone.data.AvailableBuild
import com.patrickauld.watches.phone.data.FaceStatus

data class FaceSummary(
    val slug: String,
    val name: String,
    val latestVersion: String,
    val status: FaceStatus
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FaceListScreen(
    faces: List<FaceSummary>,
    watchReachable: Boolean?,
    catalogError: String?,
    onRefresh: () -> Unit,
    onGitHubAccess: () -> Unit,
    autoUpdates: Boolean,
    onAutoUpdatesChange: (Boolean) -> Unit,
    onFaceClick: (String) -> Unit
) {
    val uriHandler = LocalUriHandler.current
    val personalBuild = (LocalContext.current.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Watch Faces") },
                actions = { TextButton(onClick = onGitHubAccess) { Text("GitHub access") } }
            )
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text("Automatic updates")
                        Text("Keep the current watch face up to date", style = MaterialTheme.typography.bodySmall)
                    }
                    Switch(checked = autoUpdates, onCheckedChange = onAutoUpdatesChange)
                }
            }
            if (watchReachable == false) {
                item {
                    Text(if (personalBuild) "Connect your watch. For first-time setup, download watch-debug.apk from the release and install it on your watch using wireless debugging."
                        else "Connect your watch. For first-time setup, select your watch on Google Play.",
                        modifier = Modifier.padding(horizontal = 16.dp))
                    TextButton(onClick = {
                        uriHandler.openUri(if (personalBuild) "https://github.com/PatrickAuld/watches/releases/latest"
                            else "https://play.google.com/store/apps/details?id=com.patrickauld.watches.companion")
                    }) { Text(if (personalBuild) "Open GitHub release" else "Set up watch companion") }
                }
            }
            if (catalogError != null || faces.isEmpty()) {
                item {
                    Text(catalogError ?: "No validated builds have been published yet.",
                        modifier = Modifier.padding(horizontal = 16.dp))
                }
            }
            item { TextButton(onClick = onRefresh) { Text("Refresh") } }
            items(faces) { face ->
                FaceCard(face = face, onClick = { onFaceClick(face.slug) })
            }
            item {
                Text(
                    text = "Privacy policy",
                    modifier = Modifier
                        .clickable { uriHandler.openUri("https://patrickauld.github.io/watches/privacy.html") }
                        .padding(16.dp),
                    color = MaterialTheme.colorScheme.primary,
                    style = MaterialTheme.typography.bodySmall
                )
            }
        }
    }
}

@Composable
private fun FaceCard(face: FaceSummary, onClick: () -> Unit) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .clickable(onClick = onClick)
    ) {
        Row(
            modifier = Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = face.name,
                    style = MaterialTheme.typography.titleMedium
                )
                Text(
                    text = "v${face.latestVersion}",
                    style = MaterialTheme.typography.bodySmall
                )
            }
            Spacer(modifier = Modifier.width(8.dp))
            Text(
                text = when (face.status) {
                    FaceStatus.NOT_INSTALLED -> "Not installed"
                    FaceStatus.INSTALLED -> "Installed"
                    FaceStatus.UPDATE_AVAILABLE -> "Update available"
                },
                style = MaterialTheme.typography.labelSmall,
                color = when (face.status) {
                    FaceStatus.UPDATE_AVAILABLE -> MaterialTheme.colorScheme.primary
                    else -> MaterialTheme.colorScheme.onSurfaceVariant
                }
            )
        }
    }
}
