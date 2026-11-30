package com.marathi.keyboard

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class SetupActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val pad = (24 * resources.displayMetrics.density).toInt()
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad, pad, pad)
        }
        layout.addView(TextView(this).apply {
            textSize = 18f
            text = "मराठी फोनेटिक कीबोर्ड\n\n१) खालील पहिले बटण दाबा आणि 'मराठी कीबोर्ड' चालू करा.\n२) दुसरे बटण दाबा आणि 'मराठी कीबोर्ड' निवडा.\n\nउदा. mi = मि, mee = मी, Sh = ष, M = ं"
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
        setContentView(layout)
    }
}
