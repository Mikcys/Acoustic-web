import numpy as np


class AcousticProcessor:
    """Stateful processor that mirrors the desktop app decision logic."""

    def __init__(self, tolerance: int = 2, buffer_size: int = 12) -> None:
        self.tolerance = tolerance
        self.buffer_size = buffer_size
        self.decision_buffer: list[int] = []

    def set_tolerance(self, value: int) -> None:
        self.tolerance = int(value)

    def get_delay(self, data: np.ndarray) -> int:
        vol = float(np.abs(data).max())
        if vol < 0.035:
            return 999

        ch1 = data[:, 0]
        ch2 = data[:, 1]

        # Highlight transients to make lag detection less sensitive to echo tails.
        ch1_diff = np.diff(ch1, prepend=0)
        ch2_diff = np.diff(ch2, prepend=0)

        correlation = np.correlate(ch1_diff, ch2_diff, mode="full")
        center = len(correlation) // 2
        delay = int(np.argmax(correlation) - center)
        return abs(delay)

    def process_frame(self, data: np.ndarray) -> dict:
        if data.ndim != 2 or data.shape[1] < 2:
            raise ValueError("Expected audio data with shape [samples, 2].")

        delay = self.get_delay(data)
        vol = float(np.abs(data).max())

        current_frame_good = delay <= self.tolerance and vol > 0.03
        self.decision_buffer.append(1 if current_frame_good else 0)
        if len(self.decision_buffer) > self.buffer_size:
            self.decision_buffer.pop(0)

        confidence = (
            sum(self.decision_buffer) / len(self.decision_buffer)
            if self.decision_buffer
            else 0.0
        )
        active = confidence > 0.7

        return {
            "status": f'{"ACTIVE" if active else "MUTED"} (Conf: {confidence * 100:.0f}%)',
            "active": active,
            "delay": delay if delay < 50 else 50,
            "volume": vol,
            "confidence": confidence,
            "tolerance": self.tolerance,
        }
