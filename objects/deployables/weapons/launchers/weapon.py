class Weapon:
    ammo = 0
    cooldown = 0
    cooling_down = False
    timer = 0
    kind = ''

    def __init__(self, ammo, cooldown, kind):
        self.ammo = ammo
        self.max_ammo = ammo
        self.cooldown = cooldown
        self.kind = kind

    def run(self, dt):
        self.run_timer(dt)

    def run_timer(self, dt):
        if self.cooling_down:
            self.timer += dt

        if self.timer > self.cooldown:
            self.cooling_down = False
            self.timer = 0


    def can_fire(self):
        if self.ammo <= 0:
            return False
        if self.cooling_down:
            return False
        return True

    def fire(self):
        self.ammo -= 1
        self.cooling_down = True
