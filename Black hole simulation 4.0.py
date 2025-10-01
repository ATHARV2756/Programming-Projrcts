import tkinter as tk
from tkinter import ttk
import math, random
from collections import deque


# ===================== Math helpers =====================
class Vec3:
    __slots__ = ("x","y","z")
    def __init__(self,x=0.0,y=0.0,z=0.0):
        self.x=float(x); self.y=float(y); self.z=float(z)
    def copy(self):
        return Vec3(self.x,self.y,self.z)
    def __add__(self,o):
        return Vec3(self.x+o.x,self.y+o.y,self.z+o.z)
    def __sub__(self,o):
        return Vec3(self.x-o.x,self.y-o.y,self.z-o.z)
    def __mul__(self,k:float):
        return Vec3(self.x*k,self.y*self.z*k)  # not used directly; keep simple
    __rmul__=__mul__
    def mag2(self):
        return self.x*self.x + self.y*self.y + self.z*self.z
    def mag(self):
        return math.sqrt(self.mag2())
    def norm(self):
        m=self.mag()
        return Vec3(self.x/m,self.y/m,self.z/m) if m!=0 else Vec3()

# Simple rotations for camera/orbits
def rot_y(v:Vec3, ang):
    s,c = math.sin(ang), math.cos(ang)
    return Vec3(c*v.x + s*v.z, v.y, -s*v.x + c*v.z)

def rot_x(v:Vec3, ang):
    s,c = math.sin(ang), math.cos(ang)
    return Vec3(v.x, c*v.y - s*v.z, s*v.y + c*v.z)

# ===================== Particles =====================
class Particle:
    __slots__=("pos","vel","id","trail_id","trail","color","alive","size")
    def __init__(self, pos:Vec3, vel:Vec3, color:str, trail_len:int, size:int=2):
        self.pos=pos; self.vel=vel; self.color=color; self.size=size
        self.trail=deque(maxlen=trail_len)
        self.id=None; self.trail_id=None; self.alive=True

# ===================== Simulator App =====================
class BlackHoleSim:
    def __init__(self, root):
        self.root = root
        root.title("Black Hole — Tkinter (Realistic 2D + Fake 3D)")

        # Layout
        self.left = ttk.Frame(root)
        self.left.grid(row=0, column=0, sticky="nsew")
        self.right = ttk.Frame(root, padding=10)
        self.right.grid(row=0, column=1, sticky="ns")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.left.rowconfigure(0, weight=1)
        self.left.columnconfigure(0, weight=1)

        # Canvas
        self.W,self.H = 1000, 720
        self.canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="black", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.cx,self.cy = self.W/2, self.H/2

        # Params
        self.G = 1.0
        self.mass = tk.DoubleVar(value=120.0)  # central mass
        self.num_particles = tk.IntVar(value=220)
        self.dt = tk.DoubleVar(value=0.22)
        self.trail_len = tk.IntVar(value=240)  # default longer trails
        self.running = False

        # Visual toggles
        self.enable_ring = tk.BooleanVar(value=True)
        self.fake3d = tk.BooleanVar(value=False)

        # Accretion ring params
        self.ring_radius = tk.DoubleVar(value=240.0)
        self.ring_thickness = tk.DoubleVar(value=42.0)
        self.ring_speed = tk.DoubleVar(value=0.9)   # deg/frame
        self.ring_incline = tk.DoubleVar(value=22.0) # disk tilt for fake 3D (deg)

        # Camera (for Fake 3D)
        self.cam_yaw = tk.DoubleVar(value=18.0)     # degrees
        self.cam_pitch = tk.DoubleVar(value=12.0)   # degrees
        self.cam_dist = tk.DoubleVar(value=700.0)   # pseudo distance for projection
        self.fov = tk.DoubleVar(value=600.0)        # perspective scale

        # State
        self.horizon_id=None
        self.ring_points=[]   # list of (id, depth) for draw mgmt
        self.star_bg_ids=[]
        self.particles=[]

        self._build_controls()
        self._draw_static_scene()
        self.reset_particles()

        # Key binds
        root.bind("<space>", lambda e: self.toggle())
        root.bind("r", lambda e: self.reset())
        root.bind("f", lambda e: self.fake3d_toggle())

        self._tick()

    # ---------------- UI ----------------
    def _build_controls(self):
        ttk.Label(self.right, text="Controls", font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w")
        # Mass
        ttk.Label(self.right, text="Mass (gravity)").grid(row=1, column=0, sticky="w")
        ttk.Scale(self.right, from_=40, to=300, variable=self.mass).grid(row=2, column=0, sticky="ew", pady=(0,6))
        # Particles
        ttk.Label(self.right, text="Particle count").grid(row=3, column=0, sticky="w")
        ttk.Scale(self.right, from_=60, to=600, variable=self.num_particles, command=lambda v: self._match_particle_count()).grid(row=4, column=0, sticky="ew", pady=(0,6))
        # Time step
        ttk.Label(self.right, text="Time step (dt)").grid(row=5, column=0, sticky="w")
        ttk.Scale(self.right, from_=0.05, to=0.5, variable=self.dt).grid(row=6, column=0, sticky="ew", pady=(0,6))
        # Trail length
        ttk.Label(self.right, text="Trail length").grid(row=7, column=0, sticky="w")
        ttk.Scale(self.right, from_=0, to=500, variable=self.trail_len, command=lambda v: self._update_trails()).grid(row=8, column=0, sticky="ew", pady=(0,6))

        # Accretion ring toggles
        ttk.Checkbutton(self.right, text="Show accretion ring", variable=self.enable_ring).grid(row=9, column=0, sticky="w", pady=(6,0))
        ttk.Label(self.right, text="Ring radius / thickness").grid(row=10, column=0, sticky="w")
        ttk.Scale(self.right, from_=120, to=360, variable=self.ring_radius).grid(row=11, column=0, sticky="ew")
        ttk.Scale(self.right, from_=10, to=80, variable=self.ring_thickness).grid(row=12, column=0, sticky="ew", pady=(0,6))
        ttk.Label(self.right, text="Ring speed (deg/frame)").grid(row=13, column=0, sticky="w")
        ttk.Scale(self.right, from_=0, to=3, variable=self.ring_speed).grid(row=14, column=0, sticky="ew", pady=(0,6))
        ttk.Label(self.right, text="Ring incline (deg)").grid(row=15, column=0, sticky="w")
        ttk.Scale(self.right, from_=0, to=90, variable=self.ring_incline).grid(row=16, column=0, sticky="ew", pady=(0,6))

        # Fake 3D
        ttk.Checkbutton(self.right, text="Fake 3D mode (F)", variable=self.fake3d).grid(row=17, column=0, sticky="w", pady=(6,0))
        ttk.Label(self.right, text="Camera yaw / pitch (deg)").grid(row=18, column=0, sticky="w")
        ttk.Scale(self.right, from_=-180, to=180, variable=self.cam_yaw).grid(row=19, column=0, sticky="ew")
        ttk.Scale(self.right, from_=-90, to=90, variable=self.cam_pitch).grid(row=20, column=0, sticky="ew")
        ttk.Label(self.right, text="Cam distance / FOV").grid(row=21, column=0, sticky="w")
        ttk.Scale(self.right, from_=400, to=1200, variable=self.cam_dist).grid(row=22, column=0, sticky="ew")
        ttk.Scale(self.right, from_=400, to=900, variable=self.fov).grid(row=23, column=0, sticky="ew")

        # Buttons
        btns = ttk.Frame(self.right)
        btns.grid(row=24, column=0, pady=10, sticky="ew")
        self.start_btn = ttk.Button(btns, text="▶ Start", command=self.toggle)
        self.start_btn.grid(row=0, column=0, padx=(0,6))
        ttk.Button(btns, text="⟲ Reset", command=self.reset).grid(row=0, column=1)

        self.right.columnconfigure(0, weight=1)

    # ---------------- Scene ----------------
    def _draw_static_scene(self):
        self.canvas.delete("all")
        self.star_bg_ids.clear(); self.ring_points.clear(); self.horizon_id=None

        # Stars
        for _ in range(240):
            x = random.randint(0, self.W); y = random.randint(0, self.H)
            b = random.randint(110, 200)
            self.star_bg_ids.append(self.canvas.create_oval(x,y,x+1,y+1, fill=f"#{b:02x}{b:02x}{b:02x}", outline=""))

        # Horizon
        r_s = self._schwarzschild_radius()
        self.horizon_id = self.canvas.create_oval(self.cx-r_s, self.cy-r_s, self.cx+r_s, self.cy+r_s, fill="black", outline="#6a00ff")

    def _schwarzschild_radius(self):
        # Scale visual radius with mass; tuned for nice look
        return max(10.0, 0.7 * self.mass.get())

    # ---------------- Particles ----------------
    def reset_particles(self):
        # Clear particles from canvas
        for p in self.particles:
            if p.id: self.canvas.delete(p.id)
            if p.trail_id: self.canvas.delete(p.trail_id)
        self.particles.clear()

        # Make particles in a band
        N = int(self.num_particles.get())
        Rmin = self._schwarzschild_radius()*1.8
        Rmax = min(self.W, self.H)*0.48
        for _ in range(N):
            theta = random.uniform(0, 2*math.pi)
            r = random.uniform(Rmin, Rmax)
            z = 0.0 if not self.fake3d.get() else random.uniform(-40, 40)
            pos = Vec3(self.cx + r*math.cos(theta), self.cy + r*math.sin(theta), z)
            # circular-ish speed
            vmag = math.sqrt(self.G*self.mass.get() / r)
            # base tangential direction in XY
            vx = -vmag*math.sin(theta); vy = vmag*math.cos(theta)
            vz = 0.0 if not self.fake3d.get() else random.uniform(-0.3,0.3)
            color = self._color_by_radius(r)
            p = Particle(pos, Vec3(vx,vy,vz), color, int(self.trail_len.get()))
            # create canvas items
            p.id = self.canvas.create_oval(0,0,0,0, fill=color, outline="")
            p.trail_id = self.canvas.create_line(0,0,0,0, fill=self._trail_color(color), width=1, smooth=True)
            self.particles.append(p)

        # Build accretion ring (as orbiting glow particles)
        self._build_ring_particles()

    def _color_by_radius(self, r):
        if r < self.ring_radius.get()*0.7:
            return "#fff6cc"  # pale yellow
        elif r < self.ring_radius.get()*0.95:
            return "#ffd27a"  # warm
        else:
            return "#ff8c3a"  # orange

    def _trail_color(self, base_hex):
        # dim the base color slightly
        try:
            r=int(base_hex[1:3],16); g=int(base_hex[3:5],16); b=int(base_hex[5:7],16)
            r=max(0,int(r*0.6)); g=max(0,int(g*0.6)); b=max(0,int(b*0.8))
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return "#66aaff"

    def _build_ring_particles(self):
        # delete old ring points
        for iid,_ in self.ring_points:
            self.canvas.delete(iid)
        self.ring_points.clear()

        if not self.enable_ring.get():
            return

        # Create a set of luminous points forming a disk; they will rotate
        R = self.ring_radius.get(); T = int(self.ring_thickness.get())
        # density increases with circumference
        count = int(2.8*math.pi*R/12)
        for i in range(count):
            a = (2*math.pi*i)/count
            rr = R + random.uniform(-T/2, T/2)
            x = self.cx + rr*math.cos(a)
            y = self.cy + rr*math.sin(a)
            col = random.choice(["#ff9a3a","#ffc04d","#ffd88a","#ffffff"])  # hot spots
            iid = self.canvas.create_oval(x-1,y-1,x+1,y+1, fill=col, outline="")
            self.ring_points.append((iid, 0.0))  # depth not used in 2D

    def _update_trails(self):
        L = int(self.trail_len.get())
        for p in self.particles:
            p.trail = deque(p.trail, maxlen=L)

    def _match_particle_count(self):
        target = int(self.num_particles.get())
        cur = len(self.particles)
        if target == cur: return
        if target < cur:
            for p in self.particles[target:]:
                self.canvas.delete(p.id); self.canvas.delete(p.trail_id)
            self.particles = self.particles[:target]
        else:
            add = target-cur
            for _ in range(add):
                theta = random.uniform(0, 2*math.pi)
                r = random.uniform(self._schwarzschild_radius()*1.8, min(self.W,self.H)*0.48)
                pos = Vec3(self.cx + r*math.cos(theta), self.cy + r*math.sin(theta), 0.0)
                vmag = math.sqrt(self.G*self.mass.get()/r)
                vel = Vec3(-vmag*math.sin(theta), vmag*math.cos(theta), 0.0)
                color = self._color_by_radius(r)
                p=Particle(pos, vel, color, int(self.trail_len.get()))
                p.id = self.canvas.create_oval(0,0,0,0, fill=color, outline="")
                p.trail_id = self.canvas.create_line(0,0,0,0, fill=self._trail_color(color), width=1, smooth=True)
                self.particles.append(p)

    # ---------------- Simulation Loop ----------------
    def toggle(self):
        self.running = not self.running
        self.start_btn.configure(text="⏸ Pause" if self.running else "▶ Start")

    def reset(self):
        self.running = False
        the_text = "▶ Start"
        self.start_btn.configure(text=the_text)
        self._draw_static_scene()
        self.reset_particles()

    def fake3d_toggle(self):
        self.fake3d.set(not self.fake3d.get())
        self.reset()

    def _tick(self):
        if self.running:
            self._step_physics()
            self._redraw()
        self._animate_ring()
        self.root.after(16, self._tick)  # ~60 fps best-effort

    def _step_physics(self):
        dt = float(self.dt.get())
        M = float(self.mass.get())
        r_s = self._schwarzschild_radius()

        alive=[]
        for p in self.particles:
            # Vector from center
            dx = p.pos.x - self.cx; dy = p.pos.y - self.cy; dz = p.pos.z
            r2 = dx*dx + dy*dy + (dz*dz if self.fake3d.get() else 0.0)
            r = math.sqrt(max(1e-9, r2))
            if r <= r_s:
                # absorbed
                self.canvas.delete(p.id); self.canvas.delete(p.trail_id)
                continue
            # acceleration toward center
            a_mag = -self.G * M / r2
            ax = a_mag * (dx / r)
            ay = a_mag * (dy / r)
            az = a_mag * (dz / r) if self.fake3d.get() else 0.0
            # integrate (semi-implicit Euler for stability)
            p.vel.x += ax*dt; p.vel.y += ay*dt; p.vel.z += az*dt
            p.pos.x += p.vel.x*dt; p.pos.y += p.vel.y*dt; p.pos.z += p.vel.z*dt

            # wrap if too far (keep scene populated)
            if p.pos.x < -100 or p.pos.x > self.W+100 or p.pos.y < -100 or p.pos.y > self.H+100:
                theta = random.uniform(0, 2*math.pi)
                R = min(self.W,self.H)*0.48
                p.pos = Vec3(self.cx + R*math.cos(theta), self.cy + R*math.sin(theta), 0.0)
                vmag = math.sqrt(self.G*M/R)
                p.vel = Vec3(-vmag*math.sin(theta), vmag*math.cos(theta), 0.0)
                p.trail.clear()

            # record trail (world XY)
            p.trail.append((p.pos.x, p.pos.y, p.pos.z))
            alive.append(p)
        self.particles = alive

    # ---------------- Rendering ----------------
    def _project(self, world:Vec3):
        # Camera at (0,0,+cam_dist) looking toward origin; rotate world by yaw,pitch first
        # Convert canvas-centered coordinates to camera space around origin
        w = Vec3(world.x - self.cx, world.y - self.cy, world.z)
        w = rot_y(w, math.radians(self.cam_yaw.get()))
        w = rot_x(w, math.radians(self.cam_pitch.get()))
        zc = self.cam_dist.get() - w.z  # camera forward
        if zc <= 1: zc = 1
        scale = self.fov.get()/zc
        sx = self.cx + w.x*scale
        sy = self.cy + w.y*scale
        depth = zc
        return sx, sy, depth, scale

    def _redraw(self):
        if self.fake3d.get():
            # depth sort by camera depth (larger zc -> farther) so draw far first
            drawlist=[]
            for p in self.particles:
                sx,sy,depth,scale = self._project(p.pos)
                drawlist.append((depth, p, sx, sy, max(1, int(p.size*scale*0.8))))
            drawlist.sort(reverse=True)  # far to near
            for depth,p,sx,sy,size in drawlist:
                self.canvas.coords(p.id, sx-size, sy-size, sx+size, sy+size)
                # project trail
                if len(p.trail)>=2:
                    flat=[]
                    for (x,y,z) in p.trail:
                        tx,ty,_,_= self._project(Vec3(x,y,z))
                        flat.extend([tx,ty])
                    self.canvas.coords(p.trail_id, *flat)
        else:
            # simple 2D draw
            for p in self.particles:
                x,y = p.pos.x, p.pos.y
                self.canvas.coords(p.id, x-2, y-2, x+2, y+2)
                if len(p.trail)>=2:
                    flat=[]
                    for (tx,ty,_) in p.trail:
                        flat.extend([tx,ty])
                    self.canvas.coords(p.trail_id, *flat)

    def _animate_ring(self):
        if not self.enable_ring.get():
            # hide ring points if disabled
            for iid,_ in self.ring_points:
                self.canvas.itemconfigure(iid, state='hidden')
            return
        else:
            for iid,_ in self.ring_points:
                self.canvas.itemconfigure(iid, state='normal')

        # rotate ring points around center; apply inclination if fake3d
        speed = math.radians(self.ring_speed.get())
        inc = math.radians(self.ring_incline.get())
        for idx,(iid,_) in enumerate(self.ring_points):
            # get current screen position
            x1,y1,x2,y2 = self.canvas.coords(iid)
            # reconstruct approx center
            x=(x1+x2)/2; y=(y1+y2)/2
            # compute vector from center
            dx = x - self.cx; dy = y - self.cy
            # rotate in XY
            nx = dx*math.cos(speed) - dy*math.sin(speed)
            ny = dx*math.sin(speed) + dy*math.cos(speed)
            # inclination: squash y to mimic tilt (for fake 3D)
            if self.fake3d.get():
                ny *= math.cos(inc)
            nx += self.cx; ny += self.cy
            self.canvas.coords(iid, nx-1, ny-1, nx+1, ny+1)

# -------------------- Main --------------------
def main():
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names(): style.theme_use("vista")
        elif "clam" in style.theme_names(): style.theme_use("clam")
    except Exception:
        pass
    app = BlackHoleSim(root)
    root.mainloop()

if __name__ == "__main__":
    main()
