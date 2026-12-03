"""Settings tab: appearance, how the service behaves, and where things are."""

from __future__ import annotations

from PyQt6.QtCore import QSettings, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lovingcool_control.core.device import user_config_dir

THEME_LABELS = [("auto", "Follow system"), ("light", "Light"), ("dark", "Dark")]


class SettingsPage(QWidget):
    theme_changed = pyqtSignal(str)

    def __init__(self, bridge=None):
        super().__init__()
        self.bridge = bridge
        self._settings = QSettings("lovingcool-control", "lovingcool-control")
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        look = QGroupBox("Appearance")
        f = QFormLayout(look)
        self.theme = QComboBox()
        for key, label in THEME_LABELS:
            self.theme.addItem(label, key)
        current = self._settings.value("ui/theme", "auto")
        self.theme.setCurrentIndex(max(0, self.theme.findData(current)))
        self.theme.currentIndexChanged.connect(self._on_theme)
        f.addRow("Theme:", self.theme)
        root.addWidget(look)

        screen = QGroupBox("Screen")
        sl = QVBoxLayout(screen)
        self.restore_after_sleep = QCheckBox("Bring the screen back after the computer wakes from sleep")
        self.restore_after_sleep.setToolTip(
            "The cooler is reset when the computer sleeps. With this on, the background service reconnects "
            "on wake and shows what was on screen before.")
        self.restore_after_sleep.setChecked(True)
        self.restore_after_sleep.setEnabled(False)   # until the service has said what it's set to
        self.restore_after_sleep.toggled.connect(self._on_restore_after_sleep)
        sl.addWidget(self.restore_after_sleep)
        root.addWidget(screen)

        files = QGroupBox("Files")
        f2 = QFormLayout(files)
        path = QLabel(str(user_config_dir()))
        f2.addRow("Settings and scenes:", path)
        open_btn = QPushButton("Open folder")
        open_btn.clicked.connect(self._open_config)
        f2.addRow("", open_btn)
        root.addWidget(files)
        root.addStretch()

        if bridge is not None:
            bridge.status_changed.connect(self._on_status)

    def _on_status(self, st: dict) -> None:
        value = (st.get("settings") or {}).get("restore_after_sleep")
        if value is None:
            self.restore_after_sleep.setEnabled(False)
            return
        self.restore_after_sleep.setEnabled(True)
        if value != self.restore_after_sleep.isChecked():
            self.restore_after_sleep.blockSignals(True)
            self.restore_after_sleep.setChecked(value)
            self.restore_after_sleep.blockSignals(False)

    def _on_restore_after_sleep(self, on: bool) -> None:
        if self.bridge is not None:
            self.bridge.call({"cmd": "settings", "restore_after_sleep": on}, lambda _r: self.bridge.refresh())

    def _on_theme(self) -> None:
        key = self.theme.currentData()
        self._settings.setValue("ui/theme", key)
        self.theme_changed.emit(key)

    def _open_config(self) -> None:
        user_config_dir().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(user_config_dir())))
