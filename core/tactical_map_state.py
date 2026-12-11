class TacticalMapState:


    def __init__(self):
        self.is_open = False

    def toggle(self):
        self.is_open = not self.is_open

    def close(self):
        self.is_open = False
