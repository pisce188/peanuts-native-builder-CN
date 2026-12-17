// Peanuts Native Builder localization layer (Simplified Chinese overlay).
// Tr.t("English") returns the translated text while the effective language is
// zh_CN, and returns the source unchanged for English or unknown strings.
// Dynamic sentences are translated by pattern rules whose captured parts are
// translated too (for example a game or message embedded in a sentence).
pragma Singleton
import QtQuick

QtObject {
    id: tr

    // "system", "zh_CN" or "en"; stored in the builder settings as prefs.lang.
    property string mode: "system"

    readonly property string systemLanguage: {
        var name = String(Qt.locale().name || "").toLowerCase()
        return name.indexOf("zh") === 0 ? "zh_CN" : "en"
    }

    readonly property string language: mode === "zh_CN" ? "zh_CN" : mode === "en" ? "en" : systemLanguage

    function t(source) {
        if (source === undefined || source === null)
            return ""
        return translate(String(source), 2)
    }

    function translate(text, depth) {
        if (language !== "zh_CN")
            return text
        var exact = ZhDict.exact
        if (Object.prototype.hasOwnProperty.call(exact, text))
            return exact[text]
        var rules = ZhDict.patterns
        for (var i = 0; i < rules.length; ++i) {
            var pattern = rules[i][0]
            pattern.lastIndex = 0
            var matched = pattern.exec(text)
            if (matched === null)
                continue
            var replacement = rules[i][1]
            return replacement.replace(/\$(\d+)|\$\$/g, function(all, number) {
                if (number === undefined)
                    return "$"
                var index = parseInt(number, 10)
                var value = index === 0 ? matched[0] : (index < matched.length ? matched[index] : all)
                if (value === undefined || value === null)
                    return ""
                if (index === 0 || depth <= 0 || value === text)
                    return String(value)
                return translate(String(value), depth - 1)
            })
        }
        return text
    }
}
