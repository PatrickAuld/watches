package com.patrickauld.watches.companion

import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.widget.Button as AndroidButton
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.wear.compose.material3.Button
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.wear.compose.material3.MaterialTheme
import androidx.wear.compose.material3.Text
import kotlinx.coroutines.launch

class CompanionActivity : ComponentActivity() {

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { /* permissions granted or denied */ }
    private val activationPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { /* user can retry installation from the phone */ }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!packageManager.hasSystemFeature(PackageManager.FEATURE_WATCH)) {
            showPhoneInstallHelp()
            return
        }
        requestPushPermissions()
        setContent {
            MaterialTheme {
                CompanionScreen(onEnableActivation = {
                    activationPermissionLauncher.launch("com.google.wear.permission.SET_PUSHED_WATCH_FACE_AS_ACTIVE")
                })
            }
        }
    }

    private fun showPhoneInstallHelp() {
        val padding = (24 * resources.displayMetrics.density).toInt()
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(padding, padding, padding, padding)
        }
        layout.addView(TextView(this).apply {
            text = "This APK belongs on your watch. To open the face catalog on this phone, install phone-debug.apk from the GitHub release."
            textSize = 18f
        })
        layout.addView(AndroidButton(this).apply {
            text = "Open GitHub release"
            setOnClickListener {
                val url = Uri.parse("https://github.com/PatrickAuld/watches/releases/latest")
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, url))
                } catch (_: android.content.ActivityNotFoundException) {
                    text = url.toString()
                    setTextIsSelectable(true)
                }
            }
        })
        setContentView(layout)
    }

    private fun requestPushPermissions() {
        val permissions = arrayOf("com.google.wear.permission.PUSH_WATCH_FACES")
        val needed = permissions.filter {
            checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED
        }
        if (needed.isNotEmpty()) {
            permissionLauncher.launch(needed.toTypedArray())
        }
    }
}

class CompanionViewModel : ViewModel() {
    var installedFaces by mutableStateOf<List<InstalledFace>>(emptyList())
        private set
    var statusMessage by mutableStateOf("Ready")
        private set

    fun loadInstalledFaces(context: android.content.Context) {
        val inst = WatchFaceInstaller(context)
        viewModelScope.launch {
            inst.listInstalled().fold(
                onSuccess = { faces -> installedFaces = faces },
                onFailure = { e -> statusMessage = "Error: ${e.message}" }
            )
        }
    }
}

@Composable
fun CompanionScreen(onEnableActivation: () -> Unit, viewModel: CompanionViewModel = viewModel()) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Text(
            text = "Watch Face Push",
            style = MaterialTheme.typography.titleMedium,
            textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth()
        )

        Text(
            text = viewModel.statusMessage,
            style = MaterialTheme.typography.bodySmall,
            textAlign = TextAlign.Center,
            modifier = Modifier
                .fillMaxWidth()
                .padding(top = 8.dp)
        )

        Button(onClick = onEnableActivation) {
            Text("Allow face activation")
        }

        if (viewModel.installedFaces.isNotEmpty()) {
            Text(
                text = "${viewModel.installedFaces.size} face(s) installed",
                style = MaterialTheme.typography.bodySmall,
                textAlign = TextAlign.Center,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 4.dp)
            )
        }
    }
}
