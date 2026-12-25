package com.omniview.translator

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Rect
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import androidx.test.core.app.ApplicationProvider
import java.io.File
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Opens every screen and saves a picture of it to build/screenshots. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w393dp-h1180dp-xhdpi")
class ScreensTest {
    private val context: Context = ApplicationProvider.getApplicationContext()

    @After
    fun reset() {
        TranslatorState.lastItems = emptyList()
    }

    @Test
    fun mainScreenLight() = save("main-light", main())

    @Test
    @Config(qualifiers = "+night")
    fun mainScreenDark() {
        Prefs(context).apply {
            sourceLang = "ja"
            targetLang = "id"
            font = "serif"
        }
        save("main-dark", main())
    }

    @Test
    fun swapExchangesLanguages() {
        val prefs = Prefs(context).apply {
            sourceLang = "ja"
            targetLang = "id"
        }
        main().findViewById<View>(R.id.swapButton).performClick()
        assertEquals("id" to "ja", prefs.sourceLang to prefs.targetLang)
    }

    @Test
    @Config(qualifiers = "w393dp-h700dp-xhdpi")
    fun textPanel() {
        TranslatorState.lastItems = listOf(
            item("La puerta está cerrada con llave.", "The door is locked."),
            item("Necesitas la llave del sótano.", "You need the key to the basement."),
        )
        save("text-panel", Robolectric.buildActivity(TextPanelActivity::class.java).setup().get().window.decorView)
    }

    @Test
    @Config(qualifiers = "w393dp-h700dp-xhdpi")
    fun emptyTextPanel() =
        save("text-empty", Robolectric.buildActivity(TextPanelActivity::class.java).setup().get().window.decorView)

    @Test
    fun bubbleAndMenu() {
        val windowManager = context.getSystemService(WindowManager::class.java)
        val bubble = FloatingBubble(context, windowManager, Prefs(context), {}, {})
        val menu = SmartMenu(context, windowManager)
        bubble.show()
        bubble.setActive(true)
        menu.show(
            0, 0,
            listOf(
                SmartMenu.Item("Stop translating", R.drawable.ic_stop, highlighted = true) {},
                SmartMenu.Item("Translate once", R.drawable.ic_once) {},
                SmartMenu.Item("Translate an area", R.drawable.ic_area) {},
                SmartMenu.Item("Read and copy text", R.drawable.ic_text) {},
                SmartMenu.Item("Swap languages", R.drawable.ic_swap) {},
                SmartMenu.Item("Language: English", R.drawable.ic_translate) {},
                SmartMenu.Item("Close floating button", R.drawable.ic_close) {},
            ),
        )
        val views = (shadowOf(windowManager) as org.robolectric.shadows.ShadowWindowManagerImpl).views
        assertEquals(2, views.size)
        views.toList().forEachIndexed { index, view ->
            windowManager.removeViewImmediate(view)
            save("overlay-$index", FrameLayout(context).apply {
                setBackgroundColor(Color.LTGRAY)
                setPadding(24, 24, 24, 24)
                addView(view, FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT)
                measure(View.MeasureSpec.UNSPECIFIED, View.MeasureSpec.UNSPECIFIED)
                layout(0, 0, measuredWidth, measuredHeight)
            })
        }
    }

    private fun main(): View =
        Robolectric.buildActivity(MainActivity::class.java).setup().get().window.decorView

    private fun item(text: String, translated: String) =
        TextItem(text = text, box = Rect(), background = 0, foreground = 0, translated = translated)

    private fun save(name: String, view: View) {
        val bitmap = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
        view.draw(Canvas(bitmap))
        val file = File("build/screenshots/$name.png")
        file.parentFile?.mkdirs()
        file.outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }
}
