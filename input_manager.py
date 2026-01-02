import pygame

class InputManager:
    def __init__(self):
        pygame.joystick.init()
        self.joystick = None
        self.deadzone = 0.1
        self.smoothing = 0.15
        
        # Current smoothed values
        self.left_stick = pygame.Vector2(0, 0)
        self.right_stick = pygame.Vector2(0, 0)
        self.left_trigger = 0.0
        self.right_trigger = 0.0
        
        # Raw physics mode
        self.physics_mode_idx = 0
        self.physics_modes = ["Normal", "Low Gravity", "Chaotic", "Vortex"]
        
        self.find_joystick()

    def find_joystick(self):
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            print(f"Controller detected: {self.joystick.get_name()}")
        else:
            print("No controller detected!")

    def update(self):
        if not self.joystick:
            self.find_joystick()
            return

        # Raw axis reads
        # Left Stick: Axis 0 (X), 1 (Y)
        # Right Stick: Axis 3 (X), 4 (Y) - Standard Xbox mapping
        # Triggers: Axis 2 (LT), 5 (RT)
        
        num_axes = self.joystick.get_numaxes()
        lx = self.joystick.get_axis(0) if num_axes > 0 else 0.0
        ly = self.joystick.get_axis(1) if num_axes > 1 else 0.0
        rx = self.joystick.get_axis(3) if num_axes > 3 else 0.0
        ry = self.joystick.get_axis(4) if num_axes > 4 else 0.0
        lt_raw = self.joystick.get_axis(2) if num_axes > 2 else -1.0
        rt_raw = self.joystick.get_axis(5) if num_axes > 5 else -1.0
        
        lt = (lt_raw + 1) / 2.0  # Normalized 0-1
        rt = (rt_raw + 1) / 2.0  # Normalized 0-1

        # Apply deadzone
        ls = pygame.Vector2(lx, ly)
        if ls.length() < self.deadzone:
            ls = pygame.Vector2(0, 0)
            
        rs = pygame.Vector2(rx, ry)
        if rs.length() < self.deadzone:
            rs = pygame.Vector2(0, 0)

        # Smooth interpolation
        self.left_stick += (ls - self.left_stick) * self.smoothing
        self.right_stick += (rs - self.right_stick) * self.smoothing
        self.left_trigger += (lt - self.left_trigger) * self.smoothing
        self.right_trigger += (rt - self.right_trigger) * self.smoothing

    def get_button_down(self, button_idx):
        if self.joystick and button_idx < self.joystick.get_numbuttons():
            return self.joystick.get_button(button_idx)
        return False

    def get_button_count(self):
        if self.joystick:
            return self.joystick.get_numbuttons()
        return 0

    def get_dpad(self):
        if self.joystick and self.joystick.get_numhats() > 0:
            return self.joystick.get_hat(0)
        return (0, 0)

    def cycle_mode(self, direction):
        self.physics_mode_idx = (self.physics_mode_idx + direction) % len(self.physics_modes)
        return self.physics_modes[self.physics_mode_idx]

    def set_rumble(self, low_freq, high_freq, duration):
        if self.joystick:
            try:
                self.joystick.rumble(low_freq, high_freq, duration)
            except:
                pass # Rumble might not be supported on all drivers
