/*
 * Copyright 2018 Aditya Mehra <aix.m@outlook.com>
 * Ported to Qt5 from OpenVoiceOS/mycroft-gui-qt6 application/shell/qml/settings,
 * restyled as a page of ovos-gui-plugin-shell-companion.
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

Item {
    id: wifiSettings
    anchors.fill: parent
    z: 2
    property string selectedSsid: ""
    property bool selectedSecured: false

    ColumnLayout {
        anchors.fill: parent
        spacing: Kirigami.Units.smallSpacing

        Kirigami.Heading {
            level: 1
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            font.bold: true
            text: qsTr("Wi-Fi")
            color: Kirigami.Theme.textColor
        }
        Kirigami.Heading {
            level: 3
            Layout.fillWidth: true
            elide: Text.ElideRight
            text: sessionData.ssid.length > 0
                  ? qsTr("Connected: ") + sessionData.ssid + "  " + sessionData.ip
                  : qsTr("Not connected")
        }
        Kirigami.Heading {
            level: 4
            Layout.fillWidth: true
            visible: sessionData.wifi_status.length > 0
            text: sessionData.wifi_status
        }
        RowLayout {
            Layout.fillWidth: true
            Controls.Button {
                text: qsTr("Scan")
                onClicked: Mycroft.MycroftController.sendRequest("ovos.phal.nm.scan", {})
            }
            Controls.Button {
                text: qsTr("Disconnect")
                enabled: sessionData.ssid.length > 0
                onClicked: Mycroft.MycroftController.sendRequest("ovos.phal.nm.disconnect",
                                                                 {"connection_name": sessionData.ssid})
            }
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: sessionData.networks
            delegate: Controls.ItemDelegate {
                width: parent ? parent.width : 0
                text: (model.secured ? "\uD83D\uDD12 " : "") + model.ssid
                highlighted: model.ssid === wifiSettings.selectedSsid
                onClicked: {
                    wifiSettings.selectedSsid = model.ssid
                    wifiSettings.selectedSecured = model.secured
                    if (!model.secured) {
                        Mycroft.MycroftController.sendRequest("ovos.phal.nm.connect.open.network",
                                                              {"connection_name": model.ssid})
                    } else {
                        password.forceActiveFocus()
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            visible: wifiSettings.selectedSecured
            Controls.TextField {
                id: password
                Layout.fillWidth: true
                echoMode: TextInput.Password
                placeholderText: qsTr("Password for ") + wifiSettings.selectedSsid
            }
            Controls.Button {
                text: qsTr("Connect")
                onClicked: Mycroft.MycroftController.sendRequest("ovos.phal.nm.connect",
                    {"connection_name": wifiSettings.selectedSsid, "password": password.text,
                     "security_type": "secured"})
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Controls.Button {
                text: qsTr("Back")
                icon.name: "go-previous"
                onClicked: Mycroft.MycroftController.sendRequest("mycroft.device.settings", {})
            }
        }
    }
}
