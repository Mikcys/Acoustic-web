import sys
import numpy as np
import sounddevice as sd
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QLabel, QProgressBar, QWidget, QSlider
from PyQt6.QtCore import Qt, QThread, pyqtSignal

# --- CONFIGURATION ---
# Replace these IDs with the ones from your sd.query_devices() list
MIC_ID = 1
VB_CABLE_ID = 6

class AudioWorker(QThread):
    status_changed = pyqtSignal(str)
    level_changed = pyqtSignal(float)
    delay_changed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.tolerance = 2
        self.is_running = True
        # Smoothing Buffer to prevent flickering
        self.decision_buffer = [] 
        self.buffer_size = 12 

    def get_delay(self, data):
        vol = np.abs(data).max()
        if vol < 0.035: # Ignore the quiet room background noise
            return 999 

        ch1, ch2 = data[:, 0], data[:, 1]
        
        # Transient Enhancement: highlights the 'starts' of words to ignore echoes
        ch1_diff = np.diff(ch1, prepend=0)
        ch2_diff = np.diff(ch2, prepend=0)
        
        # Cross-correlation to find the time lag between microphones
        correlation = np.correlate(ch1_diff, ch2_diff, mode='full')
        center = len(correlation) // 2
        delay = np.argmax(correlation) - center
        return abs(delay)

    def audio_callback(self, indata, outdata, frames, time, status):
        delay = self.get_delay(indata)
        vol = np.abs(indata).max()
        
        # 1. Determine if THIS frame is centered (Good)
        current_frame_good = (delay <= self.tolerance and vol > 0.03)
        
        # 2. Update the Decision Buffer
        self.decision_buffer.append(1 if current_frame_good else 0)
        if len(self.decision_buffer) > self.buffer_size:
            self.decision_buffer.pop(0)

        # 3. Confidence Logic: Only UNMUTE if > 70% of recent frames are good
        confidence = sum(self.decision_buffer) / len(self.decision_buffer) if self.decision_buffer else 0
        
        self.level_changed.emit(vol)
        self.delay_changed.emit(delay if delay < 50 else 50)

        if confidence > 0.7:
            outdata[:] = indata
            self.status_changed.emit(f"ACTIVE (Conf: {confidence*100:.0f}%)")
        else:
            outdata.fill(0)
            self.status_changed.emit(f"MUTED (Conf: {confidence*100:.0f}%)")

    def run(self):
        # Set to 48000 to match your Windows Sound Settings
        with sd.Stream(device=(MIC_ID, VB_CABLE_ID),
                       channels=2, samplerate=48000,
                       blocksize=1024,
                       callback=self.audio_callback):
            while self.is_running:
                self.msleep(100)

class AcousticShieldApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Acoustic Wall")
        self.setFixedSize(400, 300)

        # UI Layout
        layout = QVBoxLayout()
        
        self.status_label = QLabel("Initializing...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 18px; font-weight: bold; color: gray;")
        
        self.dist_label = QLabel("Delay (Angle Offset): 0")
        
        # Visual Meter for Angle
        self.delay_bar = QProgressBar()
        self.delay_bar.setRange(0, 20)
        self.delay_bar.setTextVisible(False)

        # Sensitivity Slider
        layout.addWidget(QLabel("Shield Sensitivity (Tolerance):"))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(1, 10)
        self.slider.setValue(2)
        self.slider.valueChanged.connect(self.update_tolerance)
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.dist_label)
        layout.addWidget(self.delay_bar)
        layout.addWidget(self.slider)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Start the Audio Thread
        self.worker = AudioWorker()
        self.worker.status_changed.connect(self.update_status)
        self.worker.delay_changed.connect(self.update_delay_ui)
        self.worker.start()

    def update_status(self, status):
        self.status_label.setText(status)
        if "ACTIVE" in status:
            self.status_label.setStyleSheet("color: green; font-size: 18px; font-weight: bold;")
        else:
            self.status_label.setStyleSheet("color: red; font-size: 18px; font-weight: bold;")

    def update_delay_ui(self, val):
        self.delay_bar.setValue(val)
        self.dist_label.setText(f"Delay (Angle Offset): {val}")

    def update_tolerance(self, val):
        self.worker.tolerance = val

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AcousticShieldApp()
    window.show()
    sys.exit(app.exec())