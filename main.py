import pygame
import sys
import math
from input_manager import InputManager
from physics_engine import PhysicsEngine
from renderer import Renderer
from audio_manager import AudioManager

def main():
    pygame.init()
    
    # Screen setup - Fullscreen with VSync
    # Screen setup - Resizable for user flexibility
    width, height = 1280, 720
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE | pygame.DOUBLEBUF, vsync=1)
    pygame.display.set_caption("Physics Sandbox Toy")
    
    clock = pygame.time.Clock()
    input_mgr = InputManager()
    physics = PhysicsEngine(width, height)
    renderer = Renderer(screen, width, height)
    audio = AudioManager()
    
    mode = "Normal"
    running = True
    
    # Button states for single-press detection
    last_buttons = [0] * 12
    last_hat = (0, 0)
    
    # Cursor for attract/repel (projected point)
    cursor_pos = pygame.Vector2(width // 2, height // 2)
    cursor_speed = 15
    
    # Spring Linker state
    last_spawned_obj = None
    
    fade_all = False
    
    print("Physics Sandbox Toy Started.")
    print("A: Spawn Ball, B: Spawn Box, X: Explosion, Y: Clear")
    print("D-Pad L/R: Cycle Modes, LS: Gravity Direction, RS: Force Cursor")
    
    # Spawn initial objects
    for _ in range(10):
        physics.spawn_ball(random.randint(width//4, 3*width//4), random.randint(height//4, height//2))
        physics.spawn_box(random.randint(width//4, 3*width//4), random.randint(height//4, height//2))
    
    while running:
        dt = clock.tick(60) / 1000.0
        if dt > 0.1: dt = 0.1 # Cap dt for stability
        
        # 1. Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.VIDEORESIZE:
                width, height = event.w, event.h
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE | pygame.DOUBLEBUF, vsync=1)
                physics.resize(width, height)
                renderer.resize(width, height)
        
        input_mgr.update()
        
        # 2. Input Handling
        # Gravity direction from LS
        ls = input_mgr.left_stick
        gravity_base = 900
        # Gravity magnitude from RT/LT (non-linear curve)
        # RT increases, LT decreases
        rt_val = input_mgr.right_trigger
        lt_val = input_mgr.left_trigger
        
        # Gravity strength multiplier: 1.0 is default, up to 5.0 with RT, down to 0.1 with LT
        grav_strength_scale = 1.0 + (rt_val * 4.0) - (lt_val * 0.9)
        
        if ls.length() > 0.1:
            gravity_vec = ls.normalize() * gravity_base * grav_strength_scale
        else:
            # Default fallback if no stick input or in deadzone
            gravity_vec = pygame.Vector2(0, 1) * gravity_base * grav_strength_scale
            
        # Mode multipliers
        if mode == "Low Gravity":
            gravity_vec *= 0.2
            
        # Pymunk takes tuple/Vec2d
        # If Vortex mode, we use grav_tuple to pass the center of the vortex
        if mode == "Vortex":
            grav_tuple = (cursor_pos.x, cursor_pos.y)
        else:
            grav_tuple = (gravity_vec.x, gravity_vec.y)

        # Right Stick Controls Force Cursor
        rs = input_mgr.right_stick
        if rs.length() > 0.1:
            cursor_pos += rs * cursor_speed
            # Clamp to screen
            cursor_pos.x = max(0, min(width, cursor_pos.x))
            cursor_pos.y = max(0, min(height, cursor_pos.y))
            
            # Apply force
            # Pull if stick is pushed up or stay neutral, Push if pushed down significantly
            is_repel = rs.y > 0.5 
            if mode != "Vortex": # Force cursor used for attract/repel in other modes
                physics.attract_repel(cursor_pos, rs.length(), is_repel)
            
        physics.update_mouse(cursor_pos)

        # Buttons
        # A: Spawn Ball (0)
        if input_mgr.get_button_down(0) and not last_buttons[0]:
            new_obj = physics.spawn_ball(cursor_pos.x, cursor_pos.y) # Spawn at cursor
            if input_mgr.get_button_down(5) and last_spawned_obj:
                physics.create_spring(last_spawned_obj, new_obj)
            last_spawned_obj = new_obj
            input_mgr.set_rumble(0.1, 0, 50)
            
        # B: Spawn Box (1)
        if input_mgr.get_button_down(1) and not last_buttons[1]:
            new_obj = physics.spawn_box(cursor_pos.x, cursor_pos.y)
            if input_mgr.get_button_down(5) and last_spawned_obj:
                physics.create_spring(last_spawned_obj, new_obj)
            last_spawned_obj = new_obj
            input_mgr.set_rumble(0.1, 0, 50)
            
        # X: Explosive Impulse (2)
        if input_mgr.get_button_down(2) and not last_buttons[2]:
            physics.apply_explosive_impulse()
            renderer.trigger_shake(20)
            renderer.emit_particles(cursor_pos, (255, 255, 255), count=30, speed=10)
            audio.play_shatter(1.0)
            input_mgr.set_rumble(0.5, 0.5, 300)
            
        # Magneto Grab (R3 / Stick Click - Button 9)
        if input_mgr.get_button_down(9) and not last_buttons[9]:
            physics.grab_object(cursor_pos)
        elif not input_mgr.get_button_down(9) and last_buttons[9]:
            physics.release_object()
            
        # Y: Smooth Clear (3)
        if input_mgr.get_button_down(3) and not last_buttons[3]:
            fade_all = True
            
        # Mode Cycling (D-Pad Hat)
        hat = input_mgr.get_dpad()
        if hat[0] != 0 and last_hat[0] == 0:
            mode = input_mgr.cycle_mode(hat[0])
            print(f"Mode: {mode}")
            
        # Update last states
        num_buttons = input_mgr.get_button_count()
        if len(last_buttons) < num_buttons:
            last_buttons.extend([0] * (num_buttons - len(last_buttons)))
            
        for i in range(num_buttons):
            last_buttons[i] = input_mgr.get_button_down(i)
        last_hat = hat

        # Start Button: Hard Reset (Button 7)
        if input_mgr.get_button_down(7) and not last_buttons[7]:
            physics.reset()
            # Clear trails
            renderer.trails_surface.fill((0, 0, 0, 0))
            # Recenter cursor
            cursor_pos = pygame.Vector2(width // 2, height // 2)
            mode = "Normal"
            fade_all = False
            print("Simulation Reset")

        # 3. Physics & Effects Logic
        if fade_all:
            physics.fade_out_all()
            if not physics.objects:
                fade_all = False

        # Slow Motion (LB Bumper - Button 4)
        time_scale = 1.0
        if input_mgr.get_button_down(4):
            time_scale = 0.2
            
        physics.update(dt * time_scale, grav_tuple, mode)
        
        # Handle collision events for rumble/shake/particles/audio
        for evt in physics.collision_events:
            intensity = min(evt["impulse"] / 2000.0, 1.0)
            renderer.trigger_shake(intensity * 5)
            renderer.emit_particles(evt["pos"], (200, 200, 255), count=int(intensity * 10))
            audio.play_thud(intensity)
            # Rumble scales with time_scale to feel more "dreamy"
            input_mgr.set_rumble(intensity * 0.2 * time_scale, 0, int(intensity * 100))
        physics.collision_events.clear()
        
        # 4. Rendering
        avg_v = getattr(physics, "avg_velocity", 0)
        # Hack to pass joints to renderer: attach them to the objects list or pass physics directly
        renderer.draw(physics.objects, cursor_pos, rs.length() > 0.1, avg_velocity=avg_v, joints=physics.joints)
        
        # Optional FPS Debug (Small, subtle)
        if input_mgr.get_button_down(8): # Back/Select button
            fps = int(clock.get_fps())
            font = pygame.font.SysFont("Arial", 18)
            fps_surf = font.render(f"FPS: {fps} | Mode: {mode}", True, (100, 100, 100))
            screen.blit(fps_surf, (20, 20))
            
        pygame.display.flip()

    pygame.quit()
    sys.exit()

import random # used inside main loop occasionally for spawns
if __name__ == "__main__":
    main()
