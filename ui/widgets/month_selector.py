from datetime import date

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QComboBox, QLabel, QDialog,
    QDialogButtonBox,
)
from PySide6.QtCore import Signal

from models.calendar_de import MONTHS_DE, month_label
from .big_stepper import BigStepper

# Wie viele Monate vor/nach dem heutigen die Liste direkt anbietet.
# Aeltere Monate gelten als archiviert, weiter entfernte sind ueber
# "Anderer Monat..." erreichbar.
MONTHS_BACK = 3
MONTHS_AHEAD = 3

OTHER_MONTH_TEXT = "Anderer Monat ..."


def add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    """Monatsarithmetik ueber Jahresgrenzen: (2026, 12) + 1 -> (2027, 1)."""
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def month_window(today: date | None = None,
                 back: int = MONTHS_BACK,
                 ahead: int = MONTHS_AHEAD) -> list[tuple[int, int]]:
    """Fortlaufende Monate von `back` Monaten vor bis `ahead` Monaten nach
    dem heutigen Monat (jahresuebergreifend)."""
    today = today or date.today()
    return [add_months(today.year, today.month, d)
            for d in range(-back, ahead + 1)]


class OtherMonthDialog(QDialog):
    """Umweg fuer Monate ausserhalb der Liste (Archiv oder ferne Zukunft)."""

    def __init__(self, year: int, month: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Anderen Monat oeffnen")

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Monat ausserhalb der Liste oeffnen\n"
            "(archivierte oder weit in der Zukunft liegende Monate):"))

        row = QHBoxLayout()
        row.addWidget(QLabel("Monat:"))
        self.month_combo = QComboBox()
        for m in range(1, 13):
            self.month_combo.addItem(MONTHS_DE[m], m)
        self.month_combo.setCurrentIndex(month - 1)
        row.addWidget(self.month_combo)
        row.addSpacing(12)
        row.addWidget(QLabel("Jahr:"))
        self.year_stepper = BigStepper("Jahr", year, 2000, 2100)
        row.addWidget(self.year_stepper)
        row.addStretch()
        layout.addLayout(row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Oeffnen")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected(self) -> tuple[int, int]:
        return self.year_stepper.value(), self.month_combo.currentData()


class MonthSelector(QWidget):
    """Ein Auswahlfeld "Monat Jahr": die letzten MONTHS_BACK und die
    naechsten MONTHS_AHEAD Monate um heute, fortlaufend ueber den
    Jahreswechsel (... Dezember 2026, Januar 2027 ...). Ein geoeffneter
    Monat ausserhalb dieses Fensters wird zusaetzlich gezeigt; alle anderen
    Monate erreicht man ueber den letzten Eintrag "Anderer Monat ..."."""

    month_changed = Signal(int, int)  # year, month

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout()
        layout.addWidget(QLabel("Monat:"))
        self.combo = QComboBox()
        self.combo.setMaxVisibleItems(16)
        self.combo.activated.connect(self._on_activated)
        layout.addWidget(self.combo)
        layout.addStretch()
        self.setLayout(layout)

        today = date.today()
        self._current = (today.year, today.month)
        self._rebuild()

    def current_month(self) -> tuple[int, int]:
        return self._current

    def _rebuild(self):
        """Liste neu aufbauen - das Fenster haengt am heutigen Datum, laeuft
        das Programm ueber einen Monatswechsel, rueckt es mit."""
        months = month_window()
        if self._current not in months:
            months = sorted(set(months) | {self._current})
        self.combo.blockSignals(True)
        self.combo.clear()
        for y, m in months:
            self.combo.addItem(month_label(y, m), (y, m))
        self.combo.insertSeparator(self.combo.count())
        self.combo.addItem(OTHER_MONTH_TEXT, None)
        index = next(i for i in range(self.combo.count())
                     if self.combo.itemData(i) == self._current)
        self.combo.setCurrentIndex(index)
        self.combo.blockSignals(False)

    def _on_activated(self, index: int):
        data = self.combo.itemData(index)
        if data is None:
            dialog = OtherMonthDialog(*self._current, self)
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
            # Auswahl zuruecksetzen; den Rest erledigt set_month nach dem Laden
            self._rebuild()
            if not accepted:
                return
            data = dialog.selected()
        year, month = data
        if (year, month) != self._current:
            self.month_changed.emit(year, month)

    def set_month(self, year: int, month: int):
        self._current = (year, month)
        self._rebuild()
