import pygame
import random
import math

class Renderer:
    def __init__(self, screen, width, height):
        self.screen = screen
        self.width = width
        self.height = height
        self.bg_color = [20, 20, 25]
        
        # Trails surface
        self.trails_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.trails_surface.fill((0, 0, 0, 0))
        
        # Screen shake
        self.shake_amount = 0
        self.shake_decay = 0.9
        self.shake_offset = pygame.Vector2(0, 0)
        
        # Particle System
        self.particles = []

    def emit_particles(self, pos, color, count=5, speed=3, lifetime=1.0):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            s = random.uniform(speed * 0.5, speed * 1.5)
            vel = pygame.Vector2(math.cos(angle) * s, math.sin(angle) * s)
            self.particles.append({
                "pos": pygame.Vector2(pos),
                "vel": vel,
                "color": list(color),
                "life": lifetime,
                "max_life": lifetime,
                "size": random.randint(2, 4)
            })

    def update_particles(self, dt):
        for p in self.particles[:]:
            p["life"] -= dt
            if p["life"] <= 0:
                self.particles.remove(p)
                continue
            p["pos"] += p["vel"]
            # Add slight friction to particles
            p["vel"] *= 0.98

    def resize(self, width, height):
        self.width = width
        self.height = height
        # Preserve old trails if possible, or just clear
        new_trails = pygame.Surface((width, height), pygame.SRCALPHA)
        new_trails.blit(self.trails_surface, (0, 0))
        self.trails_surface = new_trails

    def trigger_shake(self, amount):
        self.shake_amount += amount

    def update_shake(self):
        if self.shake_amount > 0.1:
            self.shake_offset = pygame.Vector2(
                random.uniform(-self.shake_amount, self.shake_amount),
                random.uniform(-self.shake_amount, self.shake_amount)
            )
            self.shake_amount *= self.shake_decay
        else:
            self.shake_offset = pygame.Vector2(0, 0)
            self.shake_amount = 0

    def draw(self, objects, cursor_pos, force_active, avg_velocity=0, joints=[]):
        self.update_shake()
        
        # Reactive Background
        # Shift background color slightly based on physics intensity
        intensity = min(avg_velocity / 1000.0, 1.0)
        target_bg = [
            int(20 + 30 * intensity),
            int(20 + 20 * intensity),
            int(25 + 40 * intensity)
        ]
        # Smooth color transition
        for i in range(3):
            self.bg_color[i] += (target_bg[i] - self.bg_color[i]) * 0.05

        # Accumulate trails on the dedicated surface with slight fade
        self.trails_surface.fill((0, 0, 0, 5), special_flags=pygame.BLEND_RGBA_SUB)
        
        # Clear main screen
        self.screen.fill(self.bg_color)
        
        # Update and draw particles
        # (Pass 1.0/60.0 as dt if not provided, but we should ideally pass dt to draw)
        # For now, let's use a fixed dt for simplification unless we change draw signature
        self.update_particles(1.0/60.0)
        for p in self.particles:
            alpha = int(255 * (p["life"] / p["max_life"]))
            p_color = p["color"] + [alpha]
            pygame.draw.circle(self.screen, p_color, (int(p["pos"].x + self.shake_offset.x), int(p["pos"].y + self.shake_offset.y)), p["size"])
        
        # Draw trails BEFORE objects
        self.screen.blit(self.trails_surface, self.shake_offset)
        
        # Draw Springs
        for joint in joints:
            if isinstance(joint, pymunk.DampedSpring):
                a = joint.a.position + joint.anchor_a
                b = joint.b.position + joint.anchor_b
                pygame.draw.line(self.screen, (100, 255, 100, 150), 
                                (int(a.x + self.shake_offset.x), int(a.y + self.shake_offset.y)), 
                                (int(b.x + self.shake_offset.x), int(b.y + self.shake_offset.y)), 2)
        
        for obj in objects:
            body = obj["body"]
            pos = body.position
            angle = math.degrees(body.angle)
            color = list(obj["shape"].color)
            alpha = obj["alpha"]
            
            # Draw trail point onto the trails surface
            # (Wait, if I draw trail points here, they won't show up until NEXT frame if I blit trails first).
            # So I should draw trail points, THEN blit trails, THEN draw objects? 
            # Or draw trail points during the loop, but blit trails before the loop? 
            # Let's draw trail points onto trails_surface, then draw objects on screen.
            
            velocity_mag = body.velocity.length
            if velocity_mag > 50:
                trail_color = color + [int(alpha * 0.2)]
                if obj["type"] == "circle":
                    pygame.draw.circle(self.trails_surface, trail_color, (int(pos.x), int(pos.y)), obj["radius"])
                else:
                    pygame.draw.circle(self.trails_surface, trail_color, (int(pos.x), int(pos.y)), obj["size"][0] // 2)

            # Draw glow for high velocity
            if velocity_mag > 300:
                glow_radius = int(50 * (velocity_mag / 1000))
                glow_radius = min(glow_radius, 100)
                glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
                glow_alpha = int(min(velocity_mag / 10, 80) * (alpha / 255))
                pygame.draw.circle(glow_surf, color + [glow_alpha], (glow_radius, glow_radius), glow_radius)
                self.screen.blit(glow_surf, (pos.x - glow_radius + self.shake_offset.x, pos.y - glow_radius + self.shake_offset.y), special_flags=pygame.BLEND_RGBA_ADD)

            # Draw the object itself
            draw_pos = (int(pos.x + self.shake_offset.x), int(pos.y + self.shake_offset.y))
            if obj["type"] == "circle":
                if alpha >= 255:
                    pygame.draw.circle(self.screen, color, draw_pos, obj["radius"])
                else:
                    fade_color = [int(c * (alpha / 255)) for c in color]
                    pygame.draw.circle(self.screen, fade_color, draw_pos, obj["radius"])
            else:
                size = obj["size"]
                poly_surf = pygame.Surface(size, pygame.SRCALPHA)
                rect = pygame.Rect(0, 0, size[0], size[1])
                pygame.draw.rect(poly_surf, color + [alpha], rect)
                rotated_surf = pygame.transform.rotate(poly_surf, -angle)
                rot_rect = rotated_surf.get_rect(center=draw_pos)
                self.screen.blit(rotated_surf, rot_rect)

        # Draw cursor if force is active
        if force_active:
            cursor_color = (255, 255, 255, 100)
            pygame.draw.circle(self.screen, cursor_color, (int(cursor_pos.x), int(cursor_pos.y)), 40, 2)
