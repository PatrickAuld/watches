package com.patrickauld.watches.phone.ui

import android.annotation.SuppressLint
import android.graphics.Color
import android.net.Uri
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember

private const val SITE = "https://patrickauld.github.io/watches/"

@SuppressLint("SetJavaScriptEnabled")
@Composable
internal fun FacePreview(slug: String) {
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    val active = remember { mutableStateOf(false) }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, _ ->
            active.value = lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)
        }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    AndroidView(
        modifier = Modifier.fillMaxWidth().height(400.dp),
        factory = { context ->
            val page = context.assets.open("preview.html").bufferedReader().use { it.readText() }
            WebView(context).apply {
                setBackgroundColor(Color.TRANSPARENT)
                settings.allowFileAccess = false
                settings.allowContentAccess = false
                settings.javaScriptEnabled = true
                webViewClient = object : WebViewClient() {
                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) = true
                }
                loadDataWithBaseURL(SITE, page.replace("__FACE__", Uri.encode(slug)), "text/html", "UTF-8", null)
            }
        },
        update = { if (active.value) it.onResume() else it.onPause() },
        onReset = null,
        onRelease = { it.destroy() }
    )
}
