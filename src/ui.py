# -*- coding: utf-8 -*-
# QFont\(\)\s+font\d+\.setFamily\(u"Agency FB"\)  to QFont(font_family)


from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from . import resource_path
from .ui_images import resources_rc

class WarningOverlay(QFrame):
    """Semi-transparent overlay with a warning message."""
    accepted = pyqtSignal()
    declined = pyqtSignal()

    def __init__(self, parent, title="WARNING", message="This Settings is your own risk."):
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setStyleSheet("background: rgba(0, 0, 0, 0.85);")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        
        container = QFrame()
        container.setFixedSize(450, 300)
        container.setStyleSheet("""
            QFrame {
                background: #1a1a1a;
                border: 2px solid #ff3333;
                border-radius: 20px;
            }
        """)
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(30, 30, 30, 30)
        c_layout.setSpacing(20)
        c_layout.setAlignment(Qt.AlignCenter)

        icon_lbl = QLabel("⚠")
        icon_lbl.setStyleSheet("color: #ff3333; font-size: 50px; border: none; background: transparent;")
        icon_lbl.setAlignment(Qt.AlignCenter)
        
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("color: white; font-size: 20px; font-weight: bold; border: none; background: transparent;")
        title_lbl.setAlignment(Qt.AlignCenter)
        
        msg_lbl = QLabel(message)
        msg_lbl.setStyleSheet("color: #cccccc; font-size: 14px; border: none; background: transparent;")
        msg_lbl.setAlignment(Qt.AlignCenter)
        msg_lbl.setWordWrap(True)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        
        self.accept_btn = QPushButton("ACCEPT")
        self.accept_btn.setFixedSize(140, 45)
        self.accept_btn.setStyleSheet("""
            QPushButton { 
                background: rgba(0, 255, 204, 0.05); 
                color: #00ffcc; 
                font-weight: bold; 
                border-radius: 10px; 
                border: 2px solid #00ffcc; 
            }
            QPushButton:hover { 
                background: #00ffcc; 
                color: black; 
            }
        """)
        
        self.decline_btn = QPushButton("DECLINE")
        self.decline_btn.setFixedSize(140, 45)
        self.decline_btn.setStyleSheet("""
            QPushButton { 
                background: rgba(255, 51, 51, 0.05); 
                color: #ff3333; 
                font-weight: bold; 
                border-radius: 10px; 
                border: 2px solid #ff3333; 
            }
            QPushButton:hover { 
                background: #ff3333; 
                color: white; 
            }
        """)
        
        btn_layout.addWidget(self.decline_btn)
        btn_layout.addWidget(self.accept_btn)
        
        c_layout.addWidget(icon_lbl)
        c_layout.addWidget(title_lbl)
        c_layout.addWidget(msg_lbl)
        c_layout.addStretch()
        c_layout.addLayout(btn_layout)
        
        layout.addWidget(container, 0, Qt.AlignCenter)
        

        self.accept_btn.clicked.connect(self.on_accept)
        self.decline_btn.clicked.connect(self.on_decline)
        self.hide()

    def on_accept(self):
        self.hide()
        self.accepted.emit()

    def on_decline(self):
        self.hide()
        self.declined.emit()

    def show_warning(self):
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.raise_()
        self.show()

    def resizeEvent(self, event):
        if self.parent():
            self.setGeometry(self.parent().rect())
        super().resizeEvent(event)

class CircularProgress(QWidget):
    def __init__(self, title, accent_color="#00ffcc"):
        super().__init__()
        self.value = 0
        self.title = title
        self.accent_color = QColor(accent_color)
        self.setFixedSize(140, 140)

    def set_value(self, value):
        self.value = value
        self.update()

    def paintEvent(self, event):
        width = self.width()
        height = self.height()
        radius = min(width, height) // 2 - 10
        center = self.rect().center()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background Track
        track_pen = QPen(QColor(50, 50, 50, 150))
        track_pen.setWidth(8)
        track_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(track_pen)
        painter.drawEllipse(center, radius, radius)

        # Progress Arc
        progress_pen = QPen(self.accent_color)
        progress_pen.setWidth(8)
        progress_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(progress_pen)
        
        span_angle = int(-self.value * 3.6 * 16)
        painter.drawArc(center.x() - radius, center.y() - radius, radius * 2, radius * 2, 90 * 16, span_angle)

        # Text - Percentage
        painter.setPen(Qt.white)
        font = QFont(self.font().family(), 18, QFont.Bold)
        painter.setFont(font)
        # Move percentage slightly up to make room for title
        percent_rect = self.rect().adjusted(0, -15, 0, -15)
        painter.drawText(percent_rect, Qt.AlignCenter, f"{int(self.value)}%")

        # Text - Title
        font_small = QFont(self.font().family(), 8, QFont.Bold)
        painter.setFont(font_small)
        painter.setPen(self.accent_color)
        # Position title directly below percentage inside the circle
        title_rect = self.rect().adjusted(0, 25, 0, 25)
        painter.drawText(title_rect, Qt.AlignCenter, self.title)

class LiveGraph(QWidget):
    def __init__(self, color="#00ffcc"):
        super().__init__()
        self.data = [0] * 50
        self.color = QColor(color)
        self.setMinimumHeight(60)

    def add_data(self, value):
        self.data.pop(0)
        self.data.append(value)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        path = QPainterPath()
        w = self.width()
        h = self.height()
        step = w / (len(self.data) - 1)
        
        for i, val in enumerate(self.data):
            x = i * step
            y = h - (val / 100 * h)
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        
        path_fill = QPainterPath(path)
        path_fill.lineTo(w, h)
        path_fill.lineTo(0, h)
        path_fill.closeSubpath()

        # Draw Gradient Fill
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0, self.color)
        grad.setColorAt(1, Qt.transparent)
        painter.setBrush(grad)
        painter.setOpacity(0.2)
        painter.drawPath(path_fill)

        # Draw Line
        pen = QPen(self.accent_color if hasattr(self, 'accent_color') else self.color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setOpacity(1.0)
        painter.drawPath(path)


class LoadingSpinner(QWidget):
    def __init__(self, parent=None, size=30, color="#00ffcc"):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.angle = 0
        self.color = QColor(color)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        self.hide()

    def rotate(self):
        self.angle = (self.angle + 30) % 360
        self.update()

    def start(self):
        self.show()
        self.timer.start(50)

    def stop(self):
        self.hide()
        self.timer.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.angle)
        
        pen = QPen(self.color)
        pen.setWidth(3)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        
        for i in range(8):
            painter.rotate(45)
            painter.setOpacity(0.1 + (0.9 / 8) * i)
            # Use int() to avoid TypeError with drawLine
            y1 = int(-self.width() / 5)
            y2 = int(-self.width() / 2.5)
            painter.drawLine(0, y1, 0, y2)


class ConnectionOverlay(QWidget):
    def __init__(self, parent=None, blur_target=None):
        super().__init__(parent)
        self.blur_target = blur_target
        self.blur_effect = QGraphicsBlurEffect()
        self.blur_effect.setBlurRadius(0)
        
        if self.blur_target:
            self.blur_target.setGraphicsEffect(self.blur_effect)
            
        self.setObjectName("connection_overlay")
        self.setStyleSheet("""
            #connection_overlay {
                background-color: rgba(0, 0, 0, 150);
                border-radius: 12px;
            }
            QLabel {
                color: #00ffcc;
                font-size: 18px;
                font-weight: bold;
                background: transparent;
                text-transform: uppercase;
                letter-spacing: 2px;
            }
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setAlignment(Qt.AlignCenter)
        self.layout.setSpacing(20)

        self.spinner = LoadingSpinner(self, size=60)
        self.layout.addWidget(self.spinner, 0, Qt.AlignCenter)

        self.status_label = QLabel("Connecting...")
        self.layout.addWidget(self.status_label, 0, Qt.AlignCenter)
        
        self.hide()

    def show_status(self, message, loading=True, color="#00ffcc"):
        self.status_label.setText(message)
        self.status_label.setStyleSheet(f"color: {color};")
        
        if self.blur_target:
            self.blur_effect.setBlurRadius(15)
            self.blur_effect.setEnabled(True)
            
        if loading:
            self.spinner.start()
        else:
            self.spinner.stop()
        
        self.show()
        self.raise_()

    def hide_overlay(self):
        if self.blur_target:
            self.blur_effect.setBlurRadius(0)
            self.blur_effect.setEnabled(False)
            
        self.spinner.stop()
        self.hide()


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1310, 739)
        MainWindow.setMinimumSize(QSize(1310, 739))
        MainWindow.setMaximumSize(QSize(1310, 739))
        font_id = QFontDatabase.addApplicationFont(resource_path(r"assets\fonts\AGENCYR.TTF"))
        font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
        font = QFont(font_family)
        font.setBold(True)
        font.setWeight(75)
        MainWindow.setFont(font)
        icon = QIcon()
        icon.addFile(resource_path(r"assets\icons\logo.ico"), QSize(), QIcon.Normal, QIcon.Off)
        MainWindow.setWindowIcon(icon)
        MainWindow.setStyleSheet(u"QMenu::item { background-color: rgb(85, 85, 85); }\n"
                                 "                QComboBox::drop-down {\n"
                                 "                border-image: none;\n"
                                 "                }\n"
                                 "                QComboBox {\n"
                                 "                border: 1px solid rgba(255, 255, 255, 20);\n"
                                 "                border-radius: 4px;\n"
                                 "                background: rgba(0, 0, 0, 100);\n"
                                 "                text-align: center;\n"
                                 "                color: #ffffff;\n"
                                 "                padding-left: 10px;\n"
                                 "                }\n"
                                 "\n"
                                 "                QComboBox QAbstractItemView {\n"
                                 "                background-color: #2b2b2b;\n"
                                 "                color: #ffffff;\n"
                                 "                selection-background-color: #00ffcc;\n"
                                 "                selection-color: #000000;\n"
                                 "                border: 1px solid #00ffcc;\n"
                                 "                outline: none;\n"
                                 "                }\n"
                                 "\n"
                                 "                QToolTip {\n"
                                 "                background-color: rgba(30,30,30, 230);\n"
                                 "                color: white;\n"
                                 "                border: 1px solid #00ffcc;\n"
                                 "                border-radius: 4px;\n"
                                 "                padding: 5px;\n"
                                 "                font-family: 'Agency FB';\n"
                                 "                font-size: 13px;\n"
                                 "                }\n"
                                 "\n"
                                 "                QPushButton {\n"
                                 "                background: transparent;\n"
                                 "                text-align: center;\n"
                                 "                border: none;\n"
                                 "                color: #ffffff;\n"
                                 "                padding: 5px;\n"
                                 "                }\n"
                                 "\n"
                                 "                QPushButton:checked,\n"
                                 "                QPushButton:pressed {\n"
                                 "                background: rgba(0, 255, 204, 50);\n"
                                 "                border-radius: 4px;\n"
                                 "                color: #ffffff;\n"
                                 "                text-align: center;\n"
                                 "                }\n"
                                 "\n"
                                 "                QPushButton:disabled {\n"
                                 "                color: rgb(80, 80, 80);\n"
                                 "                background-color: rgba(6, 6, 6, 200);\n"
                                 "                }\n"
                                 "            ")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.appbackground = QLabel(self.centralwidget)
        self.appbackground.setObjectName(u"appbackground")
        self.appbackground.setEnabled(True)
        self.appbackground.setGeometry(QRect(0, 0, 1311, 741))
        self.appbackground.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.stackedWidget = QStackedWidget(self.centralwidget)
        self.stackedWidget.setObjectName(u"stackedWidget")
        self.stackedWidget.setGeometry(QRect(29, 80, 1081, 651))
        self.stackedWidget.setStyleSheet(u"QStackedWidget { background-color: transparent; }")
        
        self.connection_overlay = ConnectionOverlay(self.centralwidget, self.stackedWidget)
        self.connection_overlay.setGeometry(self.stackedWidget.geometry())
        
        # --- HOME PAGE (System Info) ---
        self.home_page = QWidget()
        self.home_page.setObjectName(u"home_page")
        self.home_bg = QLabel(self.home_page)
        self.home_bg.setObjectName(u"home_bg")
        self.home_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.home_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.home_title = QLabel(self.home_page)
        self.home_title.setObjectName(u"home_title")
        self.home_title.setGeometry(QRect(30, 25, 400, 50))
        self.home_title.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 16pt;
            }
        """)
        self.home_title.setText("SYSTEM DASHBOARD")
        
        # Container for Specs
        self.specs_frame = QFrame(self.home_page)
        self.specs_layout = QGridLayout(self.specs_frame)
        self.specs_layout.setSpacing(15)
        self.specs_layout.setContentsMargins(0, 0, 0, 0)
        
        # Upper row: Gauges & Graphs
        self.gauge_container = QFrame(self.home_page)
        self.gauge_container.setGeometry(QRect(30, 90, 1000, 220))
        self.gauge_container.setStyleSheet("background: rgba(40, 40, 40, 80); border-radius: 15px; border: 1px solid rgba(255,255,255,5);")
        
        self.gauge_layout = QHBoxLayout(self.gauge_container)
        self.gauge_layout.setContentsMargins(20, 10, 20, 10)
        self.gauge_layout.setSpacing(30)

        # CPU Gauge + Graph Group
        self.cpu_group = QWidget()
        self.cpu_vbox = QVBoxLayout(self.cpu_group)
        self.cpu_gauge = CircularProgress("CPU UTILIZATION", "#00ffcc")
        self.cpu_graph = LiveGraph("#00ffcc")
        self.cpu_vbox.addWidget(self.cpu_gauge, 0, Qt.AlignCenter)
        self.cpu_vbox.addWidget(self.cpu_graph)
        
        # RAM Gauge + Graph Group
        self.ram_group = QWidget()
        self.ram_vbox = QVBoxLayout(self.ram_group)
        self.ram_vbox.setSpacing(5)
        self.ram_gauge = CircularProgress("", "#0099ff")
        self.ram_graph = LiveGraph("#0099ff")
        
        self.ram_boost_btn = QPushButton("BOOST")
        self.ram_boost_btn.setObjectName("ram_boost_btn")
        self.ram_boost_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.ram_boost_btn.setFixedSize(80, 24)
        self.ram_boost_btn.setStyleSheet("""
            QPushButton {
                background: rgba(0, 153, 255, 30);
                color: #0099ff;
                border: 1px solid rgba(0, 153, 255, 80);
                border-radius: 12px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
                margin-bottom: 5px;
            }
            QPushButton:hover {
                background: #0099ff;
                color: white;
                border: 1px solid #0099ff;
            }
        """)
        self.ram_boost_btn.setToolTip("Instantly clear RAM cache and standby lists.")
        
        self.ram_vbox.addWidget(self.ram_gauge, 0, Qt.AlignCenter)
        self.ram_vbox.addWidget(self.ram_boost_btn, 0, Qt.AlignCenter)
        self.ram_vbox.addWidget(self.ram_graph)

        self.gauge_layout.addWidget(self.cpu_group)
        self.gauge_layout.addWidget(self.ram_group)

        # Move Specs frame down
        self.specs_frame.setGeometry(QRect(30, 330, 1000, 250))
        
        # Helper method logic inlined (simplified card creation style)
        def create_spec_card(object_name, icon_text):
            frame = QFrame()
            frame.setStyleSheet("""
                QFrame {
                    background-color: rgba(40, 40, 40, 160);
                    border: 1px solid rgba(255, 255, 255, 12);
                    border-radius: 12px;
                }
                QFrame:hover {
                    background-color: rgba(55, 55, 55, 180);
                    border: 1px solid rgba(0, 255, 204, 0.6);
                }
            """)
            frame.setMinimumSize(220, 85)
            frame.setMaximumHeight(110)
            
            layout = QVBoxLayout(frame)
            layout.setContentsMargins(15, 12, 15, 12)
            layout.setSpacing(0)
            
            title = QLabel(icon_text) 
            title.setStyleSheet("color: #00ffcc; font-size: 13px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent; padding-bottom: 0px; border-bottom: 1px solid rgba(0, 255, 204, 0.2);")
            title.setAlignment(Qt.AlignLeft)
            
            value = QLabel("Loading...")
            value.setObjectName(object_name)
            value.setStyleSheet("color: #ffffff; font-size: 16px; border: none; background: transparent; font-weight: 500; margin-top: 5px;")
            value.setAlignment(Qt.AlignLeft)
            value.setWordWrap(True)
            
            layout.addWidget(title)
            layout.addWidget(value)
            layout.addStretch()
            return frame, value

        # Create Cards
        self.card_os, self.label_os = create_spec_card("label_os", "OPERATING SYSTEM")
        self.card_cpu, self.label_cpu = create_spec_card("label_cpu", "PROCESSOR (CPU)")
        self.card_ram, self.label_ram = create_spec_card("label_ram", "MEMORY (RAM)")
        self.card_gpu, self.label_gpu = create_spec_card("label_gpu", "GRAPHICS (GPU)")
        self.card_storage, self.label_storage = create_spec_card("label_storage", "STORAGE")
        self.card_gl, self.label_gl = create_spec_card("label_gl", "GAMELOOP VERSION")
        self.card_dx, self.label_dx = create_spec_card("label_dx", "DIRECTX VERSION")
        self.card_other, self.label_other = create_spec_card("label_other", "RENDERERS")

        # Add to Layout
        self.specs_layout.addWidget(self.card_os, 0, 0)
        self.specs_layout.addWidget(self.card_cpu, 0, 1)
        self.specs_layout.addWidget(self.card_ram, 0, 2)
        self.specs_layout.addWidget(self.card_gpu, 0, 3)
        self.specs_layout.addWidget(self.card_storage, 1, 0)
        self.specs_layout.addWidget(self.card_gl, 1, 1)
        self.specs_layout.addWidget(self.card_dx, 1, 2)
        self.specs_layout.addWidget(self.card_other, 1, 3)

        self.stackedWidget.addWidget(self.home_page)
        # --- END HOME PAGE ---
        
        self.gfx_page = QWidget()
        self.gfx_page.setObjectName(u"gfx_page")
        self.gfx_page_background = QLabel(self.gfx_page)
        self.gfx_page_background.setObjectName(u"gfx_page_background")
        self.gfx_page_background.setEnabled(True)
        self.gfx_page_background.setGeometry(QRect(-30, -80, 1311, 741))
        self.gfx_page_background.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.submit_gfx_btn = QPushButton(self.gfx_page)
        self.submit_gfx_btn.setObjectName(u"submit_gfx_btn")
        self.submit_gfx_btn.setGeometry(QRect(960, 580, 121, 51))
        font1 = QFont(font_family)
        font1.setPointSize(20)
        font1.setBold(True)
        font1.setItalic(False)
        font1.setUnderline(False)
        font1.setWeight(75)
        self.submit_gfx_btn.setFont(font1)
        self.submit_gfx_btn.setStyleSheet(u"QPushButton {\n"
                                          "    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #00ffcc, stop:1 #0099ff);\n"
                                          "    border-radius: 8px;\n"
                                          "    color: #000;\n"
                                          "    border: none;\n"
                                          "    font-weight: bold;\n"
                                          "}\n"
                                          "QPushButton:hover {\n"
                                          "    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #00e6b8, stop:1 #008ae6);\n"
                                          "}\n"
                                          "QPushButton:pressed {\n"
                                          "    background: #00b38f;\n"
                                          "    padding-top: 2px;\n"
                                          "}\n"
                                          "QPushButton:disabled {\n"
                                          "    background: #333;\n"
                                          "    color: #666;\n"
                                          "}")
        self.connect_gameloop_btn = QPushButton(self.gfx_page)
        self.connect_gameloop_btn.setObjectName(u"connect_gameloop_btn")
        self.connect_gameloop_btn.setEnabled(True)
        self.connect_gameloop_btn.setGeometry(QRect(710, 580, 241, 51))
        font2 = QFont(font_family)
        font2.setPointSize(14)
        font2.setBold(True)
        font2.setWeight(75)
        self.connect_gameloop_btn.setFont(font2)
        self.connect_gameloop_btn.setStyleSheet(u"QPushButton {\n"
                                                "    background: rgba(0, 255, 204, 0.05);\n"
                                                "    border: 1px solid rgba(0, 255, 204, 0.5);\n"
                                                "    border-radius: 10px;\n"
                                                "    color: #00ffcc;\n"
                                                "}\n"
                                                "QPushButton:hover {\n"
                                                "    background: rgba(0, 255, 204, 0.25);\n"
                                                "    border: 1px solid #00ffcc;\n"
                                                "    color: #ffffff;\n"
                                                "}\n"
                                                "QPushButton:checked {\n"
                                                "    background: #00ffcc;\n"
                                                "    color: #000;\n"
                                                "    font-weight: bold;\n"
                                                "}\n"
                                                "QPushButton:disabled {\n"
                                                "    background: rgba(50, 50, 50, 0.5);\n"
                                                "    border: 1px solid #333;\n"
                                                "    color: #666;\n"
                                                "}")
        self.connect_gameloop_btn.setCheckable(True)
        
        self.connect_note = QLabel(self.gfx_page)
        self.connect_note.setGeometry(QRect(710, 635, 241, 20))
        self.connect_note.setText("Note: Best for auto-finding games")
        self.connect_note.setStyleSheet("color: rgba(255,255,255,100); font-size: 8pt; font-style: italic;")
        self.connect_note.setAlignment(Qt.AlignCenter)

        self.connect_spinner = LoadingSpinner(self.gfx_page, 20, "#00ffcc")
        self.connect_spinner.setGeometry(QRect(920, 595, 20, 20))

        self.adb_activate_btn = QPushButton(self.gfx_page)
        self.adb_activate_btn.setObjectName(u"adb_activate_btn")
        self.adb_activate_btn.setGeometry(QRect(200, 580, 241, 51))
        self.adb_activate_btn.setFont(font2)
        self.adb_activate_btn.setStyleSheet(u"QPushButton {\n"
                                             "    background: rgba(255, 50, 50, 0.05);\n"
                                             "    border: 1px solid rgba(255, 50, 50, 0.5);\n"
                                             "    border-radius: 10px;\n"
                                             "    color: #ff3232;\n"
                                             "}\n"
                                             "QPushButton:hover {\n"
                                             "    background: rgba(255, 50, 50, 0.25);\n"
                                             "    border: 1px solid #ff3232;\n"
                                             "    color: #ffffff;\n"
                                             "}\n"
                                             "QPushButton:pressed {\n"
                                             "    background: rgba(255, 50, 50, 0.4);\n"
                                             "    padding-top: 2px;\n"
                                             "}\n"
                                             "QPushButton:disabled {\n"
                                             "    background: rgba(50, 50, 50, 0.5);\n"
                                             "    border: 1px solid #333;\n"
                                             "    color: #666;\n"
                                             "}")
        self.adb_activate_btn.setText("Activate ADB")
        
        self.adb_note = QLabel(self.gfx_page)
        self.adb_note.setGeometry(QRect(200, 635, 241, 20))
        self.adb_note.setText("Note: Fixes 'Failed to Connect' errors")
        self.adb_note.setStyleSheet("color: rgba(255,255,255,100); font-size: 8pt; font-style: italic;")
        self.adb_note.setAlignment(Qt.AlignCenter)

        self.adb_spinner = LoadingSpinner(self.gfx_page, 20, "#ff3232")
        self.adb_spinner.setGeometry(QRect(410, 595, 20, 20))

        self.PubgchooseFrame = QFrame(self.gfx_page)
        self.PubgchooseFrame.setObjectName(u"PubgchooseFrame")
        self.PubgchooseFrame.setGeometry(QRect(450, 570, 261, 90))
        self.PubgchooseFrame.setFrameShape(QFrame.NoFrame)
        self.pubgchoose_btn = QPushButton(self.PubgchooseFrame)
        self.pubgchoose_btn.setObjectName(u"pubgchoose_btn")
        self.pubgchoose_btn.setGeometry(QRect(180, 10, 71, 51))
        sizePolicy = QSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.MinimumExpanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pubgchoose_btn.sizePolicy().hasHeightForWidth())
        self.pubgchoose_btn.setSizePolicy(sizePolicy)
        font3 = QFont(font_family)
        font3.setPointSize(11)
        font3.setBold(True)
        font3.setWeight(75)
        font3.setStyleStrategy(QFont.PreferAntialias)
        self.pubgchoose_btn.setFont(font3)
        self.pubgchoose_btn.setStyleSheet(u"")
        self.pubgchoose_btn.setFlat(True)
        self.pubgchoose_dropdown = QComboBox(self.PubgchooseFrame)
        self.pubgchoose_dropdown.setObjectName(u"pubgchoose_dropdown")
        self.pubgchoose_dropdown.setGeometry(QRect(0, 10, 171, 51))
        font4 = QFont(font_family)
        font4.setPointSize(13)
        font4.setBold(True)
        font4.setWeight(75)
        self.pubgchoose_dropdown.setFont(font4)
        self.pubgchoose_dropdown.setStyleSheet(u"")
        self.pubgchoose_label = QLabel(self.PubgchooseFrame)
        self.pubgchoose_label.setObjectName(u"pubgchoose_label")
        self.pubgchoose_label.setGeometry(QRect(0, 59, 251, 21))
        font5 = QFont(font_family)
        font5.setPointSize(10)
        font5.setBold(True)
        font5.setWeight(75)
        self.pubgchoose_label.setFont(font5)
        self.pubgchoose_label.setStyleSheet(u"color: rgb(255, 255, 255);\n"
                                            "                                    text-align: center;\n"
                                            "                                    padding-top: -30px;\n"
                                            "                                ")
        font6 = QFont(font_family)
        font6.setPointSize(14)
        font6.setBold(True)
        font6.setWeight(75)
        # Scroll area removed to make page non-scrollable

        self.frame = QFrame(self.gfx_page)
        self.frame.setObjectName(u"frame")
        self.frame.setGeometry(QRect(0, 0, 1081, 575))
        self.frame.setFrameShape(QFrame.NoFrame)
        self.frame.setStyleSheet(u"""
            QFrame { background: transparent; }
            QLabel { color: #ffffff; }
            QPushButton {
                background: rgba(0, 0, 0, 160);
                border: 1px solid rgba(0, 255, 204, 0.4);
                border-radius: 4px;
                color: #ffffff;
                text-align: center;
                border-image: none;
                padding: 2px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background: rgba(0, 255, 204, 0.15);
                border: 1px solid rgba(0, 255, 204, 0.8);
            }
            QPushButton:checked {
                background: #00ffcc;
                border: 1px solid #00ffcc;
                color: #000000;
                font-weight: bold;
            }
            QPushButton:disabled {
                background: rgba(30, 30, 30, 200);
                border: 1px solid #333;
                color: #666;
            }
        """)
        # self.gfx_scroll_area.setWidget(self.frame) - Line removed

        self.gridLayout = QGridLayout(self.frame)
        self.gridLayout.setSpacing(8)
        self.gridLayout.setContentsMargins(10, 5, 20, 5)
        self.GraphicsFrame = QFrame(self.frame)
        self.GraphicsFrame.setObjectName(u"GraphicsFrame")
        self.GraphicsFrame.setMinimumSize(QSize(1, 80))
        self.GraphicsFrame.setMaximumSize(QSize(99999, 80))
        self.GraphicsFrame.setFixedHeight(80)
        self.GraphicsFrame.setStyleSheet(u"")
        self.graphics_label = QLabel(self.GraphicsFrame)
        self.graphics_label.setObjectName(u"graphics_label")
        self.graphics_label.setGeometry(QRect(10, 5, 200, 25))
        font_header = QFont(font_family)
        font_header.setPointSize(12)
        font_header.setBold(True)
        self.graphics_label.setFont(font_header)
        self.graphics_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget = QWidget(self.GraphicsFrame)
        self.layoutWidget.setObjectName(u"layoutWidget")
        self.layoutWidget.setGeometry(QRect(10, 35, 861, 40))
        self.GraphicsLayout = QHBoxLayout(self.layoutWidget)
        self.GraphicsLayout.setSpacing(5)
        self.GraphicsLayout.setObjectName(u"GraphicsLayout")
        self.GraphicsLayout.setContentsMargins(0, 0, 0, 0)
        self.smooth_graphics_btn = QPushButton(self.layoutWidget)
        self.smooth_graphics_btn.setObjectName(u"smooth_graphics_btn")
        self.smooth_graphics_btn.setMinimumSize(QSize(120, 35))
        self.smooth_graphics_btn.setMaximumSize(QSize(120, 35))
        self.smooth_graphics_btn.setFont(font3)
        self.smooth_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.smooth_graphics_btn)

        self.balanced_graphics_btn = QPushButton(self.layoutWidget)
        self.balanced_graphics_btn.setObjectName(u"balanced_graphics_btn")
        self.balanced_graphics_btn.setMinimumSize(QSize(120, 35))
        self.balanced_graphics_btn.setMaximumSize(QSize(120, 35))
        self.balanced_graphics_btn.setFont(font3)
        self.balanced_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.balanced_graphics_btn)

        self.hd_graphics_btn = QPushButton(self.layoutWidget)
        self.hd_graphics_btn.setObjectName(u"hd_graphics_btn")
        self.hd_graphics_btn.setMinimumSize(QSize(120, 35))
        self.hd_graphics_btn.setMaximumSize(QSize(120, 35))
        self.hd_graphics_btn.setFont(font3)
        self.hd_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.hd_graphics_btn)

        self.hdr_graphics_btn = QPushButton(self.layoutWidget)
        self.hdr_graphics_btn.setObjectName(u"hdr_graphics_btn")
        self.hdr_graphics_btn.setMinimumSize(QSize(120, 35))
        self.hdr_graphics_btn.setMaximumSize(QSize(120, 35))
        self.hdr_graphics_btn.setFont(font3)
        self.hdr_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.hdr_graphics_btn)

        self.ultrahd_graphics_btn = QPushButton(self.layoutWidget)
        self.ultrahd_graphics_btn.setObjectName(u"ultrahd_graphics_btn")
        self.ultrahd_graphics_btn.setMinimumSize(QSize(120, 35))
        self.ultrahd_graphics_btn.setMaximumSize(QSize(120, 35))
        self.ultrahd_graphics_btn.setFont(font3)
        self.ultrahd_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.ultrahd_graphics_btn)

        self.uhd_graphics_btn = QPushButton(self.layoutWidget)
        self.uhd_graphics_btn.setObjectName(u"uhd_graphics_btn")
        self.uhd_graphics_btn.setEnabled(False)
        self.uhd_graphics_btn.setMinimumSize(QSize(140, 35))
        self.uhd_graphics_btn.setMaximumSize(QSize(140, 35))
        self.uhd_graphics_btn.setFont(font3)
        self.uhd_graphics_btn.setCheckable(True)

        self.GraphicsLayout.addWidget(self.uhd_graphics_btn)

        self.GraphicsFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.GraphicsFrame, 0, 0, 1, 3)

        self.FramerateFrame = QFrame(self.frame)
        self.FramerateFrame.setObjectName(u"FramerateFrame")
        self.FramerateFrame.setMinimumSize(QSize(821, 80))
        self.FramerateFrame.setFixedHeight(80)
        self.fps_label = QLabel(self.FramerateFrame)
        self.fps_label.setObjectName(u"fps_label")
        self.fps_label.setGeometry(QRect(10, 5, 200, 25))
        self.fps_label.setFont(font_header)
        self.fps_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget1 = QWidget(self.FramerateFrame)
        self.layoutWidget1.setObjectName(u"layoutWidget1")
        self.layoutWidget1.setGeometry(QRect(10, 35, 981, 40))
        self.FramerateLayout = QHBoxLayout(self.layoutWidget1)
        self.FramerateLayout.setSpacing(5)
        self.FramerateLayout.setObjectName(u"FramerateLayout")
        self.FramerateLayout.setContentsMargins(0, 0, 0, 0)
        self.low_fps_btn = QPushButton(self.layoutWidget1)
        self.low_fps_btn.setObjectName(u"low_fps_btn")
        self.low_fps_btn.setMinimumSize(QSize(120, 35))
        self.low_fps_btn.setMaximumSize(QSize(120, 35))
        self.low_fps_btn.setFont(font3)
        self.low_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.low_fps_btn)

        self.medium_fps_btn = QPushButton(self.layoutWidget1)
        self.medium_fps_btn.setObjectName(u"medium_fps_btn")
        self.medium_fps_btn.setMinimumSize(QSize(120, 35))
        self.medium_fps_btn.setMaximumSize(QSize(120, 35))
        self.medium_fps_btn.setFont(font3)
        self.medium_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.medium_fps_btn)

        self.high_fps_btn = QPushButton(self.layoutWidget1)
        self.high_fps_btn.setObjectName(u"high_fps_btn")
        self.high_fps_btn.setMinimumSize(QSize(120, 35))
        self.high_fps_btn.setMaximumSize(QSize(120, 35))
        self.high_fps_btn.setFont(font3)
        self.high_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.high_fps_btn)

        self.ultra_fps_btn = QPushButton(self.layoutWidget1)
        self.ultra_fps_btn.setObjectName(u"ultra_fps_btn")
        self.ultra_fps_btn.setMinimumSize(QSize(120, 35))
        self.ultra_fps_btn.setMaximumSize(QSize(120, 35))
        self.ultra_fps_btn.setFont(font3)
        self.ultra_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.ultra_fps_btn)

        self.extreme_fps_btn = QPushButton(self.layoutWidget1)
        self.extreme_fps_btn.setObjectName(u"extreme_fps_btn")
        self.extreme_fps_btn.setMinimumSize(QSize(120, 35))
        self.extreme_fps_btn.setMaximumSize(QSize(120, 35))
        self.extreme_fps_btn.setFont(font3)
        self.extreme_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.extreme_fps_btn)

        self.fps90_fps_btn = QPushButton(self.layoutWidget1)
        self.fps90_fps_btn.setObjectName(u"fps90_fps_btn")
        self.fps90_fps_btn.setMinimumSize(QSize(120, 35))
        self.fps90_fps_btn.setMaximumSize(QSize(120, 35))
        self.fps90_fps_btn.setFont(font3)
        self.fps90_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.fps90_fps_btn)

        self.fps120_fps_btn = QPushButton(self.layoutWidget1)
        self.fps120_fps_btn.setObjectName(u"fps120_fps_btn")
        self.fps120_fps_btn.setMinimumSize(QSize(140, 35))
        self.fps120_fps_btn.setMaximumSize(QSize(140, 35))
        self.fps120_fps_btn.setFont(font3)
        self.fps120_fps_btn.setCheckable(True)
        self.FramerateLayout.addWidget(self.fps120_fps_btn)

        self.FramerateFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.FramerateFrame, 1, 0, 1, 3)

        self.StyleFrame = QFrame(self.frame)
        self.StyleFrame.setObjectName(u"StyleFrame")
        self.StyleFrame.setEnabled(True)
        self.StyleFrame.setMinimumSize(QSize(820, 160))
        self.StyleFrame.setFixedHeight(160)
        self.StyleFrame.setMaximumSize(QSize(9999, 9999))
        self.StyleFrame.setStyleSheet(u"QPushButton {\n"
                                      "                                border: none;\n"
                                      "                                border-image: none;\n"
                                      "                                background: transparent;\n"
                                      "                                icon-size: 100%;\n"
                                      "                                qproperty-iconSize: 120px; /* reduced size */\n"
                                      "                                qproperty-text: \"\"; /* set the text displayed on the button */\n"
                                      "                                qproperty-flat: true; /* remove the default button border */\n"
                                      "                                padding: 0; /* remove any padding */\n"
                                      "                                }\n"
                                      "\n"
                                      "                                QPushButton:checked {\n"
                                      "                                border-width: 5px; /* set the width of the border */\n"
                                      "                                border-image: url(:/Graphics/checked.png);\n"
                                      "                                }\n"
                                      "                            ")
        self.style_label = QLabel(self.StyleFrame)
        self.style_label.setObjectName(u"style_label")
        self.style_label.setGeometry(QRect(10, 5, 200, 25))
        self.style_label.setFont(font_header)
        self.style_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget2 = QWidget(self.StyleFrame)
        self.layoutWidget2.setObjectName(u"layoutWidget2")
        self.layoutWidget2.setGeometry(QRect(10, 35, 851, 135))
        self.StyleLayout = QHBoxLayout(self.layoutWidget2)
        self.StyleLayout.setSpacing(10)
        self.StyleLayout.setObjectName(u"StyleLayout")
        self.StyleLayout.setContentsMargins(0, 0, 0, 0)
        self.classic_style_btn = QPushButton(self.layoutWidget2)
        self.classic_style_btn.setObjectName(u"classic_style_btn")
        self.classic_style_btn.setMinimumSize(QSize(120, 120))
        self.classic_style_btn.setMaximumSize(QSize(120, 120))
        self.classic_style_btn.setStyleSheet(u"QPushButton {\n"
                                             "                                                qproperty-icon: url(:/Graphics/Classic.png); /* set the button icon */\n"
                                             "                                                }\n"
                                             "                                            ")
        self.classic_style_btn.setCheckable(True)

        self.StyleLayout.addWidget(self.classic_style_btn)

        self.colorful_style_btn = QPushButton(self.layoutWidget2)
        self.colorful_style_btn.setObjectName(u"colorful_style_btn")
        sizePolicy.setHeightForWidth(self.colorful_style_btn.sizePolicy().hasHeightForWidth())
        self.colorful_style_btn.setSizePolicy(sizePolicy)
        self.colorful_style_btn.setMinimumSize(QSize(130, 130))
        self.colorful_style_btn.setMaximumSize(QSize(130, 130))
        self.colorful_style_btn.setStyleSheet(u"QPushButton {\n"
                                              "                                                qproperty-icon: url(:/Graphics/Colorful.png); /* set the button icon */\n"
                                              "                                                }\n"
                                              "\n"
                                              "                                            ")
        self.colorful_style_btn.setCheckable(True)

        self.StyleLayout.addWidget(self.colorful_style_btn)

        self.realistic_style_btn = QPushButton(self.layoutWidget2)
        self.realistic_style_btn.setObjectName(u"realistic_style_btn")
        self.realistic_style_btn.setMinimumSize(QSize(120, 120))
        self.realistic_style_btn.setMaximumSize(QSize(120, 120))
        self.realistic_style_btn.setStyleSheet(u"QPushButton { qproperty-icon: url(:/Graphics/Realistic.png); }")
        self.realistic_style_btn.setCheckable(True)
        self.StyleLayout.addWidget(self.realistic_style_btn)

        self.soft_style_btn = QPushButton(self.layoutWidget2)
        self.soft_style_btn.setObjectName(u"soft_style_btn")
        self.soft_style_btn.setMinimumSize(QSize(120, 120))
        self.soft_style_btn.setMaximumSize(QSize(120, 120))
        self.soft_style_btn.setStyleSheet(u"QPushButton { qproperty-icon: url(:/Graphics/Soft.png); }")
        self.soft_style_btn.setCheckable(True)
        self.StyleLayout.addWidget(self.soft_style_btn)

        self.movie_style_btn = QPushButton(self.layoutWidget2)
        self.movie_style_btn.setObjectName(u"movie_style_btn")
        self.movie_style_btn.setMinimumSize(QSize(120, 120))
        self.movie_style_btn.setMaximumSize(QSize(120, 120))
        self.movie_style_btn.setStyleSheet(u"QPushButton { qproperty-icon: url(:/Graphics/Movie.png); }")
        self.movie_style_btn.setCheckable(True)
        self.StyleLayout.addWidget(self.movie_style_btn)

        self.StyleFrame.setStyleSheet(u"QPushButton { border: none; border-image: none; background: transparent; icon-size: 100%; qproperty-iconSize: 110px; qproperty-text: \"\"; qproperty-flat: true; padding: 0; }\n"
                                      "QPushButton:checked { background: transparent; border-width: 4px; border-image: url(:/Graphics/checked.png); }\n"
                                      "QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.StyleFrame, 2, 0, 1, 3)

        self.ShadowFrame = QFrame(self.frame)
        self.ShadowFrame.setObjectName(u"ShadowFrame")
        self.ShadowFrame.setFixedHeight(80)
        self.shadow_label = QLabel(self.ShadowFrame)
        self.shadow_label.setObjectName(u"shadow_label")
        self.shadow_label.setGeometry(QRect(10, 5, 200, 25))
        self.shadow_label.setFont(font_header)
        self.shadow_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget_2 = QWidget(self.ShadowFrame)
        self.layoutWidget_2.setObjectName(u"layoutWidget_2")
        self.layoutWidget_2.setGeometry(QRect(10, 35, 287, 40))
        self.ShadowLayout = QHBoxLayout(self.layoutWidget_2)
        self.ShadowLayout.setSpacing(5)
        self.ShadowLayout.setObjectName(u"ShadowLayout")
        self.ShadowLayout.setContentsMargins(0, 0, 0, 0)
        self.disable_shadow_btn = QPushButton(self.layoutWidget_2)
        self.disable_shadow_btn.setObjectName(u"disable_shadow_btn")
        self.disable_shadow_btn.setEnabled(False)
        self.disable_shadow_btn.setMinimumSize(QSize(120, 35))
        self.disable_shadow_btn.setMaximumSize(QSize(120, 35))
        self.disable_shadow_btn.setFont(font3)
        self.disable_shadow_btn.setCheckable(True)
        self.ShadowLayout.addWidget(self.disable_shadow_btn)

        self.enable_shadow_btn = QPushButton(self.layoutWidget_2)
        self.enable_shadow_btn.setObjectName(u"enable_shadow_btn")
        self.enable_shadow_btn.setEnabled(False)
        self.enable_shadow_btn.setMinimumSize(QSize(120, 35))
        self.enable_shadow_btn.setMaximumSize(QSize(120, 35))
        self.enable_shadow_btn.setFont(font3)
        self.enable_shadow_btn.setCheckable(True)
        self.ShadowLayout.addWidget(self.enable_shadow_btn)

        self.ShadowFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.ShadowFrame, 3, 0, 1, 1)

        self.ResolutionkrFrame = QFrame(self.frame)
        self.ResolutionkrFrame.setObjectName(u"ResolutionkrFrame")
        self.ResolutionkrFrame.setMinimumSize(QSize(1, 1))
        self.ResolutionkrFrame.setMaximumSize(QSize(9999, 9999))
        self.ResolutionkrFrame.setFixedHeight(80)
        self.resolution_label = QLabel(self.ResolutionkrFrame)
        self.resolution_label.setObjectName(u"resolution_label")
        self.resolution_label.setGeometry(QRect(10, 5, 200, 25))
        self.resolution_label.setFont(font_header)
        self.resolution_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.resolution_btn = QPushButton(self.ResolutionkrFrame)
        self.resolution_btn.setObjectName(u"resolution_btn")
        self.resolution_btn.setGeometry(QRect(10, 35, 120, 35))
        self.resolution_btn.setMinimumSize(QSize(120, 35))
        self.resolution_btn.setMaximumSize(QSize(120, 35))
        self.resolution_btn.setFont(font3)
        self.resolution_btn.setCheckable(True)

        self.ResolutionkrFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.ResolutionkrFrame, 4, 2, 1, 1)

        self.AntialiasingFrame = QFrame(self.frame)
        self.AntialiasingFrame.setObjectName(u"AntialiasingFrame")
        self.AntialiasingFrame.setFixedHeight(80)
        self.aa_label = QLabel(self.AntialiasingFrame)
        self.aa_label.setObjectName(u"aa_label")
        self.aa_label.setGeometry(QRect(10, 5, 200, 25))
        self.aa_label.setFont(font_header)
        self.aa_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget_aa = QWidget(self.AntialiasingFrame)
        self.layoutWidget_aa.setObjectName(u"layoutWidget_aa")
        self.layoutWidget_aa.setGeometry(QRect(10, 35, 650, 40))
        self.AntialiasingLayout = QHBoxLayout(self.layoutWidget_aa)
        self.AntialiasingLayout.setSpacing(5)
        self.AntialiasingLayout.setObjectName(u"AntialiasingLayout")
        self.AntialiasingLayout.setContentsMargins(0, 0, 0, 0)
        self.aa_close_btn = QPushButton(self.layoutWidget_aa)
        self.aa_close_btn.setObjectName(u"aa_close_btn")
        self.aa_close_btn.setMinimumSize(QSize(120, 35))
        self.aa_close_btn.setMaximumSize(QSize(120, 35))
        self.aa_close_btn.setFont(font3)
        self.aa_close_btn.setCheckable(True)
        self.AntialiasingLayout.addWidget(self.aa_close_btn)

        self.aa_2x_btn = QPushButton(self.layoutWidget_aa)
        self.aa_2x_btn.setObjectName(u"aa_2x_btn")
        self.aa_2x_btn.setMinimumSize(QSize(120, 35))
        self.aa_2x_btn.setMaximumSize(QSize(120, 35))
        self.aa_2x_btn.setFont(font3)
        self.aa_2x_btn.setCheckable(True)
        self.AntialiasingLayout.addWidget(self.aa_2x_btn)

        self.aa_4x_btn = QPushButton(self.layoutWidget_aa)
        self.aa_4x_btn.setObjectName(u"aa_4x_btn")
        self.aa_4x_btn.setMinimumSize(QSize(120, 35))
        self.aa_4x_btn.setMaximumSize(QSize(120, 35))
        self.aa_4x_btn.setFont(font3)
        self.aa_4x_btn.setCheckable(True)
        self.AntialiasingLayout.addWidget(self.aa_4x_btn)

        self.AntialiasingFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.AntialiasingFrame, 3, 1, 1, 2)

        self.PowerSavingFrame = QFrame(self.frame)
        self.PowerSavingFrame.setObjectName(u"PowerSavingFrame")
        self.PowerSavingFrame.setFixedHeight(80)
        self.ps_label = QLabel(self.PowerSavingFrame)
        self.ps_label.setObjectName(u"ps_label")
        self.ps_label.setGeometry(QRect(10, 5, 200, 25))
        self.ps_label.setFont(font_header)
        self.ps_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget_ps = QWidget(self.PowerSavingFrame)
        self.layoutWidget_ps.setObjectName(u"layoutWidget_ps")
        self.layoutWidget_ps.setGeometry(QRect(10, 35, 260, 40))
        self.PowerSavingLayout = QHBoxLayout(self.layoutWidget_ps)
        self.PowerSavingLayout.setSpacing(5)
        self.PowerSavingLayout.setObjectName(u"PowerSavingLayout")
        self.PowerSavingLayout.setContentsMargins(0, 0, 0, 0)
        self.ps_close_btn = QPushButton(self.layoutWidget_ps)
        self.ps_close_btn.setObjectName(u"ps_close_btn")
        self.ps_close_btn.setMinimumSize(QSize(120, 35))
        self.ps_close_btn.setMaximumSize(QSize(120, 35))
        self.ps_close_btn.setFont(font3)
        self.ps_close_btn.setCheckable(True)
        self.PowerSavingLayout.addWidget(self.ps_close_btn)

        self.ps_open_btn = QPushButton(self.layoutWidget_ps)
        self.ps_open_btn.setObjectName(u"ps_open_btn")
        self.ps_open_btn.setMinimumSize(QSize(120, 35))
        self.ps_open_btn.setMaximumSize(QSize(120, 35))
        self.ps_open_btn.setFont(font3)
        self.ps_open_btn.setCheckable(True)
        self.PowerSavingLayout.addWidget(self.ps_open_btn)

        self.PowerSavingFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.PowerSavingFrame, 4, 1, 1, 1)

        self.AutoAdjustFrame = QFrame(self.frame)
        self.AutoAdjustFrame.setObjectName(u"AutoAdjustFrame")
        self.AutoAdjustFrame.setFixedHeight(80)
        self.auto_label = QLabel(self.AutoAdjustFrame)
        self.auto_label.setObjectName(u"auto_label")
        self.auto_label.setGeometry(QRect(10, 5, 300, 25))
        self.auto_label.setFont(font_header)
        self.auto_label.setStyleSheet(u"color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;")
        self.layoutWidget_auto = QWidget(self.AutoAdjustFrame)
        self.layoutWidget_auto.setObjectName(u"layoutWidget_auto")
        self.layoutWidget_auto.setGeometry(QRect(10, 35, 260, 40))
        self.AutoAdjustLayout = QHBoxLayout(self.layoutWidget_auto)
        self.AutoAdjustLayout.setSpacing(5)
        self.AutoAdjustLayout.setObjectName(u"AutoAdjustLayout")
        self.AutoAdjustLayout.setContentsMargins(0, 0, 0, 0)
        self.auto_close_btn = QPushButton(self.layoutWidget_auto)
        self.auto_close_btn.setObjectName(u"auto_close_btn")
        self.auto_close_btn.setMinimumSize(QSize(120, 35))
        self.auto_close_btn.setMaximumSize(QSize(120, 35))
        self.auto_close_btn.setFont(font3)
        self.auto_close_btn.setCheckable(True)
        self.AutoAdjustLayout.addWidget(self.auto_close_btn)

        self.auto_open_btn = QPushButton(self.layoutWidget_auto)
        self.auto_open_btn.setObjectName(u"auto_open_btn")
        self.auto_open_btn.setMinimumSize(QSize(120, 35))
        self.auto_open_btn.setMaximumSize(QSize(120, 35))
        self.auto_open_btn.setFont(font3)
        self.auto_open_btn.setCheckable(True)
        self.AutoAdjustLayout.addWidget(self.auto_open_btn)

        self.AutoAdjustFrame.setStyleSheet(u"QFrame { background: rgba(40,40,40,160); border: 1px solid rgba(255,255,255,10); border-radius: 12px; }")
        self.gridLayout.addWidget(self.AutoAdjustFrame, 4, 0, 1, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        self.gridLayout.addItem(self.verticalSpacer, 6, 0, 1, 3)


        self.stackedWidget.addWidget(self.gfx_page)
        self.other_page = QWidget()
        self.other_page.setObjectName(u"other_page")
        self.other_page_background = QLabel(self.other_page)
        self.other_page_background.setObjectName(u"other_page_background")
        self.other_page_background.setGeometry(QRect(-30, -80, 1311, 741))
        self.other_page_background.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.tempcleaner_other_btn = QPushButton(self.other_page)
        self.tempcleaner_other_btn.setObjectName(u"tempcleaner_other_btn")
        self.tempcleaner_other_btn.setGeometry(QRect(50, 120, 411, 51))
        self.tempcleaner_other_btn.setMinimumSize(QSize(141, 1))
        self.tempcleaner_other_btn.setMaximumSize(QSize(999, 999))
        font8 = QFont(font_family)
        font8.setPointSize(20)
        font8.setBold(True)
        font8.setWeight(75)
        font8.setKerning(False)
        self.tempcleaner_other_btn.setFont(font8)
        self.tempcleaner_other_btn.setStyleSheet(u"")
        self.tempcleaner_other_btn.setCheckable(False)
        self.forceclosegl_other_btn = QPushButton(self.other_page)
        self.forceclosegl_other_btn.setObjectName(u"forceclosegl_other_btn")
        self.forceclosegl_other_btn.setGeometry(QRect(50, 190, 411, 51))
        self.forceclosegl_other_btn.setMinimumSize(QSize(141, 1))
        self.forceclosegl_other_btn.setMaximumSize(QSize(999, 999))
        self.forceclosegl_other_btn.setFont(font8)
        self.forceclosegl_other_btn.setStyleSheet(u"QPushButton {\n"
                                                  "                                background-color: rgba(255, 0, 4, 50);\n"
                                                  "                                }\n"
                                                  "\n"
                                                  "\n"
                                                  "                            ")
        self.forceclosegl_other_btn.setCheckable(False)
        self.dns_dropdown = QComboBox(self.other_page)
        self.dns_dropdown.addItem("")
        self.dns_dropdown.addItem("")
        self.dns_dropdown.addItem("")
        self.dns_dropdown.addItem("")
        self.dns_dropdown.addItem("")
        self.dns_dropdown.setObjectName(u"dns_dropdown")
        self.dns_dropdown.setGeometry(QRect(540, 280, 301, 46))
        self.dns_dropdown.setFont(font2)
        self.dns_dropdown.setStyleSheet(u"")
        self.shortcut_dropdown = QComboBox(self.other_page)
        self.shortcut_dropdown.addItem("")
        self.shortcut_dropdown.addItem("")
        self.shortcut_dropdown.addItem("")
        self.shortcut_dropdown.addItem("")
        self.shortcut_dropdown.addItem("")
        self.shortcut_dropdown.setObjectName(u"shortcut_dropdown")
        self.shortcut_dropdown.setGeometry(QRect(540, 150, 301, 46))
        self.shortcut_dropdown.setFont(font2)
        self.shortcut_dropdown.setStyleSheet(u"")
        self.optimizer_label = QLabel(self.other_page)
        self.optimizer_label.setObjectName(u"optimizer_label")
        self.optimizer_label.setGeometry(QRect(30, 50, 351, 51))
        font9 = QFont(font_family)
        font9.setPointSize(18)
        font9.setBold(True)
        font9.setWeight(75)
        self.optimizer_label.setFont(font9)
        self.optimizer_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.shortcut_other_btn = QPushButton(self.other_page)
        self.shortcut_other_btn.setObjectName(u"shortcut_other_btn")
        self.shortcut_other_btn.setGeometry(QRect(854, 150, 221, 46))
        self.shortcut_other_btn.setFont(font8)
        self.shortcut_other_btn.setStyleSheet(u"")
        self.shortcut_other_btn.setCheckable(False)
        self.line = QFrame(self.other_page)
        self.line.setObjectName(u"line")
        self.line.setGeometry(QRect(480, 110, 20, 361))
        self.line.setFrameShape(QFrame.VLine)
        self.line.setFrameShadow(QFrame.Sunken)
        self.shortcut_label = QLabel(self.other_page)
        self.shortcut_label.setObjectName(u"shortcut_label")
        self.shortcut_label.setGeometry(QRect(520, 90, 351, 51))
        self.shortcut_label.setFont(font9)
        self.shortcut_label.setStyleSheet("""
            QLabel {
                color: #00ffcc;
                text-transform: uppercase;
                letter-spacing: 3px;
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.dns_label = QLabel(self.other_page)
        self.dns_label.setObjectName(u"dns_label")
        self.dns_label.setGeometry(QRect(520, 220, 351, 51))
        self.dns_label.setFont(font9)
        self.dns_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.dns_other_btn = QPushButton(self.other_page)
        self.dns_other_btn.setObjectName(u"dns_other_btn")
        self.dns_other_btn.setGeometry(QRect(854, 280, 221, 46))
        self.dns_other_btn.setFont(font8)
        self.dns_other_btn.setStyleSheet(u"")
        self.dns_other_btn.setCheckable(False)
        self.dns_status_label = QLabel(self.other_page)
        self.dns_status_label.setObjectName(u"dns_status_label")
        self.dns_status_label.setGeometry(QRect(550, 330, 301, 31))
        self.dns_status_label.setFont(font4)
        self.dns_status_label.setStyleSheet(u"color: #969696;")
        self.dns_status_label.setStyleSheet(u"color: #969696;")
        self.stackedWidget.addWidget(self.other_page)
        
        # Registry Page
        self.registry_page = QWidget()
        self.registry_page.setObjectName(u"registry_page")
        self.registry_page_bg = QLabel(self.registry_page)
        self.registry_page_bg.setObjectName(u"registry_page_bg")
        self.registry_page_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.registry_page_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.registry_label = QLabel(self.registry_page)
        self.registry_label.setObjectName(u"registry_label")
        self.registry_label.setGeometry(QRect(30, 50, 600, 60))
        self.registry_label.setFont(font9)
        self.registry_label.setStyleSheet(u"color: white;")
        self.registry_label.setAlignment(Qt.AlignLeft)
        self.stackedWidget.addWidget(self.registry_page)

        # Gameloop Settings Page
        self.gameloop_page = QWidget()
        self.gameloop_page.setObjectName(u"gameloop_page")
        self.gameloop_page_bg = QLabel(self.gameloop_page)
        self.gameloop_page_bg.setObjectName(u"gameloop_page_bg")
        self.gameloop_page_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.gameloop_page_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.gameloop_label = QLabel(self.gameloop_page)
        self.gameloop_label.setObjectName(u"gameloop_label")
        self.gameloop_label.setGeometry(QRect(30, 25, 400, 50))
        self.gameloop_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.gameloop_label.setText("EMULATOR SETTINGS")

        # Main Container with Grid Layout for Cards
        self.gl_grid_container = QWidget(self.gameloop_page)
        self.gl_grid_container.setGeometry(QRect(30, 80, 1030, 420))
        self.gl_main_layout = QGridLayout(self.gl_grid_container)
        self.gl_main_layout.setSpacing(15)
        self.gl_main_layout.setContentsMargins(0, 0, 0, 0)

        # Helper to create a card
        def create_gl_card(title_text):
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background: rgba(40, 40, 40, 160);
                    border: 1px solid rgba(255, 255, 255, 12);
                    border-radius: 12px;
                }
                QLabel {
                    background: transparent;
                    border: none;
                    color: #ffffff;
                }
                QComboBox, QLineEdit {
                    background: rgba(0, 0, 0, 150);
                    border: 1px solid rgba(0, 255, 204, 0.4);
                    border-radius: 6px;
                    color: #ffffff;
                    padding-left: 8px;
                }
                QLineEdit:focus {
                    border: 1px solid #00ffcc;
                }
            """)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(15, 10, 15, 15)
            layout.setSpacing(10)

            header = QLabel(title_text)
            header.setFont(font_header)
            header.setStyleSheet("color: #00ffcc; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; padding-bottom: 5px; border-bottom: 1px solid rgba(0, 255, 204, 0.2);")
            layout.addWidget(header)
            
            content_layout = QGridLayout()
            content_layout.setSpacing(10)
            layout.addLayout(content_layout)
            layout.addStretch()
            
            return card, content_layout

        # Card 1: Performance
        self.perf_card, self.perf_layout = create_gl_card("PERFORMANCE SETTINGS")
        
        self.gl_engine_label = QLabel("Engine Mode:")
        self.gl_engine_label.setFont(font3)
        self.gl_engine_combo = QComboBox()
        self.gl_engine_combo.addItems(["Auto", "OpenGL+", "DirectX+", "Vulkan"])
        self.gl_engine_combo.setFont(font3)
        self.gl_engine_combo.setMinimumHeight(35)
        self.perf_layout.addWidget(self.gl_engine_label, 0, 0)
        self.perf_layout.addWidget(self.gl_engine_combo, 0, 1)

        self.gl_memory_label = QLabel("Memory (RAM):")
        self.gl_memory_label.setFont(font3)
        self.gl_memory_combo = QComboBox()
        self.gl_memory_combo.addItems(["Auto", "1024MB", "2048MB", "4096MB", "8192MB", "12288MB", "16384MB", "20480MB", "24576MB"])
        self.gl_memory_combo.setFont(font3)
        self.gl_memory_combo.setMinimumHeight(35)
        self.perf_layout.addWidget(self.gl_memory_label, 1, 0)
        self.perf_layout.addWidget(self.gl_memory_combo, 1, 1)

        self.gl_cpu_label = QLabel("CPU Cores:")
        self.gl_cpu_label.setFont(font3)
        self.gl_cpu_combo = QComboBox()
        self.gl_cpu_combo.addItems(["Auto", "1 Core", "2 Cores", "4 Cores", "8 Cores", "12 Cores", "16 Cores", "20 Cores"])
        self.gl_cpu_combo.setFont(font3)
        self.gl_cpu_combo.setMinimumHeight(35)
        self.perf_layout.addWidget(self.gl_cpu_label, 2, 0)
        self.perf_layout.addWidget(self.gl_cpu_combo, 2, 1)

        self.btn_layout = QHBoxLayout()
        self.btn_layout.setSpacing(10)

        self.gl_auto_opt_btn = QPushButton("AUTO OPTIMIZE")
        self.gl_auto_opt_btn.setMinimumHeight(35)
        self.gl_auto_opt_btn.setFont(font3)
        self.gl_auto_opt_btn.setStyleSheet("""
            QPushButton {
                background: rgba(0, 255, 204, 0.1);
                border: 1px solid rgba(0, 255, 204, 0.6);
                border-radius: 6px;
                color: #00ffcc;
            }
            QPushButton:hover {
                background: #00ffcc;
                color: black;
            }
        """)
        
        self.gl_pc_opt_btn = QPushButton("PC OPTIMIZE")
        self.gl_pc_opt_btn.setMinimumHeight(35)
        self.gl_pc_opt_btn.setFont(font3)
        self.gl_pc_opt_btn.setStyleSheet("""
            QPushButton {
                background: rgba(0, 153, 255, 0.1);
                border: 1px solid rgba(0, 153, 255, 0.6);
                border-radius: 6px;
                color: #0099ff;
            }
            QPushButton:hover {
                background: #0099ff;
                color: white;
            }
        """)
        
        self.btn_layout.addWidget(self.gl_auto_opt_btn)
        self.btn_layout.addWidget(self.gl_pc_opt_btn)
        self.perf_layout.addLayout(self.btn_layout, 3, 0, 1, 2)

        # Card 2: Display
        self.display_card, self.display_layout = create_gl_card("DISPLAY SETTINGS")

        self.gl_res_label = QLabel("Resolution:")
        self.gl_res_label.setFont(font3)
        self.res_input_frame = QFrame()
        self.res_input_frame.setStyleSheet("background: transparent; border: none;")
        self.res_input_layout = QHBoxLayout(self.res_input_frame)
        self.res_input_layout.setContentsMargins(0, 0, 0, 0)
        self.res_input_layout.setSpacing(5)
        
        self.gl_res_w_input = QLineEdit()
        self.gl_res_w_input.setPlaceholderText("W")
        self.gl_res_w_input.setFont(font3)
        self.gl_res_w_input.setMinimumHeight(35)
        self.gl_res_w_input.setFixedWidth(75)
        
        self.gl_res_x_label = QLabel("x")
        self.gl_res_x_label.setStyleSheet("color: #00ffcc; font-weight: bold;")
        
        self.gl_res_h_input = QLineEdit()
        self.gl_res_h_input.setPlaceholderText("H")
        self.gl_res_h_input.setFont(font3)
        self.gl_res_h_input.setMinimumHeight(35)
        self.gl_res_h_input.setFixedWidth(75)
        
        self.res_input_layout.addWidget(self.gl_res_w_input)
        self.res_input_layout.addWidget(self.gl_res_x_label)
        self.res_input_layout.addWidget(self.gl_res_h_input)
        self.res_input_layout.addStretch()
        
        self.display_layout.addWidget(self.gl_res_label, 0, 0)
        self.display_layout.addWidget(self.res_input_frame, 0, 1)

        self.gl_dpi_label = QLabel("Screen DPI:")
        self.gl_dpi_label.setFont(font3)
        self.gl_dpi_combo = QComboBox()
        self.gl_dpi_combo.addItems(["120", "160", "240", "320", "480"])
        self.gl_dpi_combo.setFont(font3)
        self.gl_dpi_combo.setMinimumHeight(35)
        self.display_layout.addWidget(self.gl_dpi_label, 1, 0)
        self.display_layout.addWidget(self.gl_dpi_combo, 1, 1)

        self.gl_refresh_label = QLabel("Refresh Rate:")
        self.gl_refresh_label.setFont(font3)
        self.gl_refresh_combo = QComboBox()
        self.gl_refresh_combo.addItems(["60 Hz", "90 Hz", "120 Hz", "144 Hz", "180 Hz"])
        self.gl_refresh_combo.setFont(font3)
        self.gl_refresh_combo.setMinimumHeight(35)
        self.display_layout.addWidget(self.gl_refresh_label, 2, 0)
        self.display_layout.addWidget(self.gl_refresh_combo, 2, 1)

        # Card 3: Device
        self.device_card, self.device_layout = create_gl_card("DEVICE & QUALITY")

        self.gl_model_label = QLabel("Device Name:")
        self.gl_model_label.setFont(font3)
        self.gl_model_input = QLineEdit()
        self.gl_model_input.setPlaceholderText("ROG Phone 3")
        self.gl_model_input.setFont(font3)
        self.gl_model_input.setMinimumHeight(35)
        self.device_layout.addWidget(self.gl_model_label, 0, 0)
        self.device_layout.addWidget(self.gl_model_input, 0, 1)

        self.gl_type_label = QLabel("Model Type:")
        self.gl_type_label.setFont(font3)
        self.gl_type_input = QLineEdit()
        self.gl_type_input.setPlaceholderText("ASUS_I003D")
        self.gl_type_input.setFont(font3)
        self.gl_type_input.setMinimumHeight(35)
        self.device_layout.addWidget(self.gl_type_label, 1, 0)
        self.device_layout.addWidget(self.gl_type_input, 1, 1)

        self.gl_quality_label = QLabel("Render Quality:")
        self.gl_quality_label.setFont(font3)
        self.gl_quality_combo = QComboBox()
        self.gl_quality_combo.addItems(["Auto", "Smooth", "Balanced", "HD"])
        self.gl_quality_combo.setFont(font3)
        self.gl_quality_combo.setMinimumHeight(35)
        self.device_layout.addWidget(self.gl_quality_label, 2, 0)
        self.device_layout.addWidget(self.gl_quality_combo, 2, 1)

        # Card 4: Advanced
        self.advanced_card, self.adv_layout = create_gl_card("ADVANCED ENGINE")

        adv_widgets = [
            ("Root Mode:", "gl_root_label", "gl_root_combo", ["Disable", "Enable"]),
            ("Anti-Aliasing:", "gl_aa_label", "gl_aa_combo", ["Close", "Balanced", "Ultra"]),
            ("Vert. Sync:", "gl_vsync_label", "gl_vsync_combo", ["Disable", "Enable"]),
            ("Render Opt.:", "gl_opt_label", "gl_opt_combo", ["Disable", "Enable"]),
            ("Indep. GPU:", "gl_gpu_label", "gl_gpu_combo", ["Disable", "Enable"]),
            ("ASTC Texture:", "gl_astc_label", "gl_astc_combo", ["Disable", "Enable"])
        ]

        for i, (label_text, label_obj, combo_obj, items) in enumerate(adv_widgets):
            label = QLabel(label_text)
            label.setFont(font3)
            combo = QComboBox()
            combo.addItems(items)
            combo.setFont(font3)
            combo.setMinimumHeight(28)
            setattr(self, label_obj, label)
            setattr(self, combo_obj, combo)
            self.adv_layout.addWidget(label, i // 2, (i % 2) * 2)
            self.adv_layout.addWidget(combo, i // 2, (i % 2) * 2 + 1)

        # Add cards to main layout
        self.gl_main_layout.addWidget(self.perf_card, 0, 0)
        self.gl_main_layout.addWidget(self.display_card, 0, 1)
        self.gl_main_layout.addWidget(self.device_card, 1, 0)
        self.gl_main_layout.addWidget(self.advanced_card, 1, 1)

        # Apply Button
        self.gl_apply_btn = QPushButton(self.gameloop_page)
        self.gl_apply_btn.setText("APPLY CHANGES")
        self.gl_apply_btn.setObjectName("gl_apply_btn")
        self.gl_apply_btn.setGeometry(QRect(130, 515, 930, 45))
        font_btn = QFont(font_family)
        font_btn.setPointSize(16)
        font_btn.setBold(True)
        self.gl_apply_btn.setFont(font_btn)
        self.gl_apply_btn.setStyleSheet("""
            QPushButton {
                 background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #00ffcc, stop:1 #0099ff);
                 color: black;
                 border-radius: 8px;
                 font-weight: bold;
            }
            QPushButton:hover {
                 background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #00e6b8, stop:1 #008ae6);
            }
            QPushButton:pressed {
                 background: #00b38f;
            }
        """)

        self.stackedWidget.addWidget(self.gameloop_page)



        self.stackedWidget.addWidget(self.gameloop_page)

        # Resolution Changer Page
        self.ipad_view_page = QWidget()
        self.ipad_view_page.setObjectName(u"ipad_view_page")
        self.ipad_view_page_bg = QLabel(self.ipad_view_page)
        self.ipad_view_page_bg.setObjectName(u"ipad_view_page_bg")
        self.ipad_view_page_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.ipad_view_page_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.ipad_view_label = QLabel(self.ipad_view_page)
        self.ipad_view_label.setObjectName(u"ipad_view_label")
        self.ipad_view_label.setGeometry(QRect(30, 50, 600, 60))
        self.ipad_view_label.setFont(font9)
        self.ipad_view_label.setStyleSheet(u"color: white;")
        self.ipad_view_label.setAlignment(Qt.AlignLeft)

        # Moved iPad Widgets
        self.ipad_label = QLabel(self.ipad_view_page)
        self.ipad_label.setObjectName(u"ipad_label")
        self.ipad_label.setGeometry(QRect(50, 130, 400, 51))
        self.ipad_label.setFont(font9)
        self.ipad_label.setStyleSheet(u"border: none; color: rgb(255, 255, 255);")

        self.ipad_dropdown = QComboBox(self.ipad_view_page)
        self.ipad_dropdown.addItem("")
        self.ipad_dropdown.addItem("")
        self.ipad_dropdown.addItem("")
        self.ipad_dropdown.addItem("")
        self.ipad_dropdown.setObjectName(u"ipad_dropdown")
        self.ipad_dropdown.setGeometry(QRect(50, 190, 301, 46))
        self.ipad_dropdown.setFont(font2)
        self.ipad_dropdown.setStyleSheet(u"")

        self.ipad_other_btn = QPushButton(self.ipad_view_page)
        self.ipad_other_btn.setObjectName(u"ipad_other_btn")
        self.ipad_other_btn.setGeometry(QRect(370, 190, 221, 46))
        self.ipad_other_btn.setFont(font8)
        self.ipad_other_btn.setStyleSheet(u"")
        self.ipad_other_btn.setCheckable(False)

        self.ipad_code = QLineEdit(self.ipad_view_page)
        self.ipad_code.setObjectName(u"ipad_code")
        self.ipad_code.setGeometry(QRect(50, 250, 301, 31))
        font10 = QFont(font_family)
        font10.setPointSize(17)
        font10.setBold(True)
        self.ipad_code.setFont(font10)
        self.ipad_code.setStyleSheet(u"border-image: url(:/Graphics/fps.png); text-align: center; color: #969696;")
        self.ipad_code.setReadOnly(True)

        self.ipad_rest_btn = QPushButton(self.ipad_view_page)
        self.ipad_rest_btn.setObjectName(u"ipad_rest_btn")
        self.ipad_rest_btn.setGeometry(QRect(370, 250, 221, 31))
        font12 = QFont(font_family)
        font12.setPointSize(15)
        font12.setBold(True)
        self.ipad_rest_btn.setFont(font12)
        self.ipad_rest_btn.setStyleSheet(u"")
        self.ipad_rest_btn.setCheckable(False)

        self.ipad_code_label = QLabel(self.ipad_view_page)
        self.ipad_code_label.setObjectName(u"ipad_code_label")
        self.ipad_code_label.setGeometry(QRect(60, 280, 251, 21))
        font11 = QFont(font_family)
        font11.setPointSize(12)
        font11.setBold(True)
        self.ipad_code_label.setFont(font11)
        self.ipad_code_label.setStyleSheet(u"color: #969696;")
        
        self.stackedWidget.addWidget(self.ipad_view_page)
        
        # PUBG Advanced Page
        self.advanced_page = QWidget()
        self.advanced_page.setObjectName(u"advanced_page")
        self.advanced_bg = QLabel(self.advanced_page)
        self.advanced_bg.setObjectName(u"advanced_bg")
        self.advanced_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.advanced_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.advanced_label = QLabel(self.advanced_page)
        self.advanced_label.setObjectName(u"advanced_label")
        self.advanced_label.setGeometry(QRect(30, 25, 600, 50))
        self.advanced_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.advanced_label.setText("PUBG ADVANCED SETTINGS")
        
        # Scroll Area for Advanced Settings
        self.adv_scroll = QScrollArea(self.advanced_page)
        self.adv_scroll.setGeometry(QRect(30, 100, 1020, 530))
        self.adv_scroll.setWidgetResizable(True)
        self.adv_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { background: rgba(40, 40, 40, 100); width: 10px; border-radius: 5px; }
            QScrollBar::handle:vertical { background: rgba(0, 255, 204, 0.3); border-radius: 5px; }
        """)
        
        self.adv_container = QWidget()
        self.adv_container.setStyleSheet("background: transparent;")
        self.adv_vbox = QVBoxLayout(self.adv_container)
        self.adv_vbox.setSpacing(15)
        self.adv_vbox.setContentsMargins(10, 10, 20, 10)

        def create_adv_card(title_text):
            frame = QFrame()
            frame.setStyleSheet("""
                QFrame {
                    background-color: rgba(40, 40, 40, 160);
                    border: 1px solid rgba(255, 255, 255, 10);
                    border-radius: 12px;
                }
            """)
            layout = QVBoxLayout(frame)
            layout.setContentsMargins(15, 12, 15, 15)
            layout.setSpacing(10)
            
            lbl = QLabel(title_text)
            lbl.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px;")
            layout.addWidget(lbl)
            return frame, layout

        # 1. Aim Assist
        self.card_aim, self.aim_layout = create_adv_card("AIM ASSIST CONTROL")
        self.aim_btn_layout = QHBoxLayout()
        self.aim_enable_btn = QPushButton("ENABLE")
        self.aim_strong_btn = QPushButton("STRONG")
        self.aim_disable_btn = QPushButton("DISABLE")
        for btn in [self.aim_enable_btn, self.aim_strong_btn, self.aim_disable_btn]:
            btn.setCheckable(True)
            btn.setFixedSize(120, 40)
            btn.setFont(font3)
            btn.setStyleSheet("""
                QPushButton { background: rgba(0,0,0,100); border: 1px solid #444; color: white; border-radius: 8px; }
                QPushButton:checked { background: #00ffcc; color: black; font-weight: bold; border: 1px solid #00ffcc; }
                QPushButton:hover:not(:checked) { background: rgba(0,255,204,30); }
            """)
        self.aim_btn_layout.addWidget(self.aim_enable_btn)
        self.aim_btn_layout.addWidget(self.aim_strong_btn)
        self.aim_btn_layout.addWidget(self.aim_disable_btn)
        self.aim_btn_layout.addStretch()
        self.aim_layout.addLayout(self.aim_btn_layout)
        self.adv_vbox.addWidget(self.card_aim)

        # 2. Sensitivity
        self.card_sens, self.sens_layout = create_adv_card("SENSITIVITY OVERRIDE")
        
        def create_sens_slider(label_name, obj_name, max_val=200):
            row = QHBoxLayout()
            lbl = QLabel(label_name)
            lbl.setFixedWidth(150)
            lbl.setStyleSheet("color: white; font-size: 12px;")
            
            slider = QSlider(Qt.Horizontal)
            slider.setObjectName(obj_name)
            slider.setRange(1, max_val)
            slider.setStyleSheet("""
                QSlider::groove:horizontal { background: #333; height: 6px; border-radius: 3px; }
                QSlider::handle:horizontal { background: #00ffcc; width: 16px; height: 16px; margin: -5px 0; border-radius: 8px; }
            """)
            
            val_lbl = QLabel("100")
            val_lbl.setFixedWidth(40)
            val_lbl.setStyleSheet("color: #00ffcc; font-weight: bold;")
            slider.valueChanged.connect(lambda v: val_lbl.setText(str(v)))
            
            row.addWidget(lbl)
            row.addWidget(slider)
            row.addWidget(val_lbl)
            return row, slider

        self.row_gen_sens, self.gen_sens_slider = create_sens_slider("General Sensitivity", "gen_sens")
        self.row_ads_sens, self.ads_sens_slider = create_sens_slider("ADS Sensitivity", "ads_sens")
        self.sens_layout.addLayout(self.row_gen_sens)
        self.sens_layout.addLayout(self.row_ads_sens)
        self.adv_vbox.addWidget(self.card_sens)

        # 3. Hit Effect
        self.card_hit, self.hit_layout = create_adv_card("HIT EFFECT COLOR")
        self.hit_btn_layout = QHBoxLayout()
        colors = [("GREEN", "#00ff00"), ("RED", "#ff0000"), ("YELLOW", "#ffff00")]
        self.hit_btns = []
        for name, hex_c in colors:
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setFixedSize(120, 35)
            btn.setStyleSheet(f"""
                QPushButton {{ background: rgba(0,0,0,100); border: 1px solid {hex_c}44; color: white; border-radius: 6px; }}
                QPushButton:checked {{ background: {hex_c}; color: black; font-weight: bold; }}
            """)
            self.hit_btn_layout.addWidget(btn)
            self.hit_btns.append(btn)
        self.hit_btn_layout.addStretch()
        self.hit_layout.addLayout(self.hit_btn_layout)
        
        # Hit Intensity Slider
        self.row_hit_intensity, self.hit_intensity_slider = create_sens_slider("Effect Intensity", "hit_intensity", 100)
        self.hit_intensity_slider.setRange(10, 100)
        self.hit_layout.addLayout(self.row_hit_intensity)
        
        self.adv_vbox.addWidget(self.card_hit)

        # 4. View Settings
        self.card_view, self.view_layout = create_adv_card("VIEW & MOVEMENT")
        self.row_sprint, self.sprint_slider = create_sens_slider("Sprint Sensitivity", "sprint_sens", 100)
        self.row_tpp, self.tpp_slider = create_sens_slider("TPP View Angle", "tpp_view", 180)
        self.tpp_slider.setRange(80, 180)
        self.view_layout.addLayout(self.row_sprint)
        self.view_layout.addLayout(self.row_tpp)
        self.adv_vbox.addWidget(self.card_view)
        
        self.adv_vbox.addStretch()
        self.adv_scroll.setWidget(self.adv_container)
        
        # Connect Button for Advanced
        self.connect_adv_btn = QPushButton(self.advanced_page)
        self.connect_adv_btn.setObjectName(u"connect_adv_btn")
        self.connect_adv_btn.setGeometry(QRect(710, 25, 200, 45))
        self.connect_adv_btn.setFont(font3)
        self.connect_adv_btn.setStyleSheet(u"QPushButton {\n"
                                             "    background: rgba(0, 255, 204, 0.05);\n"
                                             "    border: 1px solid rgba(0, 255, 204, 0.5);\n"
                                             "    border-radius: 10px;\n"
                                             "    color: #00ffcc;\n"
                                             "}\n"
                                             "QPushButton:hover {\n"
                                             "    background: rgba(0, 255, 204, 0.25);\n"
                                             "    border: 1px solid #00ffcc;\n"
                                             "    color: #ffffff;\n"
                                             "}\n"
                                             "QPushButton:checked {\n"
                                             "    background: #00ffcc;\n"
                                             "    color: #000;\n"
                                             "    font-weight: bold;\n"
                                             "}\n"
                                             "QPushButton:disabled {\n"
                                             "    background: rgba(50, 50, 50, 0.5);\n"
                                             "    border: 1px solid #333;\n"
                                             "    color: #666;\n"
                                             "}")
        self.connect_adv_btn.setCheckable(True)
        self.connect_adv_btn.setText("Connect to Gameloop")

        self.adv_spinner = LoadingSpinner(self.advanced_page, 20, "#00ffcc")
        self.adv_spinner.setGeometry(QRect(880, 37, 20, 20))

        # Apply Button for Advanced
        self.apply_adv_btn = QPushButton(self.advanced_page)
        self.apply_adv_btn.setGeometry(QRect(920, 25, 120, 45))
        self.apply_adv_btn.setText("APPLY")
        self.apply_adv_btn.setFont(font3)
        self.apply_adv_btn.setStyleSheet("""
            QPushButton { 
                background: qlineargradient(stop:0 #00ffcc, stop:1 #0099ff); 
                color: black; 
                font-weight: bold; 
                border-radius: 10px;
            }
            QPushButton:hover { background: #00ffcc; }
        """)

        self.stackedWidget.addWidget(self.advanced_page)

        # Android Optimizer Page
        self.android_opt_page = QWidget()
        self.android_opt_page.setObjectName(u"android_opt_page")
        self.android_opt_bg = QLabel(self.android_opt_page)
        self.android_opt_bg.setObjectName(u"android_opt_bg")
        self.android_opt_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.android_opt_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.android_opt_label = QLabel(self.android_opt_page)
        self.android_opt_label.setObjectName(u"android_opt_label")
        self.android_opt_label.setGeometry(QRect(30, 25, 600, 50))
        self.android_opt_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.android_opt_label.setText("ANDROID SYSTEM OPTIMIZER")

        # Scroll Area for Android Optimizer
        self.opt_scroll = QScrollArea(self.android_opt_page)
        self.opt_scroll.setGeometry(QRect(30, 100, 1020, 530))
        self.opt_scroll.setWidgetResizable(True)
        self.opt_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { background: rgba(40, 40, 40, 100); width: 10px; border-radius: 5px; }
            QScrollBar::handle:vertical { background: rgba(0, 255, 204, 0.3); border-radius: 5px; }
        """)

        self.opt_container = QWidget()
        self.opt_container.setStyleSheet("background: transparent;")
        self.opt_vbox = QVBoxLayout(self.opt_container)
        self.opt_vbox.setSpacing(15)
        self.opt_vbox.setContentsMargins(10, 10, 20, 10)

        def create_opt_toggle(label_name, desc):
            row = QHBoxLayout()
            v_layout = QVBoxLayout()
            name_lbl = QLabel(label_name)
            name_lbl.setStyleSheet("color: #00ffcc; font-size: 13px; font-weight: bold;")
            desc_lbl = QLabel(desc)
            desc_lbl.setStyleSheet("color: rgba(255,255,255,150); font-size: 10px; font-style: italic;")
            v_layout.addWidget(name_lbl)
            v_layout.addWidget(desc_lbl)
            
            toggle = QPushButton("OFF")
            toggle.setCheckable(True)
            toggle.setFixedSize(80, 30)
            toggle.setFont(font11)
            toggle.setStyleSheet("""
                QPushButton { background: rgba(0,0,0,120); border: 1px solid #444; color: #888; border-radius: 15px; font-weight: bold; }
                QPushButton:checked { background: #00ffcc; border: 1px solid #00ffcc; color: black; }
                QPushButton:hover:not(:checked) { border: 1px solid #00ffcc; }
            """)
            toggle.toggled.connect(lambda checked: toggle.setText("ON" if checked else "OFF"))
            
            row.addLayout(v_layout)
            row.addStretch()
            row.addWidget(toggle)
            return row, toggle

        # 1. System Turbo
        self.card_turbo, self.turbo_layout = create_adv_card("SYSTEM TURBO")
        self.row_anim, self.opt_anim_btn = create_opt_toggle("Disable System Animations", "Remove Android UI transitions for instant speed.")
        self.row_gpu, self.opt_gpu_btn = create_opt_toggle("Force GPU Rendering", "Force Android to use High-Performance GPU for 2D UI.")
        self.row_hw, self.opt_hw_btn = create_opt_toggle("Disable HW Overlays", "Combine screen layers using GPU (Reduces CPU load).")
        self.turbo_layout.addLayout(self.row_anim)
        self.turbo_layout.addLayout(self.row_gpu)
        self.turbo_layout.addLayout(self.row_hw)
        self.opt_vbox.addWidget(self.card_turbo)

        # 2. Background Control
        self.card_bg, self.bg_layout = create_adv_card("BACKGROUND SERVICES")
        self.row_playstore, self.opt_playstore_btn = create_opt_toggle("Freeze Play Store", "Stop background update checks and Play Protect lag.")
        self.row_sync, self.opt_sync_btn = create_opt_toggle("Disable System Sync", "Kill background data syncing of contacts and accounts.")
        self.row_limit, self.opt_limit_btn = create_opt_toggle("Zero Background Process", "Force Android to only run PUBG (Limit background to 0).")
        self.bg_layout.addLayout(self.row_playstore)
        self.bg_layout.addLayout(self.row_sync)
        self.bg_layout.addLayout(self.row_limit)
        self.opt_vbox.addWidget(self.card_bg)

        # 3. Android Cleanup
        self.card_clean, self.clean_layout = create_adv_card("ANDROID CLEANUP")
        self.row_cache, self.opt_cache_btn = create_opt_toggle("Deep Cache Clean", "Wipe system logs, Tencent MSF junk, and ANR data.")
        self.opt_cache_btn.setToolTip("Clears Tencent MSF logs and system crash data to free up I/O speed.")
        self.clean_layout.addLayout(self.row_cache)
        self.opt_vbox.addWidget(self.card_clean)

        # 4. Performance Core
        self.card_core, self.core_layout = create_adv_card("PERFORMANCE CORE")
        
        self.row_120fps, self.opt_120fps_btn = create_opt_toggle("Lock 120 FPS Fixed", "Force min/max refresh rate to 120Hz (Skips 60Hz drop).")
        self.opt_120fps_btn.setToolTip("Synchronizes Android refresh rate to a fixed 120Hz, preventing the emulator from dropping to 60Hz.")
        
        self.row_ram_boost, self.opt_ram_btn = create_opt_toggle("Max RAM Boost", "Instantly clear memory buffer and boost LMK priority.")
        self.opt_ram_btn.setToolTip("Optimizes the Android Low Memory Killer (LMK) to prioritize PUBG and free up standby memory.")
        
        self.row_input, self.opt_input_btn = create_opt_toggle("Fast Input Response", "Reduce touch lag and increase pointer event rate.")
        self.opt_input_btn.setToolTip("Tunes kernel parameters to reduce mouse-to-screen latency and process input events at a higher rate.")
        
        self.row_throttle, self.opt_throttle_btn = create_opt_toggle("Disable Throttling", "Stop Android from slowing down CPU during long sessions.")
        self.opt_throttle_btn.setToolTip("Disables virtual thermal monitoring to prevent the emulator from throttling performance during long gaming sessions.")
        
        self.core_layout.addLayout(self.row_120fps)
        self.core_layout.addLayout(self.row_ram_boost)
        self.core_layout.addLayout(self.row_input)
        self.core_layout.addLayout(self.row_throttle)
        self.opt_vbox.addWidget(self.card_core)

        # 5. Services Optimizer
        self.card_services, self.services_layout = create_adv_card("SERVICES OPTIMIZER")
        self.row_gms, self.opt_gms_btn = create_opt_toggle("Kill Google Services", "Disable GMS & GSF to stop background CPU spikes.")
        self.opt_gms_btn.setToolTip("WARNING: This may break Google Login in some games. Use Guest/Alternative login.")
        
        self.row_location, self.opt_location_btn = create_opt_toggle("Disable Location", "Kill GPS and fused location checks to save CPU cycles.")
        self.opt_location_btn.setToolTip("Gameloop doesn't need GPS. Disabling this stops background tracking lag.")

        self.row_airplane, self.opt_airplane_btn = create_opt_toggle("Airplane Mode", "Enable airplane mode to cut radio & background noise.")
        self.opt_airplane_btn.setToolTip("Cuts off unnecessary network hooks that can cause micro-stutters.")

        self.services_layout.addLayout(self.row_gms)
        self.services_layout.addLayout(self.row_location)
        self.services_layout.addLayout(self.row_airplane)
        self.opt_vbox.addWidget(self.card_services)

        self.opt_vbox.addStretch()
        self.opt_scroll.setWidget(self.opt_container)

        # Connect & Apply in Header for Android Opt
        self.connect_opt_btn = QPushButton(self.android_opt_page)
        self.connect_opt_btn.setGeometry(QRect(710, 25, 200, 45))
        self.connect_opt_btn.setFont(font3)
        self.connect_opt_btn.setStyleSheet(self.connect_adv_btn.styleSheet())
        self.connect_opt_btn.setCheckable(True)
        self.connect_opt_btn.setText("Connect to Gameloop")

        self.opt_spinner = LoadingSpinner(self.android_opt_page, 20, "#00ffcc")
        self.opt_spinner.setGeometry(QRect(880, 37, 20, 20))

        self.apply_opt_btn = QPushButton(self.android_opt_page)
        self.apply_opt_btn.setGeometry(QRect(920, 25, 120, 45))
        self.apply_opt_btn.setText("APPLY ALL")
        self.apply_opt_btn.setFont(font3)
        self.apply_opt_btn.setStyleSheet(self.apply_adv_btn.styleSheet())

        self.stackedWidget.addWidget(self.android_opt_page)
        # PC Tweaks Page (Modernized)
        self.pc_tweaks_page = QWidget()
        self.pc_tweaks_page.setObjectName(u"pc_tweaks_page")
        self.pc_tweaks_page.setStyleSheet("background: transparent;")
        self.pc_tweaks_bg = QLabel(self.pc_tweaks_page)
        self.pc_tweaks_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.pc_tweaks_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.pc_tweaks_label = QLabel(self.pc_tweaks_page)
        self.pc_tweaks_label.setGeometry(QRect(30, 25, 600, 50))
        self.pc_tweaks_label.setStyleSheet("""
            QLabel {
                color: #00ffcc; 
                text-transform: uppercase; 
                letter-spacing: 3px; 
                background: transparent;
                padding-left: 15px;
                border-left: 5px solid #00ffcc;
                font-weight: bold;
                font-size: 18pt;
            }
        """)
        self.pc_tweaks_label.setText("PC PERFORMANCE TWEAKS")

        # ULTRA ONE-CLICK OPTIMIZE BUTTON
        self.pro_optimize_btn = QPushButton(self.pc_tweaks_page)
        self.pro_optimize_btn.setGeometry(QRect(740, 25, 280, 50))
        self.pro_optimize_btn.setText("ULTRA ONE-CLICK OPTIMIZE")
        self.pro_optimize_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.pro_optimize_btn.setToolTip("Instantly activate all performance tweaks and set power plan to Ultimate.")
        self.pro_optimize_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #00ffcc, stop:1 #0099ff);
                color: black;
                border: none;
                border-radius: 12px;
                font-weight: bold;
                font-size: 13px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #00ffcc, stop:1 #00ccff);
            }
        """)

        self.pc_scroll = QScrollArea(self.pc_tweaks_page)
        self.pc_scroll.setGeometry(QRect(30, 100, 1020, 530))
        self.pc_scroll.setWidgetResizable(True)
        self.pc_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.pc_container = QWidget()
        self.pc_container.setStyleSheet("background: transparent;")
        self.pc_grid = QGridLayout(self.pc_container)
        self.pc_grid.setSpacing(20)
        self.pc_grid.setContentsMargins(10, 10, 20, 10)

        def create_action_card(title_text, desc_text, btn_text, obj_name, accent):
            frame = QFrame()
            frame.setStyleSheet(f"""
                QFrame {{
                    background-color: rgba(40, 40, 40, 160);
                    border: 1px solid rgba(255, 255, 255, 12);
                    border-radius: 15px;
                }}
                QFrame:hover {{
                    background-color: rgba(55, 55, 55, 180);
                    border: 1px solid {accent}66;
                }}
            """)
            frame.setMinimumHeight(180)
            frame.setMaximumHeight(180)
            layout = QVBoxLayout(frame)
            layout.setContentsMargins(20, 18, 20, 18)
            layout.setSpacing(10)
            
            title = QLabel(title_text)
            title.setStyleSheet(f"color: {accent}; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
            
            desc = QLabel(desc_text)
            desc.setStyleSheet("color: #aaaaaa; font-size: 11px; border: none; background: transparent;")
            desc.setWordWrap(True)
            
            btn = QPushButton(btn_text)
            btn.setObjectName(obj_name)
            btn.setCursor(QCursor(Qt.PointingHandCursor))
            btn.setFixedSize(200, 40)
            btn_font = QFont(font_family)
            btn_font.setPointSize(10)
            btn_font.setBold(True)
            btn.setFont(btn_font)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {accent}22;
                    color: {accent};
                    border: 1px solid {accent}44;
                    border-radius: 8px;
                    font-weight: bold;
                    text-transform: uppercase;
                }}
                QPushButton:hover {{
                    background: {accent};
                    color: black;
                }}
                QPushButton:pressed {{
                    background: {accent}cc;
                }}
            """)
            
            layout.addWidget(title)
            layout.addWidget(desc)
            layout.addWidget(btn, 0, Qt.AlignCenter)
            layout.addStretch()
            return frame, btn

        # Custom Monitor Latency Card with individual toggles
        self.card_monitor = QFrame()
        self.card_monitor.setStyleSheet("""
            QFrame {
                background-color: rgba(40, 40, 40, 160);
                border: 1px solid rgba(255, 255, 255, 12);
                border-radius: 15px;
            }
            QFrame:hover {
                background-color: rgba(55, 55, 55, 180);
                border: 1px solid #00ffcc66;
            }
        """)
        self.card_monitor.setMinimumHeight(320)
        self.monitor_layout = QVBoxLayout(self.card_monitor)
        self.monitor_layout.setContentsMargins(20, 15, 20, 15)
        self.monitor_layout.setSpacing(8)

        monitor_header = QHBoxLayout()
        monitor_title = QLabel("MONITOR LATENCY FIX")
        monitor_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        self.monitor_apply_all_btn = QPushButton("DISABLE ALL")
        self.monitor_apply_all_btn.setFixedSize(100, 30)
        self.monitor_apply_all_btn.setCheckable(True)
        self.monitor_apply_all_btn.setChecked(True)
        self.monitor_apply_all_btn.setCursor(QCursor(Qt.PointingHandCursor))
        def update_monitor_master(checked):
            self.monitor_apply_all_btn.setText("DISABLE ALL" if checked else "ENABLE ALL")
            if checked:
                self.monitor_apply_all_btn.setStyleSheet("QPushButton { background: rgba(0, 255, 204, 0.1); color: #00ffcc; border: 1px solid #00ffcc; border-radius: 6px; font-size: 10px; font-weight: bold; }")
            else:
                self.monitor_apply_all_btn.setStyleSheet("QPushButton { background: rgba(255, 68, 68, 0.05); color: #ff4444; border: 1px solid #ff4444; border-radius: 6px; font-size: 10px; font-weight: bold; }")

        self.monitor_apply_all_btn.toggled.connect(update_monitor_master)
        update_monitor_master(self.monitor_apply_all_btn.isChecked())
        
        monitor_header.addWidget(monitor_title)
        monitor_header.addStretch()
        monitor_header.addWidget(self.monitor_apply_all_btn)
        self.monitor_layout.addLayout(monitor_header)

        def create_latency_toggle(label_name, obj_name):
            row = QHBoxLayout()
            
            # Indicator Dot for Status Clarity
            indicator = QLabel("●")
            indicator.setFixedWidth(20)
            indicator.setStyleSheet("color: #00ffcc; font-size: 16px; margin-right: 2px; border: none; background: transparent;")
            
            lbl = QLabel(label_name)
            lbl.setStyleSheet("color: white; font-size: 12px; border: none; background: transparent; font-weight: bold;")
            
            toggle = QPushButton("DISABLE")
            toggle.setObjectName(obj_name)
            toggle.setCheckable(True)
            toggle.setChecked(True)
            toggle.setFixedSize(100, 30)
            btn_font_s = QFont(font_family)
            btn_font_s.setPointSize(10)
            btn_font_s.setBold(True)
            toggle.setFont(btn_font_s)
            toggle.setCursor(QCursor(Qt.PointingHandCursor))
            
            # Dynamic Visual Update Function
            def update_toggle_visuals(checked):
                if checked:
                    toggle.setText("DISABLE")
                    indicator.setStyleSheet("color: #00ffcc; font-size: 16px; margin-right: 2px; border: none; background: transparent;")
                    toggle.setStyleSheet("""
                        QPushButton { 
                            background: rgba(0, 255, 204, 0.15); 
                            border: 1px solid #00ffcc; 
                            color: #00ffcc; 
                            border-radius: 12px; 
                            font-weight: bold; 
                        }
                        QPushButton:hover { 
                            background: #00ffcc; 
                            color: black; 
                        }
                    """)
                else:
                    toggle.setText("ENABLE")
                    indicator.setStyleSheet("color: #ff4444; font-size: 16px; margin-right: 2px; border: none; background: transparent;")
                    toggle.setStyleSheet("""
                        QPushButton { 
                            background: rgba(0,0,0,120); 
                            border: 1px solid #ff4444; 
                            color: #ff4444; 
                            border-radius: 12px; 
                            font-weight: bold; 
                        }
                        QPushButton:hover { 
                            background: rgba(255, 68, 68, 0.1);
                        }
                    """)

            toggle.toggled.connect(update_toggle_visuals)
            # Set initial state
            update_toggle_visuals(toggle.isChecked())
            
            row.addWidget(indicator)
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(toggle)
            return row, toggle

        self.row_gamebar, self.toggle_gamebar = create_latency_toggle("Disable Game Bar", "toggle_gamebar")
        self.row_fse, self.toggle_fse = create_latency_toggle("Fullscreen Optimization", "toggle_fse")
        self.row_trans, self.toggle_trans = create_latency_toggle("Transparency Effects", "toggle_trans")
        self.row_focus, self.toggle_focus = create_latency_toggle("Focus Assist Fix", "toggle_focus")
        self.row_hags, self.toggle_hags = create_latency_toggle("GPU Scheduling Fix", "toggle_hags")
        self.row_mpo, self.toggle_mpo = create_latency_toggle("MPO Fix (Fix Stutter)", "toggle_mpo")
        self.row_vrr, self.toggle_vrr = create_latency_toggle("VRR Optimization", "toggle_vrr")

        self.toggle_gamebar.setToolTip("Disable Windows Game Bar & DVR background processes.\nBEST SETTING: ENABLED (Recommended to fix stutters)")
        self.toggle_fse.setToolTip("Disable Global Fullscreen Optimizations for faster DX11/DX12 processing.\nBEST SETTING: ENABLED (Recommended for lowest input lag)")
        self.toggle_trans.setToolTip("Disable transparency effects to save GPU/DWM resources.\nBEST SETTING: ENABLED (Recommended for better FPS)")
        self.toggle_focus.setToolTip("Disable notifications and Focus Assist to prevent micro-stutters during gameplay.\nBEST SETTING: ENABLED (Recommended for stability)")
        self.toggle_hags.setToolTip("Enable Hardware-accelerated GPU scheduling for better frame times.\nBEST SETTING: ENABLED (Recommended for modern GPUs)")
        self.toggle_mpo.setToolTip("Disable Multi-Plane Overlay to fix desktop flickering/stuttering issues.\nBEST SETTING: ENABLED (Recommended if you experience flickering)")
        self.toggle_vrr.setToolTip("Optimize Variable Refresh Rate/G-Sync for lower latency in all window modes.\nBEST SETTING: ENABLED (Recommended for G-Sync/FreeSync owners)")

        self.monitor_layout.addLayout(self.row_gamebar)
        self.monitor_layout.addLayout(self.row_fse)
        self.monitor_layout.addLayout(self.row_trans)
        self.monitor_layout.addLayout(self.row_focus)
        self.monitor_layout.addLayout(self.row_hags)
        self.monitor_layout.addLayout(self.row_mpo)
        self.monitor_layout.addLayout(self.row_vrr)
        
        self.monitor_layout.addStretch()
        self.pc_grid.addWidget(self.card_monitor, 2, 0)

        # Custom System Input Optimization Card with individual toggles
        self.card_input_opt = QFrame()
        self.card_input_opt.setStyleSheet(self.card_monitor.styleSheet())
        self.card_input_opt.setMinimumHeight(280)
        self.input_opt_layout = QVBoxLayout(self.card_input_opt)
        self.input_opt_layout.setContentsMargins(20, 15, 20, 15)
        self.input_opt_layout.setSpacing(8)

        input_header = QHBoxLayout()
        input_title = QLabel("SYSTEM INPUT OPTIMIZATION")
        input_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        self.input_apply_all_btn = QPushButton("DISABLE ALL")
        self.input_apply_all_btn.setFixedSize(100, 30)
        self.input_apply_all_btn.setCheckable(True)
        self.input_apply_all_btn.setChecked(True)
        self.input_apply_all_btn.setCursor(QCursor(Qt.PointingHandCursor))
        def update_input_master(checked):
            self.input_apply_all_btn.setText("DISABLE ALL" if checked else "ENABLE ALL")
            if checked:
                self.input_apply_all_btn.setStyleSheet(self.monitor_apply_all_btn.styleSheet())
            else:
                self.input_apply_all_btn.setStyleSheet("QPushButton { background: rgba(255, 68, 68, 0.05); color: #ff4444; border: 1px solid #ff4444; border-radius: 6px; font-size: 10px; font-weight: bold; }")

        self.input_apply_all_btn.toggled.connect(update_input_master)
        update_input_master(self.input_apply_all_btn.isChecked())
        
        input_header.addWidget(input_title)
        input_header.addStretch()
        input_header.addWidget(self.input_apply_all_btn)
        self.input_opt_layout.addLayout(input_header)

        # Re-use create_latency_toggle style for input toggles
        self.row_kbd, self.toggle_kbd = create_latency_toggle("Keyboard Response Fix", "toggle_kbd")
        self.row_mouse, self.toggle_mouse = create_latency_toggle("Mouse Precision Fix", "toggle_mouse")
        self.row_acc, self.toggle_acc = create_latency_toggle("Accessibility Tweak", "toggle_acc")
        self.row_m_queue, self.toggle_m_queue = create_latency_toggle("Mouse Queue Fix", "toggle_m_queue")
        self.row_k_queue, self.toggle_k_queue = create_latency_toggle("Kbd Queue Fix", "toggle_k_queue")
        self.row_usb, self.toggle_usb = create_latency_toggle("USB Port Power Fix", "toggle_usb")
        
        # Adjusting labels for input
        for row in [self.row_kbd, self.row_mouse, self.row_acc, self.row_m_queue, self.row_k_queue, self.row_usb]:
            row.itemAt(0).widget().setStyleSheet("color: white; font-size: 12px; border: none; background: transparent; font-weight: bold;")

        self.toggle_kbd.setToolTip("Reduces keyboard response delay and increases repeat rate.\nBEST SETTING: ENABLED (Recommended for fast rapid fire/movement)")
        self.toggle_mouse.setToolTip("Disables 'Enhance Pointer Precision' for raw, 1:1 linear mouse movement.\nBEST SETTING: ENABLED (Recommended for consistent aim)")
        self.toggle_m_queue.setToolTip("Reduces mouse data buffer size to speed up click-to-screen response.\nBEST SETTING: ENABLED (Recommended for competitive gaming)")
        self.toggle_k_queue.setToolTip("Reduces keyboard data buffer size to speed up key-to-screen response.\nBEST SETTING: ENABLED (Recommended for faster movement)")
        self.toggle_usb.setToolTip("Disables USB Selective Suspend to prevent power-saving lag on mouse/keyboard ports.\nBEST SETTING: ENABLED (Recommended for responsiveness)")
        self.toggle_acc.setToolTip("Disables Sticky Keys and pop-ups that can interrupt your game.\nBEST SETTING: ENABLED (Recommended to avoid accidental pop-ups)")

        self.input_opt_layout.addLayout(self.row_kbd)
        self.input_opt_layout.addLayout(self.row_mouse)
        self.input_opt_layout.addLayout(self.row_m_queue)
        self.input_opt_layout.addLayout(self.row_k_queue)
        self.input_opt_layout.addLayout(self.row_usb)
        self.input_opt_layout.addLayout(self.row_acc)
        self.input_opt_layout.addStretch()

        self.pc_grid.addWidget(self.card_input_opt, 2, 1)

        # card_dns_pc was here, removed.

        self.card_temp, self.tempcleaner_other_btn = create_action_card(
            "PC TEMP FILE CLEANER",
            "Clean Windows temporary files to free up disk space and improve system performance.",
            "CLEAN TEMP FILES",
            "tempcleaner_other_btn",
            "#00ffcc"
        )
        self.tempcleaner_other_btn.setToolTip("Clears Windows temporary files, prefetch, and junk logs to free up system I/O.\nBEST SETTING: RUN ONCE before starting PUBG")
        self.pc_grid.addWidget(self.card_temp, 4, 0)

        # CPU Performance Card
        self.card_cpu = QFrame()
        self.card_cpu.setStyleSheet(self.card_monitor.styleSheet())
        self.card_cpu.setMinimumHeight(220)
        self.cpu_layout = QVBoxLayout(self.card_cpu)
        self.cpu_layout.setContentsMargins(20, 15, 20, 15)
        self.cpu_layout.setSpacing(8)

        cpu_header = QHBoxLayout()
        cpu_title = QLabel("CPU PERFORMANCE")
        cpu_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        self.cpu_apply_all_btn = QPushButton("DISABLE ALL")
        self.cpu_apply_all_btn.setFixedSize(100, 30)
        self.cpu_apply_all_btn.setCheckable(True)
        self.cpu_apply_all_btn.setChecked(True)
        def update_cpu_master(checked):
            self.cpu_apply_all_btn.setText("DISABLE ALL" if checked else "ENABLE ALL")
            if checked:
                self.cpu_apply_all_btn.setStyleSheet(self.monitor_apply_all_btn.styleSheet())
            else:
                self.cpu_apply_all_btn.setStyleSheet("QPushButton { background: rgba(255, 68, 68, 0.05); color: #ff4444; border: 1px solid #ff4444; border-radius: 6px; font-size: 10px; font-weight: bold; }")

        self.cpu_apply_all_btn.toggled.connect(update_cpu_master)
        update_cpu_master(self.cpu_apply_all_btn.isChecked())
        
        cpu_header.addWidget(cpu_title)
        cpu_header.addStretch()
        cpu_header.addWidget(self.cpu_apply_all_btn)
        self.cpu_layout.addLayout(cpu_header)

        self.row_park, self.toggle_park = create_latency_toggle("Unpark All Cores", "toggle_park")
        self.row_idle, self.toggle_idle = create_latency_toggle("Disable CPU Idle", "toggle_idle")
        self.row_cstates, self.toggle_cstates = create_latency_toggle("Disable C-States", "toggle_cstates")
        self.row_priority, self.toggle_priority = create_latency_toggle("Win32 Priority Fix", "toggle_priority")
        
        for row in [self.row_park, self.row_idle, self.row_cstates, self.row_priority]:
            row.itemAt(0).widget().setStyleSheet("color: white; font-size: 12px; border: none; background: transparent; font-weight: bold;")

        self.toggle_park.setToolTip("Stops Windows from putting CPU cores to sleep, keeping them ready for gaming.\nBEST SETTING: ENABLED (Recommended for zero core-wake lag)")
        self.toggle_idle.setToolTip("Disables CPU idle states to keep clock speeds maximum and consistent.\nBEST SETTING: ENABLED (Recommended for stable frequency)")
        self.toggle_cstates.setToolTip("Disables power-saving C-States to prevent frequency drops during gameplay.\nBEST SETTING: ENABLED (Recommended for highest performance)")
        self.toggle_priority.setToolTip("Optimizes Win32 Priority to favor foreground games over background services.\nBEST SETTING: ENABLED (Recommended for better FPS stability)")

        self.cpu_layout.addLayout(self.row_park)
        self.cpu_layout.addLayout(self.row_idle)
        self.cpu_layout.addLayout(self.row_cstates)
        self.cpu_layout.addLayout(self.row_priority)
        self.cpu_layout.addStretch()
        self.pc_grid.addWidget(self.card_cpu, 3, 0)

        # Network Performance Card
        self.card_net = QFrame()
        self.card_net.setStyleSheet(self.card_monitor.styleSheet())
        self.card_net.setMinimumHeight(320)
        self.net_layout = QVBoxLayout(self.card_net)
        self.net_layout.setContentsMargins(20, 15, 20, 15)
        self.net_layout.setSpacing(8)

        net_header = QHBoxLayout()
        net_title = QLabel("NETWORK PERFORMANCE")
        net_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        self.net_apply_all_btn = QPushButton("DISABLE ALL")
        self.net_apply_all_btn.setFixedSize(100, 30)
        self.net_apply_all_btn.setCheckable(True)
        self.net_apply_all_btn.setChecked(True)
        def update_net_master(checked):
            self.net_apply_all_btn.setText("DISABLE ALL" if checked else "ENABLE ALL")
            if checked:
                self.net_apply_all_btn.setStyleSheet(self.monitor_apply_all_btn.styleSheet())
            else:
                self.net_apply_all_btn.setStyleSheet("QPushButton { background: rgba(255, 68, 68, 0.05); color: #ff4444; border: 1px solid #ff4444; border-radius: 6px; font-size: 10px; font-weight: bold; }")

        self.net_apply_all_btn.toggled.connect(update_net_master)
        update_net_master(self.net_apply_all_btn.isChecked())
        
        net_header.addWidget(net_title)
        net_header.addStretch()
        net_header.addWidget(self.net_apply_all_btn)
        self.net_layout.addLayout(net_header)

        self.row_nagle, self.toggle_nagle = create_latency_toggle("TCP No Delay Fix", "toggle_nagle")
        self.row_throttle, self.toggle_throttle = create_latency_toggle("Network Throttling", "toggle_throttle")
        self.row_maxport, self.toggle_maxport = create_latency_toggle("Max User Port Fix", "toggle_maxport")
        self.row_chimney, self.toggle_chimney = create_latency_toggle("TCP Chimney Offload", "toggle_chimney")
        self.row_wifiscan, self.toggle_wifiscan = create_latency_toggle("Disable WiFi Scan", "toggle_wifiscan")
        self.row_wifigaming, self.toggle_wifigaming = create_latency_toggle("WiFi Gaming Mode", "toggle_wifigaming")

        for row in [self.row_nagle, self.row_throttle, self.row_maxport, self.row_chimney, self.row_wifiscan, self.row_wifigaming]:
            row.itemAt(0).widget().setStyleSheet("color: white; font-size: 12px; border: none; background: transparent; font-weight: bold;")

        self.toggle_nagle.setToolTip("Disables Nagle's Algorithm for instant packet transmission in online games.\nBEST SETTING: ENABLED (Recommended for lower ping/jitter)")
        self.toggle_throttle.setToolTip("Removes Windows network throttling for maximum bandwidth and lower latency.\nBEST SETTING: ENABLED (Recommended for better network speed)")
        self.toggle_maxport.setToolTip("Increases ephemeral ports to prevent 'Out of Ports' errors in high-speed gaming.\nBEST SETTING: ENABLED (Recommended for heavy online usage)")
        self.toggle_chimney.setToolTip("Disables TCP Chimney to keep network processing on the CPU for lower overhead.\nBEST SETTING: ENABLED (Recommended to fix network crashes)")
        self.toggle_wifiscan.setToolTip("Stops periodic WiFi background scanning which causes massive ping spikes.\nBEST SETTING: ENABLED (Recommended MUST for WiFi users)")
        self.toggle_wifigaming.setToolTip("Optimizes wireless packet priority for gaming using the Multimedia Class Scheduler.\nBEST SETTING: ENABLED (Recommended for stable wireless ping)")

        self.net_layout.addLayout(self.row_nagle)
        self.net_layout.addLayout(self.row_throttle)
        self.net_layout.addLayout(self.row_maxport)
        self.net_layout.addLayout(self.row_chimney)
        self.net_layout.addLayout(self.row_wifiscan)
        self.net_layout.addLayout(self.row_wifigaming)
        self.net_layout.addStretch()
        self.pc_grid.addWidget(self.card_net, 3, 1)

        # Power Plan Management Card (Full Width)
        self.card_power = QFrame()
        self.card_power.setStyleSheet(self.card_monitor.styleSheet())
        self.card_power.setMinimumHeight(120)
        power_l = QVBoxLayout(self.card_power)
        power_l.setContentsMargins(20, 15, 20, 15)
        
        power_title = QLabel("SYSTEM POWER MANAGEMENT")
        power_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px;")
        
        power_row = QHBoxLayout()
        self.power_dropdown = QComboBox()
        self.power_dropdown.addItems(["Power Saver", "Balanced", "High Performance", "Ultimate Performance"])
        self.power_dropdown.setCurrentText("High Performance")
        self.power_dropdown.setStyleSheet("color: white; height: 35px; min-width: 250px;")
        
        self.power_dropdown.setToolTip("Select the power profile for your PC. Ultimate Performance is strongest for gaming.")
        
        self.power_apply_btn = QPushButton("APPLY PLAN")
        self.power_apply_btn.setToolTip("Apply the selected power profile to your system.\nBEST SETTING: Ultimate Performance")
        self.power_apply_btn.setFixedSize(120, 35)
        self.power_apply_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.power_apply_btn.setStyleSheet(self.dns_other_btn.styleSheet())
        
        power_row.addWidget(self.power_dropdown)
        power_row.addStretch()
        power_row.addWidget(self.power_apply_btn)
        
        power_l.addWidget(power_title)
        power_l.addLayout(power_row)
        self.pc_grid.addWidget(self.card_power, 1, 0, 1, 2)

        # card_ram_boost was here, removed.

        # Ultra Response Engine Card
        self.card_ultra = QFrame()
        self.card_ultra.setStyleSheet(self.card_monitor.styleSheet())
        self.card_ultra.setMinimumHeight(280)
        self.ultra_layout = QVBoxLayout(self.card_ultra)
        self.ultra_layout.setContentsMargins(20, 15, 20, 15)
        self.ultra_layout.setSpacing(8)

        ultra_header = QHBoxLayout()
        ultra_title = QLabel("ULTRA RESPONSE ENGINE")
        ultra_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        self.ultra_apply_all_btn = QPushButton("DISABLE ALL")
        self.ultra_apply_all_btn.setFixedSize(100, 30)
        self.ultra_apply_all_btn.setCheckable(True)
        self.ultra_apply_all_btn.setChecked(True)
        def update_ultra_master(checked):
            self.ultra_apply_all_btn.setText("DISABLE ALL" if checked else "ENABLE ALL")
            if checked:
                self.ultra_apply_all_btn.setStyleSheet(self.monitor_apply_all_btn.styleSheet())
            else:
                self.ultra_apply_all_btn.setStyleSheet("QPushButton { background: rgba(255, 68, 68, 0.05); color: #ff4444; border: 1px solid #ff4444; border-radius: 6px; font-size: 10px; font-weight: bold; }")

        self.ultra_apply_all_btn.toggled.connect(update_ultra_master)
        update_ultra_master(self.ultra_apply_all_btn.isChecked())
        
        ultra_header.addWidget(ultra_title)
        ultra_header.addStretch()
        ultra_header.addWidget(self.ultra_apply_all_btn)
        self.ultra_layout.addLayout(ultra_header)

        self.row_hpet, self.toggle_hpet = create_latency_toggle("Disable HPET/Ticks", "toggle_hpet")
        self.row_resp, self.toggle_resp = create_latency_toggle("100% Responsiveness", "toggle_resp")
        self.row_tele, self.toggle_tele = create_latency_toggle("Disable Telemetry", "toggle_tele")
        self.row_fso_app, self.toggle_fso_app = create_latency_toggle("Deep FSO Override", "toggle_fso_app")
        self.row_net_mod, self.toggle_net_mod = create_latency_toggle("Net Mod. Off", "toggle_net_mod")

        self.toggle_hpet.setToolTip("Disables HPET motherboard timer for zero-latency Hand-to-Eye synchronization.\nBEST SETTING: ENABLED (Recommended for lowestHand-lag)")
        self.toggle_resp.setToolTip("Removes the 20% CPU reservation for background tasks, giving 100% to PUBG.\nBEST SETTING: ENABLED (Recommended for maximum CPU focus)")
        self.toggle_tele.setToolTip("Stops Windows from collecting data and scanning in background during games.\nBEST SETTING: ENABLED (Recommended to fix random spikes)")
        self.toggle_fso_app.setToolTip("Directly disables Fullscreen Optimizations for the Gameloop process for lowest lag.\nBEST SETTING: ENABLED (Recommended for Gameloop Stability)")
        self.toggle_net_mod.setToolTip("Forces Windows to process network packets instantly without bundling them.\nBEST SETTING: ENABLED (Recommended for ultra low ping processing)")

        self.ultra_layout.addLayout(self.row_hpet)
        self.ultra_layout.addLayout(self.row_resp)
        self.ultra_layout.addLayout(self.row_tele)
        self.ultra_layout.addLayout(self.row_fso_app)
        self.ultra_layout.addLayout(self.row_net_mod)
        self.ultra_layout.addStretch()

        self.pc_grid.addWidget(self.card_ultra, 4, 1)

        # 11. Pro Gamer Tools Card (Redesigned)
        self.card_pro_hub = QFrame()
        self.card_pro_hub.setStyleSheet("""
            QFrame {
                background-color: rgba(40, 40, 40, 160);
                border: 1px solid rgba(0, 255, 204, 0.2);
                border-radius: 15px;
            }
            QFrame:hover {
                background-color: rgba(55, 55, 55, 180);
                border: 1px solid rgba(0, 255, 204, 0.5);
            }
        """)
        self.card_pro_hub.setMinimumHeight(200)
        pro_hub_l = QVBoxLayout(self.card_pro_hub)
        pro_hub_l.setContentsMargins(25, 20, 25, 20)
        pro_hub_l.setSpacing(15)
        
        pro_hub_title = QLabel("PRO GAMER HUB")
        pro_hub_title.setStyleSheet("color: #00ffcc; font-size: 16px; font-weight: bold; text-transform: uppercase; letter-spacing: 2px; border: none; background: transparent;")
        pro_hub_title.setAlignment(Qt.AlignCenter)
        pro_hub_l.addWidget(pro_hub_title)

        pro_grid = QGridLayout()
        pro_grid.setSpacing(15)

        # Helper for Pro Buttons
        def create_pro_btn(text, icon, tooltip, checkable=False):
            btn = QPushButton(f"  {icon}    {text}")
            btn.setCheckable(checkable)
            btn.setCursor(QCursor(Qt.PointingHandCursor))
            btn.setMinimumHeight(50)
            btn.setFont(font3)
            # Custom Style
            btn.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 255, 204, 0.1), stop:1 rgba(0, 153, 255, 0.1));
                    border: 1px solid rgba(0, 255, 204, 0.3);
                    border-radius: 10px;
                    color: white;
                    font-weight: bold;
                    text-align: left;
                    padding-left: 20px;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 255, 204, 0.25), stop:1 rgba(0, 153, 255, 0.25));
                    border: 1px solid #00ffcc;
                    color: #00ffcc;
                }
                QPushButton:checked {
                    background: #00ffcc;
                    color: black;
                    border: 1px solid #00ffcc;
                }
                QPushButton:pressed {
                    background: rgba(0, 255, 204, 0.4);
                }
            """)
            btn.setToolTip(tooltip)
            return btn

        self.crosshair_btn = create_pro_btn("CROSSHAIR OVERLAY", "✛", "Toggle a static crosshair at the center of your screen.\n(Always on Top)", True)
        self.gl_priority_btn = create_pro_btn("FORCE HIGH PRIORITY", "⚡", "Sets Gameloop processes to High Priority for CPU focus.")
        self.gl_log_purge_btn = create_pro_btn("DEEP CLEAN LOGS", "🧹", "Delete massive Gameloop log files (Can save GBs of space).")
        self.flush_dns_btn = create_pro_btn("FLUSH DNS CACHE", "🌐", "Flushes DNS cache, resets Winsock, and clears IP config.")
        self.ram_boost_btn = create_pro_btn("AGGRESSIVE RAM BOOST", "🚀", "Instantly clear standby memory for maximum game RAM.")
        self.ram_boost_btn.setObjectName("ram_boost_btn")

        pro_grid.addWidget(self.crosshair_btn, 0, 0)
        pro_grid.addWidget(self.gl_priority_btn, 0, 1)
        pro_grid.addWidget(self.gl_log_purge_btn, 1, 0)
        pro_grid.addWidget(self.ram_boost_btn, 1, 1)
        pro_grid.addWidget(self.flush_dns_btn, 2, 0)

        # Added DNS Changer Section below standard buttons
        dns_group = QHBoxLayout()
        dns_group.setSpacing(10)
        
        self.dns_dropdown = QComboBox()
        self.dns_dropdown.addItems(["Google DNS - 8.8.8.8", "Cloudflare DNS - 1.1.1.1", "Quad9 DNS - 9.9.9.9", "Cisco Umbrella - 208.67.222.222", "Yandex DNS - 77.88.8.1"])
        self.dns_dropdown.setMinimumHeight(50)
        self.dns_dropdown.setStyleSheet("""
            QComboBox {
                background: rgba(0, 0, 0, 80);
                border: 1px solid rgba(0, 255, 204, 0.3);
                border-radius: 10px;
                color: white;
                padding-left: 15px;
                font-weight: bold;
            }
            QComboBox:hover {
                border: 1px solid #00ffcc;
            }
            QComboBox::drop-down { border: none; }
        """)
        
        self.dns_other_btn = create_pro_btn("CHANGE DNS", "🌐", "Apply selected DNS servers.")
        self.dns_other_btn.setMinimumWidth(180)
        self.dns_other_btn.setStyleSheet(self.dns_other_btn.styleSheet() + "padding-left: 10px; text-align: center;")
        
        dns_group.addWidget(self.dns_dropdown, 1)
        dns_group.addWidget(self.dns_other_btn, 0)
        
        pro_grid.addLayout(dns_group, 2, 1)

        self.dns_status_label = QLabel("")
        self.dns_status_label.setStyleSheet("color: rgba(255,255,255,100); font-size: 10px; margin-top: -5px;")
        pro_hub_l.addWidget(self.dns_status_label)

        pro_hub_l.addLayout(pro_grid)
        self.pc_grid.addWidget(self.card_pro_hub, 0, 0, 1, 2)

        self.pc_scroll.setWidget(self.pc_container)
        self.stackedWidget.addWidget(self.pc_tweaks_page)

        # Additional Setting Page (Legacy)
        self.additional_page = QWidget()
        self.additional_page.setObjectName(u"additional_page")
        self.additional_page.setStyleSheet("background: transparent;")
        self.additional_bg = QLabel(self.additional_page)
        self.additional_bg.setGeometry(QRect(-30, -80, 1311, 741))
        self.additional_bg.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        
        self.additional_label = QLabel(self.additional_page)
        self.additional_label.setGeometry(QRect(30, 25, 600, 50))
        self.additional_label.setStyleSheet(self.pc_tweaks_label.styleSheet())
        self.additional_label.setText("ADDITIONAL EMULATOR SETTINGS")

        self.add_scroll = QScrollArea(self.additional_page)
        self.add_scroll.setGeometry(QRect(30, 100, 1020, 530))
        self.add_scroll.setWidgetResizable(True)
        self.add_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.add_container = QWidget()
        self.add_container.setStyleSheet("background: transparent;")
        self.add_grid = QGridLayout(self.add_container)
        self.add_grid.setSpacing(20)

        self.card_kill, self.kill_all_gl_btn = create_action_card(
            "GAMELOOP PROCESS CONTROL",
            "Terminate all active Gameloop services and background processes to fix glitches instantly.",
            "KILL ALL PROCESSES",
            "kill_all_gl_btn",
            "#00ffcc"
        )
        self.forceclosegl_other_btn = self.kill_all_gl_btn
        self.add_grid.addWidget(self.card_kill, 0, 0)

        self.card_wasd, self.update_wasd_speed_btn = create_action_card(
            "KEYBOARD WASD SPEED",
            "Force update internal emulator WASD movement speed to 10000 for better fluidity.",
            "UPDATE WASD SPEED",
            "update_wasd_speed_btn",
            "#00ffcc"
        )
        self.add_grid.addWidget(self.card_wasd, 0, 1)

        self.card_shader, self.shader_cleaner_btn = create_action_card(
            "GAMELOOP SHADER CACHE",
            "Clear Gameloop shader cache to fix graphics glitches and improve rendering.",
            "CLEAR SHADER CACHE",
            "shader_cleaner_btn",
            "#00ffcc"
        )
        self.add_grid.addWidget(self.card_shader, 1, 0)

        # Shortcut card requires custom layout
        self.card_gl_shortcut = QFrame()
        self.card_gl_shortcut.setStyleSheet("""
            QFrame {
                background-color: rgba(40, 40, 40, 160);
                border: 1px solid rgba(255, 255, 255, 12);
                border-radius: 15px;
            }
            QFrame:hover {
                background-color: rgba(55, 55, 55, 180);
                border: 1px solid #00ffcc66;
            }
        """)
        self.card_gl_shortcut.setMinimumHeight(180)
        self.card_gl_shortcut.setMaximumHeight(180)
        gl_shortcut_layout = QVBoxLayout(self.card_gl_shortcut)
        gl_shortcut_layout.setContentsMargins(20, 18, 20, 18)
        gl_shortcut_layout.setSpacing(10)
        
        gl_shortcut_title = QLabel("GAMELOOP EMULATOR SHORTCUT")
        gl_shortcut_title.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold; text-transform: uppercase; letter-spacing: 1.5px; border: none; background: transparent;")
        
        gl_shortcut_desc = QLabel("Create desktop shortcut for AndroidEmulatorEn.exe with -VM 100.")
        gl_shortcut_desc.setStyleSheet("color: #aaaaaa; font-size: 11px; border: none; background: transparent;")
        gl_shortcut_desc.setWordWrap(True)
        
        # Name Input Removed as per user request
        
        self.gl_shortcut_create_btn = QPushButton("CREATE EMULATOR SHORTCUT")
        self.gl_shortcut_create_btn.setObjectName("gl_shortcut_create_btn")
        self.gl_shortcut_create_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.gl_shortcut_create_btn.setFixedSize(220, 40)
        btn_font_gl = QFont(font_family)
        btn_font_gl.setPointSize(10)
        btn_font_gl.setBold(True)
        self.gl_shortcut_create_btn.setFont(btn_font_gl)
        self.gl_shortcut_create_btn.setStyleSheet("""
            QPushButton {
                background: #00ffcc22;
                color: #00ffcc;
                border: 1px solid #00ffcc44;
                border-radius: 8px;
                font-weight: bold;
                text-transform: uppercase;
            }
            QPushButton:hover {
                background: #00ffcc;
                color: black;
            }
            QPushButton:pressed {
                background: #00ffcccc;
            }
        """)
        
        gl_shortcut_layout.addWidget(gl_shortcut_title)
        gl_shortcut_layout.addWidget(gl_shortcut_desc)
        gl_shortcut_layout.addWidget(self.gl_shortcut_create_btn, 0, Qt.AlignCenter)
        self.add_grid.addWidget(self.card_gl_shortcut, 1, 1)

        self.add_scroll.setWidget(self.add_container)
        self.stackedWidget.addWidget(self.additional_page)
        self.about_page = QWidget()
        self.about_page.setObjectName(u"about_page")
        self.about_page.setMaximumSize(QSize(1081, 651))
        self.label_8 = QLabel(self.about_page)
        self.label_8.setObjectName(u"label_8")
        self.label_8.setEnabled(False)
        self.label_8.setGeometry(QRect(-30, -80, 1311, 741))
        self.label_8.setStyleSheet(u"border-image: url(:/Graphics/bg.png);")
        self.about_label_text = QLabel(self.about_page)
        self.about_label_text.setObjectName(u"about_label_text")
        self.about_label_text.setGeometry(QRect(20, 0, 1061, 571))
        self.about_label_text.setMaximumSize(QSize(1061, 571))
        font13 = QFont(font_family)
        font13.setPointSize(22) # Increased for better clarity
        font13.setBold(False)
        self.about_label_text.setFont(font13)
        self.about_label_text.setStyleSheet(u"text-align: center;\n"
                                            "                                border: none;\n"
                                            "                                color: rgb(255, 255, 255);\n"
                                            "                            ")
        self.about_label_text.setOpenExternalLinks(True)
        self.stackedWidget.addWidget(self.about_page)
        self.appname_label = QLabel(self.centralwidget)
        self.appname_label.setObjectName(u"appname_label")
        self.appname_label.setGeometry(QRect(30, 0, 669, 57))
        font14 = QFont(font_family)
        font14.setPointSize(22)
        font14.setBold(True)
        font14.setWeight(75)
        self.appname_label.setFont(font14)
        self.appname_label.setStyleSheet(u"text-align: center;\n"
                                         "                        border: none;\n"
                                         "                        color: rgb(255, 255, 255);\n"
                                         "                    ")
        self.creator_label = QLabel(self.centralwidget)
        self.creator_label.setObjectName(u"creator_label")
        self.creator_label.setGeometry(QRect(30, 45, 300, 30))
        font_creator = QFont(font_family)
        font_creator.setPointSize(12)
        font_creator.setBold(True)
        self.creator_label.setFont(font_creator)
        self.creator_label.setStyleSheet(u"color: rgb(200, 200, 200); border: none;")
        # Status Bar Container (Glassmorphism Footer)
        self.status_bar_frame = QFrame(self.centralwidget)
        self.status_bar_frame.setGeometry(QRect(0, 670, 1311, 70))
        self.status_bar_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(20, 20, 20, 0), stop:1 rgba(0, 0, 0, 200));
                border-top: 1px solid rgba(255, 255, 255, 10);
            }
        """)
        
        status_h_layout = QHBoxLayout(self.status_bar_frame)
        status_h_layout.setContentsMargins(30, 0, 30, 10)
        status_h_layout.setSpacing(10)

        self.appstatus_label = QLabel("SYSTEM STATUS:")
        font15 = QFont(font_family)
        font15.setPointSize(12)
        font15.setBold(True)
        self.appstatus_label.setFont(font15)
        self.appstatus_label.setStyleSheet("color: #00ffcc; background: transparent; border: none; letter-spacing: 1px;")
        
        self.appstatus_text_lable = QLabel("Ready")
        font16 = QFont(font_family)
        font16.setPointSize(12)
        font16.setBold(False)
        self.appstatus_text_lable.setFont(font16)
        self.appstatus_text_lable.setStyleSheet("color: white; background: transparent; border: none;")
        
        status_h_layout.addWidget(self.appstatus_label)
        status_h_layout.addWidget(self.appstatus_text_lable)
        status_h_layout.addStretch()

        # Add a subtle glowing decoration for the status bar
        decor_dot = QLabel("●")
        decor_dot.setStyleSheet("color: #00ffcc; font-size: 10px; background: transparent; border: none;")
        status_h_layout.addWidget(decor_dot)
        self.close_btn = QPushButton(self.centralwidget)
        self.close_btn.setObjectName(u"close_btn")
        self.close_btn.setGeometry(QRect(1240, 10, 51, 41))
        font17 = QFont()
        font17.setFamily(u"MS Shell Dlg 2")
        font17.setPointSize(30)
        font17.setBold(True)
        font17.setWeight(75)
        self.close_btn.setFont(font17)
        self.close_btn.setStyleSheet(u"QPushButton {\n"
                                     "                        border-image: none;\n"
                                     "                        background-color: none;\n"
                                     "                        background-repeat: no-repeat;\n"
                                     "                        text-align: center;\n"
                                     "                        border: none;\n"
                                     "                        color: #FFF;\n"
                                     "                        padding-top: -3px;\n"
                                     "                        }\n"
                                     "\n"
                                     "                        QPushButton:checked,\n"
                                     "                        QPushButton:pressed {\n"
                                     "                        border-image: none;\n"
                                     "                        background-color: rgba(0, 0, 0, 0);\n"
                                     "                        background-repeat: no-repeat;\n"
                                     "                        color: #c7fff6;\n"
                                     "                        text-align: center;\n"
                                     "                        }\n"
                                     "                    ")
        self.close_btn.setFlat(True)
        
        self.refresh_app_top_btn = QPushButton(self.centralwidget)
        self.refresh_app_top_btn.setObjectName(u"refresh_app_top_btn")
        self.refresh_app_top_btn.setGeometry(QRect(1120, 10, 51, 41))
        font_refresh = QFont()
        font_refresh.setFamily(u"MS Shell Dlg 2")
        font_refresh.setPointSize(24)
        font_refresh.setBold(True)
        self.refresh_app_top_btn.setFont(font_refresh)
        self.refresh_app_top_btn.setStyleSheet(u"QPushButton {\n"
                                          "                        border-image: none;\n"
                                          "                        background-color: none;\n"
                                          "                        background-repeat: no-repeat;\n"
                                          "                        text-align: center;\n"
                                          "                        border: none;\n"
                                          "                        color: rgba(255, 255, 255, 180);\n"
                                          "                        padding-top: -3px;\n"
                                          "                        }\n"
                                          "                        QPushButton:hover {\n"
                                          "                        color: #00ffcc;\n"
                                          "                        }\n"
                                          "                        QPushButton:pressed {\n"
                                          "                        color: #c7fff6;\n"
                                          "                        }\n"
                                          "                    ")
        self.refresh_app_top_btn.setFlat(True)
        self.refresh_app_top_btn.setCursor(QCursor(Qt.PointingHandCursor))

        self.minimize_btn = QPushButton(self.centralwidget)
        self.minimize_btn.setObjectName(u"minimize_btn")
        self.minimize_btn.setGeometry(QRect(1180, 10, 51, 41))
        font18 = QFont()
        font18.setFamily(u"MS Shell Dlg 2")
        font18.setPointSize(36)
        font18.setBold(True)
        font18.setWeight(75)
        self.minimize_btn.setFont(font18)
        self.minimize_btn.setStyleSheet(u"QPushButton {\n"
                                        "                        border-image: none;\n"
                                        "                        background-color: none;\n"
                                        "                        background-repeat: no-repeat;\n"
                                        "                        text-align: center;\n"
                                        "                        border: none;\n"
                                        "                        color: #FFF;\n"
                                        "                        padding-top: -3px;\n"
                                        "                        }\n"
                                        "\n"
                                        "                        QPushButton:checked,\n"
                                        "                        QPushButton:pressed {\n"
                                        "                        border-image: none;\n"
                                        "                        background-color: rgba(0, 0, 0, 0);\n"
                                        "                        background-repeat: no-repeat;\n"
                                        "                        color: #c7fff6;\n"
                                        "                        text-align: center;\n"
                                        "                        }\n"
                                        "                    ")
        self.minimize_btn.setFlat(True)
        self.PagesFrame = QFrame(self.centralwidget)
        self.PagesFrame.setObjectName(u"PagesFrame")
        self.PagesFrame.setGeometry(QRect(1140, 50, 168, 661))
        self.PagesFrame.setStyleSheet(u"QPushButton {\n"
                                      "                        border-image: none;\n"
                                      "                        text-align: center;\n"
                                      "                        border: none;\n"
                                      "                        color: #777777;\n"
                                      "                        background: transparent;\n"
                                      "                        padding-left: 10px;\n"
                                      "                        }\n"
                                      "                        QPushButton:hover {\n"
                                      "                        color: #ffffff;\n"
                                      "                        background: rgba(255, 255, 255, 5);\n"
                                      "                        }\n"
                                      "                        QPushButton:checked {\n"
                                      "                        color: #00ffcc;\n"
                                      "                        background: rgba(0, 255, 204, 10);\n"
                                      "                        border-left: 4px solid #00ffcc;\n"
                                      "                        font-weight: bold;\n"
                                      "                        }\n"
                                      "                    ")
        self.PagesFrame.setFrameShape(QFrame.NoFrame)
        self.PagesFrame.setFrameShape(QFrame.NoFrame)
        
        self.home_button = QPushButton(self.PagesFrame)
        self.home_button.setObjectName(u"home_button")
        self.home_button.setGeometry(QRect(0, 10, 168, 80))
        self.home_button.setFont(font6)
        self.home_button.setCheckable(True)
        self.home_button.setFlat(True)

        self.gfx_button = QPushButton(self.PagesFrame)
        self.gfx_button.setObjectName(u"gfx_button")
        self.gfx_button.setGeometry(QRect(0, 90, 168, 80))
        self.gfx_button.setFont(font6)
        self.gfx_button.setCheckable(True)
        self.gfx_button.setFlat(True)

        self.gameloop_button = QPushButton(self.PagesFrame)
        self.gameloop_button.setObjectName(u"gameloop_button")
        self.gameloop_button.setGeometry(QRect(0, 170, 168, 80))
        self.gameloop_button.setFont(font6)
        self.gameloop_button.setCheckable(True)
        self.gameloop_button.setFlat(True)

        self.pc_tweaks_button = QPushButton(self.PagesFrame)
        self.pc_tweaks_button.setObjectName(u"pc_tweaks_button")
        self.pc_tweaks_button.setGeometry(QRect(0, 250, 168, 80))
        self.pc_tweaks_button.setFont(font6)
        self.pc_tweaks_button.setCheckable(True)
        self.pc_tweaks_button.setFlat(True)

        self.additional_button = QPushButton(self.PagesFrame)
        self.additional_button.setObjectName(u"additional_button")
        self.additional_button.setGeometry(QRect(0, 330, 168, 80))
        self.additional_button.setFont(font6)
        self.additional_button.setCheckable(True)
        self.additional_button.setFlat(True)

        self.advanced_button = QPushButton(self.PagesFrame)
        self.advanced_button.setObjectName(u"advanced_button")
        self.advanced_button.setGeometry(QRect(0, 410, 168, 80))
        self.advanced_button.setFont(font6)
        self.advanced_button.setCheckable(True)
        self.advanced_button.setFlat(True)

        self.android_opt_button = QPushButton(self.PagesFrame)
        self.android_opt_button.setObjectName(u"android_opt_button")
        self.android_opt_button.setGeometry(QRect(0, 490, 168, 80))
        self.android_opt_button.setFont(font6)
        self.android_opt_button.setCheckable(True)
        self.android_opt_button.setFlat(True)

        self.about_button = QPushButton(self.PagesFrame)
        self.about_button.setObjectName(u"about_button")
        self.about_button.setGeometry(QRect(0, 570, 168, 80))
        self.about_button.setFont(font6)
        self.about_button.setCheckable(True)
        self.about_button.setFlat(True)
        self.footer_label = QLabel(self.centralwidget)
        self.footer_label.setObjectName(u"footer_label")
        self.footer_label.setGeometry(QRect(100, 715, 1210, 20))
        self.footer_label.setStyleSheet("color: #444; font-size: 10px; background: transparent;")
        self.footer_label.setAlignment(Qt.AlignCenter)
        self.footer_label.setText("© 2026 Pubg Pro. All rights reserved.")
        
        # Warning Overlay
        self.warning_overlay = WarningOverlay(self.centralwidget)
        
        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        self.stackedWidget.setCurrentIndex(0)

        QMetaObject.connectSlotsByName(MainWindow)
        # setupUi

    def retranslateUi(self, MainWindow):
            MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"Pubg Pro - by Thigan", None))
            self.appbackground.setText("")
            self.gfx_page_background.setText("")
            self.submit_gfx_btn.setText(QCoreApplication.translate("MainWindow", u"Submit", None))
            # if QT_CONFIG(tooltip)
            self.connect_gameloop_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Click here to connect to Gameloop", None))
            # endif // QT_CONFIG(tooltip)
            self.connect_gameloop_btn.setText(QCoreApplication.translate("MainWindow", u"Connect to Gameloop", None))
            self.pubgchoose_btn.setText(QCoreApplication.translate("MainWindow", u"Use", None))
            self.pubgchoose_label.setText(
                    QCoreApplication.translate("MainWindow", u"Select the game version you need to use.", None))
            self.graphics_label.setText(QCoreApplication.translate("MainWindow", u"Graphics Settings", None))
            self.smooth_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"Smooth", None))
            self.balanced_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"Balanced", None))
            self.hd_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"HD", None))
            self.hdr_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"HDR", None))
            self.ultrahd_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"Ultra HD", None))
            # if QT_CONFIG(tooltip)
            self.uhd_graphics_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"<html><head/><body><p>UHD graphics feature\n"
                                                             "                                                not yet available in the game.</p></body></html>\n"
                                                             "                                            ", None))
            # endif // QT_CONFIG(tooltip)
            self.uhd_graphics_btn.setText(QCoreApplication.translate("MainWindow", u"Extreme HDR", None))
            self.fps_label.setText(QCoreApplication.translate("MainWindow", u"Frame Rate", None))
            self.low_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Low", None))
            self.low_fps_btn.setToolTip("Target 20 FPS (Saves most power).")
            self.medium_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Medium", None))
            self.medium_fps_btn.setToolTip("Target 25-30 FPS.")
            self.high_fps_btn.setText(QCoreApplication.translate("MainWindow", u"High", None))
            self.high_fps_btn.setToolTip("Target 30-40 FPS.")
            self.ultra_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Ultra", None))
            self.ultra_fps_btn.setToolTip("Target 40-60 FPS.")
            self.extreme_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Extreme", None))
            self.extreme_fps_btn.setToolTip("Unlocks 60 FPS mode.")
            self.fps90_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Extreme+", None))
            self.fps90_fps_btn.setToolTip("Unlocks 90 FPS Engine.")
            self.fps120_fps_btn.setText(QCoreApplication.translate("MainWindow", u"Ultra Extreme", None))
            self.style_label.setText(QCoreApplication.translate("MainWindow", u"Style", None))
            
            self.classic_style_btn.setToolTip("Original game colors.")
            self.colorful_style_btn.setToolTip("Vibrant colors for easier enemy spotting.")
            self.realistic_style_btn.setToolTip("Natural lighting and realistic textures.")
            self.soft_style_btn.setToolTip("Lower contrast for less eye strain.")
            self.movie_style_btn.setToolTip("Cinematic look with deeper shadows.")
            self.shadow_label.setText(QCoreApplication.translate("MainWindow", u"Shadow", None))
            # if QT_CONFIG(tooltip)
            self.disable_shadow_btn.setToolTip(QCoreApplication.translate("MainWindow", u"Soon Can Edit", None))
            # endif // QT_CONFIG(tooltip)
            self.disable_shadow_btn.setText(QCoreApplication.translate("MainWindow", u"Disable", None))
            # if QT_CONFIG(tooltip)
            self.enable_shadow_btn.setToolTip(QCoreApplication.translate("MainWindow", u"Soon Can Edit", None))
            # endif // QT_CONFIG(tooltip)
            self.enable_shadow_btn.setText(QCoreApplication.translate("MainWindow", u"Enable", None))
            
            self.aa_label.setText(QCoreApplication.translate("MainWindow", u"Anti-aliasing", None))
            self.aa_close_btn.setText(QCoreApplication.translate("MainWindow", u"Disable", None))
            self.aa_close_btn.setToolTip("Disable Anti-Aliasing for jagged edges but higher FPS.")
            self.aa_2x_btn.setText(QCoreApplication.translate("MainWindow", u"2x", None))
            self.aa_2x_btn.setToolTip("Moderate edges smoothing.")
            self.aa_4x_btn.setText(QCoreApplication.translate("MainWindow", u"4x", None))
            self.aa_4x_btn.setToolTip("Maximum edge smoothing for best quality.")
            
            self.ps_label.setText(QCoreApplication.translate("MainWindow", u"Power Saving", None))
            self.ps_close_btn.setText(QCoreApplication.translate("MainWindow", u"Disable", None))
            self.ps_close_btn.setToolTip("Full performance mode (high battery/energy usage).")
            self.ps_open_btn.setText(QCoreApplication.translate("MainWindow", u"Open", None))
            self.ps_open_btn.setToolTip("Reduce power to save battery (may lower FPS).")
            
            self.auto_label.setText(QCoreApplication.translate("MainWindow", u"Auto Graphic Adjustment", None))
            self.auto_close_btn.setText(QCoreApplication.translate("MainWindow", u"Disable", None))
            self.auto_close_btn.setToolTip("Keep fixed manual graphics settings.")
            self.auto_open_btn.setText(QCoreApplication.translate("MainWindow", u"Open", None))
            self.auto_open_btn.setToolTip("Game will lower visuals if FPS drops during combat.")

            self.resolution_label.setText(QCoreApplication.translate("MainWindow", u"Resolution PUBG KR", None))
            self.resolution_btn.setText(QCoreApplication.translate("MainWindow", u"1080p", None))
            self.other_page_background.setText("")
            # if QT_CONFIG(tooltip)
            self.tempcleaner_other_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Clean temporary files and boost system performance.",
                                               None))
            # endif // QT_CONFIG(tooltip)
            self.tempcleaner_other_btn.setText(QCoreApplication.translate("MainWindow", u"Temp Cleaner", None))
            # if QT_CONFIG(tooltip)
            self.forceclosegl_other_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Force Kill Gameloop Processes.", None))
            # endif // QT_CONFIG(tooltip)
            self.forceclosegl_other_btn.setText(QCoreApplication.translate("MainWindow", u"Force Close Gameloop", None))
            self.dns_dropdown.setItemText(0, QCoreApplication.translate("MainWindow", u"Google DNS - 8.8.8.8", None))
            self.dns_dropdown.setItemText(1,
                                          QCoreApplication.translate("MainWindow", u"Cloudflare DNS - 1.1.1.1", None))
            self.dns_dropdown.setItemText(2, QCoreApplication.translate("MainWindow", u"Quad9 DNS - 9.9.9.9", None))
            self.dns_dropdown.setItemText(3,
                                          QCoreApplication.translate("MainWindow", u"Cisco Umbrella - 208.67.222.222",
                                                                     None))
            self.dns_dropdown.setItemText(4, QCoreApplication.translate("MainWindow", u"Yandex DNS - 77.88.8.1", None))

            self.shortcut_dropdown.setItemText(0, QCoreApplication.translate("MainWindow", u"PUBG Mobile Global", None))
            self.shortcut_dropdown.setItemText(1, QCoreApplication.translate("MainWindow", u"PUBG Mobile VN", None))
            self.shortcut_dropdown.setItemText(2, QCoreApplication.translate("MainWindow", u"PUBG Mobile TW", None))
            self.shortcut_dropdown.setItemText(3, QCoreApplication.translate("MainWindow", u"PUBG Mobile KR", None))
            self.shortcut_dropdown.setItemText(4,
                                               QCoreApplication.translate("MainWindow", u"Battlegrounds Mobile India",
                                                                          None))

            self.optimizer_label.setText(QCoreApplication.translate("MainWindow", u"Optimizer", None))
            # if QT_CONFIG(tooltip)
            self.shortcut_other_btn.setToolTip(QCoreApplication.translate("MainWindow",
                                                                          u"Click here to create a shortcut for your game on the desktop",
                                                                          None))
            # endif // QT_CONFIG(tooltip)
            self.shortcut_other_btn.setText(QCoreApplication.translate("MainWindow", u"Create Shortcut", None))
            self.shortcut_label.setText(QCoreApplication.translate("MainWindow", u"Shortcut Maker", None))
            self.dns_label.setText(QCoreApplication.translate("MainWindow", u"DNS Changer", None))
            # if QT_CONFIG(tooltip)
            self.dns_other_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Click here to change your DNS settings", None))
            # endif // QT_CONFIG(tooltip)
            self.dns_other_btn.setText(QCoreApplication.translate("MainWindow", u"Change DNS", None))
            self.dns_status_label.setText("")
            self.ipad_label.setText(QCoreApplication.translate("MainWindow", u"Resolution Changer", None))
            # if QT_CONFIG(tooltip)
            self.ipad_other_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Click here to change your DNS settings", None))
            # endif // QT_CONFIG(tooltip)
            self.ipad_other_btn.setText(QCoreApplication.translate("MainWindow", u"Change Resolution", None))
            self.ipad_dropdown.setItemText(0, QCoreApplication.translate("MainWindow", u"1920 x 1440", None))
            self.ipad_dropdown.setItemText(1, QCoreApplication.translate("MainWindow", u"1600 x 1200", None))
            self.ipad_dropdown.setItemText(2, QCoreApplication.translate("MainWindow", u"1440 x 1080", None))
            self.ipad_dropdown.setItemText(3, QCoreApplication.translate("MainWindow", u"1280 x 960", None))

            # if QT_CONFIG(tooltip)
            self.ipad_code.setToolTip(
                    QCoreApplication.translate("MainWindow", u"The layout code is provided here", None))
            # endif // QT_CONFIG(tooltip)
            self.ipad_code.setText("")
            self.ipad_code_label.setText("")
            # if QT_CONFIG(tooltip)
            self.ipad_rest_btn.setToolTip(
                    QCoreApplication.translate("MainWindow", u"Click here to change your DNS settings", None))
            # endif // QT_CONFIG(tooltip)
            self.ipad_rest_btn.setText(QCoreApplication.translate("MainWindow", u"Reset Resolution", None))
            self.label_8.setText("")
            self.about_label_text.setText(QCoreApplication.translate("MainWindow",
                                        "<center>"
                                        "<h2>PUBG PRO TOOL v1.0.8</h2>"
                                        "<p style='color: #00ffcc;'>THE ULTIMATE PERFORMANCE COMMAND CENTER</p>"
                                        "<div style='text-align: left; padding: 20px; font-size: 18px;'>"
                                        "<b>CORE FEATURES:</b><br>"
                                        "• 120 FPS Extreme Unlocking & Rendering Styles<br>"
                                        "• Global/KR/VN/TW Version Configuration Support<br>"
                                        "• Real-time System Usage Dashboard (CPU/RAM/GPU)<br>"
                                        "• Advanced Engine Tuning (DirectX+/Vulkan/ASTC)<br>"
                                        "• Registry-level WASD & Input Lag Minimization<br>"
                                        "• Android Optimizer: Deep Cache & GMS Debloating<br>"
                                        "• Security Warning System for Advanced Modifications<br>"
                                        "• PC Stability Tweaks & RAM Cache Boosting<br>"
                                        "• DNS & Network Latency Precision Calibration"
                                        "</div>"
                                        "<p>Created by Thigan | © 2026 All Rights Reserved</p>"
                                        "</center>"
                                        "", None))
            self.appname_label.setText(QCoreApplication.translate("MainWindow", u"Pubg Pro", None))
            self.creator_label.setText(QCoreApplication.translate("MainWindow", u"Created by Thigan", None))
            self.appstatus_label.setText(QCoreApplication.translate("MainWindow", u"Status:", None))
            self.appstatus_text_lable.setText("")
            self.close_btn.setText(QCoreApplication.translate("MainWindow", u"X", None))
            self.minimize_btn.setText(QCoreApplication.translate("MainWindow", u"-", None))
            self.gfx_button.setText(QCoreApplication.translate("MainWindow", u"Graphics Settings", None))
            self.advanced_button.setText(QCoreApplication.translate("MainWindow", u"PUBG Advanced", None))
            self.android_opt_button.setText(QCoreApplication.translate("MainWindow", u"Android Optimizer", None))
            self.pc_tweaks_button.setText(QCoreApplication.translate("MainWindow", u"PC Tweaks", None))
            self.additional_button.setText(QCoreApplication.translate("MainWindow", u"Additional Setting", None))
            self.refresh_app_top_btn.setText(QCoreApplication.translate("MainWindow", u"\u21bb", None))
            self.about_button.setText(QCoreApplication.translate("MainWindow", u"About", None))
            self.about_button.setToolTip("Information about the software and creator.")
            
            self.home_button.setToolTip("System Dashboard & Performance Monitoring.")
            self.gfx_button.setToolTip("Unlock 120 FPS and advanced graphics styles.")
            self.advanced_button.setToolTip("Advanced PUBG gameplay settings: Aim Assist, Sensitivity, etc.")
            self.android_opt_button.setToolTip("Direct Android-level performance tweaks for Gameloop.")
            self.connect_adv_btn.setToolTip("Connect to unlock and load game tweaks.")
            self.connect_opt_btn.setToolTip("Connect to unlock and load game tweaks.")
            self.gameloop_button.setToolTip("High-end emulator engine and hardware settings.")
            self.pc_tweaks_button.setToolTip("Additional system boosters and cleaning tools.")
            self.refresh_app_top_btn.setToolTip("Restart the application (Hot Reload).")
            self.close_btn.setToolTip("Close the application.")
            self.minimize_btn.setToolTip("Minimize to Taskbar.")
            
            self.submit_gfx_btn.setToolTip("Apply selected graphics settings and restart game.")
            self.pubgchoose_btn.setToolTip("Confirm the selected PUBG version.")
            self.smooth_graphics_btn.setToolTip("Lowest textures for maximum FPS.")
            self.balanced_graphics_btn.setToolTip("Balance between visuals and performance.")
            self.hd_graphics_btn.setToolTip("High definition textures (Requires good GPU).")
            self.hdr_graphics_btn.setToolTip("Realistic lighting and shadows.")
            self.ultrahd_graphics_btn.setToolTip("Maximum texture detail and quality.")
            self.fps120_fps_btn.setToolTip("Unlocks 120 FPS engine support.")
            self.disable_shadow_btn.setToolTip("Remove shadows to increase visibility and FPS.")
            self.enable_shadow_btn.setToolTip("Turn on realistic real-time shadows.")
            
            self.gl_auto_opt_btn.setToolTip("Analyzes hardware to auto-configure:\n- Best Engine Mode (DirectX+)\n- 75% RAM & CPU Allocation\n- GPU-based Texture Scaling\n- Smart VSync calibration.")
            self.gl_pc_opt_btn.setToolTip("Optimizes Windows for maximum stability:\n- Prioritizes Game Process priority\n- Disables Network Throttling\n- Switches to High-Performance Power Plan\n- Disables Game DVR stutters.")
            self.gl_apply_btn.setToolTip("Save configuration and restart Gameloop engine.")
            
            self.home_title.setText(QCoreApplication.translate("MainWindow", u"System Specifications", None))
            self.home_button.setText(QCoreApplication.translate("MainWindow", u"Home", None))

            self.gameloop_label.setText(QCoreApplication.translate("MainWindow", u"Gameloop Settings", None))
            self.pc_tweaks_label.setText(QCoreApplication.translate("MainWindow", u"PC Tweaks", None))
            self.additional_label.setText(QCoreApplication.translate("MainWindow", u"Additional Setting", None))

            self.gameloop_button.setText(QCoreApplication.translate("MainWindow", u"Gameloop", None))
            self.pc_tweaks_button.setText(QCoreApplication.translate("MainWindow", u"PC Tweaks", None))
            self.additional_button.setText(QCoreApplication.translate("MainWindow", u"Additional Setting", None))
            
            # Gameloop Dropdowns & Inputs
            self.gl_engine_combo.setToolTip("Select graphics engine: Vulkan/DirectX+ usually best for performance.")
            self.gl_memory_combo.setToolTip("Amount of RAM shared with the emulator.")
            self.gl_cpu_combo.setToolTip("Number of CPU cores the emulator can use.")
            self.gl_res_w_input.setToolTip("Custom Width in pixels.")
            self.gl_res_h_input.setToolTip("Custom Height in pixels.")
            self.gl_dpi_combo.setToolTip("Screen pixel density (higher = sharper but heavier).")
            self.gl_refresh_combo.setToolTip("Target refresh rate (Syncs with monitor Hz).")
            self.gl_model_input.setToolTip("Custom Device Name (Ex: ROG Phone 5).")
            self.gl_type_input.setToolTip("Device Model ID.")
            self.gl_quality_combo.setToolTip("Render scaling quality.")
            
            # Advanced Engine Tooltips
            self.gl_root_combo.setToolTip("Enable/Disable Android root access.")
            self.gl_aa_combo.setToolTip("Smooth jagged edges in engine.")
            self.gl_vsync_combo.setToolTip("Prevents screen tearing by syncing FPS with monitor.")
            self.gl_opt_combo.setToolTip("Gameloop engine-level performance optimization.")
            self.gl_gpu_combo.setToolTip("Force use of Dedicated Graphics card.")
            self.gl_astc_combo.setToolTip("Improved texture compression for mobile games.")
    # retranslateUi