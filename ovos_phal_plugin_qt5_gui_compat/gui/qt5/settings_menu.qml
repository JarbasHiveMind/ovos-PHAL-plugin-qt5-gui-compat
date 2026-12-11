/*
 * Copyright 2018 Aditya Mehra <aix.m@outlook.com>
 * Ported to Qt5 from OpenVoiceOS/mycroft-gui-qt6 application/shell/qml/settings.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *    http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import QtQuick 2.12
import QtQuick.Layouts 1.12
import QtQuick.Controls 2.12 as Controls
import org.kde.kirigami 2.5 as Kirigami
import Mycroft 1.0 as Mycroft

Mycroft.Delegate {
    id: settingsMenu

    ColumnLayout {
        anchors.fill: parent
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Heading {
            level: 1
            text: qsTr("Settings")
            Layout.fillWidth: true
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Wi-Fi")
            onClicked: Mycroft.MycroftController.sendRequest("ovos.phal.wifi.plugin.user.activated", {})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Next wallpaper")
            onClicked: Mycroft.MycroftController.sendRequest("ovos.wallpaper.manager.change.wallpaper", {})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("SSH")
            onClicked: Mycroft.MycroftController.sendRequest("mycroft.device.settings.ssh", {})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("About")
            onClicked: Mycroft.MycroftController.sendRequest("mycroft.device.settings.about", {})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Reboot")
            onClicked: Mycroft.MycroftController.sendRequest("system.reboot", {"display": true})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Shutdown")
            onClicked: Mycroft.MycroftController.sendRequest("system.shutdown", {"display": true})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Home")
            onClicked: Mycroft.MycroftController.sendRequest("system.display.homescreen", {})
        }
    }
}
