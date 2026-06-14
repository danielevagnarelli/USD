"""
app.py

PySide6 user interface for the USD Variant Switcher.

This is the ONLY file that knows about Qt. All USD logic lives in
usd_inspector.py and is called from here — the UI is just plumbing that
wires tested functions to buttons, dropdowns, and a display panel.

Run from the project root:
    python main.py
"""

import os
import sys

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QComboBox, QLabel,
    QVBoxLayout, QHBoxLayout, QScrollArea, QTextEdit, QFileDialog,
    QMessageBox, QFrame,
)
from PySide6.QtCore import Qt

# Import the tested USD logic. These functions know nothing about Qt.
from usd_inspector import (
    open_stage,
    find_variant_sets,
    set_variant_selection,
    describe_variant_effects,
    save_stage,
)


# ---------------------------------------------------------------------------
# Styling — a dark theme with a cold-teal accent.
# QSS is Qt's stylesheet language: CSS-like rules targeting widget classes
# and object names. Kept in one place so the look is easy to adjust.
# ---------------------------------------------------------------------------
ACCENT = "#2dd4bf"        # cold teal
ACCENT_DIM = "#1b8a7d"    # darker teal for pressed/secondary
BG = "#1e1f22"            # window background
PANEL = "#27282c"         # raised panels / cards
PANEL_HI = "#2f3136"      # hover
BORDER = "#3a3c42"        # subtle borders
TEXT = "#e4e6eb"          # primary text
TEXT_DIM = "#9aa0a6"      # secondary text

STYLESHEET = f"""
QMainWindow, QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}}

/* Buttons */
QPushButton {{
    background-color: {ACCENT};
    color: #06201c;
    border: none;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #34e7d1;
}}
QPushButton:pressed {{
    background-color: {ACCENT_DIM};
}}
QPushButton:disabled {{
    background-color: {BORDER};
    color: {TEXT_DIM};
}}

/* Variant set "cards" */
QFrame#variantCard {{
    background-color: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
}}
QFrame#variantCard:hover {{
    border: 1px solid {ACCENT_DIM};
}}

/* Dropdowns */
QComboBox {{
    background-color: {BG};
    border: 1px solid {BORDER};
    border-radius: 5px;
    padding: 5px 8px;
    color: {TEXT};
}}
QComboBox:hover {{
    border: 1px solid {ACCENT};
}}
/* Intentionally NOT styling ::drop-down or ::down-arrow. Overriding the
   drop-down sub-control suppresses Qt's native arrow on most platform
   styles, leaving an empty box. Leaving it unstyled keeps a reliable,
   always-visible arrow; the teal border and hover still make the combo
   box read clearly as interactive. */
QComboBox QAbstractItemView {{
    background-color: {PANEL};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT_DIM};
    selection-color: {TEXT};
    outline: none;
}}

/* Effects panel — monospace so values align */
QTextEdit {{
    background-color: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 10px;
    color: {TEXT};
    font-family: "Cascadia Code", "Consolas", "Menlo", monospace;
    font-size: 12px;
}}

/* Scroll area */
QScrollArea {{
    border: none;
}}
QScrollBar:vertical {{
    background: {BG};
    width: 10px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 5px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT_DIM};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

/* Section header labels */
QLabel#sectionHeader {{
    font-size: 14px;
    font-weight: 700;
    color: {TEXT};
}}
QLabel#cardTitle {{
    font-size: 13px;
    font-weight: 700;
    color: {ACCENT};
}}
QLabel#cardPath {{
    color: {TEXT_DIM};
    font-size: 11px;
}}
QLabel#fileLabel {{
    color: {TEXT_DIM};
}}
"""


class VariantSwitcher(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("USD Variant Switcher")
        self.resize(1180, 680)
        self.setMinimumSize(960, 560)

        # Application state
        self.stage = None          # the currently open USD stage
        self.current_path = None   # path of the open file

        self._build_ui()

    # -----------------------------------------------------------------
    # UI construction
    # -----------------------------------------------------------------
    def _build_ui(self):
        """Assemble the window: a toolbar on top, a split panel below."""
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(14)

        # --- Toolbar row: Open / Save buttons + filename label ---
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.open_btn = QPushButton("Open USD…")
        self.open_btn.clicked.connect(self.on_open)
        toolbar.addWidget(self.open_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.on_save)
        self.save_btn.setEnabled(False)  # nothing to save until a file is open
        toolbar.addWidget(self.save_btn)

        self.file_label = QLabel("No file loaded")
        self.file_label.setObjectName("fileLabel")
        toolbar.addWidget(self.file_label)

        toolbar.addStretch()  # push everything to the left
        root_layout.addLayout(toolbar)

        # --- Main split: variant controls (left) | effects (right) ---
        split = QHBoxLayout()
        split.setSpacing(14)

        # Left: a scroll area that will hold one row per variant set
        left_label = QLabel("Variant Sets")
        left_label.setObjectName("sectionHeader")

        self.controls_container = QWidget()
        self.controls_layout = QVBoxLayout(self.controls_container)
        self.controls_layout.setAlignment(Qt.AlignTop)
        self.controls_layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.controls_container)
        scroll.setMinimumWidth(320)

        left_column = QVBoxLayout()
        left_column.setSpacing(8)
        left_column.addWidget(left_label)
        left_column.addWidget(scroll)

        # Right: a read-only text area describing what the selection changes
        right_label = QLabel("What the current selection changes")
        right_label.setObjectName("sectionHeader")

        self.effects_view = QTextEdit()
        self.effects_view.setReadOnly(True)

        right_column = QVBoxLayout()
        right_column.setSpacing(8)
        right_column.addWidget(right_label)
        right_column.addWidget(self.effects_view)

        split.addLayout(left_column, 1)
        split.addLayout(right_column, 2)
        root_layout.addLayout(split)

    # -----------------------------------------------------------------
    # Actions (slots)
    # -----------------------------------------------------------------
    def on_open(self):
        """Open-file dialog -> load stage -> populate variant controls."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open USD file",
            "",
            "USD files (*.usd *.usda *.usdc *.usdz);;All files (*)",
        )
        if not path:
            return  # user cancelled

        stage = open_stage(path)
        if stage is None:
            QMessageBox.critical(
                self, "Could not open file",
                f"USD was unable to open:\n{path}\n\n"
                "The file may be missing, malformed, or depend on a layer "
                "that cannot be found."
            )
            return

        self.stage = stage
        self.current_path = path
        self.file_label.setText(path)
        self.save_btn.setEnabled(True)

        self._populate_controls()

    def on_save(self):
        """Write current variant selections back to the file."""
        if self.stage is None:
            return
        try:
            save_stage(self.stage)
            QMessageBox.information(
                self, "Saved", "Variant selections written to file."
            )
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))

    # -----------------------------------------------------------------
    # Populating the variant controls
    # -----------------------------------------------------------------
    def _populate_controls(self):
        """Clear and rebuild the left panel from the open stage."""
        self._clear_layout(self.controls_layout)

        sets = find_variant_sets(self.stage)

        if not sets:
            self.controls_layout.addWidget(QLabel("No variant sets in this file."))
            self.effects_view.clear()
            return

        for s in sets:
            self.controls_layout.addWidget(self._make_variant_row(s))

        # Show effects for the first set by default
        self._show_effects(sets[0]["prim_path"], sets[0]["set_name"])

    def _make_variant_row(self, variant_info):
        """
        Build one labelled dropdown for a single variant set.
        variant_info is a dict from find_variant_sets().
        """
        prim_path = variant_info["prim_path"]
        set_name = variant_info["set_name"]

        frame = QFrame()
        frame.setObjectName("variantCard")
        layout = QVBoxLayout(frame)
        layout.setSpacing(6)

        # Label: which prim and which set
        header = QLabel(f"{set_name}")
        header.setObjectName("cardTitle")
        layout.addWidget(header)

        sub = QLabel(prim_path)
        sub.setObjectName("cardPath")
        layout.addWidget(sub)

        # Dropdown of options
        combo = QComboBox()
        combo.addItems(variant_info["options"])
        combo.setCurrentText(variant_info["selected"])

        # When the user changes this dropdown, update the stage and effects.
        # The lambda captures THIS row's prim_path and set_name.
        combo.currentTextChanged.connect(
            lambda value, p=prim_path, n=set_name: self.on_variant_changed(p, n, value)
        )
        layout.addWidget(combo)

        return frame

    # -----------------------------------------------------------------
    # Reacting to a dropdown change
    # -----------------------------------------------------------------
    def on_variant_changed(self, prim_path, set_name, value):
        """A dropdown changed: apply it to the stage and refresh the effects."""
        if self.stage is None:
            return
        set_variant_selection(self.stage, prim_path, set_name, value)
        self._show_effects(prim_path, set_name)

    def _show_effects(self, prim_path, set_name):
        """Describe what the given variant set changes, in the right panel.

        The currently selected option is marked so changing a dropdown
        produces a visible response in this panel.
        """
        effects = describe_variant_effects(self.stage, prim_path, set_name)
        if effects is None:
            self.effects_view.setPlainText("Could not inspect this variant set.")
            return

        # Find which option is currently active on the stage.
        prim = self.stage.GetPrimAtPath(prim_path)
        current = ""
        if prim.IsValid():
            vset = prim.GetVariantSets().GetVariantSet(set_name)
            if vset:
                current = vset.GetVariantSelection()

        lines = [f"{prim_path}  —  {set_name}", ""]

        if not effects["changes"]:
            lines.append("No differing properties detected across options.")
        else:
            for change in effects["changes"]:
                lines.append(f"{change['prim']}")
                lines.append(f"    .{change['property']}")
                for option, val in change["values"].items():
                    marker = "   <- current" if option == current else ""
                    lines.append(f"        {option:<12} -> {val}{marker}")
                lines.append("")

        self.effects_view.setPlainText("\n".join(lines))

    # -----------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------
    @staticmethod
    def _clear_layout(layout):
        """Remove and delete every widget currently in a layout."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    window = VariantSwitcher()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
