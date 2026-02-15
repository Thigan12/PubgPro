from PyQt5.QtWidgets import QSplashScreen, QProgressBar, QLabel, QApplication, QFrame
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QColor, QFont
from . import resource_path
import time

class SplashScreen(QSplashScreen):
    def __init__(self):
        # Create a plain dark background pixmap
        pixmap = QPixmap(600, 350)
        pixmap.fill(QColor("#1e1e1e"))
        super().__init__(pixmap)
        
        self.setWindowFlag(Qt.FramelessWindowHint)
        
        # Main Layout Frame
        self.main_frame = QFrame(self)
        self.main_frame.setGeometry(0, 0, 600, 350)
        self.main_frame.setStyleSheet("""
            QFrame {
                background-color: #1e1e1e;
                border: 1px solid #333;
                border-radius: 10px;
            }
        """)

        # Title
        self.title_label = QLabel("PUBG PRO", self.main_frame)
        self.title_label.setGeometry(0, 40, 600, 60)
        self.title_label.setAlignment(Qt.AlignCenter)
        font_title = QFont("Segoe UI", 36, QFont.Bold)
        self.title_label.setFont(font_title)
        self.title_label.setStyleSheet("color: #00ffcc; border: none;") # Cyan/Teal neon look

        # Creator
        self.creator_label = QLabel("Created by Thigan", self.main_frame)
        self.creator_label.setGeometry(0, 100, 600, 30)
        self.creator_label.setAlignment(Qt.AlignCenter)
        font_creator = QFont("Segoe UI", 12)
        self.creator_label.setFont(font_creator)
        self.creator_label.setStyleSheet("color: #aaaaaa; border: none;")

        # Loading Text
        self.loading_label = QLabel("Initializing...", self.main_frame)
        self.loading_label.setGeometry(0, 240, 600, 25)
        self.loading_label.setAlignment(Qt.AlignCenter)
        self.loading_label.setStyleSheet("color: #ffffff; font-size: 14px; border: none;")

        # Progress Bar
        self.progressBar = QProgressBar(self.main_frame)
        self.progressBar.setGeometry(50, 270, 500, 10)
        self.progressBar.setStyleSheet("""
            QProgressBar {
                background-color: #333333;
                border-radius: 5px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #00ffcc, stop:1 #0099ff);
                border-radius: 5px;
            }
        """)
        self.progressBar.setTextVisible(False)
        self.progressBar.setValue(0)

    def progress(self):
        for i in range(101):
            time.sleep(0.02) # Simulate loading time
            self.progressBar.setValue(i)
            
            if i < 20:
                self.loading_label.setText("Loading Application...")
            elif i < 40:
                self.loading_label.setText("Loading Assets...")
            elif i < 60:
                self.loading_label.setText("Checking System Requirements...")
            elif i < 80:
                self.loading_label.setText("Optimizing Interface...")
            else:
                self.loading_label.setText("Starting Pubg Pro...")
                
            QApplication.processEvents()

