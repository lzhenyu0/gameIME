from __future__ import annotations

from typing import override

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from gameime.core.overlay_state import OverlayState


class CandidateView(QWidget):
    """绘制组合串、候选词和调试诊断。"""

    def __init__(self) -> None:
        super().__init__()
        self._state = OverlayState.hidden()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(520, 86)

    def update_state(self, state: OverlayState) -> None:
        self._state = state
        self.update()

    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 86)

    @override
    def paintEvent(self, event) -> None:  # noqa: N802, ANN001
        if not self._state.visible:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        bounds = self.rect().adjusted(1, 1, -1, -1)

        painter.setBrush(QColor(24, 26, 32, 232))
        painter.setPen(QPen(QColor(92, 97, 110, 210), 1))
        painter.drawRoundedRect(bounds, 6, 6)

        self._draw_composition(painter)
        self._draw_candidates(painter)
        self._draw_diagnostics(painter)

    def _draw_composition(self, painter: QPainter) -> None:
        painter.setFont(QFont("Microsoft YaHei UI", 13, QFont.Weight.DemiBold))
        painter.setPen(QColor(240, 244, 255))
        text = self._state.composition or " "
        painter.drawText(QRect(14, 8, 490, 24), Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_candidates(self, painter: QPainter) -> None:
        painter.setFont(QFont("Microsoft YaHei UI", 12))
        x = 14
        y = 42
        for index, candidate in enumerate(self._state.candidates[:9]):
            label = f"{index + 1}. {candidate}"
            width = max(52, min(96, 22 + len(candidate) * 18))
            rect = QRect(x, y, width, 28)
            if index == self._state.selected_index:
                painter.setBrush(QColor(56, 104, 190, 235))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(rect, 4, 4)
                painter.setPen(QColor(255, 255, 255))
            else:
                painter.setPen(QColor(214, 219, 232))
            painter.drawText(rect.adjusted(8, 0, -4, 0), Qt.AlignmentFlag.AlignVCenter, label)
            x += width + 8
            if x > 470:
                break

    def _draw_diagnostics(self, painter: QPainter) -> None:
        if not self._state.diagnostics:
            return
        painter.setFont(QFont("Microsoft YaHei UI", 9))
        painter.setPen(QColor(255, 193, 120))
        painter.drawText(
            QRect(14, 66, 490, 16),
            Qt.AlignmentFlag.AlignVCenter,
            self._state.diagnostics,
        )
