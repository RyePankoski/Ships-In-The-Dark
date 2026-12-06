class TacticalMapState:


    def __init__(self):
        self.is_open = False
        self.markers = []
        self.marker_mode = None

    @property
    def placing(self):
        return self.marker_mode is not None

    def toggle(self):
        self.is_open = not self.is_open
        self.marker_mode = None

    def close(self):
        self.is_open = False

    def start_marker(self):
        self.marker_mode = 'PICK'

    def choose_shape(self, shape):
        self.marker_mode = shape.upper()

    def cancel_marker(self):
        self.marker_mode = None

    def place(self, marker):
        if marker is None:
            return False
        self.markers.append(marker)
        self.marker_mode = None
        return True

    def clear_markers(self):
        self.markers.clear()
