package com.omniview.translator

import android.content.Context
import android.graphics.Typeface
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File
import java.io.IOException

/** A font for the translated text. [key] is what gets saved in [Prefs.font]. */
data class FontOption(val key: String, val label: String) {
    override fun toString() = label
}

/** Android's built-in font families plus one font file supplied by the user. */
object Fonts {
    const val DEFAULT = ""
    const val CUSTOM = "custom"

    private val builtIn = listOf(
        FontOption(DEFAULT, "System default"),
        FontOption("sans-serif-light", "Light"),
        FontOption("sans-serif-medium", "Medium"),
        FontOption("sans-serif-condensed", "Condensed (fits more text)"),
        FontOption("serif", "Serif"),
        FontOption("monospace", "Monospace"),
        FontOption("casual", "Casual"),
        FontOption("cursive", "Cursive"),
    )

    fun options(context: Context, prefs: Prefs): List<FontOption> =
        if (customFile(context).exists()) {
            builtIn + FontOption(CUSTOM, "My font: ${prefs.customFontName}")
        } else {
            builtIn
        }

    fun typeface(context: Context, key: String): Typeface = when (key) {
        DEFAULT -> Typeface.DEFAULT
        CUSTOM -> load(customFile(context)) ?: Typeface.DEFAULT
        else -> Typeface.create(key, Typeface.NORMAL)
    }

    /**
     * Copies the picked file into the app and selects it. Returns false, keeping the previous
     * font, when the file is not a usable font. Does file I/O: call it off the main thread.
     */
    fun importCustom(context: Context, prefs: Prefs, uri: Uri): Boolean {
        val temp = File(context.filesDir, "custom_font.tmp")
        try {
            val input = context.contentResolver.openInputStream(uri) ?: return false
            input.use { source -> temp.outputStream().use { source.copyTo(it) } }
            if (load(temp) == null || !temp.renameTo(customFile(context))) return false
            prefs.customFontName = displayName(context, uri)
            prefs.font = CUSTOM
            return true
        } catch (e: IOException) {
            return false
        } catch (e: SecurityException) {
            return false
        } finally {
            temp.delete()
        }
    }

    private fun customFile(context: Context) = File(context.filesDir, "custom_font")

    /** Null when the file is missing or is not a font (reported differently across versions). */
    private fun load(file: File): Typeface? = try {
        if (file.length() > 0) Typeface.Builder(file).build() else null
    } catch (e: RuntimeException) {
        null
    }

    private fun displayName(context: Context, uri: Uri): String {
        val columns = arrayOf(OpenableColumns.DISPLAY_NAME)
        val name = context.contentResolver.query(uri, columns, null, null, null)?.use {
            if (it.moveToFirst()) it.getString(0) else null
        }
        return name?.substringBeforeLast('.') ?: "font file"
    }
}
