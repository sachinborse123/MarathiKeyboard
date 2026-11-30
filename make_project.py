# -*- coding: utf-8 -*-
# make_project.py  v3.0  (Marathi Lekhan keyboard, key table v1.07)
# This script re-creates the whole Android project (all folders and files).
# GitHub Actions runs it automatically. You do not need to run it yourself.
import os

FILES = {}
FILES['app/build.gradle.kts'] = r"""plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.marathi.keyboard"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.marathi.keyboard"
        minSdk = 24
        targetSdk = 34
        versionCode = 3
        versionName = "3.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
"""
FILES['app/src/main/AndroidManifest.xml'] = r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:allowBackup="true"
        android:label="@string/app_name">

        <activity
            android:name=".SetupActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".MarathiIME"
            android:label="@string/app_name"
            android:exported="true"
            android:permission="android.permission.BIND_INPUT_METHOD">
            <intent-filter>
                <action android:name="android.view.InputMethod" />
            </intent-filter>
            <meta-data
                android:name="android.view.im"
                android:resource="@xml/method" />
        </service>
    </application>
</manifest>
"""
FILES['app/src/main/java/com/marathi/keyboard/MarathiIME.kt'] = r"""package com.marathi.keyboard

import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.StateListDrawable
import android.inputmethodservice.InputMethodService
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.widget.LinearLayout
import android.widget.TextView

class MarathiIME : InputMethodService() {

    private val buf = StringBuilder()          // roman letters of the current word
    private var shiftState = 0                 // 0 off, 1 once, 2 lock
    private var userMarathi = true             // user's own choice (मरा / EN)
    private var marathi = true                 // effective mode for this field
    private var symbols = false

    private var strip: LinearLayout? = null
    private var keysBox: LinearLayout? = null
    private var shiftKey: TextView? = null
    private val letterKeys = mutableListOf<Pair<TextView, Char>>()
    private val handler = Handler(Looper.getMainLooper())

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    // ---------------------------------------------------------- views

    override fun onCreateInputView(): View {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(0xFF202124.toInt())
            setPadding(dp(2), 0, dp(2), dp(4))
        }
        val s = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44))
        }
        strip = s
        root.addView(s)
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        keysBox = box
        root.addView(box)
        renderKeys()
        return root
    }

    private fun bg(color: Int, pressed: Int): StateListDrawable {
        fun shape(c: Int) = GradientDrawable().apply {
            setColor(c)
            cornerRadius = dp(6).toFloat()
        }
        return StateListDrawable().apply {
            addState(intArrayOf(android.R.attr.state_pressed), shape(pressed))
            addState(intArrayOf(), shape(color))
        }
    }

    private fun key(
        label: String,
        weight: Float,
        special: Boolean = false,
        onLong: (() -> Unit)? = null,
        onClick: () -> Unit
    ): TextView = TextView(this).apply {
        text = label
        textSize = 18f
        gravity = Gravity.CENTER
        setTextColor(Color.WHITE)
        background = bg(if (special) 0xFF2B2D30.toInt() else 0xFF3C4043.toInt(), 0xFF6B6F73.toInt())
        layoutParams = LinearLayout.LayoutParams(0, dp(46), weight).apply {
            setMargins(dp(2), dp(3), dp(2), dp(3))
        }
        isClickable = true
        setOnClickListener {
            performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
            safe { onClick() }
        }
        if (onLong != null) {
            setOnLongClickListener { safe { onLong() }; true }
        }
    }

    private var repeating = false
    private val repeatRunnable = object : Runnable {
        override fun run() {
            if (!repeating) return
            safe { backspace() }
            handler.postDelayed(this, 60)
        }
    }

    private fun stopRepeat() {
        repeating = false
        handler.removeCallbacks(repeatRunnable)
    }

    private fun safe(block: () -> Unit) {
        try {
            block()
        } catch (e: Exception) {
            buf.setLength(0)
            clearSuggestions()
        }
    }

    private fun backKey(weight: Float): TextView {
        return key("⌫", weight, true) { }.apply {
            setOnClickListener(null)
            setOnTouchListener { v, ev ->
                when (ev.action) {
                    MotionEvent.ACTION_DOWN -> {
                        v.isPressed = true
                        v.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
                        safe { backspace() }
                        stopRepeat()
                        repeating = true
                        handler.postDelayed(repeatRunnable, 400)
                    }
                    MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                        v.isPressed = false
                        stopRepeat()
                    }
                }
                true
            }
        }
    }

    private fun row(keys: List<View>): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        keys.forEach { addView(it) }
    }

    private fun letterKey(c: Char): TextView {
        val k = key(c.toString(), 1f) { onLetter(c) }
        letterKeys.add(k to c)
        return k
    }

    private fun renderKeys() {
        val box = keysBox ?: return
        stopRepeat()
        box.removeAllViews()
        letterKeys.clear()
        shiftKey = null
        if (symbols) renderSymbols(box) else renderLetters(box)
    }

    private fun renderLetters(box: LinearLayout) {
        val devDigits = "०१२३४५६७८९"
        box.addView(row("1234567890".map { d ->
            key(
                if (marathi) devDigits[d - '0'].toString() else d.toString(),
                1f, true,
                onLong = { commitRaw(d.toString()) }
            ) { onDigit(d) }
        }))
        box.addView(row("qwertyuiop".map { letterKey(it) }))
        box.addView(row("asdfghjkl".map { letterKey(it) }))

        val sk = key("⇧", 1.5f, true) { toggleShift() }
        shiftKey = sk
        box.addView(row(listOf(sk) + "zxcvbnm".map { letterKey(it) } + listOf(backKey(1.5f))))

        box.addView(row(listOf(
            key("?123", 1.3f, true) { finishWord(); symbols = true; renderKeys() },
            key(if (marathi) "मरा" else "EN", 1.3f, true) { toggleMode() },
            key("~", 1f) { onSymbol('~') },
            key(",", 1f) { commitRaw(",") },
            key("space", 2.6f) { commitRaw(" ") },
            key(".", 1f, onLong = { commitRaw("।") }) { commitRaw(".") },
            key("↵", 1.3f, true) { enterPressed() }
        )))
        refreshShift()
    }

    private fun renderSymbols(box: LinearLayout) {
        fun symRow(s: String) = row(s.map { c -> key(c.toString(), 1f) { onSymbol(c) } })
        box.addView(symRow("!@#\$%^&*()"))
        box.addView(symRow("~`_-+=|\\{}"))
        box.addView(symRow("[]\"':;<>?/"))
        box.addView(row(listOf(
            key("abc", 1.4f, true) { finishWord(); symbols = false; renderKeys() },
            key("।", 1f) { commitRaw("।") },
            key(",", 1f) { commitRaw(",") },
            key("space", 3f) { commitRaw(" ") },
            key(".", 1f) { commitRaw(".") },
            backKey(1.3f),
            key("↵", 1.4f, true) { enterPressed() }
        )))
    }

    private fun refreshShift() {
        letterKeys.forEach { (b, c) ->
            b.text = if (shiftState > 0) c.uppercaseChar().toString() else c.toString()
        }
        shiftKey?.apply {
            text = if (shiftState == 2) "⇧⇧" else "⇧"
            background = bg(
                if (shiftState > 0) 0xFF1A73E8.toInt() else 0xFF2B2D30.toInt(),
                0xFF6B6F73.toInt()
            )
        }
    }

    private fun toggleShift() {
        shiftState = when (shiftState) { 0 -> 1; 1 -> 2; else -> 0 }
        refreshShift()
    }

    // ---------------------------------------------------------- lifecycle

    override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
        super.onStartInputView(info, restarting)
        buf.setLength(0)
        clearSuggestions()
        shiftState = 0

        val type = info?.inputType ?: 0
        val cls = type and InputType.TYPE_MASK_CLASS
        val variation = type and InputType.TYPE_MASK_VARIATION
        val forceEnglish = cls == InputType.TYPE_CLASS_NUMBER ||
            cls == InputType.TYPE_CLASS_PHONE ||
            cls == InputType.TYPE_CLASS_DATETIME ||
            (cls == InputType.TYPE_CLASS_TEXT && (
                variation == InputType.TYPE_TEXT_VARIATION_PASSWORD ||
                variation == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD ||
                variation == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD ||
                variation == InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS ||
                variation == InputType.TYPE_TEXT_VARIATION_URI))
        val newMarathi = userMarathi && !forceEnglish
        if (newMarathi != marathi || symbols) {
            marathi = newMarathi
            symbols = false
            renderKeys()
        } else {
            refreshShift()
        }
    }

    override fun onFinishInputView(finishingInput: Boolean) {
        super.onFinishInputView(finishingInput)
        stopRepeat()
    }

    override fun onWindowHidden() {
        super.onWindowHidden()
        stopRepeat()
    }

    override fun onDestroy() {
        stopRepeat()
        handler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    override fun onFinishInput() {
        super.onFinishInput()
        buf.setLength(0)
        clearSuggestions()
    }

    override fun onUpdateSelection(
        oldSelStart: Int, oldSelEnd: Int, newSelStart: Int, newSelEnd: Int,
        candidatesStart: Int, candidatesEnd: Int
    ) {
        super.onUpdateSelection(
            oldSelStart, oldSelEnd, newSelStart, newSelEnd, candidatesStart, candidatesEnd
        )
        // the user moved the cursor elsewhere: the current word is finished
        if (buf.isNotEmpty() && (newSelStart != candidatesEnd || newSelEnd != candidatesEnd)) {
            buf.setLength(0)
            clearSuggestions()
            currentInputConnection?.finishComposingText()
        }
    }

    // ---------------------------------------------------------- typing

    private fun onLetter(c: Char) {
        val ch = if (shiftState > 0) c.uppercaseChar() else c
        if (marathi) appendBuf(ch) else currentInputConnection?.commitText(ch.toString(), 1)
        if (shiftState == 1) { shiftState = 0; refreshShift() }
    }

    private fun onDigit(d: Char) {
        if (marathi) appendBuf(d) else commitRaw(d.toString())
    }

    /** ~ ' ^ belong to the word (halant / apostrophe / anusvara); others end it. */
    private fun onSymbol(ch: Char) {
        if (marathi && (ch == '~' || ch == '\'' || ch == '^')) appendBuf(ch)
        else commitRaw(ch.toString())
    }

    private fun appendBuf(ch: Char) {
        buf.append(ch)
        renderComposing()
    }

    private fun renderComposing() {
        val ic = currentInputConnection ?: return
        val dev = Transliterator.convert(buf.toString())
        ic.setComposingText(dev, 1)
        showSuggestions(dev)
    }

    private fun finishWord() {
        if (buf.isNotEmpty()) {
            currentInputConnection?.finishComposingText()
            buf.setLength(0)
        }
        clearSuggestions()
    }

    private fun commitRaw(text: String) {
        finishWord()
        currentInputConnection?.commitText(text, 1)
    }

    private fun backspace() {
        if (buf.isNotEmpty()) {
            val t = Transliterator.trimForBackspace(buf.toString())
            buf.setLength(0)
            buf.append(t)
            if (buf.isEmpty()) {
                currentInputConnection?.setComposingText("", 1)
                currentInputConnection?.finishComposingText()
                clearSuggestions()
            } else {
                renderComposing()
            }
        } else {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DEL)
        }
    }

    private fun enterPressed() {
        finishWord()
        val opts = currentInputEditorInfo?.imeOptions ?: 0
        val action = opts and EditorInfo.IME_MASK_ACTION
        val noEnterAction = (opts and EditorInfo.IME_FLAG_NO_ENTER_ACTION) != 0
        if (!noEnterAction && action != EditorInfo.IME_ACTION_NONE &&
            action != EditorInfo.IME_ACTION_UNSPECIFIED
        ) {
            currentInputConnection?.performEditorAction(action)
        } else {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_ENTER)
        }
    }

    private fun toggleMode() {
        finishWord()
        userMarathi = !userMarathi
        marathi = userMarathi
        renderKeys()
    }

    // ---------------------------------------------------------- suggestions

    private fun clearSuggestions() {
        strip?.removeAllViews()
    }

    private fun showSuggestions(dev: String) {
        val s = strip ?: return
        s.removeAllViews()
        if (dev.isEmpty()) return
        (listOf(dev) + Transliterator.suggest(dev)).forEach { w -> s.addView(suggestionView(w)) }
    }

    private fun suggestionView(w: String): TextView = TextView(this).apply {
        text = w
        textSize = 20f
        gravity = Gravity.CENTER
        setTextColor(Color.WHITE)
        setPadding(dp(14), 0, dp(14), 0)
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.MATCH_PARENT
        )
        setOnClickListener { pick(w) }
    }

    private fun pick(word: String) {
        val ic = currentInputConnection ?: return
        ic.setComposingText(word, 1)
        ic.finishComposingText()
        buf.setLength(0)
        ic.commitText(" ", 1)
        clearSuggestions()
    }
}
"""
FILES['app/src/main/java/com/marathi/keyboard/SetupActivity.kt'] = r"""package com.marathi.keyboard

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class SetupActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val pad = (20 * resources.displayMetrics.density).toInt()
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad, pad, pad)
        }
        layout.addView(TextView(this).apply {
            textSize = 17f
            text = "मराठी लेखन कीबोर्ड v3.0 (की-तक्ता v1.07)\n\n" +
                "१) पहिले बटण दाबा आणि 'मराठी लेखन' चालू करा.\n" +
                "२) दुसरे बटण दाबा आणि 'मराठी लेखन' निवडा.\n" +
                "३) खालच्या चौकटीत टाइप करून पाहा.\n\n" +
                "उदा. namaskaar = नमस्कार, maraaThii = मराठी, swapn~ = स्वप्न्\n" +
                "'.' = पूर्णविराम, '.' जास्त वेळ दाबल्यास = '।'\n" +
                "?123 बटणाने सर्व चिन्हे मिळतात."
        })
        layout.addView(Button(this).apply {
            text = "१) कीबोर्ड चालू करा"
            setOnClickListener { startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)) }
        })
        layout.addView(Button(this).apply {
            text = "२) कीबोर्ड निवडा"
            setOnClickListener {
                (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager).showInputMethodPicker()
            }
        })
        layout.addView(EditText(this).apply {
            hint = "येथे टाइप करून पाहा"
            textSize = 20f
            minLines = 4
            gravity = android.view.Gravity.TOP
        })
        setContentView(ScrollView(this).apply { addView(layout) })
    }
}
"""
FILES['app/src/main/java/com/marathi/keyboard/Transliterator.kt'] = r"""package com.marathi.keyboard

/**
 * Marathi phonetic engine, a direct port of marathi-lekhan v1.07
 * (Roman key -> Devanagari). Case matters: t = त, T = ट, etc.
 */
object Transliterator {

    private class Entry(val type: Int, val a: String, val b: String)

    private const val VOWEL = 0
    private const val CONS = 1
    private const val EXTRA = 2

    private val dict: Map<String, Entry> = HashMap<String, Entry>().apply {
        fun v(k: String, independent: String, matra: String) { put(k, Entry(VOWEL, independent, matra)) }
        fun c(k: String, value: String) { put(k, Entry(CONS, value, "")) }
        fun x(k: String, value: String) { put(k, Entry(EXTRA, value, "")) }

        v("aa", "आ", "ा")
        v("ee", "ई", "ी"); v("ii", "ई", "ी"); v("I", "ई", "ी")
        v("oo", "ऊ", "ू"); v("uu", "ऊ", "ू"); v("U", "ऊ", "ू")
        v("ai", "ऐ", "ै"); v("ei", "ऐ", "ै")
        v("au", "औ", "ौ"); v("ou", "औ", "ौ")
        v("a^", "अं", "ं")
        v("aH", "अः", "ः")
        v("a", "अ", "")
        v("i", "इ", "ि")
        v("u", "उ", "ु")
        v("e", "ए", "े")
        v("A", "अ\u200Dॅ", "ॅ")
        v("o", "ओ", "ो")
        v("O", "ऑ", "ॉ")

        c("kSh", "क्ष"); c("jNj", "ज्ञ"); c("chh", "छ"); c("Ng", "ङ"); c("Nj", "ञ")
        c("Th", "ठ"); c("Dh", "ढ"); c("th", "थ"); c("dh", "ध"); c("ph", "फ"); c("bh", "भ")
        c("sh", "श"); c("kh", "ख"); c("gh", "घ"); c("jh", "झ"); c("ch", "च")
        c("Gy", "ज्ञ"); c("Tr", "त्र"); c("dny", "ज्ञ")
        c("k", "क"); c("g", "ग"); c("j", "ज")
        c("T", "ट"); c("D", "ड"); c("N", "ण")
        c("t", "त"); c("d", "द"); c("n", "न")
        c("p", "प"); c("f", "फ"); c("b", "ब"); c("m", "म")
        c("y", "य"); c("r", "र"); c("l", "ल"); c("v", "व"); c("w", "व")
        c("Sh", "ष"); c("s", "स"); c("h", "ह")
        c("X", "क्ष"); c("L", "ळ"); c("c", "च"); c("z", "झ"); c("Z", "झ")

        x("M", "ं"); x("MM", "ँ"); x("H", "ः"); x("AUM", "ॐ")
    }

    private val maxLen: Int = dict.keys.maxOf { it.length }

    fun convert(input: String): String {
        val out = StringBuilder()
        val n = input.length
        var i = 0
        var lastWasConsonant = false

        while (i < n) {
            val ch = input[i]

            // "~" = halant / syllable break
            if (ch == '~') {
                if (lastWasConsonant) { out.append('्'); lastWasConsonant = false }
                i++
                continue
            }
            // "q" = nukta after any consonant
            if (ch == 'q') {
                if (lastWasConsonant) out.append('\u093C')
                i++
                continue
            }
            if (ch in '0'..'9') {
                out.append(('\u0966'.code + (ch - '0')).toChar())
                lastWasConsonant = false
                i++
                continue
            }
            if (ch == 'R') {
                if (i + 1 < n && input[i + 1] == '~') {
                    out.append(if (lastWasConsonant) "्ऱ्" else "ऱ्")
                    lastWasConsonant = false
                    i += 2
                } else {
                    out.append(if (lastWasConsonant) "ृ" else "ऋ")
                    lastWasConsonant = false
                    i++
                }
                continue
            }

            var entry: Entry? = null
            var matchedLen = 0
            var len = maxLen
            while (len >= 1) {
                if (i + len <= n) {
                    val e = dict[input.substring(i, i + len)]
                    if (e != null) { entry = e; matchedLen = len; break }
                }
                len--
            }

            if (entry != null) {
                when (entry.type) {
                    VOWEL -> {
                        out.append(if (lastWasConsonant) entry.b else entry.a)
                        lastWasConsonant = false
                    }
                    CONS -> {
                        if (lastWasConsonant) out.append('्')
                        out.append(entry.a)
                        lastWasConsonant = true
                    }
                    else -> {
                        out.append(entry.a)
                        lastWasConsonant = false
                    }
                }
                i += matchedLen
            } else {
                out.append(ch)
                lastWasConsonant = false
                i++
            }
        }
        return out.toString()
    }

    /** Backspace: drop roman letters until the on-screen text is one char shorter. */
    fun trimForBackspace(buffer: String): String {
        val target = convert(buffer).length - 1
        var t = buffer
        while (t.isNotEmpty() && convert(t).length > target) t = t.dropLast(1)
        return t
    }

    private val words = listOf(
        "मराठी", "महाराष्ट्र", "नमस्कार", "धन्यवाद", "कसे", "कसा", "आहात", "आहे", "आहेत",
        "तुम्ही", "तुम्हाला", "आम्ही", "आपण", "काय", "कुठे", "केव्हा", "का", "मला", "मी",
        "तू", "तुझे", "माझे", "माझी", "आपले", "शुभेच्छा", "घर", "शाळा", "शिक्षक", "विद्यार्थी",
        "पुस्तक", "पाणी", "जेवण", "चहा", "आई", "बाबा", "भाऊ", "बहीण", "मित्र", "प्रेम", "आनंद",
        "आज", "उद्या", "काल", "सकाळ", "संध्याकाळ", "रात्र", "दिवस", "वेळ", "काम", "खूप", "थोडे",
        "नाही", "होय", "आणि", "पण", "किंवा", "म्हणून", "कारण", "पुणे", "मुंबई", "नाशिक",
        "नागपूर", "भारत", "सरकार", "शहर", "गाव", "रस्ता", "फोन", "कीबोर्ड", "संगणक", "माहिती",
        "प्रश्न", "उत्तर", "मदत", "कृपया", "क्षमस्व", "स्वागत", "सुंदर", "चांगले", "वाईट"
    )

    fun suggest(prefix: String): List<String> =
        if (prefix.isEmpty()) emptyList()
        else words.filter { it.startsWith(prefix) && it != prefix }.take(3)
}
"""
FILES['app/src/main/res/values/strings.xml'] = r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">मराठी लेखन</string>
</resources>
"""
FILES['app/src/main/res/xml/method.xml'] = r"""<?xml version="1.0" encoding="utf-8"?>
<input-method xmlns:android="http://schemas.android.com/apk/res/android">
    <subtype
        android:label="मराठी लेखन (फोनेटिक)"
        android:imeSubtypeLocale="mr_IN"
        android:imeSubtypeMode="keyboard" />
</input-method>
"""
FILES['build.gradle.kts'] = r"""plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "1.9.24" apply false
}
"""
FILES['gradle.properties'] = r"""org.gradle.jvmargs=-Xmx2g
android.useAndroidX=true
android.nonTransitiveRClass=true
"""
FILES['settings.gradle.kts'] = r"""pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositories { google(); mavenCentral() }
}
rootProject.name = "MarathiKeyboard"
include(":app")
"""

for path, content in FILES.items():
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("created", path)
