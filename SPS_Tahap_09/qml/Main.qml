import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
    id: win
    visible: true; width: 1250; height: 900; title: "E-Nose Signal Processing Lab"
    property var records: []
    property var channels: []
    function selectDataset() { records = backend.recordings(ds.currentText); rec.currentIndex = records.length ? 0 : -1; selectRecord() }
    function selectRecord() { channels = rec.currentIndex >= 0 && rec.currentIndex < records.length ? backend.channels(records[rec.currentIndex].index) : []; ch.currentIndex=channels.length ? 0 : -1 }
    function run() { if(rec.currentIndex>=0 && ch.currentIndex>=0) backend.process(records[rec.currentIndex].index,ch.currentIndex,method.currentText,m.value,Number(fc.text),ord.value,Number(sigma.text),base.currentText,windowBox.currentText,eng.currentText) }
    Component.onCompleted: { selectDataset(); run() }
    header: ToolBar { Label { anchors.centerIn: parent; text: "E-Nose Signal Processing Lab  |  SPS Stage 09"; font.pixelSize: 20 } }
    RowLayout {
        anchors.fill: parent; anchors.margins: 16; spacing: 16
        ScrollView {
            Layout.preferredWidth: 290; Layout.fillHeight: true; contentWidth: availableWidth
            ColumnLayout {
                width: 270
                Label { text: "Dataset" }
                ComboBox { id: ds; Layout.fillWidth:true; model: backend.datasets; onActivated: win.selectDataset() }
                Label { text:"Recording" }
                ComboBox { id:rec; Layout.fillWidth:true; model:win.records; textRole:"name"; onActivated:win.selectRecord() }
                Label { text:"Channel" }
                ComboBox { id:ch; Layout.fillWidth:true; model:win.channels }
                Label { text:"Engine" }
                ComboBox { id:eng; Layout.fillWidth:true; model:backend.rustAvailable ? ["Python","Rust"] : ["Python"] }
                Label { text:"Baseline" }
                ComboBox { id:base; Layout.fillWidth:true; model:["None","Initial mean (10 samples)"] }
                Label { text:"Filter" }
                ComboBox { id:method; Layout.fillWidth:true; model:["Raw","Moving average","Gaussian","Savitzky-Golay","FIR low-pass","IIR causal","IIR zero-phase","Median","Hampel","IIR high-pass"]; currentIndex:1 }
                Label { text:"Odd window (3–501)" }
                SpinBox { id:m; from:3; to:501; value:21; stepSize:2; editable:true }
                Label { text:"Cutoff (cycles/sample)" }
                TextField { id:fc; text:"0.05"; validator:DoubleValidator { bottom:0.001; top:0.499 } }
                Label { text:"IIR order" }
                SpinBox { id:ord; from:1; to:8; value:2 }
                Label { text:"Gaussian sigma" }
                TextField { id:sigma; text:"3"; validator:DoubleValidator { bottom:0.01; top:100 } }
                Label { text:"Spectral window" }
                ComboBox { id:windowBox; Layout.fillWidth:true; model:["hann","boxcar","hamming","blackman"] }
                Button { text:"Process signal"; Layout.fillWidth:true; onClicked:win.run() }
                Label { Layout.fillWidth:true; wrapMode:Text.Wrap; text:backend.status }
                Label { Layout.fillWidth:true; wrapMode:Text.Wrap; text:"Offline analysis. Invalid values and gaps are excluded; no fabricated sampling rate." }
            }
        }
        ColumnLayout {
            Layout.fillWidth:true; Layout.fillHeight:true
            Image { Layout.fillWidth:true; Layout.fillHeight:true; source:backend.plotUrl; fillMode:Image.PreserveAspectFit; cache:false }
            ScrollView { Layout.fillWidth:true; Layout.preferredHeight:230; TextArea { text:backend.details; readOnly:true; wrapMode:TextEdit.Wrap } }
        }
    }
}
