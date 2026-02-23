import sys
import os
import random
import requests
import psutil
import subprocess
from collections import deque
from PyQt6.QtWidgets import (QApplication, QWidget, QGridLayout, QVBoxLayout,
                             QHBoxLayout, QLabel, QSizeGrip, QPushButton)
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QPainterPath, QIcon
from PyQt6.QtCore import QTimer, Qt, QPoint, QRectF

# --- CONFIGURATION ---
API_KEY = "YOUR_API_KEY"
CITY = "Tucson"
MOCK_MODE = True
ICON_FILE = "SYSMonitor.ico"


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class SleekTitleBar(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.setFixedHeight(30)
        self.oldPos = None

        layout = QHBoxLayout()
        layout.setContentsMargins(10, 0, 10, 0)

        title = QLabel("SYS_MONITOR // OVERWATCH")
        title.setStyleSheet(
            "color: rgba(255, 255, 255, 150); font-family: 'Courier New'; font-size: 11px; font-weight: bold;")

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet(
            "QPushButton { color: rgba(255, 255, 255, 150); background: transparent; border: none; font-size: 12px; } QPushButton:hover { color: #ff4444; }")
        close_btn.clicked.connect(self.parent.close)

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(close_btn)
        self.setLayout(layout)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton: self.oldPos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.oldPos and event.buttons() == Qt.MouseButton.LeftButton:
            delta = QPoint(event.globalPosition().toPoint() - self.oldPos)
            self.parent.move(self.parent.x() + delta.x(), self.parent.y() + delta.y())
            self.oldPos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.oldPos = None


class RetroGrip(QSizeGrip):
    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedSize(15, 15)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 80), 1))
        w, h = self.width(), self.height()
        for i in range(3):
            offset = i * 4
            p.drawLine(w - offset, h, w, h - offset)


class AnalogueWeatherIcon(QWidget):
    def __init__(self, color=QColor(200, 200, 220)):
        super().__init__()
        self.color = color
        self.weather_code = 800

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2

        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawLine(0, 5, 5, 5);
        p.drawLine(5, 5, 5, 0)
        p.drawLine(w, 5, w - 5, 5);
        p.drawLine(w - 5, 5, w - 5, 0)
        p.drawLine(0, h - 5, 5, h - 5);
        p.drawLine(5, h - 5, 5, h)
        p.drawLine(w, h - 5, w - 5, h - 5);
        p.drawLine(w - 5, h - 5, w - 5, h)

        p.setPen(QPen(self.color, 1.5))
        if self.weather_code == 800:
            r = min(w, h) // 4
            p.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            for i in range(8):
                p.drawLine(cx, cy - r - 3, cx, cy - r - 8)
                p.translate(cx, cy);
                p.rotate(45);
                p.translate(-cx, -cy)
        elif 801 <= self.weather_code <= 804:
            p.drawRect(int(w * 0.25), int(h * 0.5), int(w * 0.5), int(h * 0.15))
            p.drawRect(int(w * 0.4), int(h * 0.38), int(w * 0.25), int(h * 0.12))
        elif 500 <= self.weather_code <= 531:
            for i in range(3):
                p.drawLine(int(w * (0.3 + i * 0.2)), int(h * 0.3), int(w * (0.25 + i * 0.2)), int(h * 0.7))
        elif 200 <= self.weather_code <= 232:
            p.drawPolyline([QPoint(cx, int(h * 0.2)), QPoint(int(w * 0.3), cy), QPoint(int(w * 0.7), cy),
                            QPoint(cx, int(h * 0.8))])


class SciFiBar(QWidget):
    def __init__(self, label="DATA", color=QColor(0, 200, 255), unit="%"):
        super().__init__()
        self.label, self.color, self.unit, self.value = label, color, unit, 0
        self.hex_code = f"0x{random.randint(4096, 65535):04X}"

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        font_size = max(8, h // 5)
        p.setFont(QFont("Monospace", font_size, QFont.Weight.Bold))
        p.setPen(self.color)
        p.drawText(0, h // 3, f"// {self.label} [{self.hex_code}]: {self.value}{self.unit}")

        bar_y, bar_h = int(h * 0.6), max(3, h // 8)
        p.setBrush(QColor(255, 255, 255, 20))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRect(0, bar_y, w, bar_h)

        seg_count = 15
        seg_w = (w // seg_count) - 2
        filled = int((min(max(self.value, 0), 100) / 100) * seg_count)

        for i in range(seg_count):
            p.setBrush(self.color if i < filled else QColor(255, 255, 255, 10))
            p.drawRect(i * (seg_w + 2), bar_y, seg_w, bar_h)


class SciFiDial(QWidget):
    def __init__(self, color=QColor(0, 255, 150)):
        super().__init__()
        self.color = color
        self.value = 0
        self.setMinimumSize(80, 80)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        rect = QRectF(10, 10, w - 20, h - 20)

        p.setPen(QPen(QColor(255, 255, 255, 30), 4))
        p.drawArc(rect, 0, 360 * 16)

        p.setPen(QPen(self.color, 4))
        span_angle = int(-(self.value / 100) * 360 * 16)
        p.drawArc(rect, 90 * 16, span_angle)

        p.setPen(QPen(QColor(255, 255, 255, 150), 1))
        p.drawLine(w // 2 - 2, h // 2, w // 2 + 2, h // 2)
        p.drawLine(w // 2, h // 2 - 2, w // 2, h // 2 + 2)

        p.setPen(self.color)
        p.setFont(QFont("Monospace", 8, QFont.Weight.Bold))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"\n\nDISK\n{self.value}%")


class NetworkGraph(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(120, 80)
        self.down_hist = deque([0] * 40, maxlen=40)
        self.up_hist = deque([0] * 40, maxlen=40)
        self.last_io = psutil.net_io_counters()

    def update_data(self):
        io = psutil.net_io_counters()
        down = (io.bytes_recv - self.last_io.bytes_recv) / 1024
        up = (io.bytes_sent - self.last_io.bytes_sent) / 1024
        self.last_io = io
        self.down_hist.append(down)
        self.up_hist.append(up)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        p.setPen(QPen(QColor(255, 255, 255, 10), 1))
        for y in range(0, h, 10): p.drawLine(0, y, w, y)
        for x in range(0, w, 10): p.drawLine(x, 0, x, h)

        max_val = max(max(self.down_hist), max(self.up_hist), 1)

        def draw_wave(history, color):
            path = QPainterPath()
            step_x = w / len(history)
            for i, val in enumerate(history):
                x = i * step_x
                y = h - ((val / max_val) * (h - 10))
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            p.setPen(QPen(color, 1.5))
            p.drawPath(path)

        draw_wave(self.down_hist, QColor(150, 220, 255))
        draw_wave(self.up_hist, QColor(100, 150, 200))

        p.setPen(QColor(255, 255, 255, 150))
        p.setFont(QFont("Monospace", 7))
        p.drawText(5, 15, "NET_IO // KB/s")


class GlassPanelContainer(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        p.setBrush(QColor(12, 12, 16, 210))
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.drawRect(0, 0, w - 1, h - 1)

        p.setPen(QPen(QColor(255, 255, 255, 5), 1))
        for x in range(0, w, 20): p.drawLine(x, 0, x, h)
        for y in range(0, h, 20): p.drawLine(0, y, w, y)


class GlassMonitorHUD(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(280, 420)
        self.initUI()

        self.timer = QTimer();
        self.timer.timeout.connect(self.update_metrics);
        self.timer.start(1000)
        self.w_timer = QTimer();
        self.w_timer.timeout.connect(self.fetch_weather);
        self.w_timer.start(600000)
        self.fetch_weather()

    def initUI(self):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # --- THE FIX: Pass the absolute path to QIcon ---
        icon_path = resource_path(ICON_FILE)
        self.setWindowIcon(QIcon(icon_path))

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.title_bar = SleekTitleBar(self)
        content_container = GlassPanelContainer()

        grid = QGridLayout(content_container)
        grid.setContentsMargins(15, 15, 15, 15)

        self.weather_icon = AnalogueWeatherIcon(QColor(200, 210, 220))
        self.weather_text = QLabel("WEATHER_INIT...")
        self.weather_text.setStyleSheet("color: rgba(255, 255, 255, 180); font-family: 'Courier New'; font-size: 11px;")

        self.cpu_bar = SciFiBar("CPU_CORE", QColor(100, 150, 200))
        self.mem_bar = SciFiBar("MEM_BANK", QColor(150, 220, 255))
        self.gpu_bar = SciFiBar("GPU_THERM", QColor(70, 160, 160), "°C")

        self.disk_dial = SciFiDial(QColor(200, 200, 200))
        self.net_graph = NetworkGraph()

        grid.addWidget(self.weather_text, 0, 0)
        grid.addWidget(self.weather_icon, 0, 1, Qt.AlignmentFlag.AlignRight)
        grid.addWidget(self.cpu_bar, 1, 0, 1, 2)
        grid.addWidget(self.mem_bar, 2, 0, 1, 2)
        grid.addWidget(self.gpu_bar, 3, 0, 1, 2)
        grid.addWidget(self.disk_dial, 4, 0, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(self.net_graph, 4, 1)

        self.grip = RetroGrip(content_container)
        grid.addWidget(self.grip, 5, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        main_layout.addWidget(self.title_bar)
        main_layout.addWidget(content_container)
        self.setLayout(main_layout)

    def fetch_weather(self):
        if MOCK_MODE:
            self.weather_text.setText(
                f"LOC: {CITY.upper()}\nTEMP: 22°C\nSKY: CLEAR\n[ {random.randint(10, 99)}°N - {random.randint(10, 99)}°W ]")
            self.weather_icon.weather_code = 800;
            self.weather_icon.update();
            return
        try:
            r = requests.get(f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric",
                             timeout=5)
            if r.status_code == 200:
                data = r.json()
                self.weather_text.setText(
                    f"LOC: {CITY.upper()}\nTEMP: {int(data['main']['temp'])}°C\nSKY: {data['weather'][0]['main'].upper()}")
                self.weather_icon.weather_code = data['weather'][0]['id'];
                self.weather_icon.update()
        except:
            self.weather_text.setText("CONN_ERR: OFFLINE")

    def update_metrics(self):
        self.cpu_bar.value = int(psutil.cpu_percent())
        self.mem_bar.value = int(psutil.virtual_memory().percent)
        self.disk_dial.value = int(psutil.disk_usage('/').percent)
        self.net_graph.update_data()

        try:
            process = subprocess.Popen(
                ['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            out, _ = process.communicate(timeout=1)
            self.gpu_bar.value = int(out.decode().strip())
        except Exception:
            self.gpu_bar.value = 0

        self.update()


if __name__ == '__main__':
    # --- THE FIX: Force Windows to recognize this as a unique app on the taskbar ---
    import ctypes

    myappid = 'cyberops.overwatch.hud.1'  # Arbitrary string to trick Windows
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except AttributeError:
        pass

    app = QApplication(sys.argv)
    window = GlassMonitorHUD()
    window.resize(300, 480)
    window.show()
    sys.exit(app.exec())