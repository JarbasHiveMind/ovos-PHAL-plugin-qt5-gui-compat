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
    id: sshSettings
    property string status: sessionData.ssh_status

    ColumnLayout {
        anchors.fill: parent
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Heading {
            level: 3
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: qsTr("By enabling SSH Mode, anyone can access, change or delete anything on this device by connecting to it via another device.")
        }
        Kirigami.Heading {
            level: 3
            Layout.fillWidth: true
            visible: sshSettings.status.length > 0
            text: sshSettings.status
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Enable SSH")
            onClicked: Mycroft.MycroftController.sendRequest("system.ssh.enable", {"display": false})
        }
        Controls.Button {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            text: qsTr("Disable SSH")
            onClicked: Mycroft.MycroftController.sendRequest("system.ssh.disable", {"display": false})
        }

        RowLayout {
            Layout.fillWidth: true
            Controls.Button {
                text: qsTr("Back")
                icon.name: "go-previous"
                onClicked: Mycroft.MycroftController.sendRequest("mycroft.device.settings", {})
            }
            Kirigami.Heading {
                level: 2
                text: qsTr("SSH Settings")
                Layout.fillWidth: true
            }
        }
    }
}
