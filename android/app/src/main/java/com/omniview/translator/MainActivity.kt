package com.omniview.translator

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.widget.Button
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : AppCompatActivity() {
    private lateinit var prefs: Prefs
    private lateinit var mainButton: Button
    private lateinit var status: TextView
    private lateinit var fontPreview: TextView

    private val pickFont = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importFont(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        prefs = Prefs(this)
        mainButton = findViewById(R.id.mainButton)
        status = findViewById(R.id.statusText)
        fontPreview = findViewById(R.id.fontPreview)

        onClick(R.id.source) {
            choose("Translate from", Languages.sources, { it.code == prefs.sourceLang }) {
                prefs.sourceLang = it.code
                languagesChanged()
            }
        }
        onClick(R.id.target) {
            choose("Translate to", Languages.all, { it.code == prefs.targetLang }) {
                prefs.targetLang = it.code
                languagesChanged()
            }
        }
        onClick(R.id.swapButton) {
            val source = prefs.sourceLang
            prefs.sourceLang = prefs.targetLang
            prefs.targetLang = source
            languagesChanged()
        }
        onClick(R.id.script) {
            choose("Writing system to read", Script.entries, { it == prefs.autoScript }) {
                prefs.autoScript = it
                languagesChanged()
            }
        }
        onClick(R.id.font) {
            choose("Font", Fonts.options(this, prefs), { it.key == prefs.font }) {
                prefs.font = it.key
                fontChanged()
            }
        }
        // File apps label fonts inconsistently, so accept any file and check it on import.
        onClick(R.id.fontFile) { pickFont.launch(arrayOf("*/*")) }
        onClick(R.id.download) { downloadModel() }
        onClick(R.id.lastText) { startActivity(Intent(this, TextPanelActivity::class.java)) }
        mainButton.setOnClickListener { mainAction() }
        showLanguages()
        showFont()

        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        if (intent?.getBooleanExtra(EXTRA_AUTOSTART, false) == true) startBubble()
    }

    override fun onResume() {
        super.onResume()
        showLanguages() // the bubble menu can swap them while this screen is in the background
        refresh()
    }

    /** One button that always offers the next step: allow, show, or hide. */
    private fun refresh(running: Boolean = TranslatorState.serviceRunning) {
        val granted = Settings.canDrawOverlays(this)
        mainButton.text = when {
            !granted -> "Allow display over other apps"
            running -> "Hide floating button"
            else -> "Show floating button"
        }
        status.text = when {
            !granted -> "Needed so the floating button can appear on top of the app you are reading."
            running -> "The floating button is on. Tap it in any app to translate."
            else -> "It stays on top of other apps. Tap it to translate what you see."
        }
    }

    private fun mainAction() {
        when {
            !Settings.canDrawOverlays(this) -> startActivity(
                Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
            )
            TranslatorState.serviceRunning -> {
                stopService(Intent(this, TranslatorService::class.java))
                refresh(running = false) // the service clears its own flag a moment later
            }
            else -> startBubble()
        }
    }

    private fun startBubble() {
        if (!Settings.canDrawOverlays(this)) return
        TranslatorService.start(this)
        moveTaskToBack(true)
    }

    private fun showLanguages() {
        val auto = prefs.sourceLang == Prefs.AUTO
        findViewById<TextView>(R.id.sourceValue).text = Languages.shortName(prefs.sourceLang)
        findViewById<TextView>(R.id.targetValue).text = Languages.shortName(prefs.targetLang)
        findViewById<TextView>(R.id.scriptValue).text = prefs.autoScript.label
        findViewById<View>(R.id.script).visibility = if (auto) View.VISIBLE else View.GONE
        findViewById<View>(R.id.swapButton).visibility = if (auto) View.GONE else View.VISIBLE
        showDownload("${Languages.shortName(prefs.targetLang)}, about 30 MB")
    }

    private fun languagesChanged() {
        showLanguages()
        notifyService(TranslatorService.ACTION_SETTINGS_CHANGED)
    }

    private fun notifyService(action: String) {
        if (TranslatorState.serviceRunning) {
            startService(Intent(this, TranslatorService::class.java).setAction(action))
        }
    }

    private fun showFont() {
        findViewById<TextView>(R.id.fontValue).text =
            Fonts.options(this, prefs).firstOrNull { it.key == prefs.font }?.label
        fontPreview.typeface = Fonts.typeface(this, prefs.font)
    }

    private fun fontChanged() {
        showFont()
        notifyService(TranslatorService.ACTION_FONT_CHANGED)
    }

    private fun importFont(uri: Uri) {
        lifecycleScope.launch {
            val app = applicationContext
            val imported = withContext(Dispatchers.IO) { Fonts.importCustom(app, prefs, uri) }
            if (imported) {
                fontChanged()
            } else {
                MaterialAlertDialogBuilder(this@MainActivity)
                    .setMessage("That file is not a font this phone can use. Pick a .ttf or .otf file.")
                    .setPositiveButton("OK", null)
                    .show()
            }
        }
    }

    private fun downloadModel() {
        val target = prefs.targetLang
        val source = prefs.sourceLang
        val name = Languages.shortName(target)
        showDownload("Downloading $name…")
        lifecycleScope.launch {
            val engine = OcrTranslator()
            try {
                engine.prepare(source, target)
                showDownload("$name is ready to use offline")
            } catch (e: Exception) {
                showDownload("Could not download $name. Check your internet connection and tap to retry.")
            } finally {
                engine.close()
            }
        }
    }

    private fun showDownload(text: String) {
        findViewById<TextView>(R.id.downloadValue).text = text
    }

    private fun onClick(id: Int, action: () -> Unit) =
        findViewById<View>(id).setOnClickListener { action() }

    /** Single-choice list, opened at the current choice. */
    private fun <T> choose(
        title: String, options: List<T>, isCurrent: (T) -> Boolean, onChosen: (T) -> Unit,
    ) {
        val current = options.indexOfFirst(isCurrent)
        MaterialAlertDialogBuilder(this)
            .setTitle(title)
            .setSingleChoiceItems(options.map { it.toString() }.toTypedArray(), current) { dialog, index ->
                dialog.dismiss()
                if (index != current) onChosen(options[index])
            }
            .show()
    }

    companion object {
        const val EXTRA_AUTOSTART = "autostart"
    }
}
