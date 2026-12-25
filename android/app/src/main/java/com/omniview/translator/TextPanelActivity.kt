package com.omniview.translator

import android.content.ClipData
import android.content.ClipboardManager
import android.os.Bundle
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity

/**
 * Lists the last translated text (original + translation) so it can be read comfortably
 * and copied. Tap an entry to copy its translation, long-press to copy the original.
 */
class TextPanelActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_text_panel)
        findViewById<View>(R.id.backButton).setOnClickListener { finish() }

        val items = TranslatorState.lastItems
        val font = Fonts.typeface(this, Prefs(this).font)
        val entries = findViewById<LinearLayout>(R.id.entries)
        for (item in items) {
            val row = layoutInflater.inflate(R.layout.item_translation, entries, false)
            row.findViewById<TextView>(R.id.original).text = item.text
            row.findViewById<TextView>(R.id.translated).apply {
                text = item.translated
                typeface = font
            }
            row.setOnClickListener { copy(item.translated, "Translation copied") }
            row.setOnLongClickListener {
                copy(item.text, "Original copied")
                true
            }
            entries.addView(row)
        }
        if (items.isEmpty()) {
            findViewById<View>(R.id.emptyText).visibility = View.VISIBLE
            findViewById<View>(R.id.entriesScroll).visibility = View.GONE
            findViewById<View>(R.id.copyButtons).visibility = View.GONE
        }
        findViewById<View>(R.id.copyAll).setOnClickListener {
            copy(items.joinToString("\n\n") { it.translated }, "Translations copied")
        }
        findViewById<View>(R.id.copyBoth).setOnClickListener {
            copy(
                items.joinToString("\n\n") { "${it.text}\n→ ${it.translated}" },
                "Originals and translations copied",
            )
        }
    }

    private fun copy(text: String, message: String) {
        val clipboard = getSystemService(ClipboardManager::class.java)
        clipboard.setPrimaryClip(ClipData.newPlainText("Translation", text))
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show()
    }
}
