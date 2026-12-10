class Fog:
    def __init__(self, pos_x, pos_y, dx, dy, speed):
        self.pos_x = pos_x
        self.pos_y = pos_y
        self.dx = dx
        self.dy = dy
        self.speed = speed

    def run(self, dt, width, height):
        self.pos_x += self.dx * self.speed * dt
        self.pos_y += self.dy * self.speed * dt

        if self.pos_x > width or self.pos_y > height:
            self.dx *= -1
            self.dy *= -1
        if self.pos_x < 0 or self.pos_y < 0:
            self.dx *= -1
            self.dy *= -1
