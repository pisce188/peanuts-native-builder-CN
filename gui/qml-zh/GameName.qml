// Peanuts Native Builder 简体中文覆盖层（pisce188/peanuts-native-builder-CN）：
// 游戏名：主行按语言显示（中文），其下用小字给出英文原名；英文界面下原文相同，不显示第二行。
import QtQuick

Column {
    id: gameName

    property string name: ""
    property string style: "label"

    spacing: 1

    Words {
        id: primary
        width: parent.width
        style: gameName.style
        text: Tr.t(gameName.name)
        wrapMode: Text.NoWrap
        elide: Text.ElideRight
        Accessible.ignored: true
    }
    Text {
        width: parent.width
        visible: primary.text !== gameName.name
        text: gameName.name
        font.family: Look.sans
        font.pixelSize: 12
        color: Look.text2
        wrapMode: Text.NoWrap
        elide: Text.ElideRight
        textFormat: Text.PlainText
        Accessible.ignored: true
    }
}
