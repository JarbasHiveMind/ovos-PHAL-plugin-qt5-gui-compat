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
    id: aboutSettings

    ColumnLayout {
        anchors.fill: parent
    ListView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: sessionData.packages
        header: ColumnLayout {
            width: parent.width
            Kirigami.Heading {
                level: 3
                Layout.fillWidth: true
                text: qsTr("Hostname: ") + sessionData.hostname
            }
            Kirigami.Heading {
                level: 3
                Layout.fillWidth: true
                text: qsTr("IP address: ") + sessionData.ip
            }
            Kirigami.Heading {
                level: 4
                Layout.fillWidth: true
                text: qsTr("Software versions")
            }
        }
        delegate: Controls.ItemDelegate {
            width: parent ? parent.width : 0
            text: model.name + "  " + model.version
        }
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
                text: qsTr("About")
                Layout.fillWidth: true
            }
        }
    }
}
