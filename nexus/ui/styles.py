"""Cohesive NEXUS graphite/cyan/purple desktop theme."""
APP_STYLE = r"""
QWidget { background: #080d15; color: #dce9f7; font-family: 'Segoe UI', 'Inter', sans-serif; font-size: 10pt; }
QMainWindow { background: #080d15; }
QFrame#Sidebar { background: #0b111b; border-right: 1px solid #1b2938; }
QFrame#Topbar { background: #0a111b; border-bottom: 1px solid #1c2a3b; }
QFrame#Panel, QFrame.Panel { background: #0e1622; border: 1px solid #1d2b3b; border-radius: 14px; }
QFrame#MetricCard { background: #101a28; border: 1px solid #1d2b3b; border-radius: 12px; }
QLabel { background: transparent; }
QLabel.Heading { color: #f1f7ff; font-size: 19pt; font-weight: 650; }
QLabel.Subheading { color: #8ea6bf; font-size: 9pt; }
QLabel.MetricValue { color: #effbff; font-size: 21pt; font-weight: 700; }
QLabel.MetricTitle { color: #7992ab; font-size: 8pt; font-weight: 600; letter-spacing: 1px; }
QLabel.Accent { color: #4adcf4; }
QLabel.Muted { color: #8297ad; }
QPushButton { background: #142134; border: 1px solid #263a50; border-radius: 9px; padding: 9px 14px; color: #dce9f7; font-weight: 600; }
QPushButton:hover { background: #1a2d45; border-color: #35bfdc; }
QPushButton:pressed { background: #123a4b; }
QPushButton:checked { background: #123749; border-color: #42d8ef; color: #baf7ff; }
QPushButton#PrimaryButton { background: #087f9a; border: 1px solid #20c1dc; color: white; }
QPushButton#PrimaryButton:hover { background: #0c9ab5; }
QPushButton#DangerButton { background: #351b28; border-color: #74334c; color: #ffabbf; }
QPushButton.NavButton { text-align: left; padding: 11px 13px; border: 1px solid transparent; background: transparent; color: #9ab0c7; }
QPushButton.NavButton:hover { background: #111c2a; border-color: #1e3346; color: #e9f7ff; }
QPushButton.NavButton:checked { background: #102938; border-color: #17627a; color: #57e4fb; }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { background: #0b1320; border: 1px solid #24384d; border-radius: 8px; padding: 8px 10px; selection-background-color: #127d98; }
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox QAbstractItemView { background: #101a28; border: 1px solid #26384c; selection-background-color: #124055; }
QSlider::groove:horizontal { background: #233449; height: 5px; border-radius: 2px; }
QSlider::handle:horizontal { background: #46d8ef; width: 15px; margin: -5px 0; border-radius: 7px; }
QCheckBox { spacing: 9px; color: #bfd0e1; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #38526b; border-radius: 4px; background: #0b1320; }
QCheckBox::indicator:checked { background: #19a8c0; border-color: #52e1f4; }
QListWidget { background: #0b1320; border: 1px solid #213448; border-radius: 10px; padding: 5px; }
QListWidget::item { padding: 10px; border-radius: 7px; }
QListWidget::item:selected { background: #123849; color: #c9f8ff; }
QProgressBar { background: #162334; border: 0; border-radius: 5px; height: 9px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #27c4dd; border-radius: 5px; }
QScrollArea { border: 0; }
QToolTip { background: #101a28; color: #e5f0fb; border: 1px solid #2c4259; padding: 5px; }
QMessageBox, QFileDialog, QDialog { background: #0c1420; }
"""
