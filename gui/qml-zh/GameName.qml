// Peanuts Native Builder 简体中文覆盖层（pisce188/peanuts-native-builder-CN）：
// 游戏名：按 title ID 取游戏清单里的名字（.nup、dump 文件夹的名字可能是韩版、日版标题），
// 主行按语言显示（中文），其下用小字给出英文原名；英文界面下原文相同，不显示第二行。
import QtQuick
import "GameNames.js" as GameNames

Column {
    id: gameName

    property string name: ""
    property string app: ""

    readonly property string english: GameNames.english(app, name)
    // 少数游戏名与界面词条同名，中文名由 GameNames.own() 直接给出，不走词表。
    readonly property string own: GameNames.own(app)
    property string style: "label"

    spacing: 1

    Words {
        id: primary
        width: parent.width
        style: gameName.style
        text: Tr.t(gameName.own !== "" ? gameName.own : gameName.english)
        wrapMode: Text.NoWrap
        elide: Text.ElideRight
        Accessible.ignored: true
    }
    Text {
        width: parent.width
        visible: primary.text !== gameName.english
        text: gameName.english
        font.family: Look.sans
        font.pixelSize: 12
        color: Look.text2
        wrapMode: Text.NoWrap
        elide: Text.ElideRight
        textFormat: Text.PlainText
        Accessible.ignored: true
    }
}
