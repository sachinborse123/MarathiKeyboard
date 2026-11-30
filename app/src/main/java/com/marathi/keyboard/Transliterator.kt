package com.marathi.keyboard

/** Roman -> Devanagari phonetic converter. */
object Transliterator {

    private val consonants = mapOf(
        "ksh" to "क्ष", "dny" to "ज्ञ", "gy" to "ज्ञ", "chh" to "छ",
        "kh" to "ख", "gh" to "घ", "ch" to "च", "jh" to "झ",
        "Th" to "ठ", "Dh" to "ढ", "th" to "थ", "dh" to "ध",
        "ph" to "फ", "bh" to "भ", "sh" to "श", "Sh" to "ष",
        "k" to "क", "g" to "ग", "c" to "च", "j" to "ज",
        "T" to "ट", "D" to "ड", "N" to "ण",
        "t" to "त", "d" to "द", "n" to "न",
        "p" to "प", "f" to "फ", "b" to "ब", "m" to "म",
        "y" to "य", "r" to "र", "l" to "ल", "L" to "ळ",
        "v" to "व", "w" to "व", "s" to "स", "S" to "ष", "h" to "ह",
        "q" to "क", "x" to "क्स", "z" to "ज"
    )

    // independent form to matra (vowel sign)
    private val vowels = mapOf(
        "aa" to ("आ" to "ा"), "A" to ("आ" to "ा"),
        "ii" to ("ई" to "ी"), "ee" to ("ई" to "ी"), "I" to ("ई" to "ी"),
        "uu" to ("ऊ" to "ू"), "oo" to ("ऊ" to "ू"), "U" to ("ऊ" to "ू"),
        "ai" to ("ऐ" to "ै"), "au" to ("औ" to "ौ"),
        "a" to ("अ" to ""), "i" to ("इ" to "ि"), "u" to ("उ" to "ु"),
        "e" to ("ए" to "े"), "o" to ("ओ" to "ो")
    )

    private const val HALANT = "्"

    fun convert(s: String): String {
        val out = StringBuilder()
        var afterConsonant = false
        var i = 0
        while (i < s.length) {
            var matched = false

            for (len in 3 downTo 1) {
                if (i + len > s.length) continue
                val piece = s.substring(i, i + len)
                val c = consonants[piece]
                if (c != null) {
                    if (afterConsonant) out.append(HALANT)
                    out.append(c)
                    afterConsonant = true
                    i += len
                    matched = true
                    break
                }
            }
            if (matched) continue

            for (len in 2 downTo 1) {
                if (i + len > s.length) continue
                val piece = s.substring(i, i + len)
                val v = vowels[piece]
                if (v != null) {
                    out.append(if (afterConsonant) v.second else v.first)
                    afterConsonant = false
                    i += len
                    matched = true
                    break
                }
            }
            if (matched) continue

            val ch = s[i]
            when (ch) {
                'M' -> out.append("ं")
                'H' -> out.append("ः")
                else -> out.append(ch)
            }
            afterConsonant = false
            i++
        }
        return out.toString()
    }

    val words = listOf(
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
