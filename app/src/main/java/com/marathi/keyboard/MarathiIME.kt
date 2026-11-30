package com.marathi.keyboard

import android.graphics.drawable.GradientDrawable
import android.inputmethodservice.InputMethodService
import android.view.Gravity
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MarathiIME : InputMethodService() {

    private val composing = StringBuilder()
    private var shift = false
    private var marathi = true
    private var strip: LinearLayout? = null
    private val letterKeys = mutableListOf<Pair<Button, Char>>()
    private var modeButton: Button? = null

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    override fun onCreateInputView(): View {
        letterKeys.clear()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(0xFF202124.toInt())
        }
        val s = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44))
        }
        strip = s
        root.addView(s)

        root.addView(row("1234567890".map { ch -> key(ch.toString(), 1f) { commitRaw(ch.toString()) } }))
        root.addView(row("qwertyuiop".map { letterKey(it) }))
        root.addView(row("asdfghjkl".map { letterKey(it) }))

        val shiftKey = key("⇧", 1.5f) { shift = !shift; refreshLabels() }
        val back = key("⌫", 1.5f) { backspace() }
        root.addView(row(listOf(shiftKey) + "zxcvbnm".map { letterKey(it) } + listOf(back)))

        val mode = key("मरा", 1.4f) { toggleMode() }
        modeButton = mode
        val enter = key("⏎", 1.5f) { enterPressed() }
        root.addView(row(listOf(
            mode,
            key(",", 1f) { commitRaw(",") },
            key("space", 3.5f) { commitRaw(" ") },
            key(".", 1f) { commitRaw(".") },
            key("।", 1f) { commitRaw("।") },
            enter
        )))
        refreshLabels()
        return root
    }

    override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
        super.onStartInputView(info, restarting)
        composing.clear()
        clearSuggestions()
    }

    override fun onFinishInput() {
        super.onFinishInput()
        composing.clear()
        clearSuggestions()
    }

    private fun row(keys: List<View>): LinearLayout =
        LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            keys.forEach { addView(it) }
        }

    private fun key(label: String, weight: Float, onClick: () -> Unit): Button =
        Button(this).apply {
            text = label
            isAllCaps = false
            textSize = 18f
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(0, 0, 0, 0)
            background = GradientDrawable().apply {
                setColor(0xFF3C4043.toInt())
                cornerRadius = dp(6).toFloat()
            }
            layoutParams = LinearLayout.LayoutParams(0, dp(48), weight).apply {
                setMargins(dp(2), dp(3), dp(2), dp(3))
            }
            setOnClickListener { onClick() }
        }

    private fun letterKey(c: Char): Button {
        val b = key(c.toString(), 1f) { onLetter(c) }
        letterKeys.add(b to c)
        return b
    }

    private fun refreshLabels() {
        letterKeys.forEach { (b, c) ->
            b.text = if (shift) c.uppercaseChar().toString() else c.toString()
        }
        modeButton?.text = if (marathi) "मरा" else "EN"
    }

    private fun onLetter(c: Char) {
        val ch = if (shift) c.uppercaseChar() else c
        if (marathi) {
            composing.append(ch)
            updateComposing()
        } else {
            currentInputConnection?.commitText(ch.toString(), 1)
        }
        if (shift) { shift = false; refreshLabels() }
    }

    private fun updateComposing() {
        val dev = Transliterator.convert(composing.toString())
        currentInputConnection?.setComposingText(dev, 1)
        showSuggestions(dev)
    }

    private fun finishWord() {
        if (composing.isNotEmpty()) {
            currentInputConnection?.finishComposingText()
            composing.clear()
        }
        clearSuggestions()
    }

    private fun commitRaw(text: String) {
        finishWord()
        currentInputConnection?.commitText(text, 1)
    }

    private fun backspace() {
        if (composing.isNotEmpty()) {
            composing.deleteCharAt(composing.length - 1)
            if (composing.isEmpty()) {
                currentInputConnection?.setComposingText("", 1)
                currentInputConnection?.finishComposingText()
                clearSuggestions()
            } else {
                updateComposing()
            }
        } else {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DEL)
        }
    }

    private fun enterPressed() {
        finishWord()
        val ei = currentInputEditorInfo
        val action = (ei?.imeOptions ?: 0) and EditorInfo.IME_MASK_ACTION
        val noEnterAction = ((ei?.imeOptions ?: 0) and EditorInfo.IME_FLAG_NO_ENTER_ACTION) != 0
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
        marathi = !marathi
        refreshLabels()
    }

    private fun clearSuggestions() {
        strip?.removeAllViews()
    }

    private fun showSuggestions(dev: String) {
        val s = strip ?: return
        s.removeAllViews()
        val list = listOf(dev) + Transliterator.suggest(dev)
        list.forEach { w -> s.addView(suggestionView(w)) }
    }

    private fun suggestionView(w: String): TextView =
        TextView(this).apply {
            text = w
            textSize = 20f
            setTextColor(0xFFFFFFFF.toInt())
            gravity = Gravity.CENTER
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
        composing.clear()
        ic.commitText(" ", 1)
        clearSuggestions()
    }
}
