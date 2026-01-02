import pymunk
import random
import pygame

class PhysicsEngine:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.space = pymunk.Space()
        self.space.gravity = (0, 900)
        self.space.damping = 0.9  # Juicy feel
        
        self.objects = []
        self.boundaries = []
        self.create_boundaries()
        
        # Collision handler for effects
        self.space.on_collision(post_solve=self.post_solve)
        
        self.collision_events = []
        self.joints = []
        
        # Magneto Grab
        self.mouse_body = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        self.grab_joint = None

    def post_solve(self, arbiter, space, data):
        # Capture strong collisions for haptics/shake
        impulse = arbiter.total_impulse.length
        if impulse > 500:
            pos = arbiter.contact_point_set.points[0].point_a
            self.collision_events.append({"impulse": impulse, "pos": pos})
            
            # Check for shattering
            for shape in arbiter.shapes:
                obj = self.get_obj_by_shape(shape)
                if obj and obj.get("is_glass") and impulse > 1500:
                    self.shatter(obj)

    def get_obj_by_shape(self, shape):
        for obj in self.objects:
            if obj["shape"] == shape:
                return obj
        return None

    def shatter(self, obj):
        if obj["body"].space is None: return
        pos = obj["body"].position
        self.space.remove(obj["body"], obj["shape"])
        obj["alpha"] = 0 # Mark for removal
        
        # Spawn shards (small triangles/boxes)
        # For simplicity, just spawn 4 tiny balls as shards
        for _ in range(4):
            shard_pos = pos + (random.uniform(-10, 10), random.uniform(-10, 10))
            self.spawn_ball(shard_pos.x, shard_pos.y, radius=random.randint(5, 8), mass=0.2)

    def create_boundaries(self):
        # Remove old boundaries if they exist
        if self.boundaries:
            self.space.remove(*self.boundaries)
            self.boundaries = []

        static_lines = [
            pymunk.Segment(self.space.static_body, (0, 0), (self.width, 0), 5), # top
            pymunk.Segment(self.space.static_body, (0, self.height), (self.width, self.height), 5), # bottom
            pymunk.Segment(self.space.static_body, (0, 0), (0, self.height), 5), # left
            pymunk.Segment(self.space.static_body, (self.width, 0), (self.width, self.height), 5), # right
        ]
        for line in static_lines:
            line.elasticity = 0.5
            line.friction = 0.5
            self.space.add(line)
            self.boundaries.append(line)

    def resize(self, width, height):
        self.width = width
        self.height = height
        self.create_boundaries()

    def spawn_ball(self, x, y, radius=None, mass=1):
        if radius is None:
            radius = random.randint(15, 25)
        moment = pymunk.moment_for_circle(mass, 0, radius)
        body = pymunk.Body(mass, moment)
        body.position = x, y
        shape = pymunk.Circle(body, radius)
        shape.elasticity = 0.4
        shape.friction = 0.6
        shape.color = self.get_random_color()
        self.space.add(body, shape)
        self.objects.append({
            "body": body, 
            "shape": shape, 
            "type": "circle", 
            "radius": radius, 
            "alpha": 255,
            "lifetime": random.uniform(15, 30), # Average lifetime in seconds
            "is_glass": False
        })
        return self.objects[-1]

    def spawn_box(self, x, y):
        mass = 1.5
        size = random.randint(30, 50)
        moment = pymunk.moment_for_box(mass, (size, size))
        body = pymunk.Body(mass, moment)
        body.position = x, y
        shape = pymunk.Poly.create_box(body, (size, size))
        shape.elasticity = 0.3
        shape.friction = 0.7
        shape.color = self.get_random_color()
        self.space.add(body, shape)
        self.objects.append({
            "body": body, 
            "shape": shape, 
            "type": "poly", 
            "size": (size, size), 
            "alpha": 255,
            "lifetime": random.uniform(15, 30),
            "is_glass": random.random() < 0.3 # 30% are glass
        })
        if self.objects[-1]["is_glass"]:
            shape.color = (200, 230, 255) # Glassy blue
        return self.objects[-1]

    def get_random_color(self):
        # Soft color palette
        colors = [
            (150, 200, 255), (255, 150, 150), (150, 255, 150),
            (255, 200, 150), (200, 150, 255), (150, 255, 255)
        ]
        return random.choice(colors)

    def apply_explosive_impulse(self):
        # Explosion from center
        center = (self.width / 2, self.height / 2)
        for obj in self.objects:
            body = obj["body"]
            diff = body.position - center
            if diff.length > 0.1:
                v = diff.normalized() * 5000
                body.apply_impulse_at_local_point((v.x, v.y))

    def attract_repel(self, pos, force_mag, is_repel):
        # pos is target point, force_mag is stick intensity (0 to 1)
        # is_repel: True if we should push away
        v_pos = pymunk.Vec2d(pos.x, pos.y)
        for obj in self.objects:
            body = obj["body"]
            dist_vec = v_pos - body.position
            dist = dist_vec.length
            if dist > 1:
                direction = dist_vec.normalized()
                if is_repel: direction *= -1
                strength = 3000000 * force_mag / (dist + 50)
                force = direction * strength
                # Convert to tuple for pymunk
                body.apply_force_at_world_point((force.x, force.y), body.position)

    def update(self, dt, gravity_vec, mode):
        # Handle chaotic mode noise
        if mode == "Chaotic":
            for obj in self.objects:
                noise = pymunk.Vec2d(random.uniform(-300, 300), random.uniform(-300, 300))
                obj["body"].apply_force_at_local_point(noise)

        self.space.gravity = gravity_vec
        self.space.step(dt)
        
        # Handle lifetime and fading
        self.avg_velocity = 0
        if self.objects:
            total_v = 0
            for obj in self.objects:
                obj["lifetime"] -= dt
                total_v += obj["body"].velocity.length
                
                if obj["lifetime"] <= 0:
                    obj["alpha"] -= 5
                elif obj["lifetime"] < 3: # Fast fade near end
                    obj["alpha"] = int(255 * (obj["lifetime"] / 3.0))

            self.avg_velocity = total_v / len(self.objects)
            
            # Vortex Mode logic
            if mode == "Vortex":
                vortex_center = pymunk.Vec2d(gravity_vec[0], gravity_vec[1]) # We'll pass cursor pos as gravity_vec for Vortex
                for obj in self.objects:
                    body = obj["body"]
                    r_vec = body.position - vortex_center
                    dist = r_vec.length
                    if dist > 10:
                        # Centripetal force
                        pull_force = r_vec.normalized() * -2000000 / (dist/50 + 1)
                        # Tangential swirl force
                        swirl_force = pymunk.Vec2d(-r_vec.y, r_vec.x).normalized() * 1000000 / (dist/100 + 1)
                        body.apply_force_at_world_point(pull_force + swirl_force, body.position)

            # Final cleanup of dead objects
            for obj in self.objects:
                if obj["alpha"] <= 0:
                    if obj["body"].space is not None:
                        try:
                            self.space.remove(obj["body"], obj["shape"])
                        except:
                            pass
        
        # Cleanup objects that are fading out or dead
        self.objects = [obj for obj in self.objects if obj["alpha"] > 0]

    def reset(self):
        # Remove all objects
        for obj in self.objects:
            if obj["body"].space is not None:
                self.space.remove(obj["body"], obj["shape"])
        self.objects = []
        
        # Reset gravity to default
        self.space.gravity = (0, 900)
        
        # Recreate boundaries (ensures clean state)
        self.create_boundaries()
        
        # Clear collision events
        self.collision_events = []
        
        # Clear joints
        for j in self.joints:
            self.space.remove(j)
        self.joints = []

    def fade_out_all(self):
        for obj in self.objects:
            obj["alpha"] -= 5 # Decrement alpha for rendering
            if obj["alpha"] < 0:
                obj["alpha"] = 0

    def grab_object(self, pos):
        if self.grab_joint:
            self.release_object()
            
        self.mouse_body.position = (pos.x, pos.y)
        # Find object under point
        info = self.space.point_query_nearest((pos.x, pos.y), 0, pymunk.ShapeFilter())
        if info and info.shape and not info.shape.body.body_type == pymunk.Body.STATIC:
            body = info.shape.body
            self.grab_joint = pymunk.DampedSpring(self.mouse_body, body, (0, 0), body.world_to_local((pos.x, pos.y)), rest_length=0, stiffness=2000, damping=200)
            self.space.add(self.grab_joint)
            return True
        return False

    def release_object(self):
        if self.grab_joint:
            self.space.remove(self.grab_joint)
            self.grab_joint = None

    def update_mouse(self, pos):
        self.mouse_body.position = (pos.x, pos.y)

    def create_spring(self, obj_a, obj_b):
        if obj_a and obj_b:
            joint = pymunk.DampedSpring(
                obj_a["body"], obj_b["body"], (0,0), (0,0), 
                rest_length=50, stiffness=500, damping=50
            )
            self.space.add(joint)
            self.joints.append(joint)
            return joint
        return None
