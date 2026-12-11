class Fog:
    def __init__(self, pos_x, pos_y, dx, dy, speed):
        self.pos_x = pos_x
        self.pos_y = pos_y
        self.dir_x = dx
        self.dir_y = dy
        self.speed = speed
        self.net_id = None

    def run(self, dt, width, height):
        self.pos_x += self.dir_x * self.speed * dt
        self.pos_y += self.dir_y * self.speed * dt

        if self.pos_x > width or self.pos_y > height:
            self.dir_x *= -1
            self.dir_y *= -1
        if self.pos_x < 0 or self.pos_y < 0:
            self.dir_x *= -1
            self.dir_y *= -1
