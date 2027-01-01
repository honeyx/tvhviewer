from datetime import datetime, timedelta
import sys
import os

# When running as a PyInstaller-frozen executable, make sure Qt can find
# its platform plugin (qwindows.dll / libqxcb.so etc.). PyInstaller's
# --collect-all PyQt5 bundles it under PyQt5/Qt5/plugins, which isn't
# where Qt looks by default - without this, the app fails to start with
# "no Qt platform plugin could be initialized".
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    _bundled_plugin_dir = os.path.join(sys._MEIPASS, 'PyQt5', 'Qt5', 'plugins')
    if os.path.isdir(_bundled_plugin_dir):
        os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = os.path.join(_bundled_plugin_dir, 'platforms')
        os.environ.setdefault('QT_PLUGIN_PATH', _bundled_plugin_dir)

import vlc
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QToolBar, QComboBox, QAction, QSplitter, QFrame,
    QListWidget, QDialog, QFormLayout, QLineEdit,
    QDialogButtonBox, QMessageBox, QApplication,
    QPushButton, QLabel, QSlider, QStatusBar, QGridLayout, QMenuBar, QRadioButton, QSpinBox, QGraphicsOpacityEffect, QFileDialog,
    QMenu, QDateEdit, QTimeEdit, QListWidgetItem, QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QTextEdit, QSizePolicy, QToolButton, QShortcut, QCheckBox, QGroupBox,  # Added QGroupBox here
    QScrollArea, QActionGroup, QAbstractItemView, QStackedWidget, QWidgetAction, QKeySequenceEdit
)
from PyQt5.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QEasingCurve, QAbstractAnimation, QRect, QRectF, QCoreApplication, QDateTime, pyqtSignal, QThread, QObject, QPoint, QUrl, QLocale
from PyQt5.QtGui import QPixmap, QIcon, QPainter, QColor, QKeySequence, QPalette, QBrush, QPen, QFont, QFontMetrics, QDesktopServices

# Optional OSD skin support (separate module; the app works without it)
try:
    from . import osdskin
except ImportError:
    try:
        import osdskin
    except ImportError:
        osdskin = None
# Version = the git tag; the build writes it into _version.py
try:
    from ._version import VERSION
except ImportError:
    try:
        from _version import VERSION
    except ImportError:
        VERSION = 'dev'
import json
import re
import requests
# Note: this app loads all icons via filesystem paths (see get_icon()),
# not Qt's compiled resource system, so no resources_rc import is needed.
import time
import subprocess
import threading
import tempfile
from urllib.parse import quote, unquote
import shlex
import shutil
import os
import traceback
from pathlib import Path
import logging
import platform


# ---------------------------------------------------------------------------
# Themes (compact panels, blue accent, clear grid lines)
# ---------------------------------------------------------------------------

DARK_THEME = {
    'window_bg': '#20242a',
    'panel_bg': '#262b33',
    'alt_row': '#2c313a',
    'border': '#3a4048',
    'text': '#e0e3e8',
    'text_dim': '#9aa2ad',
    'accent': '#3d8ef8',
    'accent_dark': '#2d6fd0',
    'header_bg': '#1a1d22',
    'now_line': '#ff5a5a',
    'epg_now': '#2d4a6b',
    'epg_future': '#2c313a',
    'epg_border': '#3a4048',
}

LIGHT_THEME = {
    'window_bg': '#eef1f5',
    'panel_bg': '#ffffff',
    'alt_row': '#f3f5f8',
    'border': '#c7ccd3',
    'text': '#20242a',
    'text_dim': '#5b6270',
    'accent': '#2f7cd6',
    'accent_dark': '#2266b8',
    'header_bg': '#dde3ea',
    'now_line': '#e03030',
    'epg_now': '#cfe1f7',
    'epg_future': '#f3f5f8',
    'epg_border': '#c7ccd3',
}


def build_stylesheet(c):
    """Build a Qt stylesheet from a color dict."""
    return f"""
    QMainWindow, QDialog, QWidget#centralArea {{
        background-color: {c['window_bg']};
    }}
    QWidget {{
        color: {c['text']};
        selection-background-color: {c['accent']};
        selection-color: #ffffff;
        font-size: 13px;
    }}
    QMenuBar {{
        background-color: {c['header_bg']};
        color: {c['text']};
        border-bottom: 1px solid {c['border']};
        padding: 2px;
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 4px 10px;
        border-radius: 4px;
    }}
    QMenuBar::item:selected {{
        background: {c['accent']};
        color: #ffffff;
    }}
    QMenu {{
        background-color: {c['panel_bg']};
        color: {c['text']};
        border: 1px solid {c['border']};
    }}
    QMenu::item {{
        padding: 5px 22px;
    }}
    QMenu::item:selected {{
        background-color: {c['accent']};
        color: #ffffff;
    }}
    QToolBar {{
        background-color: {c['header_bg']};
        border-bottom: 1px solid {c['border']};
        spacing: 4px;
        padding: 3px;
    }}
    QToolBar::separator {{
        background-color: {c['border']};
        width: 1px;
        margin: 4px 6px;
    }}
    QToolButton {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 5px;
        padding: 4px;
    }}
    QToolButton:hover {{
        background-color: {c['alt_row']};
        border: 1px solid {c['border']};
    }}
    QToolButton:pressed, QToolButton:checked {{
        background-color: {c['accent']};
    }}
    QStatusBar {{
        background-color: {c['header_bg']};
        color: {c['text_dim']};
        border-top: 1px solid {c['border']};
    }}
    QStatusBar::item {{
        border: none;
    }}
    QFrame {{
        color: {c['text']};
    }}
    QSplitter::handle {{
        background-color: {c['border']};
    }}
    QSplitter::handle:horizontal {{
        width: 2px;
    }}
    QTableWidget, QListWidget, QTreeWidget, QListView, QTreeView, QColumnView {{
        background-color: {c['panel_bg']};
        alternate-background-color: {c['alt_row']};
        gridline-color: {c['border']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        color: {c['text']};
    }}
    QTableWidget::item, QListWidget::item, QListView::item, QTreeView::item {{
        padding: 3px;
        color: {c['text']};
    }}
    QTableWidget::item:selected, QListWidget::item:selected, QListView::item:selected, QTreeView::item:selected {{
        background-color: {c['accent']};
        color: #ffffff;
    }}
    QFileDialog {{
        background-color: {c['window_bg']};
        color: {c['text']};
    }}
    QFileDialog QWidget {{
        color: {c['text']};
    }}
    QFileDialog QLineEdit, QFileDialog QComboBox {{
        background-color: {c['panel_bg']};
        color: {c['text']};
    }}
    QSidebar, QFileDialog QListView, QFileDialog QTreeView {{
        background-color: {c['panel_bg']};
        color: {c['text']};
    }}
    QFileDialog QToolButton, QFileDialog QPushButton {{
        background-color: {c['panel_bg']};
        color: {c['text']};
        border: 1px solid {c['border']};
    }}
    QTabWidget::pane {{
        border: 1px solid {c['border']};
        background-color: {c['panel_bg']};
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {c['header_bg']};
        color: {c['text']};
        padding: 6px 14px;
        border: 1px solid {c['border']};
        border-bottom: none;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        margin-right: 2px;
    }}
    QTabBar::tab:selected {{
        background-color: {c['panel_bg']};
        color: {c['text']};
    }}
    QTabBar::tab:!selected {{
        color: {c['text_dim']};
    }}
    QTabBar::tab:hover {{
        background-color: {c['alt_row']};
        color: {c['text']};
    }}
    QTextEdit, QPlainTextEdit, QTextBrowser {{
        background-color: {c['panel_bg']};
        color: {c['text']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        selection-background-color: {c['accent']};
        selection-color: #ffffff;
    }}
    QHeaderView::section {{
        background-color: {c['header_bg']};
        color: {c['text_dim']};
        padding: 5px;
        border: none;
        border-bottom: 1px solid {c['border']};
        border-right: 1px solid {c['border']};
    }}
    QComboBox, QLineEdit, QSpinBox {{
        background-color: {c['panel_bg']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        padding: 3px 5px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {c['panel_bg']};
        selection-background-color: {c['accent']};
    }}
    QPushButton {{
        background-color: {c['panel_bg']};
        border: 1px solid {c['border']};
        border-radius: 5px;
        padding: 5px 10px;
    }}
    QPushButton:hover {{
        background-color: {c['alt_row']};
        border-color: {c['accent']};
    }}
    QPushButton:pressed {{
        background-color: {c['accent']};
        color: #ffffff;
    }}
    QScrollBar:vertical {{
        background: {c['panel_bg']};
        width: 12px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {c['border']};
        min-height: 24px;
        border-radius: 5px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {c['accent']};
    }}
    QScrollBar:horizontal {{
        background: {c['panel_bg']};
        height: 12px;
    }}
    QScrollBar::handle:horizontal {{
        background: {c['border']};
        min-width: 24px;
        border-radius: 5px;
        margin: 2px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {c['accent']};
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        height: 0px;
        width: 0px;
    }}
    QLabel#serverLabel {{
        color: {c['text_dim']};
    }}
    """


class Logger:
    def __init__(self, name="TVHplayer"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Create logs directory
        log_dir = Path.home() / '.tvhplayer' / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create timestamped log file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = log_dir / f'tvhplayer_{timestamp}.log'
        
        # File handler with detailed formatting
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        
        # Console handler with simpler formatting
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(levelname)s: %(message)s')
        console_handler.setFormatter(console_formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Store log file path
        self.log_file = log_file
        
        # Log system info at startup
        self.log_system_info()
    
    def log_system_info(self):
        """Log detailed system information"""
        import platform
        import sys
        try:
            import psutil
        except ImportError:
            psutil = None
        
        self.logger.info("=== System Information ===")
        self.logger.info(f"OS: {platform.platform()}")
        self.logger.info(f"Python: {sys.version}")
        self.logger.info(f"CPU: {platform.processor()}")
        
        if psutil:
            self.logger.info(f"Memory: {psutil.virtual_memory().total / (1024**3):.2f} GB")
            self.logger.info(f"Disk Space: {psutil.disk_usage('/').free / (1024**3):.2f} GB free")
        
        # Log environment variables
        self.logger.info("=== Environment Variables ===")
        for key, value in os.environ.items():
            if any(sensitive in key.lower() for sensitive in ['password', 'secret', 'key', 'token']):
                self.logger.info(f"{key}=<REDACTED>")
            else:
                self.logger.info(f"{key}={value}")
        
        self.logger.info("=== Dependencies ===")
        try:
            import PyQt5
            self.logger.info(f"PyQt5 version: {PyQt5.QtCore.QT_VERSION_STR}")
        except ImportError:
            self.logger.error("PyQt5 not found")
        
        try:
            import vlc
            self.logger.info(f"python-vlc version: {vlc.__version__}")
        except ImportError:
            self.logger.error("python-vlc not found")
        
        try:
            import requests
            self.logger.info(f"requests version: {requests.__version__}")
        except ImportError:
            self.logger.error("requests not found")
    
    def debug(self, msg):
        self.logger.debug(msg)
    
    def info(self, msg):
        self.logger.info(msg)
    
    def warning(self, msg):
        self.logger.warning(msg)
    
    def error(self, msg):
        self.logger.error(msg)
    
    def critical(self, msg):
        self.logger.critical(msg)
    
    def exception(self, msg):
        self.logger.exception(msg)

class DVRStatusDialog(QDialog):
    def __init__(self, server, parent=None):
        super().__init__(parent)
        self.server = server
        self.setWindowTitle("DVR Status")
        self.resize(800, 600)
        self.setup_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(5000)  # Update every 5 seconds
        
        # Initial update
        self.update_status()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Upcoming/Current recordings tab
        self.upcoming_table = QTableWidget()
        self.upcoming_table.setColumnCount(5)  # Added one more column for status
        self.upcoming_table.setHorizontalHeaderLabels(['Channel', 'Title', 'Start Time', 'Duration', 'Status'])
        self.upcoming_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabs.addTab(self.upcoming_table, "Upcoming/Current")  # Changed tab title
        
        # Finished recordings tab
        self.finished_table = QTableWidget()
        self.finished_table.setColumnCount(4)
        self.finished_table.setHorizontalHeaderLabels(['Channel', 'Title', 'Start Time', 'Duration'])
        self.finished_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabs.addTab(self.finished_table, "Finished")
        
        # Failed recordings tab
        self.failed_table = QTableWidget()
        self.failed_table.setColumnCount(4)
        self.failed_table.setHorizontalHeaderLabels(['Channel', 'Title', 'Start Time', 'Error'])
        self.failed_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabs.addTab(self.failed_table, "Failed")
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
    def update_status(self):
        try:
            # Create auth if needed
            auth = None
            if self.server.get('username') or self.server.get('password'):
                auth = (self.server.get('username', ''), self.server.get('password', ''))
            
            # Get DVR entries
            api_url = f'{self.server["url"]}/api/dvr/entry/grid'
            response = requests.get(api_url, auth=auth)
            
            if response.status_code == 200:
                data = response.json()
                entries = data.get('entries', [])
                print(f"Debug: Found {len(entries)} DVR entries")
                
                # Sort entries by status
                upcoming = []
                finished = []
                failed = []
                
                for entry in entries:
                    status = entry.get('status', '')  # Don't convert to lowercase yet
                    sched_status = entry.get('sched_status', '').lower()
                    errors = entry.get('errors', 0)
                    error_code = entry.get('errorcode', 0)
                    
                    print(f"\nDebug: Processing entry: {entry.get('disp_title', 'Unknown')}")
                    print(f"  Status: {status}")
                    print(f"  Sched Status: {sched_status}")
                    
                    # Check status (case-sensitive for "Running")
                    if status == "Running":
                        print(f"Debug: Found active recording: {entry.get('disp_title', 'Unknown')}")
                        upcoming.append((entry.get('channelname', 'Unknown'), entry.get('disp_title', 'Unknown'), datetime.fromtimestamp(entry.get('start', 0)), timedelta(seconds=entry.get('duration', 0)), True))
                    elif 'scheduled' in status.lower() or sched_status == 'scheduled':
                        upcoming.append((entry.get('channelname', 'Unknown'), entry.get('disp_title', 'Unknown'), datetime.fromtimestamp(entry.get('start', 0)), timedelta(seconds=entry.get('duration', 0)), False))
                    elif 'completed' in status.lower() or status.lower() == 'finished':
                        finished.append((entry.get('channelname', 'Unknown'), entry.get('disp_title', 'Unknown'), datetime.fromtimestamp(entry.get('start', 0)), timedelta(seconds=entry.get('duration', 0))))
                    elif ('failed' in status.lower() or 'invalid' in status.lower() or 
                          'error' in status.lower() or errors > 0 or error_code != 0):
                        error_msg = entry.get('error', '')
                        if not error_msg and errors > 0:
                            error_msg = f"Recording failed with {errors} errors"
                        if not error_msg and error_code != 0:
                            error_msg = f"Error code: {error_code}"
                        if not error_msg:
                            error_msg = "Unknown error"
                        failed.append((entry.get('channelname', 'Unknown'), entry.get('disp_title', 'Unknown'), datetime.fromtimestamp(entry.get('start', 0)), error_msg))
                        print(f"Debug: Added to failed: {entry.get('disp_title', 'Unknown')} (Error: {error_msg})")
                    else:
                        print(f"Debug: Unhandled status: {status} for entry: {entry.get('disp_title', 'Unknown')}")
                
                print(f"\nDebug: Sorted entries - Upcoming: {len(upcoming)}, "
                      f"Finished: {len(finished)}, Failed: {len(failed)}")
                
                # Sort upcoming recordings by start time
                upcoming.sort(key=lambda x: x[2])  # Sort by start_time
                
                # Update tables
                self.upcoming_table.setRowCount(len(upcoming))
                for i, (channel, title, start, duration, is_recording) in enumerate(upcoming):
                    self.upcoming_table.setItem(i, 0, QTableWidgetItem(channel))
                    self.upcoming_table.setItem(i, 1, QTableWidgetItem(title))
                    self.upcoming_table.setItem(i, 2, QTableWidgetItem(start.strftime('%Y-%m-%d %H:%M')))
                    self.upcoming_table.setItem(i, 3, QTableWidgetItem(str(duration)))
                    
                    # Add status column
                    status = "Recording" if is_recording else entry.get('sched_status', 'scheduled').capitalize()
                    self.upcoming_table.setItem(i, 4, QTableWidgetItem(status))
                    
                    # Highlight currently recording entries
                    if is_recording:
                        for col in range(5):  # Update range to include new column
                            self.upcoming_table.item(i, col).setBackground(Qt.green)
                
                # Sort finished recordings by start time (most recent first)
                finished.sort(key=lambda x: x[2], reverse=True)
                
                self.finished_table.setRowCount(len(finished))
                for i, (channel, title, start, duration) in enumerate(finished):
                    self.finished_table.setItem(i, 0, QTableWidgetItem(channel))
                    self.finished_table.setItem(i, 1, QTableWidgetItem(title))
                    self.finished_table.setItem(i, 2, QTableWidgetItem(start.strftime('%Y-%m-%d %H:%M')))
                    self.finished_table.setItem(i, 3, QTableWidgetItem(str(duration)))
                
                # Sort failed recordings by start time (most recent first)
                failed.sort(key=lambda x: x[2], reverse=True)
                
                self.failed_table.setRowCount(len(failed))
                for i, (channel, title, start, error) in enumerate(failed):
                    self.failed_table.setItem(i, 0, QTableWidgetItem(channel))
                    self.failed_table.setItem(i, 1, QTableWidgetItem(title))
                    self.failed_table.setItem(i, 2, QTableWidgetItem(start.strftime('%Y-%m-%d %H:%M')))
                    self.failed_table.setItem(i, 3, QTableWidgetItem(error))
                    # Highlight failed entries in red
                    for col in range(4):
                        self.failed_table.item(i, col).setBackground(Qt.red)
                
            else:
                print(f"Debug: Failed to fetch DVR entries. Status code: {response.status_code}")
                
        except Exception as e:
            print(f"Debug: Error updating DVR status: {str(e)}")
            print(f"Debug: Traceback: {traceback.format_exc()}")
    
    def closeEvent(self, event):
        self.update_timer.stop()
        super().closeEvent(event)

class RecordingDurationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recording Duration")
        self.setModal(True)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Quick duration buttons
        quick_duration_layout = QHBoxLayout()
        
        btn_30min = QPushButton("30 minutes")
        btn_1hr = QPushButton("1 hour") 
        btn_2hr = QPushButton("2 hours")
        btn_4hr = QPushButton("4 hours")
        
        btn_30min.clicked.connect(lambda: self.set_duration(0, 30))
        btn_1hr.clicked.connect(lambda: self.set_duration(1, 0))
        btn_2hr.clicked.connect(lambda: self.set_duration(2, 0))
        btn_4hr.clicked.connect(lambda: self.set_duration(4, 0))
        
        quick_duration_layout.addWidget(btn_30min)
        quick_duration_layout.addWidget(btn_1hr)
        quick_duration_layout.addWidget(btn_2hr)
        quick_duration_layout.addWidget(btn_4hr)
        
        layout.addLayout(quick_duration_layout)

        # Duration spinboxes
        duration_layout = QHBoxLayout()
        
        self.hours_spin = QSpinBox()
        self.hours_spin.setRange(0, 24)
        self.hours_spin.setSuffix(" hours")
        
        self.minutes_spin = QSpinBox()
        self.minutes_spin.setRange(0, 59)
        self.minutes_spin.setSuffix(" minutes")
        
        duration_layout.addWidget(self.hours_spin)
        duration_layout.addWidget(self.minutes_spin)
        
        layout.addWidget(QLabel("Set custome recording duration:"))
        layout.addLayout(duration_layout)
        
        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
    def set_duration(self, hours, minutes):
        self.hours_spin.setValue(hours)
        self.minutes_spin.setValue(minutes)
    def get_duration(self):
        """Return duration in seconds"""
        hours = self.hours_spin.value()
        minutes = self.minutes_spin.value()
        return (hours * 3600) + (minutes * 60)

class ServerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Server Management")
        self.setModal(True)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Server list
        self.server_list = QListWidget()
        layout.addWidget(QLabel("Configured Servers:"))
        layout.addWidget(self.server_list)
        
        # Connect double-click signal
        self.server_list.itemDoubleClicked.connect(self.edit_server)
        
        # Buttons
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add Server")
        edit_btn = QPushButton("Edit Server")
        remove_btn = QPushButton("Remove Server")
        
        add_btn.clicked.connect(self.add_server)
        edit_btn.clicked.connect(self.edit_server)
        remove_btn.clicked.connect(self.remove_server)
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(edit_btn)
        btn_layout.addWidget(remove_btn)
        layout.addLayout(btn_layout)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
    def load_servers(self, servers):
        self.servers = servers
        self.server_list.clear()
        for server in self.servers:
            self.server_list.addItem(server['name'])
            
    def add_server(self):
        print("Debug: Opening add server dialog")
        dialog = ServerConfigDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            server = dialog.get_server_config()
            print(f"Debug: Adding new server: {server['name']}")
            self.servers.append(server)
            self.server_list.addItem(server['name'])
            
    def edit_server(self):
        current_row = self.server_list.currentRow()
        if current_row >= 0:
            print(f"Debug: Editing server at index {current_row}")
            dialog = ServerConfigDialog(self)
            dialog.set_server_config(self.servers[current_row])
            if dialog.exec_() == QDialog.Accepted:
                self.servers[current_row] = dialog.get_server_config()
                print(f"Debug: Updated server: {self.servers[current_row]['name']}")
                self.server_list.item(current_row).setText(self.servers[current_row]['name'])
                
    def remove_server(self):
        current_row = self.server_list.currentRow()
        if current_row >= 0:
            server_name = self.servers[current_row]['name']
            print(f"Debug: Removing server: {server_name}")
            self.servers.pop(current_row)
            self.server_list.takeItem(current_row)
        else:
            print("Debug: No server selected for removal")
            
class ServerConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Server Configuration")
        self.setModal(True)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QFormLayout(self)
        
        self.name_input = QLineEdit()
        self.url_input = QLineEdit()
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        
        # Style placeholder text
        placeholder_color = QColor(100, 100, 100)  # Dark gray color
        palette = self.palette()
        palette.setColor(QPalette.PlaceholderText, placeholder_color)
        self.setPalette(palette)
        
        # Apply placeholder text
        layout.addRow("Name:", self.name_input)
        self.name_input.setPlaceholderText("My Server")
        layout.addRow("Server address:", self.url_input)
        self.url_input.setPlaceholderText("http://127.0.0.1:9981")
        layout.addRow("Username:", self.username_input)
        self.username_input.setPlaceholderText("Optional")
        layout.addRow("Password:", self.password_input)
        self.password_input.setPlaceholderText("Optional")
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
    def get_server_config(self):
        return {
            'name': self.name_input.text(),
            'url': self.url_input.text(),
            'username': self.username_input.text(),
            'password': self.password_input.text()
        }
        
    def set_server_config(self, config):
        self.name_input.setText(config.get('name', ''))
        self.url_input.setText(config.get('url', ''))
        self.username_input.setText(config.get('username', ''))
        self.password_input.setText(config.get('password', ''))

    def validate_url(self, url):
        """Validate server URL format"""
        if not url.startswith('http://') and not url.startswith('https://'):
            return False, "URL must start with http:// or https://"
            
        # Remove http:// or https:// for validation
        if url.startswith('http://'):
            url = url[7:]
        else:  # https://
            url = url[8:]
            
        # Split URL into host:port and path parts
        url_parts = url.split('/', 1)
        host_port = url_parts[0]
            
        # Split host and port
        if ':' in host_port:
            host, port = host_port.split(':')
            # Validate port
            try:
                port = int(port)
                if port < 1 or port > 65535:
                    return False, "Port must be between 1 and 65535"
            except ValueError:
                return False, "Invalid port number"
        else:
            host = host_port
            
        # Validate IP address format if it looks like an IP
        if all(c.isdigit() or c == '.' for c in host):
            parts = host.split('.')
            if len(parts) != 4:
                return False, "Invalid IP address format"
            for part in parts:
                try:
                    num = int(part)
                    if num < 0 or num > 255:
                        return False, "IP numbers must be between 0 and 255"
                except ValueError:
                    return False, "Invalid IP address format"
                    
        return True, ""

    def accept(self):
        print("Debug: Validating server configuration")
        config = self.get_server_config()
        print(f"Debug: Server config: {config['name']} @ {config['url']}")
        
        if not config['name']:
            QMessageBox.warning(self, "Invalid Configuration",
                              "Please provide a server name")
            return
            
        if not config['url']:
            QMessageBox.warning(self, "Invalid Configuration",
                              "Please provide a server URL")
            return
            
        # Validate URL format
        is_valid, error_msg = self.validate_url(config['url'])
        if not is_valid:
            QMessageBox.warning(self, "Invalid Configuration",
                              f"Invalid server URL: {error_msg}")
            return
            
        super().accept()
class ConnectionErrorDialog(QDialog):
    def __init__(self, server_name, error_msg, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connection Error")
        self.setup_ui(server_name, error_msg)
        
    def setup_ui(self, server_name, error_msg):
        layout = QVBoxLayout(self)
        
        # Error icon and message
        message_layout = QHBoxLayout()
        icon_label = QLabel()
        icon_label.setPixmap(QMessageBox.standardIcon(QMessageBox.Critical))
        message_layout.addWidget(icon_label)
        
        error_text = QLabel(
            f"Failed to connect to server: {server_name}\n"
            f"Error: {error_msg}\n\n"
            "Would you like to retry the connection?"
        )
        error_text.setWordWrap(True)
        message_layout.addWidget(error_text)
        layout.addLayout(message_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        retry_btn = QPushButton("Retry")
        abort_btn = QPushButton("Abort")
        
        retry_btn.clicked.connect(self.accept)
        abort_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(retry_btn)
        button_layout.addWidget(abort_btn)
        layout.addLayout(button_layout)

class ServerStatusDialog(QDialog):
    def __init__(self, server, parent=None):
        super().__init__(parent)
        self.server = server
        self.parent = parent
        self.setWindowTitle("Server Status")
        self.resize(800, 600)
        self.setup_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(5000)  # Update every 5 seconds
        
        # Initial update
        self.update_status()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Active streams/subscriptions tab
        self.subscriptions_table = QTableWidget()
        self.subscriptions_table.setColumnCount(5)
        self.subscriptions_table.setHorizontalHeaderLabels([
            'Channel/Peer', 
            'User', 
            'Start Time', 
            'Duration',
            'Type/Status'
        ])
        self.subscriptions_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabs.addTab(self.subscriptions_table, "Active Streams")
        
        # Signal Status tab (new)
        self.signal_table = QTableWidget()
        self.signal_table.setColumnCount(5)
        self.signal_table.setHorizontalHeaderLabels([
            'Input', 
            'Signal Strength', 
            'SNR',
            'Stream',
            'Weight'
        ])
        self.signal_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabs.addTab(self.signal_table, "Signal Status")
        
        # Server info tab
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.tabs.addTab(self.info_text, "Server Info")
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
    def update_status(self):
        try:
            auth = None
            if self.server.get('username') or self.server.get('password'):
                auth = (self.server.get('username', ''), self.server.get('password', ''))

            # 1. Update Server Info Tab
            server_info = f"Server Information:\n\n"
            server_info += f"Name: {self.server.get('name', 'Unknown')}\n"
            server_info += f"URL: {self.server.get('url', 'Unknown')}\n"
            
            # Get server version and capabilities
            version_url = f"{self.server['url']}/api/serverinfo"
            try:
                version_response = requests.get(version_url, auth=auth)
                if version_response.status_code == 200:
                    server_data = version_response.json()
                    server_info += f"\nServer Version: {server_data.get('sw_version', 'Unknown')}\n"
                    server_info += f"API Version: {server_data.get('api_version', 'Unknown')}\n"
                    server_info += f"Server Name: {server_data.get('server_name', 'Unknown')}\n"
                    
                    if 'capabilities' in server_data:
                        server_info += "\nCapabilities:\n"
                        for cap in server_data['capabilities']:
                            server_info += f"- {cap}\n"
            except Exception as e:
                server_info += f"\nError fetching server info: {str(e)}\n"
            
            self.info_text.setText(server_info)

            # 2. Update Signal Status Tab
            inputs_url = f"{self.server['url']}/api/status/inputs"
            try:
                inputs_response = requests.get(inputs_url, auth=auth)
                
                if inputs_response.status_code == 200:
                    inputs = inputs_response.json().get('entries', [])
                    
                    # Set up table with double the rows (signal and SNR on separate rows)
                    self.signal_table.setRowCount(len(inputs) * 2)
                    
                    for i, input in enumerate(inputs):
                        # Base row for this input (multiply by 2 since we're using 2 rows per input)
                        base_row = i * 2
                        
                        # Input name spans both rows
                        input_item = QTableWidgetItem(str(input.get('input', 'Unknown')))
                        self.signal_table.setItem(base_row, 0, input_item)
                        self.signal_table.setSpan(base_row, 0, 2, 1)  # Span 2 rows
                        
                        # Signal row
                        signal = input.get('signal')
                        signal_scale = input.get('signal_scale', 0)
                        if signal is not None and signal_scale > 0:
                            if signal_scale == 1:  # Relative (65535 = 100%)
                                signal_value = f"{(signal * 100 / 65535):.1f}%"
                            elif signal_scale == 2:  # Absolute (1000 = 1dB)
                                signal_value = f"{(signal / 1000):.1f} dB"
                            else:
                                signal_value = "N/A"
                        else:
                            signal_value = "N/A"
                        
                        signal_item = QTableWidgetItem(signal_value)
                        self.signal_table.setItem(base_row, 1, signal_item)
                        self.signal_table.setItem(base_row, 2, QTableWidgetItem("Signal"))
                        
                        # SNR row
                        snr = input.get('snr')
                        snr_scale = input.get('snr_scale', 0)
                        if snr is not None and snr_scale > 0:
                            if snr_scale == 1:  # Relative (65535 = 100%)
                                snr_value = f"{(snr * 100 / 65535):.1f}%"
                            elif snr_scale == 2:  # Absolute (1000 = 1dB)
                                snr_value = f"{(snr / 1000):.1f} dB"
                            else:
                                snr_value = "N/A"
                        else:
                            snr_value = "N/A"
                        
                        snr_item = QTableWidgetItem(snr_value)
                        self.signal_table.setItem(base_row + 1, 1, snr_item)
                        self.signal_table.setItem(base_row + 1, 2, QTableWidgetItem("SNR"))
                        
                        # Stream and Weight info (spans both rows)
                        self.signal_table.setItem(base_row, 3, QTableWidgetItem(str(input.get('stream', 'N/A'))))
                        self.signal_table.setItem(base_row, 4, QTableWidgetItem(str(input.get('weight', 'N/A'))))
                        self.signal_table.setSpan(base_row, 3, 2, 1)  # Span 2 rows for stream
                        self.signal_table.setSpan(base_row, 4, 2, 1)  # Span 2 rows for weight
                        
                        # Color coding for signal and SNR
                        self.color_code_cell(signal_item, signal, signal_scale, 'signal')
                        self.color_code_cell(snr_item, snr, snr_scale, 'snr')
            except Exception as e:
                print(f"Debug: Error updating signal status: {str(e)}")

            # 3. Update Active Streams Tab
            connections_url = f"{self.server['url']}/api/status/connections"
            subscriptions_url = f"{self.server['url']}/api/status/subscriptions"
            
            try:
                # Get both connections and subscriptions
                connections_response = requests.get(connections_url, auth=auth)
                subscriptions_response = requests.get(subscriptions_url, auth=auth)
                
                if connections_response.status_code == 200 and subscriptions_response.status_code == 200:
                    connections = connections_response.json().get('entries', [])
                    subscriptions = subscriptions_response.json().get('entries', [])
                    
                    # Calculate total rows needed (connections + subscriptions)
                    total_rows = len(connections) + len(subscriptions)
                    self.subscriptions_table.setRowCount(total_rows)
                    
                    # Add connections
                    row = 0
                    for conn in connections:
                        # Peer (IP address/hostname)
                        peer = conn.get('peer', 'Unknown')
                        self.subscriptions_table.setItem(row, 0, QTableWidgetItem(str(peer)))
                        self.subscriptions_table.setItem(row, 1, QTableWidgetItem(str(conn.get('user', 'N/A'))))
                        
                        # Start time
                        start = datetime.fromtimestamp(conn.get('started', 0)).strftime('%H:%M:%S')
                        self.subscriptions_table.setItem(row, 2, QTableWidgetItem(start))
                        
                        # Duration
                        duration = int(time.time() - conn.get('started', 0))
                        hours = duration // 3600
                        minutes = (duration % 3600) // 60
                        seconds = duration % 60
                        duration_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                        self.subscriptions_table.setItem(row, 3, QTableWidgetItem(duration_str))
                        
                        # Type/Status
                        self.subscriptions_table.setItem(row, 4, QTableWidgetItem("Connection"))
                        
                        row += 1
                    
                    # Add subscriptions
                    for sub in subscriptions:
                        # Channel/Service name
                        channel = sub.get('channel', 'Unknown')
                        if isinstance(channel, dict):
                            channel = channel.get('name', 'Unknown')
                        self.subscriptions_table.setItem(row, 0, QTableWidgetItem(str(channel)))
                        self.subscriptions_table.setItem(row, 1, QTableWidgetItem(str(sub.get('username', 'N/A'))))
                        
                        # Start time
                        start = datetime.fromtimestamp(sub.get('start', 0)).strftime('%H:%M:%S')
                        self.subscriptions_table.setItem(row, 2, QTableWidgetItem(start))
                        
                        # Duration
                        duration = int(time.time() - sub.get('start', 0))
                        hours = duration // 3600
                        minutes = (duration % 3600) // 60
                        seconds = duration % 60
                        duration_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                        self.subscriptions_table.setItem(row, 3, QTableWidgetItem(duration_str))
                        
                        # Type/Status
                        status = f"Subscription ({sub.get('state', 'Unknown')})"
                        self.subscriptions_table.setItem(row, 4, QTableWidgetItem(status))
                        
                        row += 1

            except Exception as e:
                print(f"Debug: Error fetching connections/subscriptions: {str(e)}")

        except Exception as e:
            print(f"Debug: Error in update_status: {str(e)}")
            print(f"Debug: Traceback: {traceback.format_exc()}")

    def color_code_cell(self, item, value, scale, type='signal'):
        """Helper method to color code signal and SNR values"""
        if value is not None and scale > 0:
            if scale == 1:
                quality = (value * 100 / 65535)
            else:  # scale == 2
                if type == 'signal':
                    quality = min(100, max(0, (value / 1000 + 15) * 6.67))
                else:  # SNR
                    quality = min(100, max(0, (value / 1000 - 10) * 10))
            
            if quality >= 80:
                item.setBackground(Qt.green)
            elif quality >= 60:
                item.setBackground(Qt.yellow)
            elif quality >= 40:
                item.setBackground(Qt.darkYellow)
            else:
                item.setBackground(Qt.red)
    
    def closeEvent(self, event):
        self.update_timer.stop()
        super().closeEvent(event)

# --------------------------------------------------------------------------
# Remote-profile (.remote) import and the key-binding dialog
# --------------------------------------------------------------------------
_VK_NAMES = {173: 'Volume Mute', 174: 'Volume Down', 175: 'Volume Up',
             176: 'Media Next', 177: 'Media Previous', 178: 'Media Stop', 179: 'Media Play'}
_KEY_ALIASES = {'back': 'Backspace', 'add': '+', 'subtract': '-', 'spacebar': 'Space',
                'enter': 'Return', 'return': 'Return', 'esc': 'Esc', 'escape': 'Esc',
                'pgup': 'PgUp', 'pageup': 'PgUp', 'pgdown': 'PgDown', 'pagedown': 'PgDown',
                'left': 'Left', 'right': 'Right', 'up': 'Up', 'down': 'Down',
                'home': 'Home', 'end': 'End', 'insert': 'Ins', 'delete': 'Del', 'tab': 'Tab'}


def remote_key_to_qt(text):
    """'CTRL SHIFT 5' / 'ALT Enter' / 'ch175' -> Qt portable key string, or None"""
    parts = (text or '').split()
    if not parts:
        return None
    modifiers = []
    for part in parts[:-1]:
        name = {'ctrl': 'Ctrl', 'shift': 'Shift', 'alt': 'Alt'}.get(part.lower())
        if name is None:
            return None
        modifiers.append(name)
    key = parts[-1]
    vk = re.fullmatch(r'ch(\d+)', key, re.I)
    if vk:
        key = _VK_NAMES.get(int(vk.group(1)))
        if key is None:
            return None
    else:
        key = _KEY_ALIASES.get(key.lower(), key.upper() if len(key) == 1 else key)
    sequence = QKeySequence('+'.join(modifiers + [key]))
    return None if sequence.isEmpty() else sequence.toString(QKeySequence.PortableText)


def parse_remote_file(path):
    """Read a DVBViewer-style .remote XML profile.
    Returns {command name: [Qt key strings]}; a command that is in the file without a
    keyboard event maps to [] (= deliberately unassigned)."""
    import xml.etree.ElementTree as ET
    result = {}
    for command in ET.parse(path).getroot().iter('Command'):
        name = command.get('Name')
        if not name:
            continue
        keys = []
        for event in command.iter('Event'):
            if (event.get('Source') or '').lower() != 'keyboard':
                continue
            key = remote_key_to_qt(event.text)
            if key and key not in keys:
                keys.append(key)
        # DVBViewer's "Enter" is both Enter keys
        if 'Return' in keys and 'Enter' not in keys:
            keys.append('Enter')
        elif 'Enter' in keys and 'Return' not in keys:
            keys.insert(keys.index('Enter'), 'Return')
        result[name] = keys
    return result


_QT_TO_REMOTE = {'Backspace': 'Back', 'Space': 'Spacebar', 'Return': 'Enter', 'Esc': 'Esc',
                 'Volume Mute': 'ch173', 'Volume Down': 'ch174', 'Volume Up': 'ch175'}


def qt_to_remote_key(portable):
    """'Ctrl+Shift+5' -> 'CTRL SHIFT 5' (the notation of .remote files); None if not expressible"""
    portable = portable or ''
    if portable.endswith('+'):                       # the '+' key itself, maybe with modifiers
        parts = [p for p in portable[:-1].split('+') if p] + ['+']
    else:
        parts = [p for p in portable.split('+') if p]
    if not parts:
        return None
    *mods, key = parts
    key = _QT_TO_REMOTE.get(key, key)
    return ' '.join([m.upper() for m in mods] + [key])


def keymap_from_profile(profile, defaults):
    """Key map {command: 'K1, K2'}: what the profile says for the commands it lists,
    the built-in default for the rest (max. two keys per command)."""
    result = {}
    for command, default in defaults.items():
        if command in profile:
            result[command] = ', '.join(profile[command][:2])
        else:
            result[command] = default
    return result


def write_remote_file(path, keymap, template=None):
    """Write the key map into a .remote profile. An existing profile (or `template`) is
    updated in place so commands we don't handle (and non-keyboard events) survive."""
    import xml.etree.ElementTree as ET
    source = template if template and os.path.exists(template) else (path if os.path.exists(path) else None)
    if source:
        tree = ET.parse(source)
        root = tree.getroot()
    else:
        root = ET.Element('Remote', Version='1.0')
        tree = ET.ElementTree(root)
    root.set('Name', os.path.splitext(os.path.basename(path))[0])
    commands = {c.get('Name'): c for c in root.iter('Command')}
    group = None
    for command, keys in keymap.items():
        element = commands.get(command)
        if element is None:
            if group is None:
                group = next((g for g in root.iter('Group') if g.get('Name') == 'TVHviewer'), None)
                if group is None:
                    group = ET.SubElement(root, 'Group', Name='TVHviewer', ID='99')
            element = ET.SubElement(group, 'Command', Name=command, Value='0', ID='0')
        for event in list(element):
            if event.tag == 'Event' and (event.get('Source') or '').lower() == 'keyboard':
                element.remove(event)
        written = []
        for key in [k.strip() for k in str(keys).split(',') if k.strip()]:
            text = qt_to_remote_key(key)
            if key == 'Enter' and 'Return' in [k.strip() for k in str(keys).split(',')]:
                continue                      # 'Enter' in a .remote file covers both
            if text and text not in written:
                written.append(text)
                ET.SubElement(element, 'Event', Source='Keyboard').text = text
    if hasattr(ET, 'indent'):
        ET.indent(tree, space='  ')
    tree.write(path, encoding='utf-8', xml_declaration=True)


# DVBViewer menu entries that make no sense for a Tvheadend client: CAM Menu (Tvheadend descrambles),
# System Info (only the disk space was of use), DVBViewer Media Server
HIDDEN_MENU_IDS = {'15', '3000', '25'}
MENU_TEXT_DE = {'Program': 'Sender-EPG', 'Channels': 'Senderliste', 'CAM Menu': 'CAM Menü',
                'Recordings': 'Aufnahmen', 'Timer': 'Timer', 'Clock': 'Uhr', 'TimeLine': 'Timeline',
                "What's now": 'EPG zur Zeit', 'theMovies': 'Videos', 'Kodi': 'Kodi',
                'Main Menu': 'Hauptmenü', 'Teletext': 'Teletext', 'htpcHome': 'Media Center',
                'Preview': 'Bild in Bild', 'Mosaic Preview': 'Mosaik-Vorschau', 'System': 'System',
                'thePictures': 'Bilder', 'theUPnP': 'UPnP', 'theMusic': 'Musik',
                'thePlaylist': 'Wiedergabeliste', 'theNews': 'Nachrichten', 'theWeather': 'Wetter',
                'theComputer': 'Computer', 'Back': 'Zurück', 'theInfos': 'Infos',
                'theSettings': 'Einstellungen', 'Exit': 'Beenden', 'Standby': 'Standby',
                'Hibernate': 'Ruhezustand', 'Power Off': 'Ausschalten', 'Reboot': 'Neustart',
                'Disable AV': 'Bild/Ton aus', 'Media Server': 'Media Server', 'EPG-Search': 'EPG-Suche',
                'Favourites': 'Favoriten', 'Color, Brightness': 'Farbe, Helligkeit',
                'Aspect Ratio': 'Seitenverhältnis', 'Zoom': 'Zoom', 'Music Settings': 'Musik-Einstellungen',
                'Video Settings': 'Video-Einstellungen', 'Equalizer': 'Equalizer',
                'Picture Settings': 'Bild-Einstellungen', 'Unlock HTPC-Mode': 'HTPC-Modus entsperren'}
MENU_TEXT_EN = {'Main Menu': 'Main Menu', 'htpcHome': 'Media Center', 'thePictures': 'Pictures',
                'theUPnP': 'UPnP', 'theMusic': 'Music', 'thePlaylist': 'Playlist', 'theNews': 'News',
                'theWeather': 'Weather', 'theComputer': 'Computer', 'theInfos': 'Info',
                'theSettings': 'Settings', 'Preview': 'Picture in Picture',
                'Program': 'Channel EPG', 'Channels': 'Channels', 'CAM Menu': 'CAM Menu',
                'Recordings': 'Recordings', 'Timer': 'Timer', 'Clock': 'Clock', 'TimeLine': 'Timeline',
                "What's now": "What's on now", 'theMovies': 'Videos', 'Kodi': 'Kodi'}


def app_version():
    """The tag this build was made from. Run from a git checkout: what 'git describe' says"""
    if VERSION != 'dev':
        return VERSION
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.isdir(os.path.join(root, '.git')):
        try:
            out = subprocess.run(['git', '-C', root, 'describe', '--tags', '--always'], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
            text = out.stdout.decode('utf-8', 'replace').strip()
            if out.returncode == 0 and text:
                return text[1:] if re.match(r'v\d', text) else text
        except Exception:
            pass
    return 'development version'


VIDEO_EXTENSIONS = ('.ts', '.m2ts', '.mts', '.mp4', '.m4v', '.mkv', '.avi', '.mov', '.mpg', '.mpeg',
                    '.wmv', '.flv', '.webm', '.vob', '.divx')
AUDIO_EXTENSIONS = ('.mp3', '.flac', '.m4a', '.ogg', '.wav', '.aac', '.wma', '.opus')
IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp')
MEDIA_EXTENSIONS = VIDEO_EXTENSIONS + AUDIO_EXTENSIONS
# OSD file windows: key -> (config key of the folder, title, file types)
# OSD lists filled from the Tvheadend server: key -> (skin window, API endpoint)
SERVER_LISTS = {'serverrecs': ('recordings', 'grid_finished'), 'timer': ('timer', 'grid_upcoming')}

FILE_WINDOWS = {
    'videos': ('video_path', 'Video Folders', VIDEO_EXTENSIONS),
    'recordings': ('recordings_path', 'Recordings Folders', VIDEO_EXTENSIONS),
    'pictures': ('pictures_path', 'Pictures Folders', IMAGE_EXTENSIONS),
    'music': ('music_path', 'Music Folders', AUDIO_EXTENSIONS),
}


def resolve_media_path(path):
    """smb://server/share/dir as typed in a file manager -> a path this program can open:
    Linux file managers (Nemo, Nautilus...) mount it below /run/user/<uid>/gvfs, Windows uses \\\\server\\share"""
    path = (path or '').strip()
    if not path.lower().startswith('smb://'):
        return path
    parts = [unquote(p) for p in path[6:].split('/') if p]
    if len(parts) < 2:
        return path
    server, share, rest = parts[0], parts[1], parts[2:]
    if sys.platform == 'win32':
        return '\\\\' + '\\'.join([server, share] + rest)
    for base in ('/run/user/%d/gvfs' % os.getuid(), os.path.expanduser('~/.gvfs')):
        try:
            names = os.listdir(base)
        except OSError:
            continue
        for name in names:
            low = name.lower()
            if low.startswith('smb-share:') and ('server=' + server.lower()) in low and ('share=' + share.lower()) in low.split(','):
                return os.path.join(base, name, *rest)
    return path


def list_media_folder(folder, root, newest_first=False, extensions=MEDIA_EXTENSIONS):
    """OSD file list rows for a folder: '..' (below the root), sub-folders, playable files"""
    rows = []
    if os.path.normpath(folder) != os.path.normpath(root):
        rows.append({'label1': '..', 'label2': '', 'label3': '', 'icon': '',
                     'data': {'dir': os.path.dirname(os.path.normpath(folder)), 'up': True}})
    dirs, files = [], []
    try:
        for entry in os.scandir(folder):
            if entry.name.startswith('.'):
                continue
            try:
                if entry.is_dir():
                    dirs.append(entry)
                elif entry.name.lower().endswith(extensions):
                    files.append(entry)
            except OSError:
                continue
    except OSError:
        return rows
    dirs.sort(key=lambda e: e.name.lower())
    if newest_first:
        files.sort(key=lambda e: e.stat().st_mtime, reverse=True)
    else:
        files.sort(key=lambda e: e.name.lower())
    for e in dirs:
        rows.append({'label1': e.name + '/', 'label2': '', 'label3': '', 'icon': '', 'data': {'dir': e.path}})
    for e in files:
        st = e.stat()
        size = st.st_size / (1024 * 1024)
        # skins place columns 2/3 differently, so everything goes into one text column
        rows.append({'label1': "%s    %s  \u00b7  %s" % (
                         os.path.splitext(e.name)[0],
                         datetime.fromtimestamp(st.st_mtime).strftime('%d.%m.%y %H:%M'),
                         f"{size / 1024:.1f} GB" if size >= 1024 else f"{size:.0f} MB"),
                     'label2': '', 'label3': '', 'icon': '', 'data': {'file': e.path}})
    return rows


class PictureDialog(QDialog):
    """Plain picture viewer: Left/Right = previous/next picture of the folder, Esc closes"""

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pictures")
        self.resize(900, 650)
        self.setStyleSheet("background: black; color: white;")
        folder = os.path.dirname(path)
        self._files = [os.path.join(folder, n) for n in sorted(os.listdir(folder), key=str.lower)
                       if n.lower().endswith(IMAGE_EXTENSIONS)] if os.path.isdir(folder) else [path]
        self._index = self._files.index(path) if path in self._files else 0
        self._label = QLabel(self)
        self._label.setAlignment(Qt.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)
        self._show()

    def _show(self):
        pix = QPixmap(self._files[self._index])
        self._label.setPixmap(pix.scaled(self._label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.setWindowTitle(f"{os.path.basename(self._files[self._index])}  ({self._index + 1}/{len(self._files)})")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._show()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Left, Qt.Key_Up, Qt.Key_PageUp):
            self._index = (self._index - 1) % len(self._files)
            self._show()
        elif event.key() in (Qt.Key_Right, Qt.Key_Down, Qt.Key_PageDown, Qt.Key_Space):
            self._index = (self._index + 1) % len(self._files)
            self._show()
        else:
            super().keyPressEvent(event)


class ChannelPickerDialog(QDialog):
    """Plain channel chooser, built fresh every time it is opened: type to
    filter, Up/Down to move, Enter to tune. (The old persistent channel dialog
    segfaulted inside show() on some Linux Qt builds.)"""

    def __init__(self, channels, current_uuid, on_pick, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Channels")
        self.resize(420, 640)
        self._channels = channels
        self._on_pick = on_pick
        layout = QVBoxLayout(self)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Search...")
        layout.addWidget(self.filter)
        self.list = QListWidget()
        layout.addWidget(self.list)
        self._current_uuid = current_uuid
        self._fill('')
        self.filter.textChanged.connect(self._fill)
        self.filter.returnPressed.connect(lambda: self._pick(self.list.currentItem()))
        self.list.itemActivated.connect(self._pick)
        self.filter.setFocus()

    def _fill(self, text):
        needle = text.strip().lower()
        self.list.clear()
        select_row = 0
        for channel in self._channels:
            label = f"{channel.get('number') or ''}  {channel.get('name', '')}".strip()
            if needle and needle not in label.lower():
                continue
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, channel)
            self.list.addItem(item)
            if not needle and channel.get('uuid') == self._current_uuid:
                select_row = self.list.count() - 1
        if self.list.count():
            self.list.setCurrentRow(select_row)

    def _pick(self, item):
        if item is None:
            return
        channel = item.data(Qt.UserRole)
        self.accept()
        self._on_pick(channel)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown):
            self.list.keyPressEvent(event)  # arrows work from inside the search box
        else:
            super().keyPressEvent(event)


class PathPickerDialog(QDialog):
    """Simple folder / file chooser. Qt's own file dialog builds icons and watches every directory it shows,
    which crashed the viewer while scrolling through big (NTFS) drives - this one only lists names."""
    MAX_ENTRIES = 5000

    def __init__(self, parent, title, start, mode, filters='', suggested=''):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(640, 520)
        self.mode = mode                                   # 'dir' | 'open' | 'save'
        self.selected = ''
        self._filters = []
        for part in [f for f in (filters or '').split(';;') if f.strip()]:
            name = part.split('(')[0].strip() or part
            patterns = part[part.find('(') + 1:part.rfind(')')].split() if '(' in part else ['*']
            self._filters.append((part, patterns or ['*']))
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.places = QComboBox()
        self.places.addItem("Places...")
        for label, path in self._places():
            self.places.addItem(label, path)
        self.places.activated.connect(lambda i: self.places.itemData(i) and self._go(self.places.itemData(i)))
        up = QPushButton("Up")
        up.setAutoDefault(False)
        up.clicked.connect(lambda: self._go(os.path.dirname(self.folder.rstrip('/\\')) or self.folder))
        self.path_edit = QLineEdit()
        self.path_edit.returnPressed.connect(lambda: self._go(self.path_edit.text()))
        top.addWidget(self.places)
        top.addWidget(up)
        top.addWidget(self.path_edit, 1)
        layout.addLayout(top)
        self.listing = QListWidget()
        self.listing.itemDoubleClicked.connect(self._activated)
        self.listing.itemSelectionChanged.connect(self._selection_changed)
        layout.addWidget(self.listing, 1)
        self.name_edit = QLineEdit(os.path.basename(suggested) if mode == 'save' else '')
        if mode == 'save':
            layout.addWidget(self.name_edit)
        self.filter_box = QComboBox()
        for text, _patterns in self._filters:
            self.filter_box.addItem(text)
        self.filter_box.currentIndexChanged.connect(lambda _i: self._fill())
        if mode != 'dir' and self._filters:
            layout.addWidget(self.filter_box)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        ok = buttons.addButton("Select this folder" if mode == 'dir' else ("Save" if mode == 'save' else "Open"),
                               QDialogButtonBox.AcceptRole)
        ok.setDefault(True)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.folder = ''
        first = start if os.path.isdir(start or '') else os.path.dirname(start or '')
        self._go(first if first and os.path.isdir(first) else str(Path.home()))

    @staticmethod
    def _places():
        places = [("Home", str(Path.home()))]
        if os.name == 'nt':
            places += [(f"{c}:\\", f"{c}:\\") for c in 'CDEFGHIJKLMNOPQRSTUVWXYZ' if os.path.isdir(f"{c}:\\")]
        else:
            places.append(("/ (root)", '/'))
            for base in ('/mnt', '/media', f"/run/media/{os.environ.get('USER', '')}"):
                if os.path.isdir(base):
                    places.append((base, base))
                    try:
                        for name in sorted(os.listdir(base))[:40]:
                            if os.path.isdir(os.path.join(base, name)):
                                places.append((f"   {base}/{name}", os.path.join(base, name)))
                    except OSError:
                        pass
        return places

    def _go(self, path):
        path = resolve_media_path(path) if path else ''
        if path and os.path.isdir(path):
            self.folder = os.path.abspath(path)
            self.path_edit.setText(self.folder)
            self._fill()

    def _patterns(self):
        if self.mode == 'dir' or not self._filters:
            return ['*']
        return self._filters[max(0, self.filter_box.currentIndex())][1]

    def _fill(self):
        import fnmatch
        self.listing.clear()
        dirs, files = [], []
        try:
            with os.scandir(self.folder) as entries:
                for count, entry in enumerate(entries):
                    if count >= self.MAX_ENTRIES:
                        break
                    try:
                        (dirs if entry.is_dir() else files).append(entry.name)
                    except OSError:
                        continue
        except OSError as exc:
            self.listing.addItem(f"(can't read this folder: {exc})")
            return
        for name in sorted(dirs, key=str.casefold):
            item = QListWidgetItem(name + '/')
            item.setData(Qt.UserRole, os.path.join(self.folder, name))
            item.setData(Qt.UserRole + 1, True)
            self.listing.addItem(item)
        if self.mode != 'dir':
            patterns = [p.lower() for p in self._patterns()]
            for name in sorted(files, key=str.casefold):
                if any(fnmatch.fnmatch(name.lower(), pat) for pat in patterns):
                    item = QListWidgetItem(name)
                    item.setData(Qt.UserRole, os.path.join(self.folder, name))
                    item.setData(Qt.UserRole + 1, False)
                    self.listing.addItem(item)

    def _selection_changed(self):
        item = self.listing.currentItem()
        if item is not None and item.data(Qt.UserRole + 1) is False and self.mode == 'save':
            self.name_edit.setText(os.path.basename(item.data(Qt.UserRole)))

    def _activated(self, item):
        path = item.data(Qt.UserRole)
        if not path:
            return
        if item.data(Qt.UserRole + 1):
            self._go(path)
        elif self.mode != 'dir':
            self.selected = path
            self.accept()

    def _accept(self):
        item = self.listing.currentItem()
        if self.mode == 'dir':
            path = item.data(Qt.UserRole) if (item is not None and item.data(Qt.UserRole + 1)) else self.folder
            self.selected = path
        elif self.mode == 'save':
            name = self.name_edit.text().strip()
            if not name:
                return
            self.selected = os.path.join(self.folder, name)
        else:
            if item is None or item.data(Qt.UserRole + 1) is not False:
                return
            self.selected = item.data(Qt.UserRole)
        self.accept()


def pick_path(parent, title, start, mode, filters='', suggested=''):
    """Folder ('dir'), file to open ('open') or file name to save ('save'); '' when cancelled"""
    dialog = PathPickerDialog(parent, title, start, mode, filters, suggested)
    return dialog.selected if dialog.exec_() == QDialog.Accepted else ''


class KeyCaptureDialog(QDialog):
    """'Press the key for <command>': takes whatever key (or Ctrl/Alt/Shift combination) is pressed next -
    also Space, Enter, Tab, Esc and the arrow keys, which a normal edit field would swallow."""
    MODIFIER_KEYS = (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr, Qt.Key_unknown, 0)

    def __init__(self, command, current, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Learn key")
        self.sequence = None                 # QKeySequence; empty = cleared; None = cancelled
        layout = QVBoxLayout(self)
        label = QLabel(f"<b>{command}</b><br><br>Now press the key (or combination) for this command.<br>"
                       f"Currently: {current or '-'}")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        row = QHBoxLayout()
        for text, handler in (("Clear this key", self._clear), ("Cancel", self.reject)):
            button = QPushButton(text)
            button.setFocusPolicy(Qt.NoFocus)          # so that keys (Enter, Space) are not used to press it
            button.clicked.connect(handler)
            row.addWidget(button)
        layout.addLayout(row)
        self.setFocus()

    def _clear(self):
        self.sequence = QKeySequence()
        self.accept()

    def focusNextPrevChild(self, _next):          # Tab / Shift+Tab are keys like the others
        return False

    def event(self, event):
        if event.type() == event.ShortcutOverride:
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key in self.MODIFIER_KEYS:
            return
        modifiers = int(event.modifiers()) & int(Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
        self.sequence = QKeySequence(modifiers | key)
        self.accept()


class KeyMapDialog(QDialog):
    """Key bindings: double-click a key field (or select a row and use the buttons), press the key (what a
    remote / Flirc sends is just keys), save. Profiles are .remote files: open another one, save under a new name."""

    def __init__(self, keymap, defaults, parent=None, remote_path=''):
        super().__init__(parent)
        self.setWindowTitle("Keyboard / Remote Keys")
        self.resize(640, 660)
        self._defaults = defaults
        self._commands = list(defaults.keys())
        self.remote_path = remote_path
        self.keys = {c: ['', ''] for c in self._commands}
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Double-click the key (or the alternative key) of a command and press the new key.\n"
                                "A key already used by another command is taken over from it."))
        self.file_label = QLabel()
        layout.addWidget(self.file_label)
        self._show_file()
        self.table = QTableWidget(len(self._commands), 3)
        self.table.setHorizontalHeaderLabels(['Command', 'Key', 'Alternative key'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectItems)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        for row, command in enumerate(self._commands):
            for col in range(3):
                item = QTableWidgetItem(command if col == 0 else '')
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                self.table.setItem(row, col, item)
        self.table.cellDoubleClicked.connect(lambda r, c: self.learn(r, c))
        layout.addWidget(self.table)
        self._fill(keymap)

        learn_row = QHBoxLayout()
        for text, handler in (("Learn key...", lambda: self._learn_selected(1)),
                              ("Learn alternative...", lambda: self._learn_selected(2)),
                              ("Clear", self._clear_selected)):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(handler)
            learn_row.addWidget(button)
        learn_row.addStretch()
        layout.addLayout(learn_row)
        buttons = QHBoxLayout()
        open_btn = QPushButton("Open .remote file...")
        open_btn.clicked.connect(self.open_remote)
        open_btn.setAutoDefault(False)
        save_as_btn = QPushButton("Save as...")
        save_as_btn.clicked.connect(self.save_remote_as)
        save_as_btn.setAutoDefault(False)
        reset_btn = QPushButton("Defaults")
        reset_btn.clicked.connect(lambda: self._fill(self._defaults))
        reset_btn.setAutoDefault(False)
        buttons.addWidget(open_btn)
        buttons.addWidget(save_as_btn)
        buttons.addWidget(reset_btn)
        buttons.addStretch()
        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        buttons.addWidget(box)
        layout.addLayout(buttons)

    def _show_file(self):
        self.file_label.setText("Profile: <b>%s</b>" % (os.path.basename(self.remote_path) or '-'))

    def _refresh(self):
        for row, command in enumerate(self._commands):
            for col in (1, 2):
                self.table.item(row, col).setText(self.keys[command][col - 1])

    def _learn_selected(self, col):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Learn key", "Select a command first.")
            return
        self.learn(row, col)

    def _clear_selected(self):
        row, col = self.table.currentRow(), self.table.currentColumn()
        if row >= 0 and col in (1, 2):
            self.keys[self._commands[row]][col - 1] = ''
            self._refresh()

    def learn(self, row, col):
        """Ask for a key for field (row, col); col 0 (the command name) counts as the main key"""
        col = col if col in (1, 2) else 1
        command = self._commands[row]
        dialog = KeyCaptureDialog(command + ("  (alternative key)" if col == 2 else ""),
                                  self.keys[command][col - 1], self)
        if dialog.exec_() != QDialog.Accepted or dialog.sequence is None:
            return
        self.assign(row, col, dialog.sequence.toString(QKeySequence.PortableText))

    def assign(self, row, col, text):
        command = self._commands[row]
        if text:
            for other in self._commands:                  # one key, one command
                for i in (0, 1):
                    if self.keys[other][i] == text and not (other == command and i == col - 1):
                        self.keys[other][i] = ''
        self.keys[command][col - 1] = text
        self._refresh()

    def _fill(self, keymap):
        for command in self._commands:
            found = [k.strip() for k in str(keymap.get(command, '')).split(',') if k.strip()]
            parsed = [QKeySequence(k).toString(QKeySequence.PortableText) for k in found]
            self.keys[command] = ([k for k in parsed if k] + ['', ''])[:2]
        self._refresh()

    def open_remote(self):
        start = os.path.dirname(self.remote_path) if self.remote_path else str(Path.home())
        path = pick_path(self, "Open remote profile", start, 'open',
                         "Remote profiles (*.remote *.xml);;All Files (*)")
        if not path:
            return
        try:
            profile = parse_remote_file(path)
        except Exception as e:
            QMessageBox.warning(self, "Open failed", f"Couldn't read that file:\n{e}")
            return
        self._fill(keymap_from_profile(profile, self._defaults))
        self.remote_path = path
        self._show_file()
        known = sum(1 for c in profile if c in self._commands)
        QMessageBox.information(self, "Profile loaded",
                                f"{known} of the commands in this program are in the file; the others "
                                "(e.g. teletext or playlist commands) are kept in the file but not used.")

    def save_remote_as(self):
        start = self.remote_path or os.path.join(str(Path.home()), 'default.remote')
        path = pick_path(self, "Save remote profile as", os.path.dirname(start), 'save',
                         "Remote profiles (*.remote)", suggested=os.path.basename(start))
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += '.remote'
        try:
            write_remote_file(path, self.result_keymap(), template=self.remote_path)
        except Exception as e:
            QMessageBox.warning(self, "Save failed", f"Couldn't write that file:\n{e}")
            return
        self.remote_path = path
        self._show_file()

    def result_keymap(self):
        return {command: ', '.join(k for k in self.keys[command] if k) for command in self._commands}


def find_ffmpeg():
    """ffmpeg next to the program (Windows build) or from the PATH; '' if there is none"""
    if getattr(sys, 'frozen', False):
        bundled = os.path.join(os.path.dirname(sys.executable), 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg')
        if os.path.isfile(bundled):
            return bundled
    return shutil.which('ffmpeg') or ''


def format_time(ms):
    seconds = max(0, int(ms or 0)) // 1000
    return '%d:%02d:%02d' % (seconds // 3600, seconds // 60 % 60, seconds % 60)


class SeekBar(QWidget):
    """Thin position line over the lower edge of the video while a file plays: click or drag to jump.
    A window of its own, because nothing can be painted into (or layered inside) VLC's video window."""
    seekRequested = pyqtSignal(float)          # 0.0 ... 1.0
    MARGIN = 78                                # room for the times left and right of the line

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.position, self.length, self.time = 0.0, 0, 0
        self.drag = None                       # position under the pressed mouse button
        self.hover = None

    def place(self, area):
        height = 54
        self.setGeometry(QRect(area.left(), area.bottom() + 1 - height, area.width(), height))

    def set_state(self, position, length, time_ms):
        self.position, self.length, self.time = max(0.0, min(1.0, position)), length, time_ms
        self.update()

    def _at(self, x):
        return max(0.0, min(1.0, (x - self.MARGIN) / max(1.0, self.width() - 2.0 * self.MARGIN)))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag = self._at(event.x())
            self.update()

    def mouseMoveEvent(self, event):
        self.hover = self._at(event.x())
        if self.drag is not None:
            self.drag = self.hover
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.drag is not None:
            self.position, self.drag = self._at(event.x()), None
            self.update()
            self.seekRequested.emit(self.position)

    def leaveEvent(self, event):
        self.hover = None
        self.update()

    def hideEvent(self, event):
        self.drag = self.hover = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        painter.fillRect(self.rect(), QColor(0, 0, 0, 130))
        position = self.drag if self.drag is not None else self.position
        left, right, y = self.MARGIN, w - self.MARGIN, h - 18
        x = left + (right - left) * position
        painter.setPen(QPen(QColor(255, 255, 255, 110), 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(left, y, right, y)
        painter.setPen(QPen(QColor('#3d8ef8'), 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPoint(left, y), QPoint(int(x), y))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255))
        painter.drawEllipse(QRectF(x - 7, y - 7, 14, 14))
        font = QFont(self.font())
        font.setPixelSize(13)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        if self.length > 0 or self.drag is None:
            painter.drawText(QRect(0, y - 10, left - 12, 20), Qt.AlignRight | Qt.AlignVCenter,
                             format_time(self.time if self.drag is None else position * self.length))
        if self.length > 0:
            painter.drawText(QRect(right + 12, y - 10, self.MARGIN - 12, 20), Qt.AlignLeft | Qt.AlignVCenter,
                             format_time(self.length))
            if self.hover is not None:         # the time a click would jump to
                hx = int(left + (right - left) * self.hover)
                painter.drawText(QRect(hx - 50, 2, 100, 18), Qt.AlignCenter, format_time(self.hover * self.length))
        painter.end()


def mosaic_channels(channels, current, services, subscriptions=()):
    """[(channel, service uuid)] of every TV channel on the transponder (mux) the current channel is received
    from - only those can be shown without occupying another tuner."""
    def mux_of(service):
        return service.get('multiplex_uuid') or (service.get('network'), service.get('multiplex'))
    by_uuid = {s.get('uuid'): s for s in services}
    candidates = [by_uuid[u] for u in current.get('services') or [] if u in by_uuid]
    if not candidates:
        return []
    chosen = candidates[0]
    if len(candidates) > 1:                    # on several transponders: the one the server is using right now
        running = [str(s.get('service', '')) for s in subscriptions if s.get('channel') == current.get('name')]
        chosen = next((c for c in candidates if c.get('multiplex') and any(c['multiplex'] in r for r in running)), chosen)
    found = []
    for channel in channels:
        for uuid in channel.get('services') or []:
            service = by_uuid.get(uuid)
            if service and mux_of(service) == mux_of(chosen) and service.get('enabled', True) \
                    and service.get('dvb_servicetype') not in (2, 10):        # 2 / 10 = radio
                found.append((channel, uuid))
                break
    return found


class MosaicScreen:
    """Mosaic preview: the channels of the current transponder as small pictures, refreshed in turn.
    Behaves like the other OSD windows (arrow keys, OK, Back). Every picture is one frame taken by ffmpeg."""
    key = window_key = 'mosaic'
    MAX_TILES = 36
    PARALLEL = 3             # pictures fetched at the same time
    REFRESH_SECONDS = 4      # pause before the same channel is fetched again
    RETRY_SECONDS = 30       # ... after it failed
    TIMEOUT_SECONDS = 15

    def __init__(self, entries, current_uuid, base_url, auth, ffmpeg, title_of, on_ok, on_update, active):
        self.lists, self.focus, self.values = {}, None, {}
        self.base_url, self.auth, self.ffmpeg = base_url, auth, ffmpeg
        self.title_of, self.on_ok, self.on_update, self.active = title_of, on_ok, on_update, active
        self.current_uuid = current_uuid
        self.tiles = [{'channel': c, 'service': s, 'image': None, 'logo': None, 'proc': None, 'due': 0.0, 'started': 0.0,
                       'failed': False, 'by_channel': False} for c, s in entries[:self.MAX_TILES]]
        for tile in self.tiles:
            logo = tile['channel'].get('logo')
            pix = QPixmap(logo) if logo else None
            tile['logo'] = pix if pix is not None and not pix.isNull() else None
        self.index = next((i for i, t in enumerate(self.tiles) if t['channel'].get('uuid') == current_uuid), 0)
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(300)
        self.tick()

    @property
    def columns(self):
        return 4 if len(self.tiles) <= 16 else (5 if len(self.tiles) <= 25 else 6)

    # -- pictures --
    def tick(self):
        from PyQt5.QtCore import QProcess
        now = time.monotonic()
        running = [t for t in self.tiles if t['proc'] is not None]
        for tile in running:
            if now - tile['started'] > self.TIMEOUT_SECONDS:
                tile['proc'].kill()
        if not self.active():                      # other program in front: leave the server alone
            return
        waiting = sorted((t for t in self.tiles if t['proc'] is None and t['due'] <= now), key=lambda t: t['due'])
        for tile in waiting[:max(0, self.PARALLEL - len(running))]:
            proc = QProcess()
            tile['proc'], tile['started'] = proc, now
            if getattr(sys, 'frozen', False) and sys.platform.startswith('linux'):
                from PyQt5.QtCore import QProcessEnvironment      # the system's ffmpeg must not get our libraries
                env = QProcessEnvironment.systemEnvironment()
                original = os.environ.get('LD_LIBRARY_PATH_ORIG')
                env.insert('LD_LIBRARY_PATH', original) if original else env.remove('LD_LIBRARY_PATH')
                proc.setProcessEnvironment(env)
            proc.finished.connect(lambda *_a, t=tile: self._finished(t))
            proc.errorOccurred.connect(lambda error, t=tile: error == QProcess.FailedToStart and self._finished(t))
            proc.start(self.ffmpeg, self._arguments(tile))

    def _arguments(self, tile):
        # the service itself is surely on this transponder; users without 'advanced streaming' may only ask for the
        # channel. Low weight: a preview never takes a tuner away from a recording or a viewer.
        what = f"channel/{tile['channel'].get('uuid')}" if tile['by_channel'] else f"service/{tile['service']}"
        args = ['-hide_banner', '-loglevel', 'error', '-nostdin']
        if self.auth:
            import base64
            token = base64.b64encode(f'{self.auth[0]}:{self.auth[1]}'.encode('utf-8')).decode('ascii')
            args += ['-headers', f'Authorization: Basic {token}\r\n']
        return args + ['-probesize', '3M', '-analyzeduration', '3M',
                       '-i', f'{self.base_url}/stream/{what}?profile=pass&weight=20',
                       '-map', '0:v:0', '-an', '-sn', '-frames:v', '1', '-vf', 'yadif,scale=480:270',
                       '-c:v', 'mjpeg', '-q:v', '4', '-pix_fmt', 'yuvj420p', '-f', 'image2pipe', 'pipe:1']

    def _finished(self, tile):
        proc = tile['proc']
        if proc is None:
            return
        tile['proc'] = None
        pix = QPixmap()
        ok = pix.loadFromData(bytes(proc.readAllStandardOutput()))
        now = time.monotonic()
        if ok:
            tile['image'], tile['failed'], tile['due'] = pix, False, now + self.REFRESH_SECONDS
        elif not tile['by_channel'] and tile['image'] is None:
            tile['by_channel'], tile['due'] = True, now          # second way at once
        else:
            tile['failed'], tile['due'] = True, now + self.RETRY_SECONDS
        proc.deleteLater()
        self.on_update()

    def close(self):
        self.timer.stop()
        for tile in self.tiles:
            proc, tile['proc'] = tile['proc'], None
            if proc is not None:
                proc.kill()
                proc.waitForFinished(500)
                proc.deleteLater()

    # -- keys / mouse --
    def handle(self, action):
        step = {'left': -1, 'right': 1, 'up': -self.columns, 'down': self.columns}.get(action)
        if step is not None:
            target = self.index + step
            if abs(step) == 1:
                self.index = target % len(self.tiles)
            elif 0 <= target < len(self.tiles):
                self.index = target
            elif step > 0 and self.index // self.columns < (len(self.tiles) - 1) // self.columns:
                self.index = len(self.tiles) - 1              # down into a shorter last row
            return True
        if action == 'ok':
            self.on_ok(self.tiles[self.index]['channel'])
            return True
        return False

    def _tile_size(self, width, height):
        rows = (len(self.tiles) + self.columns - 1) // self.columns
        return width / self.columns, min(width / self.columns * 9 / 16, height / rows)

    def tile_at(self, x, y, width, height):
        w, h = self._tile_size(width, height)
        column, row = int(x // w), int(y // h)
        index = row * self.columns + column
        return index if 0 <= column < self.columns and 0 <= index < len(self.tiles) else None

    def paint(self, painter, width, height):
        w, h = self._tile_size(width, height)
        font = QFont()
        font.setPixelSize(max(11, int(h * 0.105)))
        for i, tile in enumerate(self.tiles):
            rect = QRectF(i % self.columns * w, i // self.columns * h, w, h)
            painter.fillRect(rect, QColor(18, 20, 24))
            if tile['image'] is not None:
                painter.drawPixmap(rect, tile['image'], QRectF(tile['image'].rect()))
            else:
                if tile['logo'] is not None:
                    logo = tile['logo'].scaled(int(w * 0.45), int(h * 0.4), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    painter.drawPixmap(int(rect.center().x() - logo.width() / 2),
                                       int(rect.center().y() - logo.height() / 2), logo)
                if tile['failed']:
                    self._text(painter, font, rect.adjusted(0, h * 0.62, 0, -h * 0.2), Qt.AlignCenter, '\u2715')
            painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(rect)
            channel = tile['channel']
            self._text(painter, font, rect.adjusted(6, 3, -6, 0), Qt.AlignHCenter | Qt.AlignTop,
                       f"{channel.get('number') or ''} {channel.get('name', '')}".strip())
            self._text(painter, font, rect.adjusted(6, 0, -6, -4), Qt.AlignHCenter | Qt.AlignBottom, self.title_of(channel))
        column, row = self.index % self.columns, self.index // self.columns
        painter.setPen(QPen(QColor('#3d8ef8'), 4))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(column * w + 2, row * h + 2, w - 4, h - 4))

    @staticmethod
    def _text(painter, font, rect, flags, text):
        """One line, white with a dark edge: readable on any picture"""
        if not text:
            return
        painter.setFont(font)
        text = QFontMetrics(font).elidedText(text, Qt.ElideRight, int(rect.width()))
        painter.setPen(QColor(0, 0, 0))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            painter.drawText(rect.translated(dx, dy), flags, text)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(rect, flags, text)


def create_server_recording(base, auth, start, stop, channel_uuid, title, description='', event_id=None, log=None,
                            start_extra=0, stop_extra=0):
    """Schedule a recording on the Tvheadend server. For a programme with an event id the
    server's own "record this event" call is tried first, otherwise (or if it is refused)
    a timer with the given times is created. Returns (ok, message)."""
    def note(text):
        print("Debug: " + text)
        if log:
            log(text)
    attempts = []
    if event_id and not (start_extra or stop_extra):      # paddings need a timer of our own
        attempts.append(('create_by_event', {'event_id': event_id, 'config_uuid': ''}))
    conf = {'enabled': True, 'start': int(start), 'stop': int(stop), 'channel': channel_uuid,
            'title': {'eng': title or 'Recording'}, 'description': {'eng': description or ''},
            'comment': 'Scheduled via TVHviewer'}
    if start_extra or stop_extra:                          # minutes before / after
        conf.update(start_extra=int(start_extra), stop_extra=int(stop_extra))
    attempts.append(('create', {'conf': json.dumps(conf)}))
    last = ''
    for endpoint, data in attempts:
        try:
            resp = requests.post(f'{base}/api/dvr/entry/{endpoint}', data=data, auth=auth, timeout=10)
        except Exception as e:
            note(f"dvr/entry/{endpoint}: {e}")
            last = str(e)
            continue
        note(f"dvr/entry/{endpoint} -> HTTP {resp.status_code} {resp.text[:300]!r}")
        if resp.status_code == 200:
            return True, ''
        last = f"HTTP {resp.status_code} ({endpoint}) {resp.text.strip()[:60]}"
    return False, last


class TimerDialog(QDialog):
    """New timer for one programme: channel, date, start, end. OK = record."""

    def __init__(self, channel_name, title, start, stop, parent=None, german=True):
        super().__init__(parent)
        t = (lambda de, en: de if german else en)
        self.setWindowTitle(t("Neuer Timer", "New timer"))
        self.setModal(True)
        layout = QVBoxLayout(self)
        head = QLabel("<b>%s</b>" % (title or ''))
        head.setWordWrap(True)
        layout.addWidget(head)
        form = QFormLayout()
        form.addRow(t("Sender", "Channel"), QLabel(channel_name))
        form.addRow(t("Aktion", "Action"), QLabel(t("Aufnahme", "Record")))
        begin = QDateTime.fromSecsSinceEpoch(int(start))
        end = QDateTime.fromSecsSinceEpoch(int(stop))
        self.date = QDateEdit(begin.date())
        self.date.setDisplayFormat('dd.MM.yyyy')
        self.date.setCalendarPopup(True)
        self.start_edit = QTimeEdit(begin.time())
        self.start_edit.setDisplayFormat('HH:mm')
        self.end_edit = QTimeEdit(end.time())
        self.end_edit.setDisplayFormat('HH:mm')
        form.addRow(t("Datum", "Date"), self.date)
        form.addRow(t("Start", "Start"), self.start_edit)
        form.addRow(t("Ende", "End"), self.end_edit)
        layout.addLayout(form)
        self.hint = QLabel()
        layout.addWidget(self.hint)
        for edit in (self.date, self.start_edit, self.end_edit):
            (edit.dateChanged if edit is self.date else edit.timeChanged).connect(self._update_hint)
        self._t = t
        self._update_hint()
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

    def times(self):
        """(start, stop) as unix times; an end before the start means the next day"""
        begin = QDateTime(self.date.date(), self.start_edit.time())
        end = QDateTime(self.date.date(), self.end_edit.time())
        if end <= begin:
            end = end.addDays(1)
        return begin.toSecsSinceEpoch(), end.toSecsSinceEpoch()

    def _update_hint(self):
        start, stop = self.times()
        now = time.time()
        if stop <= now:
            text = self._t("Liegt in der Vergangenheit.", "This is in the past.")
        elif start <= now:
            text = self._t("Läuft jetzt: wird lokal aufgenommen.", "Running now: recorded locally.")
        else:
            text = self._t("Wird auf dem Tvheadend-Server geplant.", "Scheduled on the Tvheadend server.")
        self.hint.setText(text)


class TVHeadendClient(QMainWindow):
    serverListReady = pyqtSignal(str, list, str)     # window key, rows, error text
    osdMessage = pyqtSignal(str)                     # notice for the OSD, from worker threads
    mosaicReady = pyqtSignal(int, list, list, str)   # request number, services, subscriptions, error text
    logosReady = pyqtSignal()                        # channel logos were downloaded (worker thread)

    def __init__(self):
        super().__init__()
        self.setup_paths()
        
        # Get OS-specific config path using sys.platform
        if sys.platform == 'darwin':  # macOS
            self.config_dir = os.path.join(os.path.expanduser('~/Library/Application Support'), 'TVHplayer')
        elif sys.platform == 'win32':  # Windows
            self.config_dir = os.path.join(os.getenv('APPDATA'), 'TVHplayer')
        else:  # Linux/Unix
            CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
            self.config_dir = os.path.join(CONFIG_HOME, "tvhplayer")
        
        # Ensure config directory exists
        os.makedirs(self.config_dir, exist_ok=True)
        
        # Set config file path
        self.config_file = os.path.join(self.config_dir, 'tvhplayer.conf')
        print(f"Debug: Config file location: {self.config_file}")
        self.config = self.load_config()
        print(f"Debug: Current config: {json.dumps(self.config, indent=2)}")
        print("Debug: Initializing TVHeadendClient")
        
        # Initialize fullscreen state        
        # Rest of initialization code...


        # Set window title and geometry from config
        self.setWindowTitle("TVHviewer")
        geometry = self.config.get('window_geometry', {'x': 100, 'y': 100, 'width': 1200, 'height': 700})
        # setGeometry() takes the client area (below the title bar); keep the window on a screen, because
        # earlier versions saved the frame position and so moved up by a title bar height on every start
        rect = QRect(geometry['x'], geometry['y'], geometry['width'], geometry['height'])
        screen = QApplication.screenAt(rect.center()) or QApplication.primaryScreen()
        avail = screen.availableGeometry()
        rect.setWidth(min(rect.width(), avail.width()))
        rect.setHeight(min(rect.height(), avail.height()))
        rect.moveLeft(max(avail.left(), min(rect.left(), avail.right() - rect.width())))
        rect.moveTop(max(avail.top() + 40, min(rect.top(), avail.bottom() - rect.height())))
        self.setGeometry(rect)
        
        # Initialize servers from config
        self.servers = self.config.get('servers', [])
        print(f"Debug: Loaded {len(self.servers)} servers")
        
        # Initialize channels list
        self.channels = []
        
        self.is_fullscreen = False

        # Reference to the (single) open all-channel EPG grid dialog, if any
        self._epg_grid_dialog = None

        # Tracks whichever channel is currently playing (or was last
        # played), regardless of what's selected in the (now hidden)
        # channel table - recording buttons fall back to this.
        self.current_channel_data = None

        # EPG cache: fetched once in the background and reused across
        # EPG-guide openings, so re-opening it is instant instead of
        # re-fetching (and re-waiting) every single time.
        self.epg_cache = {'channels': [], 'events_by_channel': {}}
        self.epg_fetcher = None
        self.epg_thread = None

        # OSD (on-screen display) rendered from user-supplied skins that live
        # in <config dir>/OSDskins - none are shipped with TVHviewer
        self.install_crash_log()
        self.osd_skins_dir = os.path.join(self.config_dir, 'OSDskins')
        os.makedirs(self.osd_skins_dir, exist_ok=True)
        self.osd_skin = None
        self.osd_overlay = None
        self._osd_ready = False  # stays False briefly at startup so the initial volume sync doesn't pop an OSD
        self.osd_dialog = None  # the skinned timer dialog while it is open
        self._shortcuts = []
        self._shortcut_cmds = []
        self.osd_screen = None
        self._muted = False
        self._digit_buffer = ''
        self._digit_timer = QTimer(self)
        self._digit_timer.setSingleShot(True)
        self._digit_timer.timeout.connect(self._tune_number)
        self._osd_idle = QTimer(self)
        self._osd_idle.setSingleShot(True)
        self._osd_idle.timeout.connect(self.close_osd_window)
        self._osd_mode = None

        # playing a file: position line over the video, remembered positions
        self._playing_file = False
        self._file_path, self._file_time, self._file_length, self._file_saved_at = '', 0, 0, 0
        self._file_fraction = 0.0
        self._resume_at, self._resume_until, self._seek_to = 0, 0, None
        self._position_cache = None
        self._seek_mouse, self._seek_show_until = QPoint(-1, -1), 0
        self.seek_bar = SeekBar(self)
        self.seek_bar.seekRequested.connect(self._seek_file)
        self._media_timer = QTimer(self)
        self._media_timer.timeout.connect(self._media_tick)

        # Kodi hand-off state (see launch_kodi)
        self.kodi_active = False
        self._kodi_proc = None
        self._kodi_timer = None
        self._kodi_started_at = 0
        self._kodi_watch_by_name = False
        self._kodi_seen_named = False
        self._kodi_child_exit_at = 0
        self._kodi_resume_channel = None
        self._kodi_was_fullscreen = False

        
        # Add recording indicator variables
        self.recording_indicator_timer = None
        self.recording_indicator_visible = False
        self.is_recording = False
        self.recording_animation = None
        self.opacity_effect = None
        
        # Initialize VLC with basic instance first
        print("Debug: Initializing VLC instance")
        try:
            if getattr(sys, 'frozen', False):
                # If running as compiled executable
                base_path = sys._MEIPASS
                plugin_path = os.path.join(base_path, 'vlc', 'plugins')
                
                # Set VLC plugin path via environment variable
                os.environ['VLC_PLUGIN_PATH'] = plugin_path
                
                # On Linux, might also need these
                if sys.platform.startswith('linux'):
                    os.environ['LD_LIBRARY_PATH'] = base_path
                    
                print(f"Debug: VLC plugin path set to: {plugin_path}")
                
            # Initialize VLC with hardware acceleration parameters
            vlc_args = [
                # Enable hardware decoding
                '--avcodec-hw=any',  # Try any hardware acceleration method
                '--file-caching=1000',  # Increase file caching for smoother playback
                '--network-caching=1000',  # Increase network caching for streaming
                '--no-video-title-show',  # Don't show the video title
                '--no-snapshot-preview',  # Don't show snapshot previews
                # Let Qt handle ALL keyboard/mouse input on the embedded
                # video surface. Without these, libvlc's own hotkey layer
                # (which has its own F=fullscreen / double-click=fullscreen
                # bindings) fires *in addition* to our Qt-level toggle,
                # which caused fullscreen to get stuck or double-toggle.
                '--no-keyboard-events',
                '--no-mouse-events',
            ]
            
            self.instance = vlc.Instance(vlc_args)
            if not self.instance:
                raise RuntimeError("VLC Instance creation returned None")
                
            print("Debug: VLC instance created successfully with hardware acceleration")
            
            self.media_player = self.instance.media_player_new()
            if not self.media_player:
                raise RuntimeError("VLC media player creation returned None")
                
            print("Debug: VLC media player created successfully")
            
        except Exception as e:
            print(f"Error initializing VLC: {str(e)}")
            raise RuntimeError(f"Failed to initialize VLC: {str(e)}")
        
        # Apply color theme (dark/light) before building the UI
        self.apply_theme(self.config.get('theme', 'dark'), persist=False)

        # Then setup UI
        self.setup_ui()

        # OSD skin + Media Center style key bindings
        self.load_osd_skin()
        self.setup_osd_shortcuts()
        QTimer.singleShot(2500, lambda: setattr(self, '_osd_ready', True))
        
        # Update to use config for last server
        self.server_combo.setCurrentIndex(self.config.get('last_server', 0))
        
        # Now configure hardware acceleration after UI is set up
        try:
            # Set player window - with proper type conversion
            if sys.platform.startswith('linux'):
                handle = self.video_frame.winId().__int__()
                if handle is not None:
                    self.media_player.set_xwindow(handle)
            elif sys.platform == "win32":
                self.media_player.set_hwnd(self.video_frame.winId().__int__())
            elif sys.platform == "darwin":
                self.media_player.set_nsobject(self.video_frame.winId().__int__())
            
            # Set hardware decoding to automatic
            if hasattr(self.media_player, 'set_hardware_decoding'):
                self.media_player.set_hardware_decoding(True)
            else:
                # Alternative method for older VLC Python bindings
                self.media_player.video_set_key_input(False)
                self.media_player.video_set_mouse_input(False)
            
            # Add a timer to check which hardware acceleration method is being used
            # This will check after playback starts
            self.hw_check_timer = QTimer()
            self.hw_check_timer.setSingleShot(True)
            self.hw_check_timer.timeout.connect(self.check_hardware_acceleration)
            self.hw_check_timer.start(5000)  # Check after 5 seconds of playback
                
            print("Debug: Hardware acceleration configured for VLC")
            
        except Exception as e:
            print(f"Warning: Could not configure hardware acceleration: {str(e)}")
            print("Continuing without hardware acceleration")
    
    def setup_paths(self):
        """Setup application paths for resources"""
        if getattr(sys, 'frozen', False):
            # Running as PyInstaller bundle
            self.app_dir = Path(sys._MEIPASS)
        else:
            # Running in development
            self.app_dir = Path(os.path.dirname(os.path.abspath(__file__)))
            
        # Ensure icons directory exists
        self.icons_dir = self.app_dir / 'icons'
        if not self.icons_dir.exists():
            print(f"Warning: Icons directory not found at {self.icons_dir}")
            # Try looking up one directory (in case we're in src/)
            self.icons_dir = self.app_dir.parent / 'icons'
            if not self.icons_dir.exists():
                # Try system icon directories
                system_icon_dirs = []
                if sys.platform.startswith('linux'):
                    system_icon_dirs = [
                        Path('/usr/share/icons/tvhplayer'),
                        Path('/usr/local/share/icons/tvhplayer'),
                        Path(os.path.expanduser('~/.local/share/icons/tvhplayer'))
                    ]
                elif sys.platform == 'darwin':
                    system_icon_dirs = [
                        Path('/System/Library/Icons'),
                        Path('/Library/Icons'),
                        Path(os.path.expanduser('~/Library/Icons'))
                    ]
                elif sys.platform == 'win32':
                    system_icon_dirs = [
                        Path(os.environ.get('PROGRAMDATA', 'C:/ProgramData')) / 'Icons',
                        Path(os.environ['SYSTEMROOT']) / 'System32' / 'icons'
                    ]
                
                for dir in system_icon_dirs:
                    if dir.exists():
                        self.icons_dir = dir
                        print(f"Using system icons directory: {self.icons_dir}")
                        break
                else:
                    raise RuntimeError(f"Icons directory not found in {self.app_dir}, parent directory, or system locations")
        
        print(f"Debug: Using icons directory: {self.icons_dir}")
        
    def get_icon(self, icon_name):
        """Get icon path and verify it exists"""
        # Use the already-resolved icons directory (handles the packaged/
        # installed-location fallbacks), not just app_dir/icons
        icon_path = Path(self.icons_dir) / icon_name
        if not icon_path.exists():
            print(f"Warning: Icon not found: {icon_path}")
            return None
        return str(icon_path)
    
    def apply_theme(self, theme_name, persist=True):
        """Apply the Dark or Light theme app-wide"""
        theme_name = theme_name if theme_name in ('dark', 'light') else 'dark'
        self.current_theme_name = theme_name
        self.theme = DARK_THEME if theme_name == 'dark' else LIGHT_THEME
        app = QApplication.instance()
        if app:
            app.setStyleSheet(build_stylesheet(self.theme))
        if persist:
            self.config['theme'] = theme_name
            self.save_config()
        # Keep menu checkmarks and toolbar toggle in sync if they already exist
        if hasattr(self, 'dark_theme_action'):
            self.dark_theme_action.setChecked(theme_name == 'dark')
        if hasattr(self, 'light_theme_action'):
            self.light_theme_action.setChecked(theme_name == 'light')
        # Repaint any open EPG grid so colors follow the new theme
        if hasattr(self, '_epg_grid_dialog') and self._epg_grid_dialog is not None:
            try:
                self._epg_grid_dialog.apply_theme(self.theme)
            except RuntimeError:
                pass  # dialog already closed

    def toggle_theme(self):
        """Flip between dark and light theme"""
        new_theme = 'light' if getattr(self, 'current_theme_name', 'dark') == 'dark' else 'dark'
        self.apply_theme(new_theme)

    def setup_ui(self):
        """Setup the UI elements"""

        # Create menu bar
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        channels_menu = menubar.addMenu("Channels")
        favorites_menu = menubar.addMenu("Favorites")
        view_menu = menubar.addMenu("View")
        playback_menu = menubar.addMenu("Playback")
        recording_menu = menubar.addMenu("Recording")
        epg_menu = menubar.addMenu("EPG")
        settings_menu = menubar.addMenu("Settings")
        help_menu = menubar.addMenu("Help")
        self.channels_menu = channels_menu
        self.favorites_menu = favorites_menu
        self.settings_menu = settings_menu

        play_srv_action = QAction("Play Server Recording...", self)
        play_srv_action.triggered.connect(lambda: self.open_osd_window('serverrecs'))
        file_menu.addAction(play_srv_action)
        play_rec_action = QAction("Play Local Recording...", self)
        play_rec_action.triggered.connect(lambda: self.open_media_browser('recordings'))
        file_menu.addAction(play_rec_action)
        play_vid_action = QAction("Play Video...", self)
        play_vid_action.triggered.connect(lambda: self.open_media_browser('videos'))
        file_menu.addAction(play_vid_action)

        for key, label in (('music', "Play Music..."), ('pictures', "Show Pictures...")):
            action = QAction(label, self)
            action.triggered.connect(lambda checked=False, k=key: self.open_media_browser(k))
            file_menu.addAction(action)

        # Add User Guide action to Help menu
        user_guide_action = QAction("User Guide", self)
        user_guide_action.triggered.connect(self.show_user_guide)
        help_menu.addAction(user_guide_action)
        
        # Add About action to Help menu
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        
        
        # Add Fullscreen action to View menu (key handling itself lives in
        # eventFilter below - no separate shortcut here to avoid the F key
        # firing twice and toggling fullscreen on/off in the same press)
        fullscreen_action = QAction("Fullscreen", self)
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)

        view_menu.addSeparator()

        # Theme submenu (color scheme switch)
        theme_menu = view_menu.addMenu("Color Scheme")
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)

        self.dark_theme_action = QAction("Dark", self)
        self.dark_theme_action.setCheckable(True)
        self.dark_theme_action.setChecked(getattr(self, 'current_theme_name', 'dark') == 'dark')
        self.dark_theme_action.triggered.connect(lambda: self.apply_theme('dark'))
        theme_group.addAction(self.dark_theme_action)
        theme_menu.addAction(self.dark_theme_action)

        self.light_theme_action = QAction("Light", self)
        self.light_theme_action.setCheckable(True)
        self.light_theme_action.setChecked(getattr(self, 'current_theme_name', 'dark') == 'light')
        self.light_theme_action.triggered.connect(lambda: self.apply_theme('light'))
        theme_group.addAction(self.light_theme_action)
        theme_menu.addAction(self.light_theme_action)

        view_menu.addSeparator()
        mosaic_action = QAction("Mosaic Preview", self)
        mosaic_action.setToolTip("Small live pictures of the channels on the current transponder")
        mosaic_action.triggered.connect(self.open_mosaic)
        view_menu.addAction(mosaic_action)
        show_channels_action = QAction("All Channels...", self)
        show_channels_action.triggered.connect(self.show_channel_dialog)
        view_menu.addAction(show_channels_action)

        # Playback menu (also mirrored as icon buttons in the toolbar below)
        play_action_menu = QAction("Play", self)
        play_action_menu.triggered.connect(lambda: self.play_btn.trigger())
        playback_menu.addAction(play_action_menu)
        stop_action_menu = QAction("Stop", self)
        stop_action_menu.triggered.connect(self.stop_playback)
        playback_menu.addAction(stop_action_menu)
        playback_menu.addSeparator()
        mute_action_menu = QAction("Toggle Mute", self)
        mute_action_menu.triggered.connect(self.toggle_mute)
        playback_menu.addAction(mute_action_menu)

        # Recording menu (server-side "instant record" is scheduled via
        # the EPG Guide instead - the old start/stop-now buttons never
        # worked reliably against Tvheadend, same as in the original app)
        start_local_rec_action_menu = QAction("Start Local Recording", self)
        start_local_rec_action_menu.triggered.connect(lambda: self.start_local_recording())
        recording_menu.addAction(start_local_rec_action_menu)
        stop_local_rec_action_menu = QAction("Stop Local Recording", self)
        stop_local_rec_action_menu.triggered.connect(self.stop_local_recording)
        recording_menu.addAction(stop_local_rec_action_menu)
        recording_menu.addSeparator()
        dvr_status_action_menu = QAction("Recording Status...", self)
        dvr_status_action_menu.triggered.connect(self.show_dvr_status)
        recording_menu.addAction(dvr_status_action_menu)

        # EPG menu
        epg_guide_action_menu = QAction("Program Guide (All Channels)...", self)
        epg_guide_action_menu.triggered.connect(self.show_epg_grid)
        epg_menu.addAction(epg_guide_action_menu)

        # Settings menu: server management lives here now instead of the
        # old left-hand panel
        manage_servers_action = QAction("Manage Servers...", self)
        manage_servers_action.triggered.connect(self.manage_servers)
        settings_menu.addAction(manage_servers_action)
        self.server_menu = settings_menu.addMenu("Active Server")
        self.server_action_group = QActionGroup(self)
        self.server_action_group.setExclusive(True)

        settings_menu.addSeparator()
        self.auto_resume_action = QAction("Resume last channel on startup", self)
        self.auto_resume_action.setCheckable(True)
        self.auto_resume_action.setChecked(self.config.get('auto_resume_last_channel', False))
        self.auto_resume_action.triggered.connect(self.toggle_auto_resume)
        settings_menu.addAction(self.auto_resume_action)
        self.resume_videos_action = QAction("Resume videos at last position", self)
        self.resume_videos_action.setCheckable(True)
        self.resume_videos_action.setChecked(bool(self.config.get('resume_videos', False)))
        self.resume_videos_action.triggered.connect(self.toggle_resume_videos)
        settings_menu.addAction(self.resume_videos_action)

        kodi_path_action = QAction("Kodi Path...", self)
        kodi_path_action.triggered.connect(self.set_kodi_path)
        settings_menu.addAction(kodi_path_action)

        video_folder_action = QAction("Video Folders...", self)
        video_folder_action.triggered.connect(lambda: self.set_media_folder('videos'))
        settings_menu.addAction(video_folder_action)
        rec_folder_action = QAction("Local Recordings Folders...", self)
        rec_folder_action.triggered.connect(lambda: self.set_media_folder('recordings'))
        settings_menu.addAction(rec_folder_action)

        for key, label in (('pictures', "Pictures Folders..."), ('music', "Music Folders...")):
            action = QAction(label, self)
            action.triggered.connect(lambda checked=False, k=key: self.set_media_folder(k))
            settings_menu.addAction(action)

        keys_action = QAction("Keyboard / Remote Keys...", self)
        keys_action.triggered.connect(self.edit_keymap)
        settings_menu.addAction(keys_action)

        self.osd_menu = settings_menu.addMenu("OSD Skin")
        self.osd_action_group = QActionGroup(self)
        self.osd_action_group.setExclusive(True)
        self.osd_menu.aboutToShow.connect(self.rebuild_osd_menu)
        
        # Create actions
        self.kodi_menu_action = QAction("Launch Kodi", self)
        self.kodi_menu_action.triggered.connect(self.launch_kodi)
        file_menu.addAction(self.kodi_menu_action)
        file_menu.addSeparator()
        exit_action = QAction("Exit", self)
        if sys.platform == "darwin":  # macOS
            exit_action.setShortcut("Cmd+Q")
        else:  # Windows/Linux
            exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # --- Toolbar (icon toolbar below the menu bar) ---
        # This replaces the old left-hand button panels: play/stop,
        # server + local recording, mute/volume and fullscreen all live
        # here now as small icon-only controls.
        toolbar = QToolBar("Main Toolbar")
        toolbar.setObjectName("mainToolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(22, 22))
        toolbar.setToolButtonStyle(Qt.ToolButtonIconOnly)
        self.addToolBar(toolbar)

        self.play_btn = QAction(QIcon(self.get_icon('play.svg')), "Play", self)
        self.play_btn.setToolTip("Play selected channel")
        self.play_btn.triggered.connect(self.play_button_clicked)
        toolbar.addAction(self.play_btn)

        self.stop_btn = QAction(QIcon(self.get_icon('stop.svg')), "Stop", self)
        self.stop_btn.setToolTip("Stop playback")
        self.stop_btn.triggered.connect(self.stop_playback)
        toolbar.addAction(self.stop_btn)

        toolbar.addSeparator()

        self.start_local_record_btn = QAction(QIcon(self.get_icon('reclocal.svg')), "Local Record", self)
        self.start_local_record_btn.setToolTip("Start local recording")
        self.start_local_record_btn.triggered.connect(lambda: self.start_local_recording())
        toolbar.addAction(self.start_local_record_btn)

        self.stop_local_record_btn = QAction(QIcon(self.get_icon('stopreclocal.svg')), "Stop Local Record", self)
        self.stop_local_record_btn.setToolTip("Stop local recording")
        self.stop_local_record_btn.triggered.connect(self.stop_local_recording)
        toolbar.addAction(self.stop_local_record_btn)

        toolbar.addSeparator()

        self.tb_epg_action = QAction(QIcon(self.get_icon('epg.svg')), "Guide", self)
        self.tb_epg_action.setToolTip("Program Guide (all channels)")
        self.tb_epg_action.triggered.connect(self.show_epg_grid)
        toolbar.addAction(self.tb_epg_action)

        toolbar.addSeparator()

        self.mute_btn = QAction(QIcon(self.get_icon('unmute.svg')), "Mute", self)
        self.mute_btn.setToolTip("Mute")
        self.mute_btn.setCheckable(True)
        self.mute_btn.triggered.connect(self.toggle_mute)
        toolbar.addAction(self.mute_btn)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setFixedWidth(110)
        self.volume_slider.setToolTip("Volume")
        self.volume_slider.setFocusPolicy(Qt.NoFocus)  # otherwise Up/Down change the volume
        self.volume_slider.valueChanged.connect(self.on_volume_changed)
        toolbar.addWidget(self.volume_slider)
        # The slider was set above *before* connecting valueChanged, so no
        # signal fired - VLC was still at its own default even though the
        # slider itself could show a different value. Apply it explicitly
        # once so the slider position and actual volume match. Always
        # starts at 100% regardless of any previously saved value.
        self.on_volume_changed(self.volume_slider.value())

        toolbar.addSeparator()

        self.tb_fullscreen_action = QAction(QIcon(self.get_icon('fullscreen.svg')), "Fullscreen", self)
        self.tb_fullscreen_action.setToolTip("Toggle fullscreen")
        self.tb_fullscreen_action.triggered.connect(self.toggle_fullscreen)
        toolbar.addAction(self.tb_fullscreen_action)

        toolbar.addSeparator()

        self.kodi_btn = QAction(QIcon(self.get_icon('mediacenter.svg')), "Kodi", self)
        self.kodi_btn.setToolTip("Launch Kodi (live TV pauses until Kodi is closed)")
        self.kodi_btn.triggered.connect(self.launch_kodi)
        toolbar.addAction(self.kodi_btn)

        # Spacer pushes the theme toggle to the far right
        tb_spacer = QWidget()
        tb_spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(tb_spacer)

        self.tb_theme_action = QAction(QIcon(self.get_icon('theme.svg')), "Toggle Theme", self)
        self.tb_theme_action.setToolTip("Switch between Dark and Light color scheme")
        self.tb_theme_action.triggered.connect(self.toggle_theme)
        toolbar.addAction(self.tb_theme_action)
        
        # Create main widget and layout
        main_widget = QWidget()
        main_widget.setObjectName("centralArea")
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        # --- Channel list + server selector: no longer a visible left
        # column. They stay fully functional but live inside a separate
        # "All Channels" window opened from the Channels/View menu, so
        # the video gets the full width.
        self.channel_dialog = QDialog(self)
        self.channel_dialog.setWindowTitle("Channels")
        self.channel_dialog.resize(420, 640)
        channel_dialog_layout = QVBoxLayout(self.channel_dialog)

        server_layout = QHBoxLayout()
        self.server_combo = QComboBox()
        self.server_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        for server in self.servers:
            self.server_combo.addItem(server['name'])
        self.server_combo.currentIndexChanged.connect(self.on_server_changed)

        manage_servers_btn = QToolButton()
        manage_servers_btn.clicked.connect(self.manage_servers)
        server_layout.addWidget(QLabel("Server:"))
        server_layout.addWidget(self.server_combo)
        manage_servers_btn.setText("\u2699")
        manage_servers_btn.setStyleSheet("font-size: 18px;")
        manage_servers_btn.setToolTip("Manage servers")
        server_layout.addWidget(manage_servers_btn)
        channel_dialog_layout.addLayout(server_layout)

        # Channel list
        self.channel_list = QTableWidget()
        self.channel_list.setObjectName("channelList")
        self.channel_list.setColumnCount(2)
        self.channel_list.setHorizontalHeaderLabels(['#', 'Channel Name'])
        self.channel_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.channel_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.channel_list.verticalHeader().setVisible(False)
        self.channel_list.setSelectionBehavior(QTableWidget.SelectRows)
        self.channel_list.setSelectionMode(QTableWidget.SingleSelection)
        self.channel_list.setSortingEnabled(True)
        self.channel_list.setEditTriggers(QTableWidget.NoEditTriggers)
        self.channel_list.setAlternatingRowColors(True)
        self.channel_list.setShowGrid(False)

        # Connect double-click to play
        self.channel_list.itemDoubleClicked.connect(self.play_channel_from_table)

        # Connect context menu
        self.channel_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.channel_list.customContextMenuRequested.connect(self.show_channel_context_menu)

        channel_dialog_layout.addWidget(self.channel_list)

        # Right pane (the only thing visible in the main window now)
        right_pane = QFrame()
        right_pane.setFrameStyle(QFrame.NoFrame)
        right_layout = QVBoxLayout(right_pane)
        right_layout.setObjectName("right_layout")
        right_layout.setContentsMargins(0, 0, 0, 0)

        # VLC player widget
        self.video_frame = QWidget()
        self.video_frame.setStyleSheet("""
            background-color: black;
            background-image: url(icons/playerbg.svg);
            background-position: center;
            background-repeat: no-repeat;
        """)

        right_layout.addWidget(self.video_frame)
        layout.addWidget(right_pane)

        # Status bar setup
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)

        # Create a container widget for status bar items
        status_container = QWidget()
        status_layout = QHBoxLayout(status_container)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(10)  # Space between indicator and text

        # Create recording indicator
        self.recording_indicator = QLabel()
        self.recording_indicator.setFixedSize(16, 16)
        self.recording_indicator.setStyleSheet("""
            QLabel {
                background-color: rgba(255, 0, 0, 0.8);
                min-width: 16px;
                max-width: 16px;
                min-height: 16px;
                max-height: 16px;
                border-radius: 8px;
                margin: 2px;
            }
            QLabel[recording="false"] {
                background-color: transparent;
            }
        """)
        self.recording_indicator.setProperty("recording", False)

        # Create status message label
        self.status_label = QLabel("Ready")

        # Add widgets to horizontal layout
        status_layout.addWidget(self.recording_indicator)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()  # This pushes everything to the left

        # Add the container to the status bar
        self.statusbar.addWidget(status_container)

        # Override showMessage to update our custom label
        def custom_show_message(message, timeout=0):
            self.status_label.setText(message)
        self.statusbar.showMessage = custom_show_message

        # Playback format info (video/audio codec, resolution) is
        # shows this permanently in the status bar next to the channel name
        self.format_label = QLabel("")
        self.format_label.setObjectName("serverLabel")
        self.statusbar.addPermanentWidget(self.format_label)

        # Signal strength read from Tvheadend's input status API (only
        # meaningful for DVB/ATSC tuner inputs, blank for IPTV sources)
        self.signal_label = QLabel("")
        self.signal_label.setObjectName("serverLabel")
        self.statusbar.addPermanentWidget(self.signal_label)

        # Permanent clock widget on the right of the status bar
        self.clock_label = QLabel()
        self.clock_label.setObjectName("serverLabel")
        self.statusbar.addPermanentWidget(self.clock_label)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_status_clock_and_playback_info)
        self.clock_timer.start(1000)
        self.update_status_clock_and_playback_info()

        # Poll Tvheadend for tuner signal strength every few seconds
        self.signal_timer = QTimer(self)
        self.signal_timer.timeout.connect(self.update_signal_strength)
        self.signal_timer.start(4000)

        # Initialize
        self.fetch_channels()
        self.rebuild_server_menu()

        # Connect channel list double click to play
        
        # Add event filter to video frame for double-click
        self.video_frame.installEventFilter(self)
        
        # Add key event filter to main window
        self.installEventFilter(self)
        
        # Add Server Status to View menu
        server_status_action = view_menu.addAction("Server Status")
        server_status_action.triggered.connect(self.show_server_status)
        
        # Add DVR Status to View menu
        dvr_status_action = view_menu.addAction("DVR Status")
        dvr_status_action.triggered.connect(self.show_dvr_status)
        
        # Add search box before styling it
        search_layout = QHBoxLayout()
        search_icon = QLabel("🔍")  # Unicode search icon
        self.search_box = QLineEdit()
        
        # Style placeholder text
        placeholder_color = QColor(100, 100, 100)  # Dark gray color
        search_palette = self.search_box.palette()
        search_palette.setColor(QPalette.PlaceholderText, placeholder_color)
        self.search_box.setPalette(search_palette)
        
        self.search_box.setPlaceholderText("Press S to search channels...")
        self.search_box.textChanged.connect(self.filter_channels)
        self.search_box.setClearButtonEnabled(True)  # Add clear button inside search box
        
        # Add Ctrl+F shortcut for search box
        search_shortcut = QShortcut(QKeySequence(Qt.Key_S, Qt.NoModifier), self)
        search_shortcut.activated.connect(self.search_box.setFocus)
        
        # Create custom clear button action
        clear_action = QAction("⌫", self.search_box)
        self.search_box.addAction(clear_action, QLineEdit.TrailingPosition)
        
        search_layout.addWidget(search_icon)
        search_layout.addWidget(self.search_box)
        channel_dialog_layout.insertLayout(1, search_layout)  # Insert above the channel list in the Channels dialog
        
        # Now style the search box with custom clear button styling
        
        
        # Add margins to search layout
        search_layout.setContentsMargins(0, 5, 0, 5)
        search_layout.setSpacing(5)
        
    def fetch_channels(self):
        """Fetch channel list from current TVHeadend server"""
        try:
            if not self.servers:
                print("Debug: No servers configured")
                self.statusbar.showMessage("No servers configured")
                return
                
            server = self.servers[self.server_combo.currentIndex()]
            print(f"Debug: Fetching channels from server: {server['url']}")
            
            # Initialize verification list
            channel_verification = []
            
            # Update status bar
            self.statusbar.showMessage("Connecting to server...")
            
            # Clean and format the URL properly
            url = server['url']
            if url.startswith('https://') or url.startswith('http://'):
                base_url = url
            else:
                base_url = f"http://{url}"
            
            api_url = f'{base_url}/api/channel/grid?limit=10000'
            print(f"Debug: Making request to: {api_url}")
            
            # Create auth tuple if credentials exist
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                print(f"Debug: Using authentication with username: {server.get('username', '')}")
            
            # Add timeout parameter (10 seconds)
            response = requests.get(api_url, auth=auth, timeout=10)
            
            channels = response.json()['entries']
            print(f"Debug: Found {len(channels)} channels")
            
            # First, disable sorting while adding items
            #self.channel_list.setSortingEnabled(False)
            
            # Clear existing items
            self.channel_list.setRowCount(0)
            
            # Create a list to store channel data for sorting
            channel_data = []
            
            # Process all channels first
            for channel in channels:
                try:
                    channel_name = channel.get('name', 'Unknown Channel')
                    channel_number = channel.get('number', 0)  # Use 0 as default for unnumbered channels
                    
                    # Store channel data for sorting
                    channel_data.append({
                        'number': channel_number,
                        'name': channel_name,
                        'data': channel
                    })
                    
                except Exception as e:
                    print(f"Debug: Error processing channel {channel.get('name', 'Unknown')}: {str(e)}")
                    continue
            
            # Sort channels by number, then name
            channel_data.sort(key=lambda x: (x['number'] or float('inf'), x['name'].lower()))

            # Keep a copy for other views (e.g. the all-channel EPG guide)
            self.channels = [c['data'] for c in channel_data]
            self._start_logo_fetch(base_url, auth)      # (also assigns the logos already there)
            self.rebuild_channels_menu()
            resumed = self.maybe_auto_resume_last_channel()
            self.refresh_epg_cache()
            
            # Now add sorted channels to the table
            for idx, channel in enumerate(channel_data):
                try:
                    print(f"Debug: Adding channel {idx + 1}/{len(channel_data)}: {channel['name']}")
                    
                    row = self.channel_list.rowCount()
                    self.channel_list.insertRow(row)
                    
                    # Create and add number item
                    number_item = QTableWidgetItem()
                    number_item.setData(Qt.DisplayRole, channel['number'])
                    self.channel_list.setItem(row, 0, number_item)
                    
                    # Create and add name item
                    name_item = QTableWidgetItem(channel['name'])
                    name_item.setData(Qt.UserRole, channel['data'])
                    self.channel_list.setItem(row, 1, name_item)
                    
                    # Add to verification list
                    channel_verification.append({
                        'row': row,
                        'name': channel['name'],
                        'number': channel['number']
                    })
                    
                    print(f"Debug: Added channel to row {row}: {channel['name']}")
                    
                except Exception as e:
                    print(f"Debug: Error adding channel to table: {str(e)}")
                    continue
            
            # Re-enable sorting but don't trigger an automatic sort
            self.channel_list.setSortingEnabled(True)
            
            # Verify the final table contents
            print("\nDebug: Channel Verification:")
            print(f"Original channel count: {len(channels)}")
            print(f"Added channel count: {len(channel_verification)}")
            print(f"Table row count: {self.channel_list.rowCount()}")
            
            print("\nDebug: Final Table Contents:")
            for row in range(self.channel_list.rowCount()):
                number_item = self.channel_list.item(row, 0)
                name_item = self.channel_list.item(row, 1)
                if number_item and name_item:
                    number = number_item.data(Qt.DisplayRole)
                    name = name_item.text()
                    print(f"Row {row}: #{number} - {name}")
                else:
                    print(f"Row {row}: Missing items")
            
            if not resumed:
                self.statusbar.showMessage("Channels loaded successfully")
            
        except Exception as e:
            print(f"Debug: Error in fetch_channels: {str(e)}")
            print(f"Debug: Error type: {type(e)}")
            import traceback
            print(f"Debug: Traceback: {traceback.format_exc()}")
            
            # Show error dialog
            dialog = ConnectionErrorDialog(
                server['name'], 
                f"Unexpected error: {str(e)}", 
                self
            )
            if dialog.exec_() == QDialog.Accepted:
                print("Debug: Retrying connection...")
                self.fetch_channels()
            else:
                print("Debug: Connection attempt aborted by user")
                self.statusbar.showMessage("Connection aborted")
                self.channel_list.clear()
        

    def play_button_clicked(self):
        """Resume whatever channel was last playing (e.g. after Stop),
        falling back to the selected/first channel if nothing has played
        yet this session. While a recording / video file plays, Play is Play/Pause."""
        if getattr(self, '_playing_file', False):
            try:
                if self.media_player.get_state() == vlc.State.Ended:
                    self.play_media_file(self._file_path, length=self._file_length)
                    return
                if self.media_player.is_playing():
                    self.media_player.pause()
                    self.statusbar.showMessage("Paused")
                else:
                    self.media_player.play()
                    self.statusbar.showMessage("Playing")
            except Exception as e:
                self.statusbar.showMessage(f"Couldn't pause: {e}")
            return
        if self.current_channel_data:
            self.play_channel_by_data(self.current_channel_data)
            return
        if self.channel_list.currentRow() >= 0:
            channel_data = self.channel_list.item(self.channel_list.currentRow(), 1).data(Qt.UserRole)
        elif self.channel_list.rowCount() > 0:
            channel_data = self.channel_list.item(0, 1).data(Qt.UserRole)
        else:
            channel_data = None
        self.play_channel_by_data(channel_data)

    def maybe_auto_resume_last_channel(self):
        """On first launch only (not on every channel-list refresh),
        optionally resume whatever channel was playing last session.
        Returns True if a channel was actually resumed."""
        if getattr(self, '_did_auto_resume', False):
            return False
        self._did_auto_resume = True
        if not self.config.get('auto_resume_last_channel', False):
            return False
        last_name = self.config.get('last_channel_name')
        if not last_name:
            return False
        for channel_data in self.channels:
            if channel_data.get('name') == last_name:
                self.play_channel_by_data(channel_data)
                return True
        return False

    # ------------------------------------------------------------------
    # OSD: skin-driven on-screen display + Media Center style key bindings
    # ------------------------------------------------------------------
    # Command names follow the DVBViewer remote-profile (.remote) naming so such a
    # file can be imported. Several keys per command: comma separated.
    DEFAULT_KEYMAP = dict({
        'OSD Menu': 'Ctrl+D',
        'OSD Info': 'I',
        'OSD Clock': '',
        'OSD EPG': 'Ctrl+G',
        'EPG Window': 'E',
        'Channel List': 'K',
        'OSD Channel List': 'Ctrl+K',
        'OSD Favourites List': 'Ctrl+O',
        'OSD Timeline': '',
        'OSD Timer': '',
        'OSD Recordings': '',
        'OSD Videos': '',
        'OSD Music': '',
        'OSD Pictures': '',
        'OSD HTPC Menu': '',
        'OSD Up': 'Up',
        'OSD Down': 'Down',
        'OSD Left': 'Left',
        'OSD Right': 'Right',
        'OSD OK': 'Return, Enter',
        'OSD Back': 'Backspace',
        'OSD Red': 'Ctrl+E',
        'OSD Green': 'Ctrl+I',
        'OSD Yellow': 'Ctrl+T',
        'OSD Blue': 'Ctrl+M',
        'Mute': 'M',
        'Volume Up': 'Volume Up',
        'Volume Down': 'Volume Down',
        'Channel Plus': '+',
        'Channel Minus': '-',
        'Favourite Plus': 'PgDown',
        'Favourite Minus': 'PgUp',
        'Full Screen': 'F',
        'Play': '',
        'Pause': 'Space',
        'Stop': 'X',
        'Record': 'R',
        'Jump -xx Seconds': 'Shift+Left',
        'Jump +xx Seconds': 'Shift+Right',
        'Aspect Ratio': 'P',
    }, **{f'Number {d}': str(d) for d in range(10)},
       **{f'Favourite {d}': f'Shift+{d}' for d in range(10)},
       **{'Mosaic Preview': 'V'})
    # keys that always work in addition to the profile (hardware keys, Esc as "back", Alt+Enter)
    EXTRA_KEYS = {'OSD Back': 'Esc', 'Mute': 'Volume Mute', 'Volume Up': 'Ctrl+Up', 'Volume Down': 'Ctrl+Down',
                  'Full Screen': 'Alt+Return', 'Pause': 'Ctrl+P', 'Record': 'Ctrl+R'}
    JUMP_SECONDS = 30

    def install_crash_log(self):
        """Log unhandled exceptions and hard crashes to <config dir>/tvhviewer.log.
        Without an exception hook PyQt5 aborts the process on an exception in a
        slot (the app just vanishes), and the windowed build has no console."""
        import faulthandler
        import traceback
        log_path = os.path.join(self.config_dir, 'tvhviewer.log')
        try:
            self._crash_log = open(log_path, 'a', buffering=1, encoding='utf-8')
            faulthandler.enable(self._crash_log, all_threads=True)
        except Exception:
            self._crash_log = None

        def hook(exc_type, exc, tb):
            text = ''.join(traceback.format_exception(exc_type, exc, tb))
            if self._crash_log:
                self._crash_log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] Unhandled exception:\n{text}")
            try:
                sys.__stderr__.write(text)
            except Exception:
                pass
            try:
                self.statusbar.showMessage(f"Error: {exc} (details in tvhviewer.log)")
            except Exception:
                pass
        sys.excepthook = hook

    def load_osd_skin(self):
        self.osd_skin = None
        if osdskin is None:
            return
        name = self.config.get('osd_skin', '')
        folder = osdskin.find_skins(self.osd_skins_dir).get(name)
        if folder:
            try:
                self.osd_skin = osdskin.OSDSkin(folder)
            except Exception as e:
                print(f"Debug: Couldn't load OSD skin {name}: {e}")

    def rebuild_osd_menu(self):
        """Settings -> OSD Skin: Off + every skin found in the OSDskins folder"""
        self.osd_menu.clear()
        for action in self.osd_action_group.actions():
            self.osd_action_group.removeAction(action)
        current = self.config.get('osd_skin', '')

        off = QAction("Off", self)
        off.setCheckable(True)
        off.setChecked(not current)
        off.triggered.connect(lambda: self.select_osd_skin(''))
        self.osd_action_group.addAction(off)
        self.osd_menu.addAction(off)

        skins = osdskin.find_skins(self.osd_skins_dir) if osdskin is not None else {}
        for name in skins:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(name == current)
            action.triggered.connect(lambda checked, n=name: self.select_osd_skin(n))
            self.osd_action_group.addAction(action)
            self.osd_menu.addAction(action)
        if not skins:
            empty = QAction("(no skins found)", self)
            empty.setEnabled(False)
            self.osd_menu.addAction(empty)

        self.osd_menu.addSeparator()
        opacity = QAction("Transparency...", self)
        opacity.triggered.connect(self.edit_osd_opacity)
        self.osd_menu.addAction(opacity)
        open_folder = QAction("Open OSDskins Folder", self)
        open_folder.triggered.connect(self.open_osd_folder)
        self.osd_menu.addAction(open_folder)

    def select_osd_skin(self, name):
        self.config['osd_skin'] = name
        self.save_config()
        self.load_osd_skin()
        if self.osd_skin is not None:
            self._osd_ready = True
            self.show_osd('miniepg', 5000)  # preview
        else:
            self.close_osd_window()
            if self.osd_overlay is not None:
                self.osd_overlay.hide()

    def edit_osd_opacity(self):
        """Slider for how see-through the OSD is (live preview)"""
        original = int(self.config.get('osd_opacity', 100))
        dialog = QDialog(self)
        dialog.setWindowTitle("OSD Transparency")
        layout = QVBoxLayout(dialog)
        label = QLabel()
        slider = QSlider(Qt.Horizontal)
        slider.setRange(20, 100)
        layout.addWidget(label)
        layout.addWidget(slider)
        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.accepted.connect(dialog.accept)
        box.rejected.connect(dialog.reject)
        layout.addWidget(box)

        def apply(value):
            label.setText(f"Opacity: {value} %   (100 % = fully opaque)")
            self.config['osd_opacity'] = value
            if self.osd_overlay is not None:
                self.osd_overlay.set_opacity(value / 100.0)
            self.show_osd('miniepg', 60000)  # live preview
        slider.valueChanged.connect(apply)
        slider.setValue(original)
        apply(original)
        dialog.adjustSize()
        dialog.move(self.mapToGlobal(QPoint(max(0, (self.width() - dialog.width()) // 2), 70)))
        if dialog.exec_() == QDialog.Accepted:
            self.save_config()
        else:
            self.config['osd_opacity'] = original
            if self.osd_overlay is not None:
                self.osd_overlay.set_opacity(original / 100.0)
        if self.osd_overlay is not None:
            self.osd_overlay.hide_layer('miniepg')

    def _reposition_osd(self):
        """Keep the OSD on the video when the window is moved/resized"""
        overlay = getattr(self, 'osd_overlay', None)
        if overlay is not None and overlay.isVisible() and hasattr(self, 'video_frame'):
            overlay.setGeometry(QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size()))

    def moveEvent(self, event):
        super().moveEvent(event)
        self._reposition_osd()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reposition_osd()

    def open_osd_folder(self):
        os.makedirs(self.osd_skins_dir, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.osd_skins_dir))

    def osd_stream_info(self):
        """Codec / resolution / audio format as the skin's image names"""
        info = {}
        try:
            size = self.media_player.video_get_size(0)
            if size and size[1]:
                h = size[1]
                info['tv.video.vres'] = ('2160' if h >= 2160 else '1080' if h >= 1000 else
                                         '720' if h >= 700 else '576' if h >= 560 else '480')
            media = self.media_player.get_media()
            tracks = media.tracks_get() if media is not None and hasattr(media, 'tracks_get') else None
            video_names = {'h264': 'H.264 Video', 'avc1': 'H.264 Video', 'hevc': 'HEVC Video',
                           'hev1': 'HEVC Video', 'mpgv': 'MPEG2 Video', 'mp2v': 'MPEG2 Video',
                           'wvc1': 'VC1 Video', 'vc1': 'VC1 Video'}
            for track in tracks or []:
                fourcc = track.codec.to_bytes(4, 'little').decode('ascii', errors='ignore').strip().lower()
                if track.type == vlc.TrackType.video and 'tv.video.type' not in info:
                    info['tv.video.type'] = video_names.get(fourcc, '')
                elif track.type == vlc.TrackType.audio and 'tv.audio.pic' not in info:
                    try:
                        channels = track.u.audio.contents.channels
                    except Exception:
                        channels = 2
                    if fourcc in ('a52', 'ac3', 'eac3'):
                        info['tv.audio.pic'] = 'audio_dolby51.png' if channels >= 6 else 'audio_dolby.png'
                    elif fourcc in ('mp4a', 'aac'):
                        info['tv.audio.pic'] = 'audio_AAC.png'
                    elif fourcc.startswith('dts'):
                        info['tv.audio.pic'] = 'audio_DTS.png'
                    else:
                        info['tv.audio.pic'] = 'audio_mono.png' if channels == 1 else 'audio_stereo.png'
        except Exception:
            pass  # stream info is best-effort
        return info

    def osd_values(self):
        """Everything a skin can ask for, keyed by lower-case placeholder name"""
        muted = self._muted
        proc = getattr(self, 'ffmpeg_process', None)
        values = {
            '_now': datetime.now(),
            'volume': '0' if muted else str(self.volume_slider.value()),
            'recording': proc is not None and proc.poll() is None,
        }
        channel = self.current_channel_data or {}
        values['channelname'] = channel.get('name', '')
        values['channelnr'] = str(channel.get('number') or '')
        values['channellogo'] = channel.get('logo', '')

        # now / next straight from the cached EPG
        events = self.epg_cache['events_by_channel'].get(channel.get('uuid'), [])
        now_ts = time.time()
        current = following = None
        for i, ev in enumerate(events):
            if ev.get('start', 0) <= now_ts < ev.get('stop', 0):
                current = ev
                following = events[i + 1] if i + 1 < len(events) else None
                break
            if ev.get('start', 0) > now_ts:
                following = ev
                break
        if current:
            total = current['stop'] - current['start']
            values.update({
                'tv.now.start': datetime.fromtimestamp(current['start']).strftime('%H:%M'),
                'tv.now.title': _epg_text(current.get('title')),
                'tv.now.remain': f"{max(0, int((current['stop'] - now_ts + 59) // 60))} min",  # round up
                'tv.now.percentage': str(int(100 * (now_ts - current['start']) / total)) if total > 0 else '0',
                'tv.now.description': _epg_text(current.get('description'), _epg_text(current.get('summary'))),
            })
        if following:
            values['tv.next.start'] = datetime.fromtimestamp(following['start']).strftime('%H:%M')
            values['tv.next.title'] = _epg_text(following.get('title'))
        values.update(self.osd_stream_info())
        return values

    def show_osd(self, key, timeout_ms=4000):
        """Show OSD layer `key` (volume / clock / miniepg) over the video"""
        if self.osd_skin is None or osdskin is None or not self._osd_ready:
            return
        try:
            if self.osd_overlay is None:
                self.osd_overlay = osdskin.OSDOverlay(self)
            self.osd_overlay.set_opacity(self.config.get('osd_opacity', 100) / 100.0)
            area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
            self.osd_overlay.show_layer(self.osd_skin, key, self.osd_values(), area, timeout_ms)
        except Exception as e:
            print(f"Debug: OSD error: {e}")

    OSD_NAV_COMMANDS = ('OSD Up', 'OSD Down', 'OSD Left', 'OSD Right', 'OSD OK', 'OSD Back',
                        'OSD Red', 'OSD Green', 'OSD Yellow', 'OSD Blue')
    # keys that keep working while an OSD window has the remote
    OSD_PASSTHROUGH = ('Mute', 'Volume Up', 'Volume Down', 'Record',
                       'Channel Plus', 'Channel Minus', 'Favourite Plus', 'Favourite Minus',
                       'Channel List', 'OSD Channel List', 'OSD Favourites List', 'OSD Menu', 'Mosaic Preview')   # these toggle/switch the open window
    OSD_IDLE_MS = 40000   # an open OSD window closes itself after this long without input

    def apply_osd_input_state(self):
        """While an OSD window is open the remote navigates it: the OSD keys
        are live and the global ones (channel +/-, digits, ...) are parked.
        The timer dialog takes the arrow keys, OK/Back and the digits."""
        dialog = getattr(self, 'osd_dialog', None) is not None
        active = self.osd_screen is not None or dialog
        for shortcut, command in self._shortcut_cmds:
            if command in self.OSD_NAV_COMMANDS:
                shortcut.setEnabled(active)
            elif dialog:
                shortcut.setEnabled(command.startswith('Number ') or command in ('Mute', 'Volume Up', 'Volume Down'))
            else:
                shortcut.setEnabled(not active or command in self.OSD_PASSTHROUGH)

    def open_channel_list(self):
        """K: the skinned channel list when an OSD skin is on, else the plain dialog"""
        if self.osd_skin is not None and self.osd_skin.window('channels') is not None:
            self.open_osd_window('channels')
        else:
            self.show_channel_dialog()

    def open_osd_window(self, key, favourites=False):
        skin_key = SERVER_LISTS[key][0] if key in SERVER_LISTS else key
        if osdskin is None or self.osd_skin is None or self.osd_skin.window(skin_key) is None:
            self.statusbar.showMessage("Select an OSD skin first (Settings -> OSD Skin)")
            return
        osdskin.set_language('de' if QLocale.system().language() == QLocale.German else 'en')
        mode = (key, bool(favourites))
        if self.osd_screen is not None and self._osd_mode == mode:
            self.close_osd_window()      # same key again = toggle off
            return
        if self.osd_screen is not None and self.osd_screen.key == 'mosaic':
            self.close_osd_window()
        if key in FILE_WINDOWS:
            roots = self.media_folders(key)
            if not roots:
                self._osd_notice("Set the folder first (Settings -> %s...)" % FILE_WINDOWS[key][1])
                return
            root = roots[0] if len(roots) == 1 else ''       # several folders: the window starts with their list
        self._osd_mode = mode
        if key == 'timeline':
            if not self.channels:
                self.statusbar.showMessage("No channels loaded yet")
                self._osd_mode = None
                return
            cache = self.epg_cache['events_by_channel']
            current = (self.current_channel_data or {}).get('uuid', '')
            self.osd_screen = osdskin.OSDTimeline(self.osd_skin, self.channels,
                                                  lambda c: cache.get(c.get('uuid'), []), current,
                                                  on_ok=self._osd_timeline_ok)
        elif key == 'epgchannel':
            if not self.channels:
                self.statusbar.showMessage("No channels loaded yet")
                self._osd_mode = None
                return
            current = getattr(self, '_epg_start_uuid', None) or (self.current_channel_data or {}).get('uuid')
            self._epg_start_uuid = None
            screen = osdskin.OSDScreen(self.osd_skin, 'epgchannel', on_ok=self._osd_epg_ok, on_change=self._osd_epg_changed)
            screen.channel_index = next((i for i, c in enumerate(self.channels) if c.get('uuid') == current), 0)
            self.osd_screen = screen
            self._osd_fill_epg()
        elif key in SERVER_LISTS:
            screen = osdskin.OSDScreen(self.osd_skin, skin_key, on_ok=self._osd_server_ok)
            screen.values = dict(osdskin.screen_info(self.osd_skin, skin_key), itemcount='')
            self.osd_screen = screen
            self._osd_load_server_list(key)
        elif key in FILE_WINDOWS:
            screen = osdskin.OSDScreen(self.osd_skin, key, on_ok=self._osd_file_ok)
            screen.root = screen.folder = root
            screen.roots = roots
            self.osd_screen = screen
            self._osd_fill_files()
        elif key == 'channels':
            channels = self.channels
            if favourites:
                names = self.config.get('favorites', [])
                by_name = {c.get('name'): c for c in self.channels}
                channels = [by_name[n] for n in names if n in by_name]
            if not channels:
                self.statusbar.showMessage("No channels to show")
                return
            screen = osdskin.OSDScreen(self.osd_skin, 'channels', on_ok=self._osd_ok, on_change=self._osd_changed)
            screen.group = 'fav' if favourites else 'tv'
            osdskin.set_language('de' if QLocale.system().language() == QLocale.German else 'en')
            current = (self.current_channel_data or {}).get('uuid')
            items = [{'label1': f"{c.get('number') or ''}  {c.get('name', '')}".strip(), 'icon': c.get('logo', ''),
                      'reserve_icon': True, 'data': c} for c in channels]
            start = next((i for i, c in enumerate(channels) if c.get('uuid') == current), 0)
            screen.lists['2'].set_items(items, start)
            self.osd_screen = screen
            self._osd_fill_events()
        elif key == 'home':
            entries = osdskin.load_menu_entries(osdskin.ensure_windowdef(self.osd_skins_dir))
            entries = [e for e in entries if e.get('id') not in HIDDEN_MENU_IDS and e.get('parent') not in HIDDEN_MENU_IDS]
            german = QLocale.system().language() == QLocale.German
            names = MENU_TEXT_DE if german else MENU_TEXT_EN
            for entry in entries:
                entry['display'] = names.get(entry['text'], entry['text'])
            self.osd_screen = osdskin.OSDMenuScreen(self.osd_skin, entries, on_ok=self._osd_menu_ok)
            last = self.config.get('osd_last_menu', '')       # reopen at the entry used last
            ids = [e['id'] for e in self.osd_screen.items]
            if last and last in ids:
                self.osd_screen.index = ids.index(last)
                self.osd_screen._update()
            self._log_missing_icons()
        if self.osd_overlay is None:
            self.osd_overlay = osdskin.OSDOverlay(self)
        self.osd_overlay.dynamic = self._osd_colour_values
        self.osd_overlay.screen = self.osd_screen
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        self.osd_overlay.set_opacity(self.config.get('osd_opacity', 100) / 100.0)
        self.osd_overlay.show_layer(self.osd_skin, 'screen', self.osd_values(), area, None)
        self.apply_osd_input_state()
        self._touch_osd()
        if not hasattr(self, '_osd_thumb_timer'):
            self._osd_thumb_timer = QTimer(self)
            self._osd_thumb_timer.timeout.connect(self._osd_update_thumb)
        self._osd_thumb_timer.start(1000)
        self._osd_update_thumb()

    # -- mosaic preview ---------------------------------------------------------
    def open_mosaic(self):
        """Small pictures of all channels on the current transponder (needs no skin)"""
        t = self._t
        if self.osd_screen is not None and self.osd_screen.key == 'mosaic':
            self.close_osd_window()
            return
        if osdskin is None or self.kodi_active:
            return
        self.close_osd_window()
        if not self.current_channel_data or self._playing_file:
            self._notify(t("Mosaik-Vorschau: zuerst einen Sender einschalten", "Mosaic preview: tune a channel first"))
            return
        if not find_ffmpeg():
            self._notify(t("Mosaik-Vorschau: ffmpeg ist nicht installiert", "Mosaic preview: ffmpeg is not installed"))
            return
        if not getattr(self, '_mosaic_connected', False):
            self.mosaicReady.connect(self._mosaic_ready)
            self._mosaic_connected = True
        self._mosaic_request = request = getattr(self, '_mosaic_request', 0) + 1
        base, auth = self._server_base()
        base = base.rstrip('/')
        cached = getattr(self, '_mosaic_services', None)

        def work():
            try:
                if cached and cached[0] == base and time.time() - cached[1] < 600:
                    services = cached[2]
                else:
                    reply = requests.get(f'{base}/api/mpegts/service/grid', params={'limit': 100000}, auth=auth, timeout=15)
                    if reply.status_code in (401, 403):
                        raise PermissionError
                    reply.raise_for_status()
                    services = reply.json().get('entries', [])
                    self._mosaic_services = (base, time.time(), services)
                try:
                    subs = requests.get(f'{base}/api/status/subscriptions', auth=auth, timeout=5).json().get('entries', [])
                except Exception:
                    subs = []
                self.mosaicReady.emit(request, services, subs, '')
            except PermissionError:
                self.mosaicReady.emit(request, [], [], t("der Tvheadend-Benutzer braucht Admin-Rechte",
                                                         "the Tvheadend user needs admin rights"))
            except Exception as e:
                self.mosaicReady.emit(request, [], [], str(e)[:90])
        threading.Thread(target=work, daemon=True).start()

    def _mosaic_ready(self, request, services, subscriptions, error):
        if request != self._mosaic_request or self.osd_screen is not None or self._playing_file or self.kodi_active:
            return                                  # something else was opened meanwhile
        t = self._t
        title = t("Mosaik-Vorschau: ", "Mosaic preview: ")
        if error:
            self._log("Mosaic preview: " + error)
            self._notify(title + error)
            return
        current = self.current_channel_data or {}
        entries = mosaic_channels(self.channels, current, services, subscriptions)
        if len(entries) < 2:
            self._notify(title + t("keine weiteren Sender auf diesem Transponder", "no other channels on this transponder"))
            return
        if self.osd_overlay is None:
            self.osd_overlay = osdskin.OSDOverlay(self)
        overlay = self.osd_overlay
        base, auth = self._server_base()
        self.osd_screen = MosaicScreen(entries, current.get('uuid'), base.rstrip('/'), auth, find_ffmpeg(),
                                       self._title_now, self._mosaic_ok, overlay.update, overlay.isVisible)
        self._osd_mode = ('mosaic', False)
        overlay.screen = self.osd_screen
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        overlay.show_layer(self.osd_skin or object(), 'mosaic', {}, area, None)
        self.apply_osd_input_state()

    def _title_now(self, channel):
        now = time.time()
        for event in self.epg_cache['events_by_channel'].get(channel.get('uuid'), []):
            if event.get('start', 0) <= now < event.get('stop', 0):
                return _epg_text(event.get('title'))
        return ''

    def _mosaic_ok(self, channel):
        self.close_osd_window()
        if channel.get('uuid') != (self.current_channel_data or {}).get('uuid'):
            self.play_channel_by_data(channel)

    def _mosaic_click(self, pos):
        """Mouse click on a picture: tune that channel"""
        screen = self.osd_screen
        index = screen.tile_at(pos.x(), pos.y(), self.video_frame.width(), self.video_frame.height())
        if index is None:
            self.close_osd_window()
        else:
            screen.index = index
            screen.handle('ok')

    def _osd_update_thumb(self):
        """Windows with a video window show the live picture as a thumbnail: a snapshot once a second"""
        screen = self.osd_screen
        if screen is None or self.osd_overlay is None or self.osd_skin is None:
            self._osd_thumb_timer.stop()
            return
        window = self.osd_skin.window(getattr(screen, 'window_key', screen.key))
        if not (window and osdskin.thumb_rect(self.osd_skin, window)):
            self.osd_overlay.thumb = None
            return
        path = os.path.join(tempfile.gettempdir(), 'tvhviewer_thumb.png')
        try:
            self.media_player.video_take_snapshot(0, path, 320, 0)
            pix = QPixmap(path)
            if not pix.isNull():
                self.osd_overlay.thumb = pix
                self.osd_overlay.update()
        except Exception:
            pass

    def _touch_osd(self):
        """Any input restarts the idle countdown of an open OSD window"""
        if self.osd_screen is not None and self.osd_screen.key != 'mosaic':      # the mosaic stays until closed
            self._osd_idle.start(self.OSD_IDLE_MS)

    def close_osd_window(self):
        self._osd_idle.stop()
        if hasattr(self, '_osd_thumb_timer'):
            self._osd_thumb_timer.stop()
        if self.osd_overlay is not None:
            self.osd_overlay.thumb = None
        self._picture_index = None
        if self.osd_overlay is not None:
            self.osd_overlay.picture = None
            self.osd_overlay.hide_layer('picture')
        self._osd_mode = None
        self._mosaic_request = getattr(self, '_mosaic_request', 0) + 1       # drop a mosaic still being prepared
        if self.osd_screen is not None and self.osd_screen.key == 'mosaic':
            self.osd_screen.close()
        self.osd_screen = None
        if self.osd_overlay is not None:
            self.osd_overlay.screen = None
            self.osd_overlay.hide_layer('mosaic')
            self.osd_overlay.hide_layer('screen')
        self.apply_osd_input_state()

    def osd_action(self, action):
        if getattr(self, 'osd_dialog', None) is not None:          # the timer dialog has the remote
            self.osd_dialog.handle(action)
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()
            return
        if self.osd_screen is None:
            return
        screen = self.osd_screen
        if getattr(self, '_picture_index', None) is not None:       # looking at a picture
            if action in ('left', 'up', 'right', 'down'):
                step = -1 if action in ('left', 'up') else 1
                self._picture_index = (self._picture_index + step) % len(self._picture_list)
                self._draw_picture()
            else:
                self.close_picture()
            return
        if screen.key == 'epgchannel' and action in ('left', 'right'):
            self._osd_epg_channel(-1 if action == 'left' else 1)
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()
            return
        if screen.key == 'epgchannel' and action in ('up', 'down', 'pageup', 'pagedown'):
            screen.handle(action)
            self._osd_epg_values()
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()
            return
        if action == 'back' and getattr(screen, 'can_go_up', None) and screen.can_go_up():
            screen.go_up()
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()
        elif action == 'back' and getattr(screen, 'folder', None) and \
                os.path.normpath(screen.folder) != os.path.normpath(screen.root):
            screen.folder = self._osd_folder_up(screen.folder)
            self._osd_fill_files()
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()
        elif action == 'back':
            self.close_osd_window()
        else:
            self.osd_screen.handle(action)
            self._touch_osd()
            if self.osd_overlay is not None:
                self.osd_overlay.update()

    def _osd_fill_events(self):
        """Right-hand list: upcoming programmes of the highlighted channel"""
        screen = self.osd_screen
        if screen is None or '100' not in screen.lists:
            return
        entry = screen.lists['2'].current
        channel = entry['data'] if entry else {}
        now_ts = time.time()
        events = [e for e in self.epg_cache['events_by_channel'].get(channel.get('uuid'), [])
                  if e.get('stop', 0) > now_ts][:40]
        items = []
        for ev in events:
            start = datetime.fromtimestamp(ev['start']).strftime('%H:%M')
            stop = datetime.fromtimestamp(ev['stop']).strftime('%H:%M')
            desc = _epg_text(ev.get('description'), _epg_text(ev.get('summary')))
            items.append({'label1': _epg_text(ev.get('title'), 'No title'), 'label2': start,
                          'label3': desc, 'icon': '', 'data': ev})
        screen.lists['100'].set_items(items, 0)
        screen.values = dict(osdskin.screen_info(self.osd_skin, 'channels'),
                             channelname=channel.get('name', ''), channelnr=str(channel.get('number') or ''),
                             channellogo=channel.get('logo', ''))

    def _osd_after_channel_change(self):
        """+/-, PgUp/PgDn work while the list is open: follow the new channel"""
        screen = self.osd_screen
        if screen is None or '2' not in screen.lists:
            return
        current = (self.current_channel_data or {}).get('uuid')
        lst = screen.lists['2']
        for index, item in enumerate(lst.items):
            if item['data'].get('uuid') == current:
                lst.selected = index
                lst._scroll_into_view()
                break
        self._osd_fill_events()
        self._touch_osd()
        if self.osd_overlay is not None:
            self.osd_overlay.update()

    def _osd_notice(self, text, ms=3000):
        """Small message on the video (the status bar is hidden in fullscreen)"""
        if self.osd_skin is None or osdskin is None:
            return
        if self.osd_overlay is None:
            self.osd_overlay = osdskin.OSDOverlay(self)
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        self.osd_overlay.show_notice(self.osd_skin, text, area, ms)

    def _osd_menu_ok(self, entry):
        """OK on a home-menu entry: run what we support, say so for the rest"""
        top = entry.get('id', '') if entry.get('parent') in ('0', '', None) else entry.get('parent')
        if top and self.config.get('osd_last_menu') != top:
            self.config['osd_last_menu'] = top
            self.save_config()
        entry_id, application = entry.get('id'), entry.get('application')
        self.close_osd_window()
        if application:                       # external program entry (Kodi)
            self._kodi_path_hint = application if os.path.exists(application) else ''
            self.launch_kodi()
        elif entry_id == '1':                 # Channel Window -> skinned channel list
            QTimer.singleShot(0, lambda: self.open_osd_window('channels'))
        elif entry_id == '600':               # Timeline
            QTimer.singleShot(0, lambda: self.open_osd_window('timeline'))
        elif entry_id in ('2', '3'):          # Channel EPG / EPG Now (same window)
            QTimer.singleShot(0, lambda: self.open_osd_window('epgchannel'))
        elif entry_id == '20':                # Pictures
            QTimer.singleShot(0, lambda: self.open_osd_window('pictures'))
        elif entry_id == '5':                 # Music
            QTimer.singleShot(0, lambda: self.open_osd_window('music'))
        elif entry_id == '603':               # Recordings (from the Tvheadend server)
            QTimer.singleShot(0, lambda: self.open_osd_window('serverrecs'))
        elif entry_id == '4':                 # Timer = upcoming Tvheadend recordings
            QTimer.singleShot(0, lambda: self.open_osd_window('timer'))
        elif entry_id == '6':                 # Movies / Videos
            QTimer.singleShot(0, lambda: self.open_osd_window('videos'))
        elif (entry.get('script') or '').lower() == 'togglepreview' or entry.get('text') == 'Mosaic Preview':
            QTimer.singleShot(0, self.open_mosaic)
        elif entry_id == '102':               # Clock
            self.show_osd('clock', 5000)
        else:
            self._osd_notice(f"{entry.get('display', entry.get('text', ''))}: not available yet")

    def _log_missing_icons(self):
        """Note in tvhviewer.log which menu icons the active skin doesn't have"""
        missing = sorted(getattr(self.osd_skin, 'missing_icons', ()))
        if missing and getattr(self, '_crash_log', None) and missing != getattr(self, '_logged_missing', None):
            self._logged_missing = missing
            try:
                self._crash_log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] OSD skin '{self.config.get('osd_skin')}' "
                                      f"({self.osd_skin.folder}): icons not found: {', '.join(missing)}\n")
            except Exception:
                pass

    def _osd_fill_epg(self):
        """Channel EPG window: the coming programmes of the channel being looked at"""
        screen = self.osd_screen
        channel = self.channels[screen.channel_index]
        now_ts = time.time()
        locale = QLocale()
        items = []
        for ev in self.epg_cache['events_by_channel'].get(channel.get('uuid'), []):
            if ev.get('stop', 0) <= now_ts:
                continue
            start = datetime.fromtimestamp(ev['start'])
            day = locale.dayName(start.isoweekday(), QLocale.ShortFormat)
            items.append({'label1': f"{day}  {start:%H:%M}  {_epg_text(ev.get('title'), 'No title')}",
                          'label2': '', 'label3': '', 'icon': '', 'data': ev})
        list_id = next(iter(screen.lists), None)
        if list_id is not None:
            screen.lists[list_id].set_items(items, 0)
        screen.epg_channel = channel
        self._osd_epg_values()

    def _osd_epg_values(self):
        screen = self.osd_screen
        lst = screen.lists[next(iter(screen.lists))] if screen.lists else None
        n = len(lst.items) if lst else 0
        genre = ''
        if lst and n:
            genre = _epg_text(lst.items[lst.selected]['data'].get('genre', ''))
        screen.values = dict(osdskin.screen_info(self.osd_skin, 'epgchannel'), **{
            'epg.channelname': screen.epg_channel.get('name', ''), 'epg.genre': genre, 'epg.logo': screen.epg_channel.get('logo', ''),
            'channellogo': screen.epg_channel.get('logo', ''),
            'itemcount': f"{lst.selected + 1}/{n}" if n else '0'})

    def _osd_timeline_ok(self, channel):
        self.close_osd_window()
        self.play_channel_by_data(channel)

    def _osd_epg_changed(self, list_id, item):
        self._osd_epg_values()

    def _osd_epg_ok(self, list_id, item):
        channel = self.osd_screen.epg_channel
        self.close_osd_window()
        self.play_channel_by_data(channel)

    def _osd_epg_channel(self, delta):
        screen = self.osd_screen
        screen.channel_index = (screen.channel_index + delta) % len(self.channels)
        self._osd_fill_epg()

    # -- Tvheadend recordings / upcoming timers as OSD lists -------------------
    def _server_base(self, with_auth=False):
        server = self.servers[self.server_combo.currentIndex()]
        url = server['url']
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        auth = None
        if server.get('username') or server.get('password'):
            auth = (server.get('username', ''), server.get('password', ''))
            if with_auth:
                url = url.replace('://', '://%s:%s@' % (quote(auth[0], safe=''), quote(auth[1], safe='')), 1)
        return url, auth

    def _osd_load_server_list(self, key):
        """Fetch the list in a worker thread so the UI never waits for the server"""
        if not getattr(self, '_server_list_connected', False):
            self.serverListReady.connect(self._osd_fill_server_list)
            self._server_list_connected = True
        try:
            base, auth = self._server_base()
        except Exception:
            self.serverListReady.emit(key, [], "no server")
            return
        endpoint = SERVER_LISTS[key][1]

        def work():
            try:
                resp = requests.get(f'{base}/api/dvr/entry/{endpoint}', params={'limit': 1000},
                                    auth=auth, timeout=8)
                resp.raise_for_status()
                self.serverListReady.emit(key, resp.json().get('entries', []), '')
            except Exception as e:
                self.serverListReady.emit(key, [], str(e))
        threading.Thread(target=work, daemon=True).start()

    def _osd_fill_server_list(self, key, entries, error):
        screen = self.osd_screen
        if screen is None or self._osd_mode != (key, False):
            return                                    # window was closed meanwhile
        if error == '__reload__':
            self._osd_load_server_list(key)
            return
        if error:
            self.close_osd_window()
            self._osd_notice("Tvheadend: " + error[:80])
            return
        upcoming = key == 'timer'
        self._server_entries = entries
        entries = sorted(entries, key=lambda e: e.get('start', 0),
                         reverse=(not upcoming) != getattr(self, '_rec_sort_flip', False))
        german = QLocale.system().language() == QLocale.German
        days = ('Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So') if german else ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
        rows = []
        for e in entries:
            start = datetime.fromtimestamp(e.get('start', 0))
            title = e.get('disp_title') or ''
            text = "%s %s  %s - %s" % (days[start.weekday()], start.strftime('%d.%m. %H:%M'),
                                       e.get('channelname', ''), title)
            if upcoming and e.get('sched_status') == 'recording':
                text = "\u25cf " + text
            rows.append({'label1': text, 'label2': '', 'label3': '', 'icon': '',
                         'data': {'uuid': e.get('uuid', ''), 'title': title, 'finished': not upcoming,
                                  'length': max(0, int(e.get('duration') or e.get('stop', 0) - e.get('start', 0))) * 1000}})
        list_id = next(iter(screen.lists), None)
        if list_id is not None:
            screen.lists[list_id].set_items(rows, 0)
        screen.values = dict(osdskin.screen_info(self.osd_skin, screen.key), itemcount=str(len(rows)))
        if not rows:
            self._osd_notice("Keine Einträge" if german else "No entries")
        if self.osd_overlay is not None:
            self.osd_overlay.screen = screen
            self.osd_overlay.update()

    def _osd_server_ok(self, list_id, item):
        """Enter on a server recording plays it from Tvheadend; upcoming timers are view-only"""
        if not item or not item['data'].get('finished'):
            return
        url, _ = self._server_base(with_auth=True)
        self.close_osd_window()
        self.play_media_file('%s/dvrfile/%s' % (url, item['data']['uuid']), length=item['data'].get('length', 0))

    def media_paths(self, key):
        """Folders configured for a file window, as typed (several are possible: e.g. more than one NAS)"""
        cfg_key = FILE_WINDOWS[key][0]
        paths = self.config.get(cfg_key + 's')
        if not isinstance(paths, list):
            single = self.config.get(cfg_key, '')
            if key == 'recordings' and not single:
                single = self.config.get('recording_path', '')
            paths = [single] if single else []
        return [p.strip() for p in paths if isinstance(p, str) and p.strip()]

    def media_aliases(self, key):
        """{normalised reachable folder: alias name} - the names the folders get in the OSD list"""
        names = self.config.get(FILE_WINDOWS[key][0] + '_aliases')
        found = {}
        if isinstance(names, dict):
            for path, alias in names.items():
                if isinstance(alias, str) and alias.strip():
                    found[os.path.normpath(resolve_media_path(path))] = alias.strip()
        return found

    def media_folders(self, key):
        """The configured folders that can be reached right now (network paths resolved)"""
        found = []
        for path in self.media_paths(key):
            resolved = resolve_media_path(path)
            if resolved and os.path.isdir(resolved) and resolved not in found:
                found.append(resolved)
        return found

    def media_folder(self, key):
        """First reachable folder of a file window ('' if none)"""
        folders = self.media_folders(key)
        return folders[0] if folders else ''

    def set_media_folder(self, key):
        """Dialog for the folder list: add typed or browsed paths (network paths too), remove, reorder"""
        cfg_key, title, _ = FILE_WINDOWS[key]
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(620, 360)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Folders, in this order (also network paths, e.g. \\\\server\\share\\videos on Windows,\n"
                                "smb://... once opened in the file manager, or /mnt/nas/videos):"))
        aliases = self.config.get(cfg_key + '_aliases')
        aliases = aliases if isinstance(aliases, dict) else {}
        listing = QListWidget()

        def _put(path, alias=''):
            item = QListWidgetItem()
            item.setData(Qt.UserRole, path)
            item.setData(Qt.UserRole + 1, alias)
            _label(item)
            listing.addItem(item)

        def _label(item):
            alias = item.data(Qt.UserRole + 1)
            item.setText(f"{alias}   -   {item.data(Qt.UserRole)}" if alias else item.data(Qt.UserRole))

        for path in self.media_paths(key):
            _put(path, aliases.get(path, '') if isinstance(aliases.get(path, ''), str) else '')
        layout.addWidget(listing)
        row = QHBoxLayout()
        edit = QLineEdit()
        edit.setPlaceholderText("Path to add")
        alias_edit = QLineEdit()
        alias_edit.setPlaceholderText("Name shown in the OSD (optional)")
        alias_edit.setMaximumWidth(220)
        browse = QPushButton("Browse...")
        add = QPushButton("Add")

        def _browse():
            typed = resolve_media_path(edit.text())
            start = typed if os.path.isdir(typed) else str(Path.home())
            chosen = pick_path(dialog, title, start, 'dir')
            if chosen:
                edit.setText(chosen)

        def _add():
            path = edit.text().strip()
            if not path:
                return
            if not os.path.isdir(resolve_media_path(path)):
                answer = QMessageBox.question(dialog, title, f"'{path}' can't be reached right now. Add it anyway?\n"
                                              "(smb:// addresses work once the share is open in the file manager.)")
                if answer != QMessageBox.Yes:
                    return
            if not any(listing.item(i).data(Qt.UserRole) == path for i in range(listing.count())):
                _put(path, alias_edit.text().strip())
            edit.clear()
            alias_edit.clear()

        def _set_alias():
            item = listing.currentItem()
            if item is None:
                QMessageBox.information(dialog, title, "Select a folder in the list first.")
                return
            item.setData(Qt.UserRole + 1, alias_edit.text().strip())
            _label(item)

        def _selected():
            item = listing.currentItem()
            if item is not None:
                alias_edit.setText(item.data(Qt.UserRole + 1) or '')

        def _remove():
            for item in listing.selectedItems():
                listing.takeItem(listing.row(item))

        def _move(step):
            index = listing.currentRow()
            target = index + step
            if index >= 0 and 0 <= target < listing.count():
                item = listing.takeItem(index)
                listing.insertItem(target, item)
                listing.setCurrentRow(target)
        browse.clicked.connect(_browse)
        add.clicked.connect(_add)
        edit.returnPressed.connect(_add)
        listing.currentItemChanged.connect(lambda *_: _selected())
        row.addWidget(edit)
        row.addWidget(browse)
        row.addWidget(add)
        layout.addLayout(row)
        row_alias = QHBoxLayout()
        row_alias.addWidget(QLabel("Name (alias) for the folder:"))
        row_alias.addWidget(alias_edit)
        set_alias = QPushButton("Apply to selected folder")
        set_alias.clicked.connect(_set_alias)
        row_alias.addWidget(set_alias)
        row_alias.addStretch(1)
        layout.addLayout(row_alias)
        row2 = QHBoxLayout()
        for text, handler in (("Remove", _remove), ("Up", lambda: _move(-1)), ("Down", lambda: _move(1))):
            button = QPushButton(text)
            button.clicked.connect(handler)
            row2.addWidget(button)
        row2.addStretch(1)
        layout.addLayout(row2)
        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.accepted.connect(dialog.accept)
        box.rejected.connect(dialog.reject)
        layout.addWidget(box)
        if dialog.exec_() != QDialog.Accepted:
            return
        if edit.text().strip():                     # typed but not added yet
            _add()
        paths = [listing.item(i).data(Qt.UserRole) for i in range(listing.count())]
        self.config[cfg_key + '_aliases'] = {listing.item(i).data(Qt.UserRole): listing.item(i).data(Qt.UserRole + 1)
                                             for i in range(listing.count()) if listing.item(i).data(Qt.UserRole + 1)}
        self.config[cfg_key + 's'] = paths
        self.config[cfg_key] = paths[0] if paths else ''      # first folder: older settings / where recordings go
        self.save_config()
        self.statusbar.showMessage(f"{title}: {', '.join(paths) if paths else '(not set)'}")

    def open_media_browser(self, key):
        """File menu: skinned list when a skin is on, plain file dialog otherwise"""
        if self.osd_skin is not None and self.osd_skin.window(key) is not None:
            self.open_osd_window(key)
            return
        folder = self.media_folder(key)
        if not folder:
            self.set_media_folder(key)
            folder = self.media_folder(key)
            if not folder:
                return
        filt = "Files (%s);;All Files (*)" % ' '.join('*' + e for e in FILE_WINDOWS[key][2])
        chosen = pick_path(self, "Play", folder, 'open', filt)
        if chosen:
            self.open_media_file(key, chosen)

    def _osd_fill_files(self):
        screen = self.osd_screen
        roots = [os.path.normpath(r) for r in getattr(screen, 'roots', [])]
        if len(roots) > 1 and not screen.folder:          # several folders: first the list of them
            names = self.media_aliases(screen.key)
            rows = [{'label1': names.get(r, r), 'label2': '', 'label3': '', 'icon': '', 'data': {'dir': r}}
                    for r in roots]
        else:
            rows = list_media_folder(screen.folder, screen.root if len(roots) <= 1 else '\0',
                                     newest_first=(screen.key == 'recordings'),
                                     extensions=FILE_WINDOWS[screen.key][2])
            if len(roots) > 1 and rows and rows[0]['data'].get('up'):
                rows[0]['data']['dir'] = self._osd_folder_up(screen.folder)
        list_id = next(iter(screen.lists), None)
        if list_id is None:
            return
        screen.lists[list_id].set_items(rows, 1 if rows and rows[0]['data'].get('up') and len(rows) > 1 else 0)
        screen.values = dict(osdskin.screen_info(self.osd_skin, screen.key),
                             itemcount=str(len([r for r in rows if not r['data'].get('up')])))

    def _osd_folder_up(self, folder):
        """Parent folder; from one of several configured folders back to their list ('')"""
        roots = [os.path.normpath(r) for r in getattr(self.osd_screen, 'roots', [])]
        if len(roots) > 1 and os.path.normpath(folder) in roots:
            return ''
        return os.path.dirname(os.path.normpath(folder))

    def _osd_file_ok(self, list_id, item):
        if not item:
            return
        data = item['data']
        if 'dir' in data:
            self.osd_screen.folder = data['dir']
            self._osd_fill_files()
        elif 'file' in data:
            if self.osd_screen.key == 'pictures':
                self.show_picture(data['file'])
            else:
                self.close_osd_window()
                self.open_media_file(self.osd_screen.key if self.osd_screen else 'videos', data['file'])

    def open_media_file(self, key, path):
        if key == 'pictures':
            PictureDialog(path, self).exec_()      # File menu: plain viewer, no skin needed
        else:
            self.play_media_file(path)

    # -- picture viewer (a layer on the OSD overlay) ---------------------------
    def show_picture(self, path):
        pictures = [os.path.join(os.path.dirname(path), n) for n in sorted(os.listdir(os.path.dirname(path)), key=str.lower)
                    if n.lower().endswith(IMAGE_EXTENSIONS)] if os.path.isdir(os.path.dirname(path)) else [path]
        self._picture_list = pictures or [path]
        self._picture_index = self._picture_list.index(path) if path in self._picture_list else 0
        if self.osd_overlay is None:
            self.osd_overlay = osdskin.OSDOverlay(self)
        self._draw_picture()

    def _draw_picture(self):
        path = self._picture_list[self._picture_index]
        self.osd_overlay.picture = QPixmap(path)
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        self.osd_overlay.show_layer(self.osd_skin or object(), 'picture', {}, area, None)
        self.osd_overlay.hide_layer('screen') if 'screen' in self.osd_overlay.layers else None
        self.statusbar.showMessage(f"{os.path.basename(path)}  ({self._picture_index + 1}/{len(self._picture_list)})")
        self.apply_osd_input_state()
        self._touch_osd()

    def close_picture(self):
        self._picture_index = None
        if self.osd_overlay is not None:
            self.osd_overlay.picture = None
            self.osd_overlay.hide_layer('picture')
            if self.osd_screen is not None:       # back to the file list
                area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
                self.osd_overlay.show_layer(self.osd_skin, 'screen', self.osd_values(), area, None)
        self.apply_osd_input_state()

    def play_media_file(self, path, start=None, length=0):
        """Play a recording / video file in the main player"""
        if self.kodi_active:
            self.statusbar.showMessage("Kodi is running - playback is paused until it is closed")
            return
        self._leave_file()
        if self.osd_screen is not None and self.osd_screen.key == 'mosaic':
            self.close_osd_window()
        try:
            # python-vlc takes any name with a ':' for a URL; mounted shares (gvfs: 'smb-share:server=...')
            # are plain files, so open existing paths as such
            media = self.instance.media_new_path(path) if os.path.exists(path) else self.instance.media_new(path)
            self._file_path, self._file_time, self._file_length, self._file_fraction = path, 0, length, 0.0
            self._file_saved_at = time.monotonic()
            resume, fraction = self._stored_position(path) if start is None else (0, 0)
            self._resume_at = resume
            self._seek_to = start            # 0.0 ... 1.0: wanted position when a finished file is started again
            self._resume_until = time.monotonic() + 15
            if resume and '://' not in path:
                media.add_option(':start-time=%d' % (resume // 1000))
            elif resume:                     # over HTTP VLC only knows relative positions in a .ts
                self._seek_to = fraction
            self.media_player.set_media(media)
            self.media_player.play()
            self._playing_file = True
            self._media_timer.start(200)
            self.statusbar.showMessage(f"Playing: {os.path.basename(path)}")
            if resume:
                self._notify(self._t("Fortgesetzt bei ", "Resumed at ") + format_time(resume))
        except Exception as e:
            self.statusbar.showMessage(f"Couldn't play {os.path.basename(path)}: {e}")

    # -- position in a file: seek bar, remembered positions ----------------------
    SEEKBAR_MS = 2500            # the position line disappears this long after the last mouse movement
    RESUME_MIN_MS = 30000        # shorter than this counts as "not watched"

    def _media_tick(self):
        """Five times a second while a file plays"""
        from PyQt5.QtGui import QCursor
        if not self._playing_file:
            self._media_timer.stop()
            self.seek_bar.hide()
            return
        player, now = self.media_player, time.monotonic()
        ended = player.get_state() == vlc.State.Ended
        if ended:
            self._forget_position(self._file_path)
            self._file_time = 0
        else:
            self._file_length = max(self._file_length, player.get_length() or 0)
            position = player.get_time() or 0
            if self._seek_to is not None and position > 0:
                player.set_position(self._seek_to)
                self._seek_to = None
            if self._resume_at and (position >= self._resume_at - 15000 or now > self._resume_until):
                self._resume_at = 0                  # arrived; until then the stored position is left alone
            if position > 0 and not self._resume_at:
                self._file_time, self._file_fraction = position, max(0.0, player.get_position())
            if now - self._file_saved_at > 10:
                self._file_saved_at = now
                self._remember_position()
        pos = QCursor.pos()
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        if pos != self._seek_mouse:
            self._seek_mouse = pos
            if area.contains(pos):
                self._show_seek_bar()
        bar = self.seek_bar
        visible = bar.drag is not None or (now < self._seek_show_until and self.osd_screen is None
                                           and self.osd_dialog is None
                                           and QApplication.applicationState() == Qt.ApplicationActive)
        if visible and (ended or player.is_seekable()):
            where = 1.0 if ended else player.get_position()
            bar.place(area)
            bar.set_state(where if where > 0 else 0.0, self._file_length, self._file_length if ended else player.get_time())
            if not bar.isVisible():
                bar.show()
                bar.raise_()
        elif bar.isVisible():
            bar.hide()

    def _show_seek_bar(self):
        self._seek_show_until = time.monotonic() + self.SEEKBAR_MS / 1000.0

    def _seek_file(self, position):
        """Click on the position line"""
        self._show_seek_bar()
        if not self._playing_file:
            return
        try:
            if self.media_player.get_state() == vlc.State.Ended:         # finished: VLC has to open it again
                self.play_media_file(self._file_path, start=position, length=self._file_length)
                return
            self._resume_at = 0
            self.media_player.set_position(min(position, 0.999))
        except Exception as e:
            self.statusbar.showMessage(f"Jump failed: {e}")

    def toggle_resume_videos(self, checked):
        self.config['resume_videos'] = bool(checked)
        self.save_config()

    @staticmethod
    def _position_key(path):
        """Files by path; server recordings by their id (the URL contains the password)"""
        match = re.search(r'/dvrfile/([^/?]+)', path) if '://' in path else None
        return 'dvrfile/' + match.group(1) if match else path

    def _positions(self):
        if self._position_cache is None:
            try:
                with open(os.path.join(self.config_dir, 'positions.json'), encoding='utf-8') as f:
                    data = json.load(f)
                self._position_cache = {k: [int(v[0]), float(v[1])] for k, v in data.items()}
            except Exception:
                self._position_cache = {}
        return self._position_cache

    def _save_positions(self):
        positions = self._positions()
        while len(positions) > 500:                 # oldest first
            del positions[next(iter(positions))]
        target = os.path.join(self.config_dir, 'positions.json')
        try:
            with open(target + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(positions, f, indent=1, ensure_ascii=False)
            os.replace(target + '.tmp', target)
        except Exception as e:
            print(f"Debug: couldn't save positions: {e}")

    def _stored_position(self, path):
        if not self.config.get('resume_videos') or path.lower().endswith(AUDIO_EXTENSIONS):
            return 0, 0.0
        return self._positions().get(self._position_key(path), (0, 0.0))

    def _forget_position(self, path):
        if path and self._positions().pop(self._position_key(path), None) is not None:
            self._save_positions()

    def _remember_position(self):
        """Store where the playing video is; a video seen (almost) to the end starts from the beginning next time"""
        path = self._file_path
        if not self.config.get('resume_videos') or not path or path.lower().endswith(AUDIO_EXTENSIONS) \
                or self._resume_at or self._file_time <= 0:
            return
        length = self._file_length
        if self._file_time < self.RESUME_MIN_MS or self._file_fraction > 0.97 \
                or (length and self._file_time > length - 30000):
            self._forget_position(path)
            return
        positions = self._positions()
        positions.pop(self._position_key(path), None)          # newest last
        positions[self._position_key(path)] = [int(self._file_time), round(self._file_fraction, 5)]
        self._save_positions()

    def _leave_file(self):
        """Call before something else plays / playback stops"""
        if self._playing_file:
            self._remember_position()
        self._playing_file = False
        self._media_timer.stop()
        self.seek_bar.hide()

    def _osd_changed(self, list_id, item):
        if list_id == '2':
            self._osd_fill_events()

    def _osd_ok(self, list_id, item):
        if list_id == '2' and item:
            channel = item['data']
            self.close_osd_window()
            self.play_channel_by_data(channel)

    def osd_epg_not_ready(self):
        """Ctrl+G ('OSD EPG'): the skinned channel EPG; without a skin the plain program guide"""
        if self.osd_skin is not None and self.osd_skin.window('epgchannel') is not None:
            self.open_osd_window('epgchannel')
        else:
            self.show_epg_grid()

    def change_volume(self, delta):
        if self._muted and delta > 0:                       # volume up while muted: sound on again, bar shown
            self._set_muted(False, show=False)
            self.show_osd('volume', 2500)
        self.volume_slider.setValue(max(0, min(100, self.volume_slider.value() + delta)))

    def change_channel(self, delta):
        """Next/previous channel in list order (wraps around)"""
        if not self.channels:
            return
        current = (self.current_channel_data or {}).get('uuid')
        index = next((i for i, c in enumerate(self.channels) if c.get('uuid') == current), None)
        if index is None:
            index = -1 if delta > 0 else 0
        self.play_channel_by_data(self.channels[(index + delta) % len(self.channels)])
        self._osd_after_channel_change()

    def keymap_handlers(self):
        handlers = {
            'OSD Menu': lambda: self.open_osd_window('home'),
            'OSD Info': lambda: self.show_osd('miniepg', 8000),
            'OSD Clock': lambda: self.show_osd('clock', 4000),
            'OSD EPG': self.osd_epg_not_ready,   # the skinned EPG window isn't built yet
            'EPG Window': self.show_epg_grid,
            'Channel List': self.show_channel_dialog,   # always the plain chooser; the OSD list is 'OSD Channel List'
            'OSD Channel List': lambda: self.open_osd_window('channels'),
            'OSD Favourites List': lambda: self.open_osd_window('channels', favourites=True),
            'OSD Up': lambda: self.osd_action('up'),
            'OSD Down': lambda: self.osd_action('down'),
            'OSD Left': lambda: self.osd_action('left'),
            'OSD Right': lambda: self.osd_action('right'),
            'OSD OK': lambda: self.osd_action('ok'),
            'OSD Back': lambda: self.osd_action('back'),
            'Mute': self.toggle_mute_from_key,
            'Volume Up': lambda: self.change_volume(5),
            'Volume Down': lambda: self.change_volume(-5),
            'Channel Plus': lambda: self.change_channel(1),
            'Channel Minus': lambda: self.change_channel(-1),
            'Favourite Plus': lambda: self.change_favourite(1),
            'Favourite Minus': lambda: self.change_favourite(-1),
            'Full Screen': self.toggle_fullscreen,
            'Play': self.play_button_clicked,
            'Pause': self.pause_toggle,
            'Stop': self.stop_playback,
            'Record': self.record_key,
            'Jump -xx Seconds': lambda: self.jump_seconds(-self.JUMP_SECONDS),
            'Jump +xx Seconds': lambda: self.jump_seconds(self.JUMP_SECONDS),
            'Aspect Ratio': self.cycle_aspect_ratio,
            'OSD Timeline': lambda: self.open_osd_window('timeline'),
            'OSD Timer': lambda: self.open_osd_window('timer'),
            'OSD Recordings': lambda: self.open_osd_window('serverrecs'),
            'OSD Videos': lambda: self.open_osd_window('videos'),
            'OSD Music': lambda: self.open_osd_window('music'),
            'OSD Pictures': lambda: self.open_osd_window('pictures'),
            'OSD HTPC Menu': lambda: self.open_osd_window('home'),
            'Mosaic Preview': self.open_mosaic,
            'OSD Red': lambda: self.osd_color('red'),
            'OSD Green': lambda: self.osd_color('green'),
            'OSD Yellow': lambda: self.osd_color('yellow'),
            'OSD Blue': lambda: self.osd_color('blue'),
        }
        for digit in range(10):
            handlers[f'Number {digit}'] = (lambda d=digit: self.osd_digit(d))
            handlers[f'Favourite {digit}'] = (lambda d=digit: self.tune_favourite(d))
        return handlers

    def remote_path(self):
        """The key profile in use: config['remote_file'], default <config dir>/default.remote"""
        path = self.config.get('remote_file') or os.path.join(self.config_dir, 'default.remote')
        return path

    def effective_keymap(self):
        """Keys per command: from the .remote profile in use; commands it doesn't list keep the built-in keys"""
        if self.config.get('keymap_version', 1) < 3:
            # v3: the key bindings live in a .remote profile (default.remote, based on the wmc profile)
            self.config.pop('keymap', None)
            self.config['keymap_version'] = 3
            self.save_config()
            try:
                if not os.path.exists(os.path.join(self.config_dir, 'default.remote')):
                    os.makedirs(self.config_dir, exist_ok=True)
                    write_remote_file(os.path.join(self.config_dir, 'default.remote'), self.DEFAULT_KEYMAP)
            except Exception as e:
                print(f"Debug: couldn't create default.remote: {e}")
        path = self.remote_path()
        try:
            profile = parse_remote_file(path) if os.path.exists(path) else {}
        except Exception as e:
            print(f"Debug: couldn't read {path}: {e}")
            profile = {}
        return keymap_from_profile(profile, self.DEFAULT_KEYMAP)

    def setup_osd_shortcuts(self):
        """(Re)register the key bindings. Window-scoped, so they never get in
        the way of typing in the channel search box or other dialogs."""
        for old in self._shortcuts:
            old.setEnabled(False)
            old.deleteLater()
        self._shortcuts = []
        self._shortcut_cmds = []
        if not getattr(self, '_osd_message_connected', False):
            self.osdMessage.connect(self._notify)
            self.logosReady.connect(self._logos_updated)
            self._osd_message_connected = True
        handlers = self.keymap_handlers()
        used = {}
        keymap = self.effective_keymap()
        for command in keymap:                      # hardware / convenience keys on top of the profile
            extra = self.EXTRA_KEYS.get(command)
            if extra and extra not in [k.strip() for k in keymap[command].split(',')] \
                    and not any(extra in [k.strip() for k in v.split(',')] for v in keymap.values()):
                keymap[command] = (keymap[command] + ', ' + extra).strip(', ')
        for command, keys in keymap.items():
            handler = handlers.get(command)
            if handler is None:
                continue
            for key in str(keys).split(','):
                sequence = QKeySequence(key.strip())
                if sequence.isEmpty():
                    continue
                portable = sequence.toString(QKeySequence.PortableText)
                if portable in used:  # two shortcuts on one key would cancel each other out
                    print(f"Debug: key {portable} already used by '{used[portable]}', ignoring it for '{command}'")
                    continue
                used[portable] = command
                shortcut = QShortcut(sequence, self)
                shortcut.setContext(Qt.WindowShortcut)
                shortcut.activated.connect(handler)
                self._shortcuts.append(shortcut)
                self._shortcut_cmds.append((shortcut, command))
        self.apply_osd_input_state()

    def edit_keymap(self):
        path = self.remote_path()
        dialog = KeyMapDialog(self.effective_keymap(), self.DEFAULT_KEYMAP, self, remote_path=path)
        if dialog.exec_() == QDialog.Accepted:
            path = dialog.remote_path or path
            try:
                os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
                write_remote_file(path, dialog.result_keymap(), template=path)
            except Exception as e:
                QMessageBox.warning(self, "Save failed", f"Couldn't write {path}:\n{e}")
                return
            self.config['remote_file'] = path
            self.save_config()
            self.setup_osd_shortcuts()
            self.statusbar.showMessage(f"Key bindings saved to {os.path.basename(path)}")

    def toggle_mute_from_key(self):
        self.toggle_mute()

    def change_favourite(self, delta):
        """Next/previous favourite channel (wraps around)"""
        by_name = {c.get('name'): c for c in self.channels}
        favourites = [by_name[n] for n in self.config.get('favorites', []) if n in by_name]
        if not favourites:
            self.statusbar.showMessage("No favourites defined")
            return
        current = (self.current_channel_data or {}).get('name')
        index = next((i for i, c in enumerate(favourites) if c.get('name') == current), None)
        if index is None:
            index = -1 if delta > 0 else 0
        self.play_channel_by_data(favourites[(index + delta) % len(favourites)])
        self._osd_after_channel_change()

    # ------------------------------------------------------------------
    # playback keys of the profile
    # ------------------------------------------------------------------
    def record_key(self):
        """Record: the new-timer dialog for the programme in question; while a local
        recording runs (and no OSD window is open) it stops that recording instead"""
        proc = getattr(self, 'ffmpeg_process', None)
        if proc is not None and proc.poll() is None and self.osd_screen is None:
            self.stop_local_recording()
        else:
            self.open_record_dialog()

    def pause_toggle(self):
        try:
            state = self.media_player.get_state()
            if self.media_player.is_playing() or state == vlc.State.Paused:
                self.media_player.pause()          # toggles
                self.statusbar.showMessage("Paused" if state != vlc.State.Paused else "Playing")
                return
        except Exception:
            pass
        self.play_button_clicked()

    def jump_seconds(self, delta):
        try:
            if self.media_player.is_seekable():
                self.media_player.set_time(max(0, self.media_player.get_time() + int(delta * 1000)))
                self._show_seek_bar()
                self.statusbar.showMessage("%+d s" % delta)
            else:
                self.statusbar.showMessage("Can't jump in a live stream")
        except Exception as e:
            self.statusbar.showMessage(f"Jump failed: {e}")

    ASPECT_RATIOS = (None, '16:9', '4:3', '16:10', '21:9', '1:1')

    def cycle_aspect_ratio(self):
        self._aspect_index = (getattr(self, '_aspect_index', 0) + 1) % len(self.ASPECT_RATIOS)
        ratio = self.ASPECT_RATIOS[self._aspect_index]
        try:
            self.media_player.video_set_aspect_ratio(ratio.encode() if ratio else None)
        except Exception:
            pass
        self.statusbar.showMessage("Aspect ratio: %s" % (ratio or 'default'))
        self._osd_notice("%s" % (ratio or 'Default'), 1500)

    def tune_favourite(self, digit):
        """Shift+1..9, 0 = the 1st..10th favourite"""
        by_name = {c.get('name'): c for c in self.channels}
        favourites = [by_name[n] for n in self.config.get('favorites', []) if n in by_name]
        index = (digit - 1) % 10
        if index < len(favourites):
            self.play_channel_by_data(favourites[index])
            self._osd_after_channel_change()
        else:
            self.statusbar.showMessage(f"No favourite {digit}")

    # ------------------------------------------------------------------
    # colour buttons: captions and functions per OSD window
    # ------------------------------------------------------------------
    def _t(self, de, en):
        return de if QLocale.system().language() == QLocale.German else en

    def _osd_window_key(self):
        screen = self.osd_screen
        return getattr(screen, 'window_key', screen.key) if screen is not None else ''

    def _osd_colour_values(self):
        """Captions of the red/green/yellow/blue buttons for the open window (placeholders #TV.red ...)"""
        screen = self.osd_screen
        if screen is None:
            return {}
        t = self._t
        key = self._osd_window_key()
        red = green = yellow = ''
        blue = t('Menü', 'Menu')
        if key == 'timeline':
            red = t('Sender-EPG', 'Channel EPG') if getattr(screen, 'focus_mode', '') != 'event' else t('Aufnehmen', 'Record')
            green, yellow = t('Jetzt', 'Now'), t('Vorwärts', 'Forward')
        elif key == 'epgchannel':
            red, green, yellow = t('Aufnehmen', 'Record'), t('Jetzt', 'Now'), t('Umschalten', 'Tune')
        elif key in ('serverrecs', 'recordings') and self._osd_mode and self._osd_mode[0] == 'serverrecs':
            red, green, yellow = t('Sortieren', 'Sort'), t('Info', 'Info'), t('Löschen', 'Delete')
        elif key == 'timer':
            yellow = t('Löschen', 'Delete')
        elif key in FILE_WINDOWS or key == 'recordings':
            red, green, yellow = t('Hinzufügen', 'Add'), t('Wiedergabeliste', 'Playlist'), t('Ebene höher', 'Level up')
        if (key in FILE_WINDOWS or key == 'channels') and not (self._osd_mode and self._osd_mode[0] in SERVER_LISTS):
            blue = t('Kontext', 'Context')
        return {'tv.red': red, 'tv.green': green, 'tv.yellow': yellow, 'tv.blue': blue}

    def _osd_redraw(self):
        self._touch_osd()
        if self.osd_overlay is not None:
            self.osd_overlay.update()

    def osd_color(self, color):
        """A coloured remote key. Blue is always the home menu; the others depend on the open window."""
        if getattr(self, 'osd_dialog', None) is not None:
            return
        screen = self.osd_screen
        if screen is None:
            if color == 'blue':
                self.open_osd_window('home')
            return
        if color == 'blue' and (self._osd_window_key() in FILE_WINDOWS or self._osd_window_key() == 'channels') \
                and not (self._osd_mode and self._osd_mode[0] in SERVER_LISTS):
            self._osd_context_menu()
            return
        if color == 'blue':
            if self._osd_window_key() == 'home':
                self.close_osd_window()
            else:
                self.close_osd_window()
                self.open_osd_window('home')
            return
        key = self._osd_window_key()
        mode_key = self._osd_mode[0] if self._osd_mode else key
        na = lambda: self._osd_notice(self._t("Noch nicht verfügbar", "Not available yet"))
        if key == 'timeline':
            if color == 'red':
                if screen.focus_mode == 'event':
                    self._osd_record_event(screen.event, screen.channel())
                else:
                    self._epg_start_uuid = screen.channel().get('uuid')
                    self.close_osd_window()
                    self.open_osd_window('epgchannel')
                    return
            elif color == 'green':
                screen.to_now()
            else:
                screen.shift(screen.SPAN)
        elif key == 'epgchannel':
            lst = screen.lists[next(iter(screen.lists))] if screen.lists else None
            item = lst.current if lst is not None else None
            if color == 'red':
                self._osd_record_event(item['data'] if item else None, screen.epg_channel)
            elif color == 'green' and lst is not None:
                lst.selected, lst.top = 0, 0
                self._osd_epg_values()
            elif color == 'yellow':
                self._osd_epg_ok(None, item)
                return
        elif mode_key == 'serverrecs':
            lst = screen.lists[next(iter(screen.lists))] if screen.lists else None
            item = lst.current if lst is not None else None
            if color == 'red':
                self._rec_sort_flip = not getattr(self, '_rec_sort_flip', False)
                self._osd_fill_server_list('serverrecs', getattr(self, '_server_entries', []), '')
            elif color == 'green':
                if item:
                    self._osd_notice(item['label1'], 6000)
            elif item:
                self._osd_delete_entry(item['data'], 'serverrecs')
        elif key == 'timer':
            lst = screen.lists[next(iter(screen.lists))] if screen.lists else None
            item = lst.current if lst is not None else None
            if color == 'yellow' and item:
                self._osd_delete_entry(item['data'], 'timer')
        elif key == 'channels':
            if color == 'red':                       # TV <-> favourites
                favourites = getattr(screen, 'group', 'tv') != 'fav'
                self.close_osd_window()
                self.open_osd_window('channels', favourites=favourites)
                return
            lst = screen.lists.get('2')
            item = lst.current if lst is not None else None
            if color == 'green' and item:            # EPG of the highlighted channel
                self._epg_start_uuid = item['data'].get('uuid')
                self.close_osd_window()
                self.open_osd_window('epgchannel')
                return
            if color == 'yellow':
                self.close_osd_window()
                self.manage_favorites()
                return
        elif key in FILE_WINDOWS or key == 'recordings':
            if color == 'yellow':
                self.osd_action('back')
                return
            na()
        self._osd_redraw()

    def _osd_context_menu(self):
        """Blue ("Kontext") in the channel list and the file windows: a small menu of what applies"""
        screen = self.osd_screen
        key = self._osd_window_key()
        t = self._t
        menu = QMenu(self)
        actions = []
        if key == 'channels':
            lst = screen.lists.get('2')
            item = lst.current if lst is not None else None
            channel = item['data'] if item else None
            if channel:
                name = channel.get('name', '')
                fav = name in self.config.get('favorites', [])
                actions.append((t('Sender wiedergeben', 'Play channel'), lambda: self.osd_action('ok')))
                actions.append((t('EPG des Senders', 'Channel EPG'), lambda: self.osd_color('green')))
                actions.append((t('Aus Favoriten entfernen', 'Remove from favourites') if fav
                                else t('Zu Favoriten hinzufügen', 'Add to favourites'),
                                lambda: (self.remove_favorite(name) if fav else self.add_favorite(name),
                                         self._osd_notice(name))))
        else:
            actions.append((t('Öffnen / Abspielen', 'Open / play'), lambda: self.osd_action('ok')))
            actions.append((t('Ebene höher', 'Level up'), lambda: self.osd_action('back')))
        actions.append((t('Hauptmenü', 'Main menu'), lambda: (self.close_osd_window(), self.open_osd_window('home'))))
        for text, fn in actions:
            menu.addAction(text).triggered.connect(lambda _=False, f=fn: QTimer.singleShot(0, f))
        corner = self.video_frame.mapToGlobal(QPoint(self.video_frame.width() // 2, self.video_frame.height() // 2))
        self._osd_context = menu
        menu.popup(corner)

    # -- channel logos ---------------------------------------------------------
    LOGO_RETRY_SECONDS = 24 * 3600          # a logo that couldn't be loaded is asked for again after a day
    LOGO_REFRESH_SECONDS = 7 * 24 * 3600    # loaded ones are renewed after a week (the picture may have changed)

    @property
    def logos_dir(self):
        """The user's own logo pictures (e.g. DVBViewer's Images/logos), named after the channels"""
        try:                                   # 'logos', 'Logos', 'LOGOS' ... (Linux cares about the case)
            for name in sorted(os.listdir(self.config_dir)):
                if name.lower() == 'logos' and os.path.isdir(os.path.join(self.config_dir, name)):
                    return os.path.join(self.config_dir, name)
        except OSError:
            pass
        return os.path.join(self.config_dir, 'logos')

    def _logo_base(self, channel, urls):
        """Cache file (without extension) of a logo from Tvheadend. Another address there = another file, so a
        newly assigned logo is noticed."""
        import hashlib
        return os.path.join(self.config_dir, 'logocache', '%s-%s' % (
            channel.get('uuid') or '', hashlib.md5('|'.join(urls).encode('utf-8')).hexdigest()[:10]))

    @staticmethod
    def _logo_key(text):
        """Name reduced to lower-case letters and digits, accents removed, so 'Das Erste HD' = 'das_erste hd'"""
        import unicodedata
        text = unicodedata.normalize('NFKD', str(text)).casefold()
        return ''.join(ch for ch in text if ch.isalnum() and not unicodedata.combining(ch))

    def _logo_index(self):
        index = {}
        for dirpath, _dirs, files in os.walk(self.logos_dir):
            for name in sorted(files):
                stem, ext = os.path.splitext(name)
                if ext.lower() in ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'):
                    path = os.path.join(dirpath, name)
                    index.setdefault('=' + stem.casefold(), path)       # the exact file name wins over look-alikes
                    index.setdefault(self._logo_key(stem), path)
        return index

    def _match_logo(self, index, name):
        """Logo file for a channel name: exact, without a '(xyz)' suffix, with/without 'HD'"""
        base = re.sub(r'\s*[\(\[][^\)\]]*[\)\]]\s*', ' ', name or '').strip()
        for text in (name, base):
            if text and '=' + text.casefold() in index:
                return index['=' + text.casefold()]
        keys = []
        for text in (name, base):
            key = self._logo_key(text)
            keys.append(key)
            if key.endswith('hd'):
                keys.append(key[:-2])
            else:
                keys.append(key + 'hd')
        return next((index[k] for k in keys if k and k in index), '')

    def _apply_logos(self):
        """Point every channel at its logo file: the one from Tvheadend first, then the user's folder ('' = none)"""
        index = self._logo_index()
        base_url = self._server_base()[0]
        server = own = 0
        for channel in self.channels:
            path = ''
            urls = self._logo_urls(base_url, channel)
            if urls and channel.get('uuid'):
                cached = self._logo_base(channel, urls) + '.img'
                if os.path.isfile(cached) and os.path.getsize(cached) > 0:
                    path = cached
                    server += 1
            if not path and index:
                path = self._match_logo(index, channel.get('name', ''))
                own += bool(path)
            channel['logo'] = path
        return server, own

    @staticmethod
    def _logo_urls(base_url, channel):
        """Where Tvheadend keeps a channel's picture: its image cache first, then the configured address"""
        urls = []
        for key in ('icon_public_url', 'icon'):
            value = (channel.get(key) or '').strip()
            if not value:
                continue
            if value.startswith(('http://', 'https://')):
                urls.append(value)
            elif not value.startswith(('file:', 'picon:')):
                urls.append(base_url.rstrip('/') + '/' + value.lstrip('/'))
        return list(dict.fromkeys(urls))

    def _start_logo_fetch(self, base_url, auth):
        """Load the logos Tvheadend has for the channels (in the background, only new or outdated ones)"""
        if getattr(self, '_logo_fetching', False):
            return
        todo, now, no_url, waiting = [], time.time(), 0, 0

        def younger(path, seconds):
            return os.path.isfile(path) and now - os.path.getmtime(path) < seconds

        for channel in self.channels:
            urls = self._logo_urls(base_url, channel)
            if not urls or not channel.get('uuid'):
                no_url += 1
                continue
            base = self._logo_base(channel, urls)
            if younger(base + '.none', self.LOGO_RETRY_SECONDS):
                waiting += 1
            elif not younger(base + '.img', self.LOGO_REFRESH_SECONDS):
                todo.append((channel['uuid'], base, urls))
        server, own = self._apply_logos()
        sample = next((c for c in self.channels if c.get('icon') or c.get('icon_public_url')), {})
        self._log(f"channel logos: {len(self.channels)} channels, {server} from Tvheadend, {own} from the logo folder, "
                  f"{len(todo)} to load, {no_url} without a logo in Tvheadend, {waiting} retried later"
                  + (f"; e.g. icon={sample.get('icon')!r} public={sample.get('icon_public_url')!r}" if sample else ""))
        if todo:
            self._logo_fetching = True
            threading.Thread(target=self._fetch_logos, args=(todo, auth, base_url.rstrip('/') + '/'), daemon=True).start()

    def _fetch_logos(self, todo, auth, server):
        """Worker thread: download logos into <config>/logocache"""
        from PyQt5.QtGui import QImage
        folder = os.path.join(self.config_dir, 'logocache')
        loaded, error = 0, ''
        try:
            os.makedirs(folder, exist_ok=True)
            existing = os.listdir(folder)
            for uuid, base, urls in todo:
                saved = False
                for url in urls:
                    try:
                        # the Tvheadend password is only for Tvheadend, not for a picture on some other web server
                        response = requests.get(url, auth=auth if url.startswith(server) else None, timeout=8)
                        data = response.content
                        if response.status_code != 200 or not data or len(data) > 3_000_000:
                            error = f"HTTP {response.status_code}, {len(data or b'')} bytes: {url}"
                            continue
                        if QImage.fromData(data).isNull():          # not a picture Qt can read
                            error = f"not a readable picture: {url}"
                            continue
                        with open(base + '.tmp', 'wb') as handle:
                            handle.write(data)
                        os.replace(base + '.tmp', base + '.img')
                        saved = True
                        break
                    except Exception as exc:
                        error = f"{exc}: {url}"
                if saved:
                    loaded += 1
                    for name in existing:                   # the channel's former logos
                        if name.startswith(uuid) and name != os.path.basename(base) + '.img':
                            try:
                                os.remove(os.path.join(folder, name))
                            except OSError:
                                pass
                    if loaded % 15 == 0:
                        self.logosReady.emit()
                else:
                    try:
                        open(base + '.none', 'w').close()
                    except OSError:
                        pass
        except Exception as exc:
            error = str(exc)
        finally:
            self._logo_fetching = False
        self._log(f"channel logos: {loaded} of {len(todo)} loaded from Tvheadend" + (f"; last problem: {error}" if error else ""))
        self.logosReady.emit()

    def _logos_updated(self):
        self._apply_logos()
        screen = getattr(self, 'osd_screen', None)
        lists = getattr(screen, 'lists', None) or {}
        if '2' in lists:
            for item in lists['2'].items:
                data = item.get('data')
                if isinstance(data, dict) and 'logo' in data:
                    item['icon'] = data['logo']
            if '100' in lists:
                self._osd_fill_events()
        if getattr(self, 'osd_overlay', None) is not None:
            self.osd_overlay.update()

    def _notify(self, text, ms=4000):
        """Message in the status bar and, when an OSD skin is on, on the video"""
        self.statusbar.showMessage(text, 8000)
        self._osd_notice(text, ms)

    def _log(self, text):
        log = getattr(self, '_crash_log', None)
        if log:
            try:
                log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {text}\n")
            except Exception:
                pass

    def _event_to_record(self):
        """(event, channel) the Record key / red button refers to: the programme chosen in the
        open OSD window, else the one running now on the channel being watched"""
        screen = self.osd_screen
        if screen is not None:
            key = self._osd_window_key()
            if key == 'timeline':
                return screen.event, screen.channel()
            if key == 'epgchannel':
                lst = screen.lists[next(iter(screen.lists))] if screen.lists else None
                item = lst.current if lst is not None else None
                return (item['data'] if item else None), screen.epg_channel
            if key == 'channels':
                channel_item = screen.lists['2'].current if '2' in screen.lists else None
                channel = channel_item['data'] if channel_item else None
                events = screen.lists.get('100')
                if screen.focus == '100' and events is not None and events.current:
                    return events.current['data'], channel
                if channel:
                    return self._running_event(channel), channel
                return None, None
        channel = self.current_channel_data
        return (self._running_event(channel), channel) if channel else (None, None)

    def _running_event(self, channel):
        now_ts = time.time()
        for ev in self.epg_cache['events_by_channel'].get((channel or {}).get('uuid'), []):
            if ev.get('start', 0) <= now_ts < ev.get('stop', 0):
                return ev
        return None

    def open_record_dialog(self, event=None, channel=None):
        """The new-timer dialog; OK records: a running programme locally, a later one on the server.
        With an OSD skin that has the dialog window it is the skin's; otherwise a plain Qt window."""
        if getattr(self, 'osd_dialog', None) is not None:
            return
        if event is None and channel is None:
            event, channel = self._event_to_record()
        if not event or not channel:
            self._notify(self._t("Keine Sendung zum Aufnehmen gewählt", "No programme to record"))
            return
        german = QLocale.system().language() == QLocale.German
        title = _epg_text(event.get('title'), 'Recording')
        if osdskin is not None and self.osd_skin is not None and self._osd_ready \
                and self.osd_skin.window('timerdialog') is not None and self.channels:
            self._open_skin_timer(event, channel, title, german)
            return
        dialog = TimerDialog(channel.get('name', ''), title, event['start'], event['stop'], self, german)
        dialog.setWindowFlag(Qt.WindowStaysOnTopHint, True)      # in front of the OSD
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        if dialog.exec_() != QDialog.Accepted:
            return
        start, stop = dialog.times()
        self._start_timer(channel, event, title, start, stop, 'none')

    def _open_skin_timer(self, event, channel, title, german):
        index = next((i for i, c in enumerate(self.channels) if c.get('uuid') == channel.get('uuid')), 0)
        dialog = osdskin.OSDTimerDialog(self.osd_skin, self.channels, index, title, event['start'], event['stop'],
                                        german, on_done=lambda ok: self._timer_dialog_done(ok, event, title),
                                        pre=self.config.get('record_pre', 0), post=self.config.get('record_post', 0))
        self.osd_dialog = dialog
        osdskin.set_language('de' if german else 'en')
        if self.osd_overlay is None:
            self.osd_overlay = osdskin.OSDOverlay(self)
        self.osd_overlay.dialog = dialog
        area = QRect(self.video_frame.mapToGlobal(QPoint(0, 0)), self.video_frame.size())
        self.osd_overlay.show_layer(self.osd_skin, 'dialog', self.osd_values(), area, None)
        self.apply_osd_input_state()

    def _close_skin_timer(self):
        self.osd_dialog = None
        if self.osd_overlay is not None:
            self.osd_overlay.dialog = None
            self.osd_overlay.hide_layer('dialog')
        self.apply_osd_input_state()

    def _timer_dialog_done(self, ok, event, title):
        dialog = self.osd_dialog
        self._close_skin_timer()
        if not ok or dialog is None:
            return
        start, stop = dialog.times()
        channel = dialog.channels[dialog.channel_index]
        if dialog.repeat_days():
            self._notify(self._t("Wiederholungen werden noch nicht unterstützt - einmalige Aufnahme",
                                 "Repeating isn't supported yet - recording once"))
        pre, post = max(0, min(99, dialog.n['pre'])), max(0, min(99, dialog.n['post']))
        if (pre, post) != (self.config.get('record_pre', 0), self.config.get('record_post', 0)):
            self.config['record_pre'], self.config['record_post'] = pre, post     # remembered for next time
            self.save_config()
        self._start_timer(channel, None if dialog.channel_changed else event, title, start, stop, dialog.after,
                          pre, post)

    def _start_timer(self, channel, event, title, start, stop, after, pre=0, post=0):
        if stop <= time.time():
            self._notify(self._t("Die Zeit liegt in der Vergangenheit", "That time is in the past"))
            return
        if start <= time.time():
            self._record_locally(channel, title, stop + post * 60, after)
        else:
            same = bool(event) and (int(start), int(stop)) == (int(event['start']), int(event['stop']))
            self._record_on_server(channel, event if same else None, title, start, stop, pre, post)
            if after != 'none':
                self._notify(self._t("„Danach“ gilt nur für lokale Aufnahmen", "'After' only applies to local recordings"))

    _osd_record_event = open_record_dialog

    def _record_locally(self, channel, title, stop, after='none'):
        proc = getattr(self, 'ffmpeg_process', None)
        if proc is not None and proc.poll() is None:
            self._notify(self._t("Es läuft schon eine lokale Aufnahme", "A local recording is already running"))
            return
        folder = self.config.get('recordings_path') or self.config.get('recording_path') or str(Path.home())
        folder = resolve_media_path(folder)
        if not os.path.isdir(folder):
            folder = str(Path.home())
        safe = re.sub(r'[\\/:*?"<>|]+', '_', f"{channel.get('name', '')} - {title}").strip()[:120]
        path = os.path.join(folder, f"{safe} {datetime.now():%Y-%m-%d %H-%M}.ts")
        self.start_local_recording(channel.get('name'), file_path=path)
        proc = getattr(self, 'ffmpeg_process', None)
        if proc is None:
            return
        ms = max(1000, int((stop - time.time()) * 1000))
        self._auto_stop = QTimer(self)
        self._auto_stop.setSingleShot(True)
        self._auto_stop.timeout.connect(lambda p=proc, a=after: self._finish_local_recording(p, a))
        self._auto_stop.start(ms)
        self._notify(self._t("Aufnahme läuft bis %s" % datetime.fromtimestamp(stop).strftime('%H:%M'),
                             "Recording until %s" % datetime.fromtimestamp(stop).strftime('%H:%M')))

    def _finish_local_recording(self, proc, after):
        """End time of a timed local recording: stop it, then do what 'After' asked for"""
        if getattr(self, 'ffmpeg_process', None) is not proc:
            return                                    # stopped by hand meanwhile
        self.stop_local_recording()
        self.run_after_action(after)

    def run_after_action(self, after):
        if after in (None, 'none'):
            return
        if after == 'stopplay':
            self.stop_playback()
        elif after == 'quit':
            self.close()
        else:
            commands = {
                'win32': {'shutdown': ['shutdown', '/s', '/t', '30'], 'hibernate': ['shutdown', '/h'],
                          'standby': ['rundll32.exe', 'powrprof.dll,SetSuspendState', '0,1,0']},
                'linux': {'shutdown': ['systemctl', 'poweroff'], 'hibernate': ['systemctl', 'hibernate'],
                          'standby': ['systemctl', 'suspend']},
            }.get('win32' if sys.platform == 'win32' else 'linux', {})
            command = commands.get(after)
            if command:
                self._notify(self._t("Aufnahme beendet - Rechner: ", "Recording finished - computer: ") + after, 6000)
                try:
                    subprocess.Popen(command)
                except Exception as e:
                    self._notify(f"{command[0]}: {e}")

    def _record_on_server(self, channel, event, title, start, stop, pre=0, post=0):
        try:
            base, auth = self._server_base()
        except Exception:
            self._notify("Tvheadend: no server")
            return
        desc = _epg_text((event or {}).get('description'), _epg_text((event or {}).get('summary')))
        ok_text = self._t("Aufnahme geplant: ", "Recording scheduled: ") + title

        def work():
            ok, error = create_server_recording(base, auth, start, stop, channel.get('uuid'), title, desc,
                                                (event or {}).get('eventId'), log=self._log,
                                                start_extra=pre, stop_extra=post)
            self.osdMessage.emit(ok_text if ok else "Tvheadend: " + error)
        threading.Thread(target=work, daemon=True).start()

    def _osd_delete_entry(self, data, key):
        """Yellow in Recordings / Timer: remove a finished recording or cancel an upcoming one (asks first)"""
        uuid = (data or {}).get('uuid')
        if not uuid:
            return
        title = data.get('title', '')
        question = self._t("„%s“ löschen?" if key == 'serverrecs' else "Timer „%s“ abbrechen?",
                           "Delete \"%s\"?" if key == 'serverrecs' else "Cancel timer \"%s\"?") % title
        if QMessageBox.question(self, "Tvheadend", question) != QMessageBox.Yes:
            return
        try:
            base, auth = self._server_base()
        except Exception:
            return
        endpoint = 'remove' if key == 'serverrecs' else 'cancel'

        def work():
            try:
                resp = requests.post(f'{base}/api/dvr/entry/{endpoint}', data={'uuid': uuid}, auth=auth, timeout=8)
                resp.raise_for_status()
                self.serverListReady.emit(key, [], '__reload__')
            except Exception as e:
                self.osdMessage.emit("Tvheadend: " + str(e)[:80])
        threading.Thread(target=work, daemon=True).start()

    def osd_digit(self, digit):
        """Direct channel entry: digits collect for 1.5 s, then tune (in the timer dialog: typed into the field)"""
        if getattr(self, 'osd_dialog', None) is not None:
            self.osd_dialog.digit(digit)
            if self.osd_overlay is not None:
                self.osd_overlay.update()
            return
        self._digit_buffer = (self._digit_buffer + str(digit))[-4:]
        self.statusbar.showMessage(f"Channel: {self._digit_buffer}_")
        self._digit_timer.start(1500)

    def _tune_number(self):
        wanted, self._digit_buffer = self._digit_buffer, ''
        for channel in self.channels:
            try:
                if int(channel.get('number') or -1) == int(wanted):
                    self.play_channel_by_data(channel)
                    return
            except (TypeError, ValueError):
                continue
        self.statusbar.showMessage(f"No channel {wanted}")

    # ------------------------------------------------------------------
    # Kodi hand-off: launch Kodi, pause live TV while it runs, resume after
    # ------------------------------------------------------------------
    def default_kodi_path(self):
        """Best-guess Kodi location for this platform ('' if not found)"""
        if sys.platform == 'win32':
            for env_name in ('ProgramFiles', 'ProgramFiles(x86)'):
                base = os.environ.get(env_name)
                if base:
                    candidate = os.path.join(base, 'Kodi', 'Kodi.exe')
                    if os.path.isfile(candidate):
                        return candidate
        elif sys.platform == 'darwin':
            if os.path.isdir('/Applications/Kodi.app'):
                return '/Applications/Kodi.app'
        else:
            found = shutil.which('kodi')
            if found:
                return found
        return ''

    def build_kodi_command(self, path):
        """Turn the configured path/command into an argv list. An existing
        file/.app is used as-is (so paths with spaces just work); anything
        else is split like a command line (e.g. 'flatpak run tv.kodi.Kodi')."""
        path = path.strip()
        if not path:
            return []
        if os.path.exists(path):
            cmd = [path]
        else:
            cmd = shlex.split(path, posix=(sys.platform != 'win32'))
        if cmd and sys.platform == 'darwin' and cmd[0].endswith('.app'):
            # -W: 'open' stays alive until the app quits, so we can watch it
            cmd = ['open', '-W', '-a', cmd[0]] + cmd[1:]
        return cmd

    def set_kodi_path(self):
        """Small dialog to store the path (or command) used to start Kodi"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Kodi Path")
        dialog.resize(540, 140)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Path (or command) used to launch Kodi:"))
        row = QHBoxLayout()
        edit = QLineEdit(self.config.get('kodi_path', ''))
        edit.setPlaceholderText(self.default_kodi_path() or "e.g. C:\\Program Files\\Kodi\\Kodi.exe")
        browse = QPushButton("Browse...")

        def _browse():
            start = os.path.dirname(edit.text().strip()) if edit.text().strip() else str(Path.home())
            chosen = pick_path(dialog, "Select Kodi", start, 'open', "All Files (*)")
            if chosen:
                edit.setText(chosen)
        browse.clicked.connect(_browse)
        row.addWidget(edit)
        row.addWidget(browse)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec_() == QDialog.Accepted:
            self.config['kodi_path'] = edit.text().strip()
            self.save_config()
            return True
        return False

    def launch_kodi(self):
        if self.kodi_active:
            self.statusbar.showMessage("Kodi is already running")
            return

        # Find a usable command, asking for the path if needed
        path = self.config.get('kodi_path', '').strip() or getattr(self, '_kodi_path_hint', '') or self.default_kodi_path()
        while True:
            try:
                cmd = self.build_kodi_command(path)
            except ValueError:
                cmd = []
            if cmd and (shutil.which(cmd[0]) or os.path.exists(cmd[0])):
                break
            if path:
                QMessageBox.warning(self, "Kodi not found",
                                    f"Couldn't find Kodi at:\n{path}\n\nPlease set the correct path.")
            else:
                QMessageBox.information(self, "Kodi path needed",
                                        "Please tell TVHviewer where Kodi is installed.")
            if not self.set_kodi_path():
                return
            path = self.config.get('kodi_path', '').strip() or self.default_kodi_path()

        # Leave fullscreen first - otherwise Kodi can end up behind us; remember it for the way back
        self._kodi_was_fullscreen = bool(self.is_fullscreen)
        if self.is_fullscreen:
            self._last_fullscreen_toggle = 0  # bypass the double-toggle guard
            self.toggle_fullscreen()

        try:
            popen_kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
            if sys.platform != 'win32':
                popen_kwargs['start_new_session'] = True  # Kodi survives us closing
            self._kodi_proc = subprocess.Popen(cmd, **popen_kwargs)
        except Exception as e:
            self.statusbar.showMessage(f"Couldn't start Kodi: {e}")
            self._restore_fullscreen_after_kodi()
            QMessageBox.warning(self, "Kodi", f"Couldn't start Kodi:\n{e}")
            return

        # Kodi is up: remember what was playing, then free video + audio
        was_playing = bool(self.media_player.is_playing()) and not self._playing_file
        self._kodi_resume_file = None
        if self._playing_file:               # a video continues where it was
            self._kodi_resume_file = (self._file_path, self._file_fraction, self._file_length)
        self._leave_file()
        self.close_osd_window()
        self._kodi_resume_channel = self.current_channel_data if was_playing else None
        self.kodi_active = True
        self.media_player.stop()
        self.kodi_btn.setEnabled(False)
        self.kodi_menu_action.setEnabled(False)
        self.statusbar.showMessage("Kodi running - live TV paused")

        self._kodi_started_at = time.time()
        self._kodi_watch_by_name = False
        self._kodi_seen_named = False
        self._kodi_child_exit_at = 0
        self._kodi_timer = QTimer(self)
        self._kodi_timer.timeout.connect(self._check_kodi)
        self._kodi_timer.start(1000)

    def _restore_fullscreen_after_kodi(self):
        """Back to the mode TVHviewer was in before Kodi started: fullscreen stays fullscreen, a window a window"""
        was_fullscreen = getattr(self, '_kodi_was_fullscreen', False)
        self._kodi_was_fullscreen = False
        if was_fullscreen and not self.is_fullscreen:
            self._last_fullscreen_toggle = 0  # bypass the double-toggle guard
            self.toggle_fullscreen()

    def _kodi_named_running(self):
        """True if any process named kodi* exists (needs psutil)"""
        try:
            import psutil
        except ImportError:
            return False
        for proc in psutil.process_iter(['name']):
            if (proc.info.get('name') or '').lower().startswith('kodi'):
                return True
        return False

    def _have_psutil(self):
        try:
            import psutil  # noqa: F401
            return True
        except ImportError:
            return False

    def _check_kodi(self):
        """Timer tick: has Kodi quit yet?"""
        proc = self._kodi_proc
        if proc is not None and proc.poll() is None:
            return  # our child is still running
        now = time.time()
        if proc is not None and not self._kodi_watch_by_name:
            # Child ended. On Linux, a clean exit within the first seconds
            # usually means a launcher script that handed off to the real
            # Kodi process - keep watching by process name in that case.
            if (sys.platform.startswith('linux') and proc.poll() == 0
                    and now - self._kodi_started_at < 20 and self._have_psutil()):
                self._kodi_watch_by_name = True
                self._kodi_child_exit_at = now
            else:
                self._kodi_finished()
                return
        if self._kodi_named_running():
            self._kodi_seen_named = True
            return
        if not self._kodi_seen_named and now - self._kodi_child_exit_at < 8:
            return  # the real process may still be starting
        self._kodi_finished()

    def _kodi_finished(self):
        if self._kodi_timer is not None:
            self._kodi_timer.stop()
            self._kodi_timer = None
        self._kodi_proc = None
        self.kodi_active = False
        self.kodi_btn.setEnabled(True)
        self.kodi_menu_action.setEnabled(True)
        self.raise_()
        self.activateWindow()
        self._restore_fullscreen_after_kodi()
        channel = self._kodi_resume_channel
        self._kodi_resume_channel = None
        video, self._kodi_resume_file = getattr(self, '_kodi_resume_file', None), None
        if video:
            self.play_media_file(video[0], start=video[1], length=video[2])
        elif channel:
            self.play_channel_by_data(channel)
        else:
            self.statusbar.showMessage("Kodi closed")

    def toggle_auto_resume(self, checked):
        self.config['auto_resume_last_channel'] = checked
        self.save_config()

    def get_recording_channel_name(self):
        """Best-guess channel name to record: whatever's selected in the
        channel table, falling back to whatever is currently playing."""
        current_item = self.channel_list.currentItem()
        if current_item:
            return current_item.text()
        if self.current_channel_data:
            return self.current_channel_data.get('name')
        return None

    def start_recording(self):
        print("Debug: Starting recording")
        try:
            # Get selected channel (falls back to whatever is currently playing)
            channel_name = self.get_recording_channel_name()
            if not channel_name:
                print("Debug: No channel selected for recording")
                self.statusbar.showMessage("Please select a channel to record")
                return

            # Show duration dialog
            duration_dialog = RecordingDurationDialog(self)
            if duration_dialog.exec_() != QDialog.Accepted:
                print("Debug: Recording cancelled by user")
                return
            
            duration = duration_dialog.get_duration()
            print(f"Debug: Selected recording duration: {duration} seconds")

            print(f"Debug: Attempting to record channel: {channel_name}")
            
            # Get current server
            server = self.servers[self.server_combo.currentIndex()]
            print(f"Debug: Using server: {server['url']}")
            
            # Create auth if needed
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                print(f"Debug: Using authentication with username: {server.get('username', '')}")
            
            # First, get channel UUID
            api_url = f'{server["url"]}/api/channel/grid?limit=10000'
            print(f"Debug: Getting channel UUID from: {api_url}")
            
            response = requests.get(api_url, auth=auth)
            print(f"Debug: Channel list response status: {response.status_code}")
            
            channels = response.json()['entries']
            channel_uuid = None
            for channel in channels:
                if channel['name'] == channel_name:
                    channel_uuid = channel['uuid']
                    print(f"Debug: Found channel UUID: {channel_uuid}")
                    break
                
            if not channel_uuid:
                print(f"Debug: Channel UUID not found for: {channel_name}")
                self.statusbar.showMessage("Channel not found")
                return
            
            # Prepare recording request
            now = int(datetime.now().timestamp())
            stop_time = now + duration
            
            # Format exactly as in the working curl command
            conf_data = {
                "start": now,
                "stop": stop_time,
                "channel": channel_uuid,
                "title": {"eng": "Instant Recording"},
                "subtitle": {"eng": "Recorded via TVHplayer"}
            }
            
            # Convert to string format as expected by the API
            data = {'conf': json.dumps(conf_data)}
            print(f"Debug: Recording data: {data}")
            
            # Make recording request
            record_url = f'{server["url"]}/api/dvr/entry/create'
            print(f"Debug: Sending recording request to: {record_url}")
            
            response = requests.post(record_url, data=data, auth=auth)
            print(f"Debug: Recording response status: {response.status_code}")
            print(f"Debug: Recording response: {response.text}")
            
            if response.status_code == 200:
                duration_minutes = duration // 60
                self.statusbar.showMessage(
                    f"Recording started for: {channel_name} ({duration_minutes} minutes)"
                )
                print("Debug: Recording started successfully")
                self.start_recording_indicator()  # Start the recording indicator
            else:
                self.statusbar.showMessage("Failed to start recording")
                print(f"Debug: Recording failed with status {response.status_code}")
                
        except Exception as e:
            print(f"Debug: Recording error: {str(e)}")
            print(f"Debug: Error type: {type(e)}")
            import traceback
            print(f"Debug: Traceback: {traceback.format_exc()}")
            self.statusbar.showMessage(f"Recording error: {str(e)}")
            
    def stop_playback(self):
        print("Debug: Stopping playback")
        """Stop current playback"""
        self._leave_file()
        self.media_player.stop()
        self.statusbar.showMessage("Playback stopped")

                # Create a new fullscreen window
    def toggle_fullscreen(self):
        """Toggle fullscreen mode for the whole window.

        This intentionally does NOT reparent video_frame into a separate
        frameless top-level window (the previous approach). Frameless
        windows are not reliably given keyboard focus by many Linux
        window managers (GNOME/Mutter included), which is why F/Escape
        stopped working once entering fullscreen. Using Qt's own
        showFullScreen()/showNormal() on the main window keeps the video
        widget's native window handle stable throughout (no set_xwindow
        churn) and lets the window manager treat it as a normal
        fullscreen window, so keyboard input keeps working normally.
        """
        now_ts = time.time()
        if getattr(self, '_last_fullscreen_toggle', 0) and now_ts - self._last_fullscreen_toggle < 0.35:
            print("Debug: Ignoring duplicate fullscreen toggle")
            return
        self._last_fullscreen_toggle = now_ts

        print(f"Debug: Toggling fullscreen. Current state: {self.is_fullscreen}")

        try:
            if not self.is_fullscreen:
                # Hide the chrome and go fullscreen, remembering what was
                # visible so we can restore it exactly afterwards
                self._chrome_toolbars = self.findChildren(QToolBar)
                self._menubar_was_visible = self.menuBar().isVisible()
                self._statusbar_was_visible = self.statusbar.isVisible()
                self._toolbar_visibility = {tb: tb.isVisible() for tb in self._chrome_toolbars}

                self.menuBar().setVisible(False)
                self.statusbar.setVisible(False)
                for tb in self._chrome_toolbars:
                    tb.setVisible(False)

                self.showFullScreen()
                self.setFocus(Qt.OtherFocusReason)
                self._start_cursor_hiding()
            else:
                self._stop_cursor_hiding()
                self.showNormal()

                if getattr(self, '_menubar_was_visible', True):
                    self.menuBar().setVisible(True)
                if getattr(self, '_statusbar_was_visible', True):
                    self.statusbar.setVisible(True)
                for tb, was_visible in getattr(self, '_toolbar_visibility', {}).items():
                    try:
                        tb.setVisible(was_visible)
                    except RuntimeError:
                        pass  # toolbar was deleted in the meantime

            self.is_fullscreen = not self.is_fullscreen
            print(f"Debug: New fullscreen state: {self.is_fullscreen}")

        except Exception as e:
            print(f"Debug: Error in toggle_fullscreen: {str(e)}")
            print(f"Debug: Traceback: {traceback.format_exc()}")

    CURSOR_IDLE_MS = 2500        # fullscreen: the mouse pointer disappears after this long without moving

    def _start_cursor_hiding(self):
        from PyQt5.QtGui import QCursor
        if getattr(self, '_cursor_timer', None) is None:
            self._cursor_timer = QTimer(self)
            self._cursor_timer.setInterval(250)
            self._cursor_timer.timeout.connect(self._cursor_tick)
        self._cursor_pos, self._cursor_idle, self._cursor_hidden = QCursor.pos(), 0, False
        self._cursor_timer.start()

    def _stop_cursor_hiding(self):
        timer = getattr(self, '_cursor_timer', None)
        if timer is not None:
            timer.stop()
        self._show_cursor()

    def _show_cursor(self):
        if getattr(self, '_cursor_hidden', False):
            QApplication.restoreOverrideCursor()
            self._cursor_hidden = False

    def _cursor_tick(self):
        """Like DVBViewer: hide the pointer in fullscreen when it rests, show it again when it moves"""
        from PyQt5.QtGui import QCursor
        pos = QCursor.pos()
        if pos != self._cursor_pos or QApplication.activePopupWidget() is not None \
                or QApplication.activeModalWidget() is not None:
            self._cursor_pos, self._cursor_idle = pos, 0
            self._show_cursor()
            return
        self._cursor_idle += self._cursor_timer.interval()
        if self._cursor_idle >= self.CURSOR_IDLE_MS and not self._cursor_hidden:
            QApplication.setOverrideCursor(Qt.BlankCursor)
            self._cursor_hidden = True

    def load_servers(self):
        """Load TVHeadend server configurations"""
        try:
            with open('servers.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Return empty list if no config file exists
            return []
        except json.JSONDecodeError:
            # Return default server if config file is invalid
            return [{
                'name': 'Default Server',
                'url': '127.0.0.1:9981'
            }]

    def manage_servers(self):
        print("Debug: Opening server management dialog")
        dialog = ServerDialog(self)
        dialog.load_servers(self.servers)
        print(f"Debug: Loaded {len(self.servers)} servers into dialog")
        if dialog.exec_() == QDialog.Accepted:
            self.servers = dialog.servers
            print(f"Debug: Updated servers list, now has {len(self.servers)} servers")
            self.save_config()
            
            # Update server combo
            self.server_combo.clear()
            for server in self.servers:
                print(f"Debug: Adding server to combo: {server['name']}")
                self.server_combo.addItem(server['name'])
            self.rebuild_server_menu()
            
            # Refresh channels
            self.fetch_channels()

    def save_config(self):
        """Save current configuration"""
        try:
            # Update window geometry in config
            if not self.is_fullscreen:
                geo = self.geometry()          # client area: what setGeometry() restores
                self.config['window_geometry'] = {
                    'x': geo.x(),
                    'y': geo.y(),
                    'width': geo.width(),
                    'height': geo.height()
                }
            
            # Update servers in config
            self.config['servers'] = self.servers
            
            # Update last server
            self.config['last_server'] = self.server_combo.currentIndex()
            
            # Save to file
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            print("Debug: Configuration saved successfully")
        except Exception as e:
            print(f"Debug: Error saving config: {str(e)}")

    def play_channel(self, item):
        """Play the selected channel"""
        try:
            # Get the current row
            current_row = self.channel_list.currentRow()
            if current_row < 0:
                print("Debug: No channel selected")
                self.statusbar.showMessage("Please select a channel to play")
                return
            
            # Get channel data directly from the table
            name_item = self.channel_list.item(current_row, 1)  # Get the name column item
            if not name_item:
                print("Debug: No channel item found")
                return
            
            # Get the channel data stored in UserRole
            channel_data = name_item.data(Qt.UserRole)
            if not channel_data:
                print("Debug: No channel data found in item")
                return
            
            print(f"Debug: Playing channel: {channel_data.get('name', 'Unknown')}")
            
            # Get current server
            server = self.servers[self.server_combo.currentIndex()]
            
            # Construct proper URL
            base_url = server['url']
            if not base_url.startswith(('http://', 'https://')):
                base_url = f"http://{base_url}"
            
            url = f"{base_url}/stream/channel/{channel_data['uuid']}"
            print(f"Debug: Playing URL: {url}")
            
            # Rest of the play logic...
        except Exception as e:
            print(f"Debug: Error in play_channel: {str(e)}")
            print(f"Debug: Traceback: {traceback.format_exc()}")

    def on_server_changed(self, index):
        """
        Handle when user switches to a different TVHeadend server in the dropdown.
        Updates the config file with the newly selected server index and refreshes channel list.
        
        Args:
            index (int): Index of the newly selected server in self.servers list
        """
        print(f"Debug: Server changed to index {index}")
        if index >= 0:  # Valid index selected
            print(f"Debug: Switching to server: {self.servers[index]['name']}")
            
            # Update config with new server selection
            self.config['last_server'] = index
            
            # Save updated config to file
            try:
                with open(self.config_file, 'w') as f:
                    json.dump(self.config, f)
                print(f"Debug: Saved server index {index} to config")
            except Exception as e:
                print(f"Debug: Error saving config: {e}")
                
            # Load channels from newly selected server
            self.fetch_channels()

    def _apply_audio(self):
        """Volume and mute go to VLC. 'Muted' is volume 0 (VLC's own mute flag is never set): after a long
        silence the flag could stay stuck and the sound did not come back before the channel was re-tuned."""
        player = self.media_player
        try:
            player.audio_set_mute(False)
            player.audio_set_volume(0 if self._muted else self.volume_slider.value())
        except Exception as exc:
            print(f"Debug: audio error: {exc}")

    def on_volume_changed(self, value):
        print(f"Debug: Volume changed to {value}")
        if self._muted and value > 0:           # turning the volume up ends the mute
            self._set_muted(False, show=False)
        self._apply_audio()
        self.show_osd('volume', 2500)

    def eventFilter(self, obj, event):
        """Handle double-click and key events"""
        if obj == self.video_frame:
            if event.type() == event.MouseButtonPress and event.button() == Qt.LeftButton \
                    and self.osd_screen is not None and self.osd_screen.key == 'mosaic':
                self._mosaic_clicked_at = time.time()
                self._mosaic_click(event.pos())
                return True
            if event.type() == event.MouseButtonDblClick:
                if time.time() - getattr(self, '_mosaic_clicked_at', 0) > 0.8:    # second half of a click on a picture
                    self.toggle_fullscreen()
                return True
            
        # Handle key events for both main window and fullscreen window
        if event.type() == event.KeyPress:
            if event.isAutoRepeat():
                return True
            if event.key() == Qt.Key_Escape and self.is_fullscreen:
                self.toggle_fullscreen()
                return True
            elif event.key() == Qt.Key_F:
                self.toggle_fullscreen()
                return True
            elif event.key() == Qt.Key_Q and (event.modifiers() & Qt.ControlModifier):
                self.close()
                return True
            
        return super().eventFilter(obj, event)

    def toggle_mute(self):
        """Toggle audio mute state"""
        self._set_muted(not self._muted)

    def _set_muted(self, muted, show=True):
        was_muted_for = time.time() - getattr(self, '_muted_since', time.time()) if self._muted else 0
        self._muted = bool(muted)
        self._muted_since = time.time()
        self._apply_audio()
        if not self._muted and was_muted_for > 30:
            # long silence: re-select the audio track so the audio chain is rebuilt (video is not interrupted)
            QTimer.singleShot(250, self._refresh_audio_track)
        self.mute_btn.setChecked(self._muted)
        if self._muted:
            self.mute_btn.setIcon(QIcon(f"{self.icons_dir}/mute.svg"))
            self.mute_btn.setToolTip("Unmute")
        else:
            self.mute_btn.setIcon(QIcon(f"{self.icons_dir}/unmute.svg"))
            self.mute_btn.setToolTip("Mute")
        if not self._muted and self.osd_overlay is not None:
            self.osd_overlay.hide_layer('mute')          # however the sound came back, the symbol goes
        if show:
            self._show_mute_state()

    def _refresh_audio_track(self):
        try:
            track = self.media_player.audio_get_track()
            if track is not None and track >= 0:
                self.media_player.audio_set_track(track)
            self._apply_audio()
        except Exception as exc:
            print(f"Debug: audio track refresh failed: {exc}")

    def _show_mute_state(self):
        """Muted: the skin's 'sound off' symbol stays up. Unmuted: it goes away. No volume bar for this."""
        skin = self.osd_skin
        window = skin.window('videoinfo') if skin is not None and osdskin is not None else None
        has_symbol = window is not None and any(c.get('id') == '23' for c in window.controls)
        if not has_symbol or not self._osd_ready:
            if self.osd_overlay is not None:
                self.osd_overlay.hide_layer('mute')
            self.show_osd('volume', 2500)         # skin without a symbol: the volume bar (shows 0 while muted)
            return
        if self._muted:
            self.show_osd('mute', None)
        elif self.osd_overlay is not None:
            self.osd_overlay.hide_layer('mute')

    def show_about(self):
        """Show the about dialog"""
        print("Debug: Showing about dialog")
        about_text = (
            "<div style='text-align: center;'>"
            "<h2>TVHviewer</h2>"
            f"<p>Version {app_version()}</p>"
            "<p>A more modern desktop client for Tvheadend. Watch and record live TV.</p>"
            "<p style='margin-top: 20px;'><b>Fork maintained by:</b><br>"
            "honeyx \u2014 <a href='https://github.com/honeyx/tvhviewer'>github.com/honeyx/tvhviewer</a></p>"
            "<p style='margin-top: 20px;'><b>Originally created by:</b><br>"
            "mFat \u2014 <a href='https://github.com/mfat/tvhplayer'>github.com/mfat/tvhplayer</a><br>"
            "TVHviewer is a fork of the original TVHplayer project. "
            "All credit for the original application design and functionality "
            "belongs to mFat and the TVHplayer contributors.</p>"
            "<p style='margin-top: 20px;'><b>Built with:</b><br>"
            "Python, PyQt5, and VLC</p>"
            "<p style='margin-top: 20px; font-size: 11px;'>"
            "This program is free software: you can redistribute it and/or modify "
            "it under the terms of the GNU General Public License as published by "
            "the Free Software Foundation, either version 3 of the License, or "
            "(at your option) any later version.<br><br>"
            "This program is distributed in the hope that it will be useful, "
            "but WITHOUT ANY WARRANTY; without even the implied warranty of "
            "MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the "
            "GNU General Public License for more details.<br><br>"
            "You should have received a copy of the GNU General Public License "
            "along with this program. If not, see "
            "<a href='https://www.gnu.org/licenses/'>https://www.gnu.org/licenses/</a>."
            "</p>"
            "</div>"
        )
        msg = QMessageBox()
        msg.setWindowTitle("About TVHviewer")
        msg.setText(about_text)
        msg.setTextFormat(Qt.RichText)
        msg.setMinimumWidth(400)  # Make dialog wider to prevent text wrapping
        msg.exec_()

    def show_user_guide(self):
        """Open the user guide documentation"""
        print("Debug: Opening user guide")
        try:
            # Open the GitHub wiki URL in the default web browser
            url = "https://github.com/mfat/tvhplayer/wiki/User-Guide"
            
            # Open URL in the default web browser based on platform
            if platform.system() == "Linux":
                subprocess.Popen(["xdg-open", url])
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", url])
            elif platform.system() == "Windows":
                os.startfile(url)
            else:
                # Fallback using webbrowser module
                import webbrowser
                webbrowser.open(url)
                
            print(f"Opened user guide URL: {url}")
            
        except Exception as e:
            print(f"Error opening user guide URL: {str(e)}")
            QMessageBox.critical(
                self, 
                "Error",
                f"Failed to open user guide: {str(e)}",
                QMessageBox.Ok
            )

    def toggle_recording(self):
        """Toggle between starting and stopping recording"""
        if self.record_btn.isChecked():
            self.start_recording()
        else:
            self.stop_recording()

    def stop_recording(self):
        """Stop active recordings"""
        print("Debug: Attempting to stop recordings")
        try:
            # Get current server
            server = self.servers[self.server_combo.currentIndex()]
            print(f"Debug: Using server: {server['url']}")
            
            # Create auth if needed
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                print(f"Debug: Using authentication with username: {server.get('username', '')}")
            
            # Get list of active recordings
            api_url = f'{server["url"]}/api/dvr/entry/grid'
            print(f"Debug: Getting recordings from: {api_url}")
            
            response = requests.get(api_url, auth=auth)
            print(f"Debug: Recording list response status: {response.status_code}")
            
            recordings = response.json()['entries']
            print(f"Debug: Total recordings found: {len(recordings)}")
            
            # Print all recordings and their statuses for debugging
            for recording in recordings:
                print(f"Debug: Recording '{recording.get('disp_title', 'Unknown')}' - Status: {recording.get('status', 'unknown')}")
            
            # Look for recordings with status 'Running' (this seems to be the actual status used by TVHeadend)
            active_recordings = [r for r in recordings if r['status'] in ['Running', 'recording']]
            if not active_recordings:
                print("Debug: No active recordings found")
                self.statusbar.showMessage("No active recordings to stop")
                self.stop_recording_indicator()  # Make sure to hide indicator
                return
                
            print(f"Debug: Found {len(active_recordings)} active recordings")
            
            # Stop each active recording
            for recording in active_recordings:
                stop_url = f'{server["url"]}/api/dvr/entry/stop'
                data = {'uuid': recording['uuid']}
                
                print(f"Debug: Stopping recording: {recording.get('disp_title', 'Unknown')} ({recording['uuid']})")
                stop_response = requests.post(stop_url, data=data, auth=auth)
                
                if stop_response.status_code == 200:
                    print(f"Debug: Successfully stopped recording: {recording['uuid']}")
                else:
                    print(f"Debug: Failed to stop recording: {recording['uuid']}")
                    print(f"Debug: Response: {stop_response.text}")
            
            self.stop_recording_indicator()  # Hide the indicator after stopping recordings
            self.statusbar.showMessage(f"Stopped {len(active_recordings)} recording(s)")
            
        except Exception as e:
            print(f"Debug: Error stopping recordings: {str(e)}")
            print(f"Debug: Error type: {type(e)}")
            import traceback
            print(f"Debug: Traceback: {traceback.format_exc()}")
            self.statusbar.showMessage(f"Error stopping recordings: {str(e)}")
            self.stop_recording_indicator()  # Make sure to hide indicator even on error

    def start_recording_indicator(self):
        """Start the recording indicator with smooth pulsing animation"""
        print("Debug: Starting recording indicator")
        self.is_recording = True
        self.recording_indicator.setProperty("recording", True)
        self.recording_indicator.style().polish(self.recording_indicator)
        
        # Create opacity effect
        self.opacity_effect = QGraphicsOpacityEffect(self.recording_indicator)
        self.recording_indicator.setGraphicsEffect(self.opacity_effect)
        
        # Create and configure the animation
        self.recording_animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.recording_animation.setDuration(1000)  # 1 second per pulse
        self.recording_animation.setStartValue(1.0)
        self.recording_animation.setEndValue(0.3)
        self.recording_animation.setEasingCurve(QEasingCurve.InOutSine)
        self.recording_animation.setLoopCount(-1)  # Infinite loop
        
        # Start the animation
        self.recording_animation.start()

    def stop_recording_indicator(self):
        """Stop the recording indicator and its animation"""
        print("Debug: Stopping recording indicator")
        self.is_recording = False
        if self.recording_animation:
            self.recording_animation.stop()
            self.recording_animation = None
        if hasattr(self, 'opacity_effect'):
            self.recording_indicator.setGraphicsEffect(None)
            self.opacity_effect = None
        self.recording_indicator.setProperty("recording", False)
        self.recording_indicator.style().polish(self.recording_indicator)

    def show_dvr_status(self):
        """Show DVR status dialog"""
        try:
            print("\nDebug: Opening DVR Status Dialog")
            server = self.servers[self.server_combo.currentIndex()]
            print(f"Debug: Using server: {server}")

            # Test connection first
            test_url = f"{server['url']}/api/status/connections"
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                print(f"Debug: Using authentication with username: {server.get('username', '')}")

            print(f"Debug: Testing connection to: {test_url}")
            try:
                test_response = requests.get(test_url, auth=auth, timeout=5)
                print(f"Debug: Connection test response: {test_response.status_code}")
                if test_response.status_code == 200:
                    print("Debug: Server connection successful")
                else:
                    print(f"Debug: Server connection failed with status {test_response.status_code}")
                    self.statusbar.showMessage("Failed to connect to server")
                    return
            except Exception as conn_err:
                print(f"Debug: Connection test failed: {str(conn_err)}")
                self.statusbar.showMessage("Failed to connect to server")
                return

            # Now try to get DVR data
            dvr_url = f"{server['url']}/api/dvr/entry/grid"
            print(f"Debug: Fetching DVR data from: {dvr_url}")
            try:
                dvr_response = requests.get(dvr_url, auth=auth, timeout=5)
                print(f"Debug: DVR data response: {dvr_response.status_code}")
                if dvr_response.status_code == 200:
                    dvr_data = dvr_response.json()
                    print(f"Debug: DVR data received: {len(dvr_data.get('entries', []))} entries")
                    # Print first entry as sample if available
                    if dvr_data.get('entries'):
                        print("Debug: Sample DVR entry:")
                        print(dvr_data['entries'][0])
                else:
                    print(f"Debug: Failed to get DVR data: {dvr_response.text}")
                    self.statusbar.showMessage("Failed to get DVR data")
                    return
            except Exception as dvr_err:
                print(f"Debug: DVR data fetch failed: {str(dvr_err)}")
                self.statusbar.showMessage("Failed to get DVR data")
                return

            # If we got here, show the dialog
            dialog = DVRStatusDialog(server, self)
            dialog.show()
            
        except Exception as e:
            print(f"Debug: Error showing DVR status: {str(e)}")
            print(f"Debug: Traceback: {traceback.format_exc()}")
            self.statusbar.showMessage("Error showing DVR status")

    def play_url(self, url):
        """Play media from URL"""
        try:
            media = self.instance.media_new(url)
            self.media_player.set_media(media)
            self.media_player.play()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to play media: {str(e)}")

    def start_local_recording(self, channel_name=None, file_path=None):
        """Record channel stream to local disk using ffmpeg"""
        try:
            if not channel_name:
                channel_name = self.get_recording_channel_name()
            if not channel_name:
                print("Debug: No channel selected for recording")
                self.statusbar.showMessage("Please select a channel to record")
                return

            print(f"Debug: Starting local recording for channel: {channel_name}")
            
            if not file_path:
                # Show file save dialog, defaulting to wherever the last
                # recording was saved (falls back to the home directory)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                default_filename = f"recording_{channel_name}_{timestamp}.ts"  # Using .ts format initially
                default_dir = self.config.get('recordings_path') or self.config.get('recording_path', str(Path.home()))
                if not default_dir or not os.path.isdir(default_dir):
                    default_dir = str(Path.home())
                default_path = os.path.join(default_dir, default_filename)

                file_path = pick_path(self, "Save Recording As", default_dir, 'save',
                                      "TS Files (*.ts);;MP4 Files (*.mp4);;All Files (*)", suggested=default_filename)
            
                if not file_path:  # User cancelled
                    print("Debug: Recording cancelled - no file selected")
                    return

            # Remember this location for next time
            self.config['recording_path'] = os.path.dirname(file_path)
            self.save_config()
                
            # Get current server and auth info
            server = self.servers[self.server_combo.currentIndex()]
            
            # Get channel UUID
            api_url = f'{server["url"]}/api/channel/grid?limit=10000'
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
            
            print(f"Debug: Fetching channel list from: {api_url}")
            response = requests.get(api_url, auth=auth)
            channels = response.json()['entries']
            
            channel_uuid = None
            for channel in channels:
                if channel['name'] == channel_name:
                    channel_uuid = channel['uuid']
                    break
                    
            if not channel_uuid:
                print(f"Debug: Channel UUID not found for: {channel_name}")
                self.statusbar.showMessage("Channel not found")
                return
                
            # Create stream URL
            server_url = server['url'].rstrip('/')
            if not server_url.startswith(('http://', 'https://')):
                server_url = f'http://{server_url}'
            
            stream_url = f'{server_url}/stream/channel/{channel_uuid}'
            
            # Prefer a bundled ffmpeg (shipped next to the app in the
            # Windows build) over relying purely on PATH
            ffmpeg_exe = 'ffmpeg'
            if getattr(sys, 'frozen', False):
                bundled_name = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
                bundled_path = os.path.join(os.path.dirname(sys.executable), bundled_name)
                if os.path.isfile(bundled_path):
                    ffmpeg_exe = bundled_path

            # Build ffmpeg command
            ffmpeg_cmd = [
                ffmpeg_exe,
                '-hide_banner',
                '-loglevel', 'warning',
                '-nostats',
                '-y'  # Overwrite output
            ]
            
            # Add auth headers if needed
            if auth:
                import base64
                auth_string = f"{auth[0]}:{auth[1]}"
                auth_bytes = auth_string.encode('ascii')
                base64_bytes = base64.b64encode(auth_bytes)
                base64_auth = base64_bytes.decode('ascii')
                ffmpeg_cmd.extend([
                    '-headers', f'Authorization: Basic {base64_auth}\r\n'
                ])
            
            # Add input options
            ffmpeg_cmd.extend([
                '-i', stream_url,
                '-analyzeduration', '10M',  # Increase analyze duration
                '-probesize', '10M'         # Increase probe size
            ])

            # Add output options based on file extension
            if file_path.lower().endswith('.mp4'):
                ffmpeg_cmd.extend([
                    '-c:v', 'copy',
                    '-c:a', 'aac',          # Transcode audio to AAC
                    '-b:a', '192k',         # Audio bitrate
                    '-movflags', '+faststart',
                    '-f', 'mp4'
                ])
            else:  # Default to .ts
                ffmpeg_cmd.extend([
                    '-c', 'copy',           # Copy both streams without transcoding
                    '-f', 'mpegts'          # Force MPEG-TS format
                ])
            
            # Add output file
            ffmpeg_cmd.append(file_path)
            
            print("Debug: Starting ffmpeg with command:")
            # Print command with hidden auth if present
            safe_cmd = ' '.join(ffmpeg_cmd)
            if auth:
                safe_cmd = safe_cmd.replace(base64_auth, "***")
            print(f"Debug: {safe_cmd}")
            
            # Start ffmpeg process
            popen_kwargs = dict(
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=10**8
            )
            if sys.platform == 'win32':
                # ffmpeg.exe is a console app - without this Windows pops
                # up a distracting (and, since we pipe its output, empty)
                # console window every time a recording starts.
                popen_kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
            self.ffmpeg_process = subprocess.Popen(ffmpeg_cmd, **popen_kwargs)

            # Continuously drain stderr in the background so we can show
            # ffmpeg's *live* diagnostic output even if it's still running
            # but stuck/hanging - not just after it has already exited.
            self._ffmpeg_stderr_lines = []
            def _drain_stderr(proc, sink):
                try:
                    for raw_line in iter(proc.stderr.readline, b''):
                        if not raw_line:
                            break
                        sink.append(raw_line.decode(errors='replace').rstrip())
                        if len(sink) > 200:  # keep memory/dialog size bounded
                            del sink[:len(sink) - 200]
                except Exception:
                    pass
            threading.Thread(
                target=_drain_stderr,
                args=(self.ffmpeg_process, self._ffmpeg_stderr_lines),
                daemon=True
            ).start()
            
            # Start monitoring process
            self.recording_monitor = QTimer()
            self.recording_monitor.timeout.connect(
                lambda: self.check_recording_status(file_path))  # Close parenthesis here
            self.recording_monitor.start(2000)  # Check every 2 seconds
            
            self.statusbar.showMessage(f"Local recording started: {file_path}")
            self.start_recording_indicator()
            
            # After starting ffmpeg process successfully:
            self.recording_status_dialog = RecordingStatusDialog(channel_name, file_path, self)
            self.recording_status_dialog.finished.connect(self.stop_local_recording)
            self.recording_status_dialog.show()
            
        except FileNotFoundError:
            msg = ("Local recording needs ffmpeg, which isn't installed (or not on PATH). "
                   "Install it from https://ffmpeg.org/download.html and try again.")
            print(f"Debug: Local recording error: ffmpeg not found")
            self.statusbar.showMessage(msg)
            QMessageBox.warning(self, "ffmpeg not found", msg)
        except Exception as e:
            print(f"Debug: Local recording error: {str(e)}")
            print(f"Debug: Error type: {type(e)}")
            import traceback
            print(f"Debug: Traceback: {traceback.format_exc()}")
            self.statusbar.showMessage(f"Local recording error: {str(e)}")

    def check_recording_status(self, file_path):
        """Check if the recording is actually working"""
        try:
            import os
            # Add start time tracking if not exists
            if not hasattr(self, 'recording_start_time'):
                self.recording_start_time = time.time()

            # Calculate elapsed time
            elapsed_time = time.time() - self.recording_start_time
            
            if not os.path.exists(file_path):
                print("Debug: Recording file does not exist")
                # Only show warning after a generous grace period. On
                # Windows, the first few ffmpeg launches after a fresh
                # install can be noticeably slower - Windows Defender
                # scans a newly-seen executable before letting it run -
                # so a short timeout here mostly just meant nagging the
                # user with a false alarm during exactly that warm-up.
                if elapsed_time > 45:
                    # Grab whatever ffmpeg has printed so far - via the
                    # background drain thread, this works even if ffmpeg
                    # is still running (genuinely stuck/hanging), not just
                    # after it has exited.
                    stderr_lines = getattr(self, '_ffmpeg_stderr_lines', [])
                    stderr_text = '\n'.join(stderr_lines[-40:])
                    proc = getattr(self, 'ffmpeg_process', None)
                    still_running = proc is not None and proc.poll() is None
                    if hasattr(self, 'recording_status_dialog'):
                        self.recording_status_dialog.close()
                    if still_running:
                        msg = ("Recording file was never created - ffmpeg is still running but "
                               "hasn't produced any output yet.")
                    else:
                        msg = "Recording file was never created - ffmpeg likely failed to start the stream."
                    if stderr_text:
                        msg += f"\n\nffmpeg output so far:\n{stderr_text}"
                    QMessageBox.warning(self, "Local Recording Status", msg)
                    return
                else:
                    print(f"Debug: Waiting for file creation ({int(elapsed_time)} seconds elapsed)")
                    return
            
            file_size = os.path.getsize(file_path)
            print(f"Debug: Current recording file size: {file_size} bytes")
            
            # Update status dialog if it exists
            if hasattr(self, 'recording_status_dialog'):
                is_stalled = False
                if hasattr(self, 'last_file_size') and file_size == self.last_file_size:
                    is_stalled = True
                self.recording_status_dialog.update_status(file_size, is_stalled)
            
            if hasattr(self, 'ffmpeg_process'):
                return_code = self.ffmpeg_process.poll()
                if return_code is not None:
                    # Process has ended. Don't call .communicate() here -
                    # the background drain thread is already reading
                    # stderr continuously, so read from its buffer instead
                    # of racing it for the same pipe.
                    stderr_text = '\n'.join(getattr(self, '_ffmpeg_stderr_lines', [])[-40:])
                    print(f"Debug: FFmpeg process ended with return code: {return_code}")
                    if stderr_text:
                        print(f"Debug: FFmpeg error output: {stderr_text}")
                    
                    if file_size == 0 or return_code != 0:
                        print("Debug: Recording failed - stopping processes")
                        self.stop_local_recording()
                        if len(stderr_text) > 2000:  # keep the dialog readable
                            stderr_text = '...\n' + stderr_text[-2000:]
                        error_msg = f"Recording failed (ffmpeg exit code {return_code})."
                        if stderr_text:
                            error_msg += f"\n\n{stderr_text}"
                        QMessageBox.critical(self, "Recording Error", error_msg)
                        return
                    
                # Check if file is growing
                if hasattr(self, 'last_file_size'):
                    if file_size == self.last_file_size:
                        print("Debug: File size not increasing - potential stall")
                        self.stall_count = getattr(self, 'stall_count', 0) + 1
                        # After 30 seconds of no growth (was 10s - brief
                        # network/CPU hiccups, e.g. while browsing at the
                        # same time, were being mistaken for a real stall
                        # and triggering a disruptive restart).
                        if self.stall_count > 15:
                            print("Debug: Recording stalled - restarting")
                            stall_msg = "Recording stalled - attempting restart"
                            QMessageBox.warning(self, "Recording Status", stall_msg)
                            self.stop_local_recording()
                            self.start_local_recording()
                            return
                    else:
                        self.stall_count = 0
                
                self.last_file_size = file_size
            
        except Exception as e:
            error_msg = f"Debug: Error checking recording status: {str(e)}"
            print(error_msg)
            QMessageBox.critical(self, "Recording Error", error_msg)

    def stop_local_recording(self):
        """Stop local recording"""
        try:
            # Close status dialog if it exists
            if hasattr(self, 'recording_status_dialog'):
                self.recording_status_dialog.close()
                delattr(self, 'recording_status_dialog')
            
            print("Debug: Stopping local recording")
            
            # Stop monitoring
            if hasattr(self, 'recording_monitor') and self.recording_monitor is not None:
                self.recording_monitor.stop()
                self.recording_monitor = None
            
            # Stop ffmpeg process
            if hasattr(self, 'ffmpeg_process') and self.ffmpeg_process is not None:
                print("Debug: Stopping ffmpeg process")
                self.ffmpeg_process.terminate()
                try:
                    self.ffmpeg_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.ffmpeg_process.kill()
                self.ffmpeg_process = None
            
            # Clear stall detection variables
            if hasattr(self, 'last_file_size'):
                del self.last_file_size
            if hasattr(self, 'stall_count'):
                del self.stall_count
            if hasattr(self, 'recording_start_time'):
                del self.recording_start_time
            
            self.statusbar.showMessage("Local recording stopped")
            self.stop_recording_indicator()
            
        except Exception as e:
            print(f"Debug: Error stopping local recording: {str(e)}")
            self.statusbar.showMessage(f"Error stopping local recording: {str(e)}")
            self.stop_recording_indicator()

    def load_config(self):
        """Load application configuration"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            else:
                # Return default configuration
                return {
                    'volume': 100,
                    'last_server': 0,
                    'recording_path': str(Path.home()),
                    'theme': 'dark',
                    'window_geometry': {
                        'x': 100,
                        'y': 100,
                        'width': 1200,
                        'height': 700
                    },
                }
        except Exception as e:
            print(f"Debug: Error loading config: {str(e)}")
            return self.get_default_config()

    def get_default_config(self):
        """Return default configuration"""
        return {
            'volume': 100,
            'last_server': 0,
            'recording_path': str(Path.home()),
            'theme': 'dark',
            'window_geometry': {
                'x': 100,
                'y': 100,
                'width': 1200,
                'height': 700
            },
        }

    def closeEvent(self, event):
        """Save configuration when closing the application"""
        self._leave_file()
        self.close_osd_window()
        self.save_config()
        super().closeEvent(event)

    def show_channel_context_menu(self, position):
        """Show context menu for channel list items"""
        menu = QMenu()
        
        # Get the item at the position
        row = self.channel_list.rowAt(position.y())
        if row >= 0:
            channel_item = self.channel_list.item(row, 1)  # Get name column item
            channel_data = channel_item.data(Qt.UserRole)
            
            # Add menu actions
            play_action = menu.addAction("Play")
            play_action.triggered.connect(lambda: self.play_channel_by_data(channel_data))
            record_action = menu.addAction("Record")
            record_action.triggered.connect(lambda: self.start_recording())
            local_record_action = menu.addAction("Record Locally")
            local_record_action.triggered.connect(
                lambda: self.start_local_recording(channel_data['name']))
            
            # Add EPG action
            epg_action = menu.addAction("Show EPG (this channel)")
            epg_action.triggered.connect(lambda: self.show_channel_epg(channel_data['name']))

            full_guide_action = menu.addAction("Program Guide (all channels)...")
            full_guide_action.triggered.connect(self.show_epg_grid)

            menu.addSeparator()
            if channel_data.get('name') in self.config.get('favorites', []):
                fav_action = menu.addAction("Remove from Favorites")
                fav_action.triggered.connect(lambda: self.remove_favorite(channel_data.get('name')))
            else:
                fav_action = menu.addAction("Add to Favorites")
                fav_action.triggered.connect(lambda: self.add_favorite(channel_data.get('name')))
            
            # Show the menu at the cursor position
            menu.exec_(self.channel_list.viewport().mapToGlobal(position))

    def show_channel_epg(self, channel_name):
        """Fetch and show EPG data for the selected channel"""
        try:
            print(f"Debug: Fetching EPG for channel: {channel_name}")
            
            # Get current server
            server = self.servers[self.server_combo.currentIndex()]
            print(f"Debug: Using server: {server['url']}")
            
            # Create auth if needed
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                print(f"Debug: Using authentication with username: {server.get('username', '')}")
            
            # First get channel UUID
            api_url = f'{server["url"]}/api/channel/grid?limit=10000'
            print(f"Debug: Getting channel UUID from: {api_url}")
            
            response = requests.get(api_url, auth=auth)
            print(f"Debug: Channel list response status: {response.status_code}")
            
            channels = response.json()['entries']
            print(f"Debug: Found {len(channels)} channels in response")
            
            channel_uuid = None
            for channel in channels:
                if channel['name'] == channel_name:
                    channel_uuid = channel['uuid']
                    print(f"Debug: Found channel UUID: {channel_uuid}")
                    break
            
            if not channel_uuid:
                print(f"Debug: Channel UUID not found for: {channel_name}")
                self.statusbar.showMessage("Channel not found")
                return
            
            # Get EPG data for the channel
            epg_url = f'{server["url"]}/api/epg/events/grid'
            params = {
                'channel': channel_uuid,
                'limit': 24  # Get next 24 events
            }
            print(f"Debug: Fetching EPG data from: {epg_url}")
            print(f"Debug: With parameters: {params}")
            
            response = requests.get(epg_url, params=params, auth=auth)
            print(f"Debug: EPG response status: {response.status_code}")
            
            if response.status_code == 200:
                epg_data = response.json()['entries']
                if epg_data:
                    dialog = EPGDialog(channel_name, epg_data, server, self)
                    dialog.show()
                else:
                    self.statusbar.showMessage("No EPG data available")
            else:
                self.statusbar.showMessage("Failed to fetch EPG data")
                
        except Exception as e:
            print(f"Debug: Error fetching EPG: {str(e)}")
            self.statusbar.showMessage(f"Error fetching EPG: {str(e)}")

    def show_channel_dialog(self):
        """Show the 'All Channels' window (channel list + server picker)"""
        if not self.channels:
            self.statusbar.showMessage("No channels loaded yet")
            return
        picker = ChannelPickerDialog(self.channels, (self.current_channel_data or {}).get('uuid'),
                                     self.play_channel_by_data, self)
        picker.setAttribute(Qt.WA_DeleteOnClose)
        self._channel_picker = picker
        picker.show()

    def rebuild_server_menu(self):
        """Rebuild the Settings -> Active Server checkable list"""
        self.server_menu.clear()
        for action in self.server_action_group.actions():
            self.server_action_group.removeAction(action)
        for i, server in enumerate(self.servers):
            action = QAction(server['name'], self)
            action.setCheckable(True)
            action.setChecked(i == self.server_combo.currentIndex())
            action.triggered.connect(lambda checked, idx=i: self.server_combo.setCurrentIndex(idx))
            self.server_action_group.addAction(action)
            self.server_menu.addAction(action)

    def rebuild_channels_menu(self):
        """Channels menu: a proper scrollable dropdown list of channels
        (like the original combo-box style), not a giant flat menu that
        can end up taller than the screen."""
        self.channels_menu.clear()
        if not self.channels:
            empty_action = QAction("(No channels loaded)", self)
            empty_action.setEnabled(False)
            self.channels_menu.addAction(empty_action)
        else:
            list_widget = QListWidget()
            list_widget.setMaximumHeight(420)
            list_widget.setMinimumWidth(260)
            list_widget.setAlternatingRowColors(True)
            for channel_data in self.channels:
                number = channel_data.get('number')
                label = f"{number}  {channel_data.get('name', '')}" if number else channel_data.get('name', '')
                item = QListWidgetItem(label)
                item.setData(Qt.UserRole, channel_data)
                list_widget.addItem(item)
            list_widget.itemClicked.connect(self._play_from_channels_menu_list)
            self._channels_menu_list = list_widget  # keep a reference alive
            widget_action = QWidgetAction(self.channels_menu)
            widget_action.setDefaultWidget(list_widget)
            self.channels_menu.addAction(widget_action)
        self.channels_menu.addSeparator()
        all_channels_action = QAction("Open Channel Browser (search)...", self)
        all_channels_action.triggered.connect(self.show_channel_dialog)
        self.channels_menu.addAction(all_channels_action)
        self.rebuild_favorites_menu()

    def _play_from_channels_menu_list(self, item):
        channel_data = item.data(Qt.UserRole)
        if channel_data:
            self.play_channel_by_data(channel_data)
        self.channels_menu.close()

    def rebuild_favorites_menu(self):
        """Favorites menu: favorite channels, click to play, plus management"""
        self.favorites_menu.clear()
        favorites = self.config.get('favorites', [])
        by_name = {c.get('name'): c for c in self.channels}
        added = False
        for fav_name in favorites:
            channel_data = by_name.get(fav_name)
            if not channel_data:
                continue
            action = QAction(fav_name, self)
            action.triggered.connect(lambda checked, cd=channel_data: self.play_channel_by_data(cd))
            self.favorites_menu.addAction(action)
            added = True
        if not added:
            empty_action = QAction("(No favorites yet)", self)
            empty_action.setEnabled(False)
            self.favorites_menu.addAction(empty_action)
        self.favorites_menu.addSeparator()
        add_current_action = QAction("Add Current Channel to Favorites", self)
        add_current_action.triggered.connect(
            lambda: self.add_favorite(self.current_channel_data.get('name'))
            if self.current_channel_data else None)
        add_current_action.setEnabled(self.current_channel_data is not None)
        self.favorites_menu.addAction(add_current_action)
        manage_favorites_action = QAction("Manage Favorites...", self)
        manage_favorites_action.triggered.connect(self.manage_favorites)
        self.favorites_menu.addAction(manage_favorites_action)

    def add_favorite(self, channel_name):
        if not channel_name:
            return
        favorites = self.config.get('favorites', [])
        if channel_name not in favorites:
            favorites.append(channel_name)
            self.config['favorites'] = favorites
            self.save_config()
            self.rebuild_favorites_menu()

    def remove_favorite(self, channel_name):
        favorites = self.config.get('favorites', [])
        if channel_name in favorites:
            favorites.remove(channel_name)
            self.config['favorites'] = favorites
            self.save_config()
            self.rebuild_favorites_menu()

    def manage_favorites(self):
        """Small dialog to check/uncheck favorite channels"""
        if not self.channels:
            QMessageBox.information(self, "No channels loaded",
                                     "Open 'All Channels...' first so the channel list can load from the server.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Manage Favorites")
        dialog.resize(340, 480)
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget()
        favorites = set(self.config.get('favorites', []))
        for channel in self.channels:
            item = QListWidgetItem(channel.get('name', ''))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if channel.get('name') in favorites else Qt.Unchecked)
            list_widget.addItem(item)
        layout.addWidget(list_widget)
        btn_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)
        if dialog.exec_() == QDialog.Accepted:
            new_favorites = []
            for i in range(list_widget.count()):
                item = list_widget.item(i)
                if item.checkState() == Qt.Checked:
                    new_favorites.append(item.text())
            self.config['favorites'] = new_favorites
            self.save_config()
            self.rebuild_favorites_menu()

    def update_status_clock_and_playback_info(self):
        """Update the status bar clock and current video/audio format info"""
        self.clock_label.setText(datetime.now().strftime('%a %d.%m.%Y  %H:%M:%S'))
        try:
            if self.media_player is not None and self.media_player.is_playing():
                size = self.media_player.video_get_size(0)
                fps = self.media_player.get_fps()
                parts = []
                if size and size[0] and size[1]:
                    parts.append(f"{size[0]}x{size[1]}")
                if fps:
                    parts.append(f"{fps:.2f} fps")
                media = self.media_player.get_media()
                if media is not None:
                    tracks = media.tracks_get() if hasattr(media, 'tracks_get') else None
                    if tracks:
                        def fourcc_to_str(codec):
                            try:
                                return codec.to_bytes(4, 'little').decode('ascii', errors='ignore').strip().upper()
                            except Exception:
                                return ''
                        for track in tracks:
                            ttype = getattr(track, 'type', None)
                            if ttype == vlc.TrackType.video:
                                codec_str = fourcc_to_str(track.codec)
                                if codec_str:
                                    parts.append(f"Video: {codec_str}")
                            elif ttype == vlc.TrackType.audio:
                                codec_str = fourcc_to_str(track.codec)
                                if codec_str:
                                    parts.append(f"Audio: {codec_str}")
                self.format_label.setText("  \u2022  ".join(parts))
            else:
                self.format_label.setText("")
        except Exception:
            # Format probing is best-effort - never let it break the clock
            self.format_label.setText("")

    def update_signal_strength(self):
        """Poll Tvheadend's input status for tuner signal strength"""
        try:
            if not self.servers or not hasattr(self, 'server_combo'):
                return
            if self.media_player is None or not self.media_player.is_playing():
                self.signal_label.setText("")
                return
            server = self.servers[self.server_combo.currentIndex()]
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
            base_url = server['url']
            if not base_url.startswith(('http://', 'https://')):
                base_url = f"http://{base_url}"
            response = requests.get(f'{base_url}/api/status/inputs', auth=auth, timeout=3)
            if response.status_code != 200:
                self.signal_label.setText("")
                return
            entries = response.json().get('entries', [])
            active = [e for e in entries if e.get('signal') or e.get('snr')]
            if not active:
                self.signal_label.setText("")
                return
            entry = active[0]
            signal = entry.get('signal')
            snr = entry.get('snr')
            parts = []
            if signal is not None:
                # Tvheadend reports signal in 1/65535 units on some inputs, percent on others
                pct = signal / 655.35 if signal > 100 else signal
                parts.append(f"Signal {pct:.0f}%")
            if snr is not None:
                parts.append(f"SNR {snr}")
            self.signal_label.setText("  \u2022  ".join(parts))
        except Exception:
            self.signal_label.setText("")

    def refresh_epg_cache(self):
        """(Re)fetch the all-channel EPG data in the background and cache
        it, so opening the guide window can show it instantly next time
        instead of waiting on a fresh fetch."""
        if self.epg_thread is not None and self.epg_thread.isRunning():
            return  # a refresh is already in flight
        if not self.servers:
            return
        server = self.servers[self.server_combo.currentIndex()]

        self.epg_thread = QThread()
        self.epg_fetcher = EPGDataFetcher(server)
        self.epg_fetcher.moveToThread(self.epg_thread)
        self.epg_thread.started.connect(self.epg_fetcher.run)
        self.epg_fetcher.dataReady.connect(self._on_epg_cache_ready)
        self.epg_fetcher.finished.connect(self.epg_thread.quit)
        self.epg_thread.finished.connect(self.epg_fetcher.deleteLater)
        self.epg_thread.start()

    def _on_epg_cache_ready(self, channels, events_by_channel):
        self.epg_cache = {'channels': channels, 'events_by_channel': events_by_channel}
        # If the guide window is currently open, push the fresh data
        # straight into it too instead of leaving it showing stale data
        # until the next manual refresh.
        if self._epg_grid_dialog is not None:
            try:
                self._epg_grid_dialog._on_data_ready(channels, events_by_channel)
            except RuntimeError:
                pass

    def show_epg_grid(self):
        """Open the program guide: all channels + a scrollable timeline"""
        if not self.servers:
            self.statusbar.showMessage("No servers configured")
            return
        server = self.servers[self.server_combo.currentIndex()]

        # Reuse an already-open guide window instead of stacking duplicates
        if self._epg_grid_dialog is not None:
            try:
                self._epg_grid_dialog.close()
            except RuntimeError:
                pass
            self._epg_grid_dialog = None

        dialog = EPGGridDialog(server, self.theme, self)
        self._epg_grid_dialog = dialog
        dialog.finished.connect(lambda _: setattr(self, '_epg_grid_dialog', None))
        dialog.show()

        if self.epg_cache['channels']:
            # Instant display from cache, then refresh quietly in the
            # background so it stays reasonably up to date. Populating via
            # a zero-delay timer (rather than synchronously, right here)
            # lets Qt finish showing/laying out the new window first -
            # doing heavy widget population immediately after show() was
            # implicated in a hard Windows-only crash inside Qt5Core.dll.
            cached_channels = self.epg_cache['channels']
            cached_events = self.epg_cache['events_by_channel']

            def _populate_from_cache():
                try:
                    dialog._on_data_ready(cached_channels, cached_events)
                except RuntimeError:
                    pass  # dialog was closed again before this ran

            QTimer.singleShot(0, _populate_from_cache)
            self.refresh_epg_cache()
        else:
            # Nothing cached yet (e.g. very first EPG open right after
            # startup, before the background prefetch has finished) -
            # fall back to a normal fetch for this dialog directly.
            QTimer.singleShot(0, dialog.load_data)

    def play_channel_from_table(self, item):
        """Play channel from table selection"""
        row = item.row()
        channel_item = self.channel_list.item(row, 1)  # Get name column item
        channel_data = channel_item.data(Qt.UserRole)  # Original data is stored here
        self.play_channel_by_data(channel_data)

    def play_channel_by_data(self, channel_data):
        """Play channel using channel data"""
        if self.kodi_active:
            self.statusbar.showMessage("Kodi is running - live TV is paused until it is closed")
            return
        self._leave_file()
        screen = self.osd_screen
        if screen is not None and screen.key == 'mosaic' and \
                (channel_data or {}).get('uuid') not in [x['channel'].get('uuid') for x in screen.tiles]:
            self.close_osd_window()          # other transponder: the previews would need a second tuner
        try:
            self.current_channel_data = channel_data
            if channel_data and channel_data.get('name'):
                self.config['last_channel_name'] = channel_data.get('name')
                self.save_config()
            server = self.servers[self.server_combo.currentIndex()]
            server_url = server['url']
            print(f"Debug: Playing channel from server: {server_url}")
            
            # Create auth string if credentials exist
            auth_string = ''
            auth = None
            if server.get('username') or server.get('password'):
                auth = (server.get('username', ''), server.get('password', ''))
                auth_string = f"{server.get('username', '')}:{server.get('password', '')}@"
            
            # Use channel UUID directly from stored data
            channel_uuid = channel_data['uuid']
            
            if channel_uuid:
                # Create media URL with auth if needed
                if auth_string:
                    # Ensure server_url starts with http:// or https://
                    if not server_url.startswith(('http://', 'https://')):
                        server_url = f'http://{server_url}'
                    
                    # Insert auth string after http:// or https://
                    stream_url = server_url.replace('://', f'://{auth_string}')
                    stream_url = f'{stream_url}/stream/channel/{channel_uuid}'

                else:
                    if not server_url.startswith(('http://', 'https://')):
                        server_url = f'http://{server_url}'
                    stream_url = f'{server_url}/stream/channel/{channel_uuid}'
                print(f"Debug: Stream URL: {stream_url}")
                
                media = self.instance.media_new(stream_url)
                self.media_player.set_media(media)
                self.media_player.play()
                print(f"Debug: Started playback")
                self.statusbar.showMessage(f"Playing: {channel_data['name']}")
                if hasattr(self, 'favorites_menu'):
                    self.rebuild_favorites_menu()
                # give VLC a moment to report codec/resolution before showing the info OSD
                QTimer.singleShot(1500, lambda: self.osd_screen is None and self.show_osd('miniepg', 6000))
            else:
                print(f"Debug: Channel not found: {channel_data['name']}")
                self.statusbar.showMessage("Channel not found")
                
        except Exception as e:
            print(f"Debug: Error in play_channel: {str(e)}")
            self.statusbar.showMessage(f"Playback error: {str(e)}")

    def show_server_status(self):
        """Show server status dialog"""
        try:
            server = self.servers[self.server_combo.currentIndex()]
            dialog = ServerStatusDialog(server, self)
            dialog.show()
        except Exception as e:
            print(f"Debug: Error showing server status: {str(e)}")
            self.statusbar.showMessage("Error showing server status")

    def filter_channels(self, search_text):
        """Filter channel list based on search text"""
        search_text = search_text.lower()
        for row in range(self.channel_list.rowCount()):
            item = self.channel_list.item(row, 1)  # Get name column item
            if item:
                channel_name = item.text().lower()
                self.channel_list.setRowHidden(row, search_text not in channel_name)

    def check_hardware_acceleration(self):
        """Check and print which hardware acceleration method is being used"""
        if not self.media_player:
            return
            
        # This only works if a media is playing
        if not self.media_player.is_playing():
            return
            
        try:
            # Get media statistics - handle different VLC Python binding versions
            media = self.media_player.get_media()
            if not media:
                print("No media currently playing")
                return
                
            # Different versions of python-vlc have different APIs for get_stats
            try:
                # Newer versions (direct call)
                stats = media.get_stats()
                print("VLC Playback Statistics:")
                print(f"Decoded video blocks: {stats.decoded_video}")
                print(f"Displayed pictures: {stats.displayed_pictures}")
                print(f"Lost pictures: {stats.lost_pictures}")
            except TypeError:
                # Older versions (requiring a stats object parameter)
                stats = vlc.MediaStats()
                media.get_stats(stats)
                print("VLC Playback Statistics:")
                print(f"Decoded video blocks: {stats.decoded_video}")
                print(f"Displayed pictures: {stats.displayed_pictures}")
                print(f"Lost pictures: {stats.lost_pictures}")
            
            # Check if hardware decoding is enabled
            if hasattr(self.media_player, 'get_role'):
                print(f"Media player role: {self.media_player.get_role()}")
            
            # Try to get more detailed hardware acceleration info
            print("Hardware acceleration is active if you see 'Using ... for hardware decoding' in the logs above")
            print("For more details, run VLC with the same content and use:")
            print("Tools -> Messages -> Info to see which decoder is being used")
            
        except Exception as e:
            print(f"Error checking hardware acceleration: {e}")
            print(f"Traceback: {traceback.format_exc()}")



def _epg_text(value, fallback=''):
    """TVHeadend EPG text fields come either as a plain string or as
    {'eng': '...'} language dicts - normalize to a plain string."""
    if isinstance(value, dict):
        if value:
            return next(iter(value.values()))
        return fallback
    if value:
        return str(value)
    return fallback


# Layout constants for the all-channel EPG timeline grid
EPG_PX_PER_MIN = 4
EPG_ROW_HEIGHT = 44
EPG_CHANNEL_COL_WIDTH = 190
EPG_HEADER_HEIGHT = 36
EPG_WINDOW_HOURS = 48
EPG_NEWSPAPER_SLOT_MINUTES = 30


class SyncedScrollArea(QScrollArea):
    """A QScrollArea that forwards its own wheel events to another scroll
    area, so the channel column and the time ruler scroll together with
    the main program grid as if it were a single widget."""
    def __init__(self, sync_target_getter, parent=None):
        super().__init__(parent)
        self._sync_target_getter = sync_target_getter

    def wheelEvent(self, event):
        target = self._sync_target_getter()
        if target is not None:
            QApplication.sendEvent(target.viewport(), event)
        else:
            super().wheelEvent(event)


class EPGRulerWidget(QWidget):
    """Draws the hour/day timeline header above the program grid"""
    def __init__(self, window_start, total_minutes, theme, parent=None):
        super().__init__(parent)
        self.window_start = window_start
        self.total_minutes = total_minutes
        self.theme = theme
        self.setFixedHeight(EPG_HEADER_HEIGHT)
        self.setMinimumWidth(int(total_minutes * EPG_PX_PER_MIN))

    def set_theme(self, theme):
        self.theme = theme
        self.update()

    def set_window(self, window_start, total_minutes):
        self.window_start = window_start
        self.total_minutes = total_minutes
        self.setMinimumWidth(int(total_minutes * EPG_PX_PER_MIN))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(self.theme['header_bg']))
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)

        current = self.window_start.replace(minute=0, second=0, microsecond=0)
        end_time = self.window_start + timedelta(minutes=self.total_minutes)
        last_day = None
        while current <= end_time:
            x = (current - self.window_start).total_seconds() / 60 * EPG_PX_PER_MIN
            painter.setPen(QPen(QColor(self.theme['border'])))
            painter.drawLine(int(x), 0, int(x), EPG_HEADER_HEIGHT)
            painter.setPen(QColor(self.theme['text']))
            painter.drawText(int(x) + 4, EPG_HEADER_HEIGHT - 6, current.strftime('%H:%M'))
            if current.day != last_day:
                painter.setPen(QColor(self.theme['accent']))
                painter.drawText(int(x) + 4, 13, current.strftime('%a %d.%m'))
                last_day = current.day
            current += timedelta(hours=1)
        painter.end()


class EPGChannelColumn(QWidget):
    """Left column listing channel names/numbers, one row per channel,
    kept in vertical sync with the program grid."""
    def __init__(self, channels, theme, parent=None):
        super().__init__(parent)
        self.channels = channels
        self.theme = theme
        self.setFixedWidth(EPG_CHANNEL_COL_WIDTH)
        self.setMinimumHeight(max(1, len(channels)) * EPG_ROW_HEIGHT)

    def set_theme(self, theme):
        self.theme = theme
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        expose = event.rect()
        painter.fillRect(expose, QColor(self.theme['panel_bg']))
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        first_row = max(0, expose.top() // EPG_ROW_HEIGHT)
        last_row = min(len(self.channels) - 1, expose.bottom() // EPG_ROW_HEIGHT)
        for i in range(first_row, last_row + 1):
            ch = self.channels[i]
            y = i * EPG_ROW_HEIGHT
            bg = QColor(self.theme['alt_row']) if i % 2 else QColor(self.theme['panel_bg'])
            painter.fillRect(0, y, self.width(), EPG_ROW_HEIGHT, bg)
            painter.setPen(QPen(QColor(self.theme['border'])))
            painter.drawLine(0, y + EPG_ROW_HEIGHT, self.width(), y + EPG_ROW_HEIGHT)
            painter.setPen(QColor(self.theme['text']))
            number = ch.get('number')
            label = f"{number}  {ch.get('name', '')}" if number else ch.get('name', '')
            elided = metrics.elidedText(label, Qt.ElideRight, self.width() - 12)
            painter.drawText(8, y + EPG_ROW_HEIGHT // 2 + 4, elided)
        painter.end()


class EPGGridCanvas(QWidget):
    """Paints the actual program blocks: one row per channel, positioned
    and sized proportionally to their start/stop time along a shared
    timeline - the multi-channel EPG grid."""
    programClicked = pyqtSignal(dict, dict)  # event data, channel data

    def __init__(self, channels, events_by_channel, window_start, total_minutes, theme, parent=None):
        super().__init__(parent)
        self.channels = channels
        self.events_by_channel = events_by_channel
        self.window_start = window_start
        self.total_minutes = total_minutes
        self.theme = theme
        self.setMinimumSize(int(total_minutes * EPG_PX_PER_MIN), max(1, len(channels)) * EPG_ROW_HEIGHT)
        self._blocks = []  # (QRectF, event, channel) for hit-testing clicks
        # The currently visible viewport in canvas-local coordinates, kept
        # up to date by EPGGridDialog on every scroll. NOT the same as a
        # paintEvent's event.rect(): during scrolling, Qt often only
        # repaints a thin newly-revealed strip (it blits the rest), so
        # using event.rect() for "sticky" title positioning made titles
        # flicker/disappear/truncate depending on which sliver happened
        # to be exposed. This tracks the real, full visible area instead.
        self._visible_rect = QRect()

    def set_visible_rect(self, rect):
        self._visible_rect = rect

    def set_theme(self, theme):
        self.theme = theme
        self.update()

    def set_window(self, window_start, total_minutes):
        self.window_start = window_start
        self.total_minutes = total_minutes
        self.setMinimumSize(int(total_minutes * EPG_PX_PER_MIN), max(1, len(self.channels)) * EPG_ROW_HEIGHT)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        expose = event.rect()
        painter.fillRect(expose, QColor(self.theme['panel_bg']))
        self._blocks = [b for b in self._blocks if not expose.intersects(b[0].toRect())]

        now = datetime.now()
        window_end = self.window_start + timedelta(minutes=self.total_minutes)

        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        metrics = QFontMetrics(font)

        # Only touch the rows and time range Qt actually asked us to
        # redraw (expose), instead of iterating every channel/program in
        # the whole 48h window on every single scroll tick - that's what
        # was making this view sluggish compared to the table-based
        # newspaper view, which already only renders visible cells.
        first_row = max(0, expose.top() // EPG_ROW_HEIGHT)
        last_row = min(len(self.channels) - 1, expose.bottom() // EPG_ROW_HEIGHT)

        for row in range(first_row, last_row + 1):
            channel = self.channels[row]
            y = row * EPG_ROW_HEIGHT
            bg = QColor(self.theme['alt_row']) if row % 2 else QColor(self.theme['panel_bg'])
            painter.fillRect(expose.left(), y, expose.width(), EPG_ROW_HEIGHT, bg)
            painter.setPen(QPen(QColor(self.theme['border'])))
            painter.drawLine(expose.left(), y + EPG_ROW_HEIGHT, expose.right(), y + EPG_ROW_HEIGHT)

            events = self.events_by_channel.get(channel.get('uuid'), [])
            for ev in events:
                try:
                    ev_start = datetime.fromtimestamp(ev['start'])
                    ev_stop = datetime.fromtimestamp(ev['stop'])
                except (KeyError, TypeError, ValueError, OSError):
                    continue
                if ev_stop <= self.window_start or ev_start >= window_end:
                    continue
                clip_start = max(ev_start, self.window_start)
                clip_stop = min(ev_stop, window_end)
                x1 = (clip_start - self.window_start).total_seconds() / 60 * EPG_PX_PER_MIN
                x2 = (clip_stop - self.window_start).total_seconds() / 60 * EPG_PX_PER_MIN
                if x2 < expose.left() or x1 > expose.right():
                    continue  # entirely outside the exposed area - skip drawing it
                width = max(2, x2 - x1)
                rect = QRectF(x1, y + 2, width, EPG_ROW_HEIGHT - 4)

                is_now = ev_start <= now <= ev_stop
                block_color = QColor(self.theme['epg_now']) if is_now else QColor(self.theme['epg_future'])
                painter.setPen(QPen(QColor(self.theme['epg_border'])))
                painter.setBrush(QBrush(block_color))
                painter.drawRoundedRect(rect, 3, 3)

                title = _epg_text(ev.get('title'), 'No title')
                # Keep the title readable even when the program started
                # long before the visible/scrolled area: anchor the text
                # to whatever part of the block is actually on screen
                # right now (event.rect() is the currently-exposed area
                # in the same widget-local coordinates), instead of the
                # program's true (possibly off-screen) start position.
                sticky = self._visible_rect if not self._visible_rect.isEmpty() else expose
                visible_left = max(rect.left(), sticky.left())
                visible_right = min(rect.right(), sticky.right())
                text_rect = QRectF(visible_left + 6, rect.top(), max(0, visible_right - visible_left - 12), rect.height())
                painter.setPen(QColor(self.theme['text']))
                elided = metrics.elidedText(title, Qt.ElideRight, max(0, int(text_rect.width())))
                painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, elided)

                self._blocks.append((rect, ev, channel))

        if self.window_start <= now <= window_end:
            now_x = (now - self.window_start).total_seconds() / 60 * EPG_PX_PER_MIN
            painter.setPen(QPen(QColor(self.theme['now_line']), 2))
            painter.drawLine(int(now_x), 0, int(now_x), self.height())

        painter.end()

    def mousePressEvent(self, event):
        pos = event.pos()
        for rect, ev, channel in self._blocks:
            if rect.contains(pos):
                self.programClicked.emit(ev, channel)
                return
        super().mousePressEvent(event)


class ProgramInfoDialog(QDialog):
    """Popup shown when clicking a program block: details + quick actions"""
    def __init__(self, event_data, channel, server, main_window, parent=None):
        super().__init__(parent)
        self.event_data = event_data
        self.channel = channel
        self.server = server
        self.main_window = main_window
        self.setWindowTitle(_epg_text(event_data.get('title'), 'Program'))
        self.setModal(True)
        self.resize(420, 260)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = _epg_text(self.event_data.get('title'), 'Unknown title')
        subtitle = _epg_text(self.event_data.get('subtitle'), '')
        description = _epg_text(
            self.event_data.get('description'),
            _epg_text(self.event_data.get('summary'), ''))

        start_time = datetime.fromtimestamp(self.event_data['start']).strftime('%a %d.%m.  %H:%M')
        stop_time = datetime.fromtimestamp(self.event_data['stop']).strftime('%H:%M')

        title_label = QLabel(f"<b>{title}</b>")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        if subtitle:
            sub_label = QLabel(subtitle)
            sub_label.setWordWrap(True)
            layout.addWidget(sub_label)

        channel_label = QLabel(f"{self.channel.get('name', '')}  \u2022  {start_time} - {stop_time}")
        channel_label.setObjectName("serverLabel")
        layout.addWidget(channel_label)

        desc_label = QLabel(description or "No description available")
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignTop)
        layout.addWidget(desc_label, stretch=1)

        btn_layout = QHBoxLayout()
        play_btn = QPushButton("Play Channel")
        play_btn.clicked.connect(self.play_channel)
        record_btn = QPushButton("Schedule Recording")
        record_btn.clicked.connect(self.schedule_recording)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(play_btn)
        btn_layout.addWidget(record_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def play_channel(self):
        if self.main_window is not None:
            self.main_window.play_channel_by_data(self.channel)
        self.accept()
        # Also close the EPG guide window itself - having picked a
        # program to watch, the guide's own job here is done.
        epg_dialog = self.parent()
        if epg_dialog is not None:
            try:
                epg_dialog.close()
            except RuntimeError:
                pass

    def schedule_recording(self):
        try:
            auth = None
            if self.server.get('username') or self.server.get('password'):
                auth = (self.server.get('username', ''), self.server.get('password', ''))
            title = _epg_text(self.event_data.get('title'), 'Scheduled Recording')
            description = _epg_text(self.event_data.get('description'), '')
            conf_data = {
                "start": self.event_data['start'],
                "stop": self.event_data['stop'],
                "channel": self.event_data.get('channelUuid', self.channel.get('uuid')),
                "title": {"eng": title},
                "description": {"eng": description},
                "comment": "Scheduled via TVHplayer",
            }
            base_url = self.server['url']
            if not base_url.startswith(('http://', 'https://')):
                base_url = f"http://{base_url}"
            data = {'conf': json.dumps(conf_data)}
            response = requests.post(f'{base_url}/api/dvr/entry/create', data=data, auth=auth)
            if response.status_code == 200:
                QMessageBox.information(self, "Success", f"Recording scheduled for {title}")
            else:
                QMessageBox.warning(self, "Error", f"Failed to schedule recording: {response.text}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to schedule recording: {e}")


class EPGDataFetcher(QObject):
    """Fetches channels + paginated EPG events off the GUI thread, so a
    slow/loaded Tvheadend server doesn't freeze the whole app (Windows
    was popping up its "not responding, force quit?" dialog during the
    old blocking, synchronous multi-request fetch).

    Uses the worker-object + moveToThread pattern rather than
    subclassing QThread directly - a QThread subclass instantiated with
    a QObject parent was reliably crashing inside Qt5Core.dll on Windows
    (0xc0000409, same faulting offset every time), which this avoids."""
    dataReady = pyqtSignal(list, dict)
    error = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, server):
        super().__init__()
        self.server = server
        self._interrupted = False

    def request_interruption(self):
        self._interrupted = True

    def run(self):
        try:
            auth = None
            if self.server.get('username') or self.server.get('password'):
                auth = (self.server.get('username', ''), self.server.get('password', ''))
            base_url = self.server['url']
            if not base_url.startswith(('http://', 'https://')):
                base_url = f"http://{base_url}"

            # All channels
            ch_resp = requests.get(f'{base_url}/api/channel/grid?limit=10000', auth=auth, timeout=10)
            ch_entries = ch_resp.json().get('entries', [])
            channels = sorted(
                ch_entries,
                key=lambda c: (c.get('number') or float('inf'), (c.get('name') or '').lower())
            )

            # EPG events for ALL channels, paginated - a single "limit"
            # was getting exhausted well before the full time window when
            # there are many channels (a single 5000-event page might
            # only cover ~24h of combined listings).
            events = []
            offset = 0
            batch_size = 5000
            while True:
                if self._interrupted:
                    return
                epg_resp = requests.get(
                    f'{base_url}/api/epg/events/grid',
                    params={'start': offset, 'limit': batch_size},
                    auth=auth, timeout=15
                )
                batch = epg_resp.json().get('entries', [])
                events.extend(batch)
                if len(batch) < batch_size:
                    break
                offset += batch_size
                if offset >= 50000:  # generous safety cap against runaway loops
                    break

            if self._interrupted:
                return

            events_by_channel = {}
            for ev in events:
                uuid = ev.get('channelUuid')
                if not uuid:
                    continue
                events_by_channel.setdefault(uuid, []).append(ev)
            for uuid in events_by_channel:
                events_by_channel[uuid].sort(key=lambda e: e.get('start', 0))

            self.dataReady.emit(channels, events_by_channel)
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.finished.emit()


class EPGGridDialog(QDialog):
    """Program guide: all channels as rows against one
    shared, scrollable timeline (instead of one dialog per channel)."""
    def __init__(self, server, theme, main_window=None):
        super().__init__(main_window)
        self.server = server
        self.theme = theme
        self.main_window = main_window
        self.setWindowTitle(f"Program Guide - {server.get('name', '')}")
        self.setModal(False)
        self.resize(1050, 620)
        self.channels = []
        self.events_by_channel = {}
        self.window_start = datetime.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
        self.total_minutes = EPG_WINDOW_HOURS * 60
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        toolbar_layout = QHBoxLayout()
        self.prev_btn = QPushButton("\u25c0 6h")
        self.prev_btn.clicked.connect(lambda: self.scroll_by_hours(-6))
        self.now_btn = QPushButton("Now")
        self.now_btn.clicked.connect(self.jump_to_now)
        self.next_btn = QPushButton("6h \u25b6")
        self.next_btn.clicked.connect(lambda: self.scroll_by_hours(6))
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.load_data)

        # View toggle: Timeline (channels as rows) vs. Newspaper (channels
        # as columns, time running down the rows - the classic TV-guide page)
        self.view_toggle_group = QActionGroup(self)
        self.timeline_view_btn = QPushButton("Timeline")
        self.timeline_view_btn.setCheckable(True)
        self.timeline_view_btn.setChecked(True)
        self.timeline_view_btn.clicked.connect(lambda: self.set_view_mode('timeline'))
        self.newspaper_view_btn = QPushButton("Guide (Columns)")
        self.newspaper_view_btn.setCheckable(True)
        self.newspaper_view_btn.clicked.connect(lambda: self.set_view_mode('newspaper'))

        self.info_label = QLabel("Loading program guide...")
        self.info_label.setObjectName("serverLabel")

        toolbar_layout.addWidget(self.prev_btn)
        toolbar_layout.addWidget(self.now_btn)
        toolbar_layout.addWidget(self.next_btn)
        toolbar_layout.addWidget(self.refresh_btn)
        toolbar_layout.addSpacing(12)
        toolbar_layout.addWidget(self.timeline_view_btn)
        toolbar_layout.addWidget(self.newspaper_view_btn)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.info_label)
        layout.addLayout(toolbar_layout)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # --- Page 1: Timeline view (channels as rows) ---
        timeline_page = QWidget()
        grid_layout = QGridLayout(timeline_page)
        grid_layout.setSpacing(0)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        corner = QWidget()
        corner.setFixedSize(EPG_CHANNEL_COL_WIDTH, EPG_HEADER_HEIGHT)
        grid_layout.addWidget(corner, 0, 0)

        self.ruler = EPGRulerWidget(self.window_start, self.total_minutes, self.theme)
        self.ruler_scroll = SyncedScrollArea(lambda: self.grid_scroll, parent=self)
        self.ruler_scroll.setWidget(self.ruler)
        self.ruler_scroll.setFixedHeight(EPG_HEADER_HEIGHT)
        self.ruler_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ruler_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ruler_scroll.setWidgetResizable(False)
        self.ruler_scroll.setFrameShape(QFrame.NoFrame)
        grid_layout.addWidget(self.ruler_scroll, 0, 1)

        self.channel_column = EPGChannelColumn([], self.theme)
        self.channel_scroll = SyncedScrollArea(lambda: self.grid_scroll, parent=self)
        self.channel_scroll.setWidget(self.channel_column)
        self.channel_scroll.setFixedWidth(EPG_CHANNEL_COL_WIDTH)
        self.channel_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.channel_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.channel_scroll.setWidgetResizable(False)
        self.channel_scroll.setFrameShape(QFrame.NoFrame)
        grid_layout.addWidget(self.channel_scroll, 1, 0)

        self.canvas = EPGGridCanvas([], {}, self.window_start, self.total_minutes, self.theme)
        self.canvas.programClicked.connect(self.on_program_clicked)
        self.grid_scroll = QScrollArea()
        self.grid_scroll.setWidget(self.canvas)
        self.grid_scroll.setWidgetResizable(False)
        self.grid_scroll.setFrameShape(QFrame.NoFrame)
        grid_layout.addWidget(self.grid_scroll, 1, 1)

        grid_layout.setColumnStretch(1, 1)
        grid_layout.setRowStretch(1, 1)

        self.grid_scroll.horizontalScrollBar().valueChanged.connect(
            self.ruler_scroll.horizontalScrollBar().setValue)
        self.grid_scroll.verticalScrollBar().valueChanged.connect(
            self.channel_scroll.verticalScrollBar().setValue)
        self.grid_scroll.horizontalScrollBar().valueChanged.connect(self._update_canvas_visible_rect)
        self.grid_scroll.verticalScrollBar().valueChanged.connect(self._update_canvas_visible_rect)

        self.stack.addWidget(timeline_page)

        # --- Page 2: Newspaper view (channels as columns, time as rows) ---
        self.newspaper_table = QTableWidget()
        self.newspaper_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.newspaper_table.setSelectionMode(QTableWidget.NoSelection)
        self.newspaper_table.setWordWrap(True)
        self.newspaper_table.verticalHeader().setDefaultSectionSize(30)
        self.newspaper_table.horizontalHeader().setDefaultSectionSize(170)
        # Pixel-based scrolling so our time->offset math (used for "Now"
        # and the 6h prev/next buttons) lines up with the actual scrollbar
        self.newspaper_table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.newspaper_table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.newspaper_table.cellClicked.connect(self._on_newspaper_cell_clicked)
        self._newspaper_cell_events = {}
        self.stack.addWidget(self.newspaper_table)

    def _update_canvas_visible_rect(self):
        """Track the real, full visible viewport (in canvas-local
        coordinates) so paintEvent can keep program titles readable even
        when Qt only repaints a thin scrolled-in strip rather than the
        whole viewport."""
        if not hasattr(self, 'grid_scroll'):
            return
        h = self.grid_scroll.horizontalScrollBar().value()
        v = self.grid_scroll.verticalScrollBar().value()
        size = self.grid_scroll.viewport().size()
        rect = QRect(h, v, size.width(), size.height())
        self.canvas.set_visible_rect(rect)
        # Force a real repaint of the whole *visible* area on every scroll
        # tick. Qt's default optimization here is to blit already-painted
        # pixels to their new scrolled position and only repaint the
        # thin newly-revealed edge - which is wrong for us, since our
        # "sticky" title text needs to slide within a block on every
        # scroll step, not just when a block's edge is freshly exposed.
        # (Passing the rect keeps this limited to the visible viewport,
        # not the whole multi-day-wide canvas - the earlier culling
        # optimization is unaffected.)
        self.canvas.update(rect)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_canvas_visible_rect()

    def set_view_mode(self, mode):
        self.timeline_view_btn.setChecked(mode == 'timeline')
        self.newspaper_view_btn.setChecked(mode == 'newspaper')
        self.stack.setCurrentIndex(0 if mode == 'timeline' else 1)

    def apply_theme(self, theme):
        self.theme = theme
        self.ruler.set_theme(theme)
        self.channel_column.set_theme(theme)
        self.canvas.set_theme(theme)
        self.refresh_newspaper_table()

    def load_data(self):
        """Delegates to the main window's shared EPG cache/fetcher instead
        of running its own - this dialog no longer owns any background
        thread at all, which also means closing it is instant."""
        self.info_label.setText("Loading program guide...")
        self.refresh_btn.setEnabled(False)
        if self.main_window is not None:
            self.main_window.refresh_epg_cache()

    def _on_data_ready(self, channels, events_by_channel):
        self.refresh_btn.setEnabled(True)
        self.channels = channels
        self.events_by_channel = events_by_channel

        self.channel_column.channels = self.channels
        self.channel_column.setMinimumHeight(max(1, len(self.channels)) * EPG_ROW_HEIGHT)
        self.canvas.channels = self.channels
        self.canvas.events_by_channel = events_by_channel
        self.canvas.setMinimumSize(
            int(self.total_minutes * EPG_PX_PER_MIN), max(1, len(self.channels)) * EPG_ROW_HEIGHT
        )
        self.channel_column.update()
        self.canvas.update()
        self.refresh_newspaper_table()
        total_programs = sum(len(v) for v in events_by_channel.values())
        self.info_label.setText(f"{len(self.channels)} channels \u2022 {total_programs} programs")
        self.jump_to_now()
        self._update_canvas_visible_rect()

    def _on_data_error(self, message):
        self.refresh_btn.setEnabled(True)
        self.info_label.setText(f"Error loading guide: {message}")

    def refresh_newspaper_table(self):
        """Fill the newspaper-style grid: channels as columns, half-hour
        time slots as rows, programs spanning multiple rows via cell merge."""
        table = self.newspaper_table
        table.clearContents()
        table.setColumnCount(len(self.channels))
        table.setHorizontalHeaderLabels([c.get('name', '') for c in self.channels])

        num_slots = max(1, int(self.total_minutes // EPG_NEWSPAPER_SLOT_MINUTES))
        table.setRowCount(num_slots)
        row_labels = []
        last_day = None
        for i in range(num_slots):
            slot_time = self.window_start + timedelta(minutes=i * EPG_NEWSPAPER_SLOT_MINUTES)
            if slot_time.day != last_day:
                row_labels.append(slot_time.strftime('%a %H:%M'))
                last_day = slot_time.day
            else:
                row_labels.append(slot_time.strftime('%H:%M'))
        table.setVerticalHeaderLabels(row_labels)

        self._newspaper_cell_events = {}
        window_end = self.window_start + timedelta(minutes=self.total_minutes)

        for col, channel in enumerate(self.channels):
            events = self.events_by_channel.get(channel.get('uuid'), [])
            for ev in events:
                try:
                    ev_start = datetime.fromtimestamp(ev['start'])
                    ev_stop = datetime.fromtimestamp(ev['stop'])
                except (KeyError, TypeError, ValueError, OSError):
                    continue
                if ev_stop <= self.window_start or ev_start >= window_end:
                    continue
                clip_start = max(ev_start, self.window_start)
                clip_stop = min(ev_stop, window_end)
                start_row = int((clip_start - self.window_start).total_seconds() // 60 // EPG_NEWSPAPER_SLOT_MINUTES)
                minutes_span = (clip_stop - clip_start).total_seconds() / 60
                span = max(1, -(-int(minutes_span) // EPG_NEWSPAPER_SLOT_MINUTES))
                if start_row < 0 or start_row >= num_slots:
                    continue
                span = min(span, num_slots - start_row)

                title = _epg_text(ev.get('title'), 'No title')
                item = QTableWidgetItem(title)
                item.setToolTip(title)
                is_now = ev_start <= datetime.now() <= ev_stop
                bg = self.theme['epg_now'] if is_now else self.theme['epg_future']
                item.setBackground(QBrush(QColor(bg)))
                item.setForeground(QBrush(QColor(self.theme['text'])))
                table.setItem(start_row, col, item)
                if span > 1:
                    table.setSpan(start_row, col, span, 1)
                self._newspaper_cell_events[(start_row, col)] = (ev, channel)

    def _on_newspaper_cell_clicked(self, row, col):
        data = self._newspaper_cell_events.get((row, col))
        if data:
            event_data, channel = data
            self.on_program_clicked(event_data, channel)

    def jump_to_now(self):
        now = datetime.now()
        x = (now - self.window_start).total_seconds() / 60 * EPG_PX_PER_MIN
        target = max(0, int(x - 100))
        self.grid_scroll.horizontalScrollBar().setValue(target)

        row_height = self.newspaper_table.verticalHeader().defaultSectionSize()
        minutes_since_start = (now - self.window_start).total_seconds() / 60
        y = minutes_since_start / EPG_NEWSPAPER_SLOT_MINUTES * row_height
        self.newspaper_table.verticalScrollBar().setValue(max(0, int(y - row_height * 3)))

    def scroll_by_hours(self, hours):
        bar = self.grid_scroll.horizontalScrollBar()
        bar.setValue(bar.value() + int(hours * 60 * EPG_PX_PER_MIN))
        v_bar = self.newspaper_table.verticalScrollBar()
        rows = int(hours * 60 / EPG_NEWSPAPER_SLOT_MINUTES)
        v_bar.setValue(v_bar.value() + rows * self.newspaper_table.verticalHeader().defaultSectionSize())

    def on_program_clicked(self, event_data, channel):
        popup = ProgramInfoDialog(event_data, channel, self.server, self.main_window, self)
        popup.exec_()


class EPGDialog(QDialog):
    def __init__(self, channel_name, epg_data, server, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"EPG Guide - {channel_name}")
        self.setModal(False)
        self.resize(800, 500)
        self.server = server
        self.channel_name = channel_name
        self.setup_ui(epg_data)
        
    def setup_ui(self, epg_data):
        layout = QVBoxLayout(self)
        
        # Create list widget for EPG entries
        self.epg_list = QListWidget()
        layout.addWidget(self.epg_list)
        
        # Add EPG entries to list with record buttons
        for entry in epg_data:
            # Create widget to hold program info and record button
            item_widget = QWidget()
            item_layout = QHBoxLayout(item_widget)
            item_layout.setContentsMargins(5, 2, 5, 2)
            # Get start and stop times
            start_time = datetime.fromtimestamp(entry['start']).strftime('%H:%M')
            stop_time = datetime.fromtimestamp(entry['stop']).strftime('%H:%M')
            
            # Get title and description
            if isinstance(entry.get('title'), dict):
                title = entry['title'].get('eng', 'No title')
            else:
                title = str(entry.get('title', 'No title'))
                
            if isinstance(entry.get('description'), dict):
                description = entry['description'].get('eng', 'No description')
            else:
                description = str(entry.get('description', 'No description'))
                
                # Create label for program info
                info_text = f"{start_time} - {stop_time}: {title}"
                info_label = QLabel(info_text)
                info_label.setToolTip(description)
                item_layout.addWidget(info_label, stretch=1)
                
                # Create record button with unicode icon
                record_btn = QPushButton("⏺")  # Unicode record symbol
                record_btn.setFixedWidth(32)  # Make button smaller since it's just an icon
                record_btn.setFixedHeight(32)  # Make it square
                record_btn.setStyleSheet("""
                    QPushButton {
                        color: red;
                        font-size: 16px;
                        border: 1px solid #ccc;
                        border-radius: 16px;
                        padding: 0px;
                    }
                    QPushButton:hover {
                        background-color: #f0f0f0;
                    }
                    QPushButton:pressed {
                        background-color: #e0e0e0;
                    }
                """)
                record_btn.setToolTip("Schedule Recording")
                record_btn.clicked.connect(
                    lambda checked, e=entry: self.schedule_recording(e))
                item_layout.addWidget(record_btn)
                
                # Create list item and set custom widget
                list_item = QListWidgetItem(self.epg_list)
                list_item.setSizeHint(item_widget.sizeHint())
                self.epg_list.addItem(list_item)
                self.epg_list.setItemWidget(list_item, item_widget)
                try:
                    self.epg_list.addItem(list_item)
                    self.epg_list.setItemWidget(list_item, item_widget)
                except Exception as e:
                    print(f"Debug: Error processing EPG entry: {str(e)}")
                    print(f"Debug: Problematic entry: {entry}")
                    continue

        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
    def schedule_recording(self, entry):
        """Schedule a recording for the selected EPG entry"""
        try:
            print(f"Debug: Scheduling recording for: {entry.get('title', 'Unknown')}")
            
            # Create auth if needed
            auth = None
            if self.server.get('username') or self.server.get('password'):
                auth = (self.server.get('username', ''), self.server.get('password', ''))
            
            # Prepare recording request with proper language object structure
            conf_data = {
                "start": entry['start'],
                "stop": entry['stop'],
                "channel": entry['channelUuid'],
                "title": {
                    "eng": entry.get('title', 'Scheduled Recording')
                },
                "description": {
                    "eng": entry.get('description', '')
                },
                "comment": "Scheduled via TVHplayer"
            }
            
            # Convert to string format as expected by the API
            data = {'conf': json.dumps(conf_data)}
            print(f"Debug: Recording data: {data}")
            
            # Make recording request
            record_url = f'{self.server["url"]}/api/dvr/entry/create'
            print(f"Debug: Sending recording request to: {record_url}")
            
            response = requests.post(record_url, data=data, auth=auth)
            print(f"Debug: Recording response status: {response.status_code}")
            print(f"Debug: Recording response: {response.text}")
            
            if response.status_code == 200:
                QMessageBox.information(
                    self,
                    "Success",
                    f"Recording scheduled successfully for {entry.get('title', 'Unknown')}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "Error",
                    f"Failed to schedule recording: {response.text}"
                )
                
        except Exception as e:
            print(f"Debug: Error scheduling recording: {str(e)}")
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to schedule recording: {str(e)}"
            )

class RecordingStatusDialog(QDialog):
    def __init__(self, channel_name, file_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recording Status")
        self.setModal(False)  # Allow interaction with main window
        self.resize(400, 200)
        self.setup_ui(channel_name, file_path)
        
    def setup_ui(self, channel_name, file_path):
        layout = QVBoxLayout(self)
        
        # Channel name
        channel_label = QLabel(f"Recording: {channel_name}")
        channel_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(channel_label)
        
        # File path
        path_label = QLabel(f"Saving to: {file_path}")
        path_label.setWordWrap(True)
        layout.addWidget(path_label)
        
        # Duration
        self.duration_label = QLabel("Duration: 00:00:00")
        layout.addWidget(self.duration_label)
        
        # File size
        self.size_label = QLabel("File size: 0 MB")
        layout.addWidget(self.size_label)
        
        # Status message
        self.status_label = QLabel("Status: Recording")
        self.status_label.setStyleSheet("color: green;")
        layout.addWidget(self.status_label)
        
        # Stop button
        stop_btn = QPushButton("Stop Recording")
        stop_btn.clicked.connect(self.stop_requested)
        layout.addWidget(stop_btn)
        
        # Start time for duration calculation
        self.start_time = time.time()
        
    def update_status(self, file_size, is_stalled=False):
        """Update the dialog with current recording status"""
        # Update duration
        duration = int(time.time() - self.start_time)
        hours = duration // 3600
        minutes = (duration % 3600) // 60
        seconds = duration % 60
        self.duration_label.setText(f"Duration: {hours:02d}:{minutes:02d}:{seconds:02d}")
        
        # Update file size
        size_mb = file_size / (1024 * 1024)  # Convert to MB
        self.size_label.setText(f"File size: {size_mb:.2f} MB")
        
        # Update status message
        if is_stalled:
            self.status_label.setText("Status: Stalled - Attempting recovery")
            self.status_label.setStyleSheet("color: orange;")
        else:
            self.status_label.setText("Status: Recording")
            self.status_label.setStyleSheet("color: green;")
    
    def stop_requested(self):
        """Signal that user wants to stop recording"""
        self.accept()

def main():
    """Main entry point for the application"""
    try:
        # Force XCB instead of Wayland on Linux - this helps VLC's video
        # embedding work correctly there. Windows/macOS have no XCB
        # plugin at all, so setting this unconditionally broke every
        # Windows build ("Could not find the Qt platform plugin 'xcb'").
        if sys.platform.startswith('linux'):
            QCoreApplication.setAttribute(Qt.AA_X11InitThreads, True)
            os.environ["QT_QPA_PLATFORM"] = "xcb"
            # Window instance name. Without it Qt reads the program arguments back for every new window, which
            # crashed at random on start ('std::bad_alloc' in QCoreApplication::arguments)
            os.environ.setdefault('RESOURCE_NAME', 'tvhviewer')
        
        if sys.platform == 'win32':
            try:   # own taskbar identity instead of the one of python.exe
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('honeyx.tvhviewer')
            except Exception:
                pass
        app = QApplication(sys.argv)
        app.setApplicationName('TVHviewer')
        app.setDesktopFileName(os.environ.get('FLATPAK_ID', 'tvhviewer'))
        player = TVHeadendClient()
        for name in ('tvhviewer.png', 'tvhplayer.png'):
            logo = Path(player.icons_dir) / name
            if logo.exists():
                app.setWindowIcon(QIcon(str(logo)))
                player.setWindowIcon(QIcon(str(logo)))
                break
        player.show()
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Error starting application: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        sys.exit(1)

if __name__ == '__main__':
    main()