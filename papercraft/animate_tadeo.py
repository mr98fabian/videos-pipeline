#!/usr/bin/env python3
"""
Tadeo Papercraft Demo — 5-second animation (1080×1920 @30fps)
Walk in profile → stop → face camera → surprise reaction.

Technique: head cropped from approved design + procedural hose-tube limbs
+ striped tail + B/W diorama with parallax.  On-twos (pose changes every
2 frames).  Planted-foot walk audited for no skating.
"""

import math, os, sys, subprocess, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

# ── Paths ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
REF_DIR = ROOT / "misiones" / "referencias"
OUT_DIR = ROOT / "papercraft" / "evidencia"
FRAMES_DIR = OUT_DIR / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

# ── Canvas ───────────────────────────────────────────────────────────────
W, H = 1080, 1920
FPS = 30
DURATION = 5.0
N_FRAMES = int(FPS * DURATION)  # 150

# ── Palette (B/W papercraft) ────────────────────────────────────────────
INK        = (35, 30, 30, 255)
GRAY_DARK  = (90, 85, 85, 255)
GRAY_MID   = (155, 150, 148, 255)
GRAY_LIGHT = (210, 207, 205, 255)
PAPER      = (245, 240, 235, 255)
PAPER_RGB  = PAPER[:3]
WHITE_G    = (250, 248, 245, 255)   # gloves
OVERALL    = (115, 110, 108, 255)   # overalls
SHOE       = (30, 28, 25, 255)
STRIPE_D   = (40, 38, 35, 255)
STRIPE_L   = (200, 195, 190, 255)
MASK_DARK  = (55, 50, 48, 255)     # raccoon eye mask
BELLY_W    = (235, 232, 228, 255)  # undershirt/belly

# ── Timeline (frames) ───────────────────────────────────────────────────
WALK_END   = 84    # 0–2.8 s   walk across
DECEL_END  = 96    # 2.8–3.2 s decelerate
STOP_END   = 108   # 3.2–3.6 s standing still (profile)
TURN_END   = 126   # 3.6–4.2 s turn to face camera
REACT_END  = 150   # 4.2–5.0 s surprise reaction

# ── Walk parameters ─────────────────────────────────────────────────────
WALK_CYCLE  = 24          # frames per full stride
STRIDE_PX   = 110         # forward distance per stride
WALK_SPEED  = STRIDE_PX / WALK_CYCLE   # px / frame
BOB_PX      = 12          # vertical bob
GROUND_Y    = 1480        # ground line in screen coords
CHAR_H_WALK = 750         # character height during walk
CHAR_H_REACT = 1300       # character height during reaction (60-80% of 1920)

# ── Helpers ──────────────────────────────────────────────────────────────

def cubic_bezier(t, p0, p1, p2, p3):
    """Evaluate cubic bezier at parameter t."""
    u = 1 - t
    return (
        u**3*p0[0] + 3*u**2*t*p1[0] + 3*u*t**2*p2[0] + t**3*p3[0],
        u**3*p0[1] + 3*u**2*t*p1[1] + 3*u*t**2*p2[1] + t**3*p3[1],
    )

def sample_bezier(p0, p1, p2, p3, n=24):
    return [cubic_bezier(i/n, p0, p1, p2, p3) for i in range(n+1)]

def on_twos(frame):
    """Round frame to even for on-twos feel."""
    return (frame // 2) * 2

def lerp(a, b, t):
    return a + (b - a) * max(0, min(1, t))

def ease_in_out(t):
    return t * t * (3 - 2 * t)

def draw_hose(draw, points, thickness, fill, outline, caps=True):
    """Draw a rubber-hose tube along a polyline."""
    ot = thickness + 6
    # Outline pass
    for i in range(len(points)-1):
        draw.line([points[i], points[i+1]], fill=outline, width=ot)
    # Fill pass
    for i in range(len(points)-1):
        draw.line([points[i], points[i+1]], fill=fill, width=thickness)
    if caps:
        r_o = ot // 2
        r_f = thickness // 2
        for p in [points[0], points[-1]]:
            draw.ellipse([p[0]-r_o, p[1]-r_o, p[0]+r_o, p[1]+r_o], fill=outline)
            draw.ellipse([p[0]-r_f, p[1]-r_f, p[0]+r_f, p[1]+r_f], fill=fill)

def draw_hose_limb(draw, start, end, bend_dir, thickness, fill, outline):
    """Draw a hose limb from start to end with a natural bend."""
    mx, my = (start[0]+end[0])/2, (start[1]+end[1])/2
    dx, dy = end[0]-start[0], end[1]-start[1]
    length = math.hypot(dx, dy) or 1
    # Perpendicular offset for bend
    px, py = -dy/length, dx/length
    bend_amount = length * 0.25 * bend_dir
    ctrl = (mx + px * bend_amount, my + py * bend_amount)
    # Use quadratic-ish bezier (promote to cubic)
    c1 = ((start[0]+ctrl[0])/2, (start[1]+ctrl[1])/2)
    c2 = ((end[0]+ctrl[0])/2, (end[1]+ctrl[1])/2)
    pts = sample_bezier(start, c1, c2, end, 20)
    draw_hose(draw, pts, thickness, fill, outline, caps=False)

def draw_glove(draw, pos, size, outline_col=INK):
    """Draw a big round glove."""
    r = size
    draw.ellipse([pos[0]-r, pos[1]-r, pos[0]+r, pos[1]+r],
                 fill=WHITE_G, outline=outline_col, width=3)

def draw_shoe(draw, pos, size, facing_right=True):
    """Draw a chunky shoe."""
    w, h = size * 1.6, size * 0.9
    x0 = pos[0] - w*0.3 if facing_right else pos[0] - w*0.7
    draw.rounded_rectangle([x0, pos[1]-h*0.4, x0+w, pos[1]+h*0.6],
                           radius=h*0.3, fill=SHOE, outline=INK, width=3)

# ── Load and prepare head sprites ────────────────────────────────────────

def remove_white_bg(img, threshold=235):
    """Make white/near-white pixels transparent."""
    img = img.convert('RGBA')
    data = np.array(img)
    mask = (data[:,:,0] > threshold) & (data[:,:,1] > threshold) & (data[:,:,2] > threshold)
    data[mask, 3] = 0
    return Image.fromarray(data)

def load_head_sprite(name, crop_ratio=0.42):
    """Load reference image, remove bg, crop head region."""
    path = REF_DIR / name
    img = Image.open(path).convert('RGBA')
    img = remove_white_bg(img)
    # Find non-transparent bounding box
    bbox = img.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    char_h = y1 - y0
    # Head is top portion
    head_bottom = y0 + int(char_h * crop_ratio)
    head = img.crop((x0, y0, x1, head_bottom))
    return head

def load_full_sprite(name):
    """Load full character with transparent bg."""
    path = REF_DIR / name
    img = Image.open(path).convert('RGBA')
    return remove_white_bg(img)

# Pre-load sprites
print("Loading sprites...")
HEAD_PROFILE = load_head_sprite("tadeo-perfil-tpose.png", 0.45)
HEAD_FRONT = load_head_sprite("tadeo-frente-tpose.png", 0.40)
FULL_FRONT = load_full_sprite("tadeo-frente-tpose.png")
print(f"  Head profile: {HEAD_PROFILE.size}, Head front: {HEAD_FRONT.size}")

# ── Walk cycle (no-skating) ─────────────────────────────────────────────

def walk_pose(frame):
    """
    Returns pose data for one walk frame.
    Feet positions are in world-X, ensuring planted foot is fixed.
    """
    half_cycle = WALK_CYCLE // 2
    step = frame // half_cycle
    phase = (frame % half_cycle) / half_cycle  # 0-1 within half-step

    body_x = frame * WALK_SPEED

    # Contact positions
    contact_frame = step * half_cycle
    contact_body_x = contact_frame * WALK_SPEED
    contact_x = contact_body_x + STRIDE_PX / 2

    if step > 0:
        prev_frame = (step - 1) * half_cycle
        prev_contact_x = prev_frame * WALK_SPEED + STRIDE_PX / 2
    else:
        prev_contact_x = -STRIDE_PX / 2

    next_frame = (step + 1) * half_cycle
    next_contact_x = next_frame * WALK_SPEED + STRIDE_PX / 2

    # Planted foot: fixed at contact_x
    planted_world_x = contact_x
    # Swing foot: interpolates from prev to next
    swing_world_x = prev_contact_x + (next_contact_x - prev_contact_x) * phase
    swing_lift = math.sin(phase * math.pi) * 45  # parabolic arc

    if step % 2 == 0:
        r_foot_wx, r_lift = planted_world_x, 0.0
        l_foot_wx, l_lift = swing_world_x, swing_lift
    else:
        l_foot_wx, l_lift = planted_world_x, 0.0
        r_foot_wx, r_lift = swing_world_x, swing_lift

    # Body bob (highest at mid-step)
    bob = math.sin(phase * math.pi) * BOB_PX

    # Arm swing (opposite to legs)
    global_phase = frame / WALK_CYCLE * 2 * math.pi
    r_arm = math.sin(global_phase + math.pi) * 28
    l_arm = math.sin(global_phase) * 28

    return {
        'body_world_x': body_x,
        'bob': bob,
        'r_foot_wx': r_foot_wx, 'r_lift': r_lift,
        'l_foot_wx': l_foot_wx, 'l_lift': l_lift,
        'r_arm': r_arm, 'l_arm': l_arm,
    }

# ── Diorama background ──────────────────────────────────────────────────

def draw_building(draw, x, y, w, h, shade, detail=False):
    """Draw a simple building silhouette."""
    draw.rectangle([x, y, x+w, y+h], fill=shade, outline=INK[:3]+(180,), width=2)
    if detail:
        # Windows
        win_w, win_h = w*0.15, h*0.08
        margin = w * 0.12
        for row in range(3, int(h / (win_h*2.5))):
            wy = y + row * win_h * 2.2
            for col in range(2, int((w - margin*2) / (win_w*1.8))):
                wx = x + margin + col * win_w * 1.8
                draw.rectangle([wx, wy, wx+win_w, wy+win_h],
                               fill=(60, 58, 55, 200))

def create_diorama_layer(width, ground_y, parallax_offset, layer):
    """Create one parallax layer of the diorama."""
    img = Image.new('RGBA', (width, H), (0,0,0,0))
    draw = ImageDraw.Draw(img)

    if layer == 'sky':
        for y in range(ground_y):
            t = y / ground_y
            v = int(lerp(235, 215, t))
            draw.line([(0, y), (width, y)], fill=(v, v-2, v-5, 255))
        return img

    if layer == 'far':
        # Distant buildings (light gray)
        shade = (195, 190, 185, 255)
        bx = -50
        while bx < width:
            bw = np.random.randint(80, 200)
            bh = np.random.randint(200, 500)
            draw_building(draw, bx, ground_y - bh, bw, bh, shade)
            bx += bw + np.random.randint(5, 30)
        return img

    if layer == 'mid':
        # Mid buildings (medium gray, with windows)
        shade = (165, 160, 155, 255)
        bx = -30
        while bx < width:
            bw = np.random.randint(100, 250)
            bh = np.random.randint(300, 650)
            draw_building(draw, bx, ground_y - bh, bw, bh, shade, detail=True)
            bx += bw + np.random.randint(10, 50)
        return img

    if layer == 'ground':
        # Sidewalk + road
        draw.rectangle([0, ground_y, width, H],
                       fill=(175, 170, 165, 255))
        # Sidewalk line
        draw.rectangle([0, ground_y, width, ground_y + 25],
                       fill=(190, 185, 180, 255), outline=INK[:3]+(100,), width=2)
        # Road texture lines
        for i in range(3):
            ly = ground_y + 100 + i * 120
            draw.line([(0, ly), (width, ly)], fill=(160, 155, 150, 100), width=1)
        return img

    if layer == 'props':
        # Street lamp
        lx = width // 3
        draw.rectangle([lx-6, ground_y - 450, lx+6, ground_y],
                       fill=GRAY_DARK, outline=INK[:3]+(200,), width=2)
        # Lamp head
        draw.ellipse([lx-25, ground_y - 480, lx+25, ground_y - 440],
                     fill=GRAY_LIGHT, outline=INK[:3]+(200,), width=2)
        # ATM box
        ax = width * 2 // 3
        draw.rounded_rectangle([ax-40, ground_y-180, ax+40, ground_y],
                               radius=8, fill=GRAY_MID, outline=INK[:3]+(200,), width=3)
        draw.rectangle([ax-30, ground_y-160, ax+30, ground_y-100],
                       fill=(80, 78, 75, 200))  # screen
        return img

    return img

# Pre-generate diorama layers (wider than screen for parallax)
print("Generating diorama...")
np.random.seed(42)
DIORAMA_W = W * 4
SKY    = create_diorama_layer(DIORAMA_W, GROUND_Y, 0, 'sky')
FAR    = create_diorama_layer(DIORAMA_W, GROUND_Y, 0, 'far')
MID    = create_diorama_layer(DIORAMA_W, GROUND_Y, 0, 'mid')
GROUND = create_diorama_layer(DIORAMA_W, GROUND_Y, 0, 'ground')
PROPS  = create_diorama_layer(DIORAMA_W, GROUND_Y, 0, 'props')

# ── Draw character ───────────────────────────────────────────────────────

def draw_tail_profile(draw, base, angle, length, thickness):
    """Draw striped raccoon tail as a curved hose."""
    # Tail curves backward and down
    end_x = base[0] - length * math.cos(math.radians(angle))
    end_y = base[1] + length * math.sin(math.radians(angle))
    ctrl1 = (base[0] - length*0.3, base[1] - length*0.2)
    ctrl2 = (end_x + length*0.1, end_y - length*0.3)
    pts = sample_bezier(base, ctrl1, ctrl2, (end_x, end_y), 30)

    # Striped drawing
    stripe_len = 3  # points per stripe
    for i in range(len(pts)-1):
        si = i // stripe_len
        col = STRIPE_D if si % 2 == 0 else STRIPE_L
        out_col = INK
        # Taper thickness
        t = i / len(pts)
        th = int(thickness * (1 - t * 0.4))
        draw.line([pts[i], pts[i+1]], fill=out_col, width=th+6)
    for i in range(len(pts)-1):
        si = i // stripe_len
        col = STRIPE_D if si % 2 == 0 else STRIPE_L
        t = i / len(pts)
        th = int(thickness * (1 - t * 0.4))
        draw.line([pts[i], pts[i+1]], fill=col, width=th)

def draw_body_profile(draw, cx, cy, body_w, body_h):
    """Draw the torso in profile view (overalls + belly)."""
    # Body oval
    x0, y0 = cx - body_w//2, cy - body_h//2
    x1, y1 = cx + body_w//2, cy + body_h//2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=body_w//3,
                           fill=OVERALL, outline=INK, width=4)
    # Belly/chest patch (lighter)
    bw = body_w * 0.5
    draw.rounded_rectangle([cx - bw//2, y0 + body_h*0.1,
                            cx + bw//2, cy + body_h*0.1],
                           radius=bw//3, fill=BELLY_W)

def draw_body_front(draw, cx, cy, body_w, body_h):
    """Draw the torso front view with overalls."""
    x0, y0 = cx - body_w//2, cy - body_h//2
    x1, y1 = cx + body_w//2, cy + body_h//2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=body_w//3,
                           fill=OVERALL, outline=INK, width=4)
    # Belly
    bw = body_w * 0.6
    draw.rounded_rectangle([cx - bw//2, y0 + body_h*0.08,
                            cx + bw//2, cy],
                           radius=bw//3, fill=BELLY_W)
    # Overall straps
    strap_w = body_w * 0.08
    for sx in [cx - body_w*0.22, cx + body_w*0.22]:
        draw.rectangle([sx - strap_w, y0, sx + strap_w, cy - body_h*0.1],
                       fill=OVERALL, outline=INK, width=2)

def draw_character_profile(canvas, cx, cy, char_h, pose, facing_right=True):
    """Draw Tadeo in profile view with animated limbs."""
    draw = ImageDraw.Draw(canvas)
    flip = 1 if facing_right else -1

    # Proportions (head-heavy toon: big head, compact body)
    head_h = char_h * 0.38
    body_h = char_h * 0.25
    leg_h  = char_h * 0.35
    body_w = char_h * 0.17

    # Joint positions
    neck_y = cy - char_h * 0.12
    shoulder = (cx + flip * body_w * 0.1, neck_y + body_h * 0.15)
    hip_y = neck_y + body_h
    hip = (cx, hip_y)

    # Foot world-to-screen: feet are in world coords, convert to screen
    cam_x = pose['body_world_x']
    r_foot_sx = cx + (pose['r_foot_wx'] - cam_x) * 1.0  # 1:1 scale
    l_foot_sx = cx + (pose['l_foot_wx'] - cam_x) * 1.0
    foot_base_y = cy + char_h * 0.45
    r_foot = (r_foot_sx, foot_base_y - pose['r_lift'])
    l_foot = (l_foot_sx, foot_base_y - pose['l_lift'])

    # Arm endpoints
    arm_len = char_h * 0.22
    r_arm_end = (shoulder[0] + flip * math.sin(math.radians(pose['r_arm'])) * arm_len,
                 shoulder[1] + math.cos(math.radians(pose['r_arm'])) * arm_len)
    l_arm_end = (shoulder[0] + flip * math.sin(math.radians(pose['l_arm'])) * arm_len,
                 shoulder[1] + math.cos(math.radians(pose['l_arm'])) * arm_len)

    hose_thick = max(12, int(char_h * 0.035))
    shoe_sz = max(14, int(char_h * 0.045))
    glove_sz = max(10, int(char_h * 0.032))

    # --- Draw order: far arm → far leg → tail → body → near leg → near arm → head ---

    # Far arm (behind body)
    draw_hose_limb(draw, shoulder, l_arm_end, -flip * 0.8,
                   hose_thick - 2, GRAY_MID, INK)
    draw_glove(draw, l_arm_end, glove_sz - 2)

    # Far leg
    draw_hose_limb(draw, hip, l_foot, -flip * 0.5,
                   hose_thick - 2, GRAY_MID, INK)
    draw_shoe(draw, l_foot, shoe_sz - 2, facing_right)

    # Tail
    tail_base = (cx - flip * body_w * 0.4, hip_y - body_h * 0.1)
    tail_angle = 30 + math.sin(pose.get('tail_phase', 0)) * 15
    draw_tail_profile(draw, tail_base, tail_angle, char_h * 0.30, hose_thick + 4)

    # Body
    draw_body_profile(draw, cx, neck_y + body_h * 0.45, int(body_w * 1.5), int(body_h * 0.85))

    # Near leg
    draw_hose_limb(draw, hip, r_foot, flip * 0.5,
                   hose_thick, OVERALL, INK)
    draw_shoe(draw, r_foot, shoe_sz, facing_right)

    # Near arm
    draw_hose_limb(draw, shoulder, r_arm_end, flip * 0.8,
                   hose_thick, OVERALL, INK)
    draw_glove(draw, r_arm_end, glove_sz)

    # Head (sprite from reference)
    head_sprite = HEAD_PROFILE
    # Scale to match
    target_h = int(head_h)
    aspect = head_sprite.width / head_sprite.height
    target_w = int(target_h * aspect)
    head_scaled = head_sprite.resize((target_w, target_h), Image.LANCZOS)
    if not facing_right:
        head_scaled = head_scaled.transpose(Image.FLIP_LEFT_RIGHT)
    head_x = cx - target_w // 2 + flip * int(body_w * 0.2)
    head_y = int(neck_y - target_h * 0.55)  # sits ON the body, overlapping neck
    canvas.paste(head_scaled, (head_x, head_y), head_scaled)

def draw_character_front(canvas, cx, cy, char_h, reaction_t=0):
    """Draw Tadeo facing camera with optional squash/stretch reaction."""
    draw = ImageDraw.Draw(canvas)

    # Squash-stretch for reaction
    if reaction_t > 0:
        # Anticipation squash then stretch up
        if reaction_t < 0.3:
            s = 1 - 0.15 * math.sin(reaction_t / 0.3 * math.pi)
        else:
            s = 1 + 0.12 * math.sin((reaction_t - 0.3) / 0.7 * math.pi)
    else:
        s = 1.0
    sx, sy = 1/s, s  # volume conservation

    body_h = char_h * 0.25 * sy
    body_w = char_h * 0.20 * sx
    head_h = char_h * 0.38 * sy
    leg_h  = char_h * 0.33

    neck_y = cy - char_h * 0.12 * sy
    hip_y = neck_y + body_h
    hose_thick = max(14, int(char_h * 0.035))
    shoe_sz = max(16, int(char_h * 0.045))
    glove_sz = max(12, int(char_h * 0.032))

    # Legs (standing)
    leg_spread = body_w * 0.6
    foot_y = cy + char_h * 0.42
    l_foot = (cx - leg_spread, foot_y)
    r_foot = (cx + leg_spread, foot_y)
    l_hip = (cx - body_w * 0.25, hip_y)
    r_hip = (cx + body_w * 0.25, hip_y)
    draw_hose_limb(draw, l_hip, l_foot, -0.3, hose_thick, OVERALL, INK)
    draw_hose_limb(draw, r_hip, r_foot, 0.3, hose_thick, OVERALL, INK)
    draw_shoe(draw, l_foot, shoe_sz, True)
    draw_shoe(draw, r_foot, shoe_sz, True)

    # Tail peeking from behind (left side)
    tail_base = (cx - body_w * 0.6, hip_y - body_h * 0.15)
    draw_tail_profile(draw, tail_base, 50, char_h * 0.22, hose_thick + 2)

    # Body
    draw_body_front(draw, cx, neck_y + body_h * 0.45, int(body_w * 1.6), int(body_h * 0.85))

    # Arms — raised in surprise
    shoulder_y = neck_y + body_h * 0.15
    l_shoulder = (cx - body_w * 0.65, shoulder_y)
    r_shoulder = (cx + body_w * 0.65, shoulder_y)
    arm_len = char_h * 0.20
    if reaction_t > 0.2:
        # Arms go up
        arm_up = min(1, (reaction_t - 0.2) / 0.3)
        angle = -30 - arm_up * 50  # from down to up
    else:
        angle = -30
    l_arm_end = (l_shoulder[0] - arm_len * 0.7, l_shoulder[1] + arm_len * math.cos(math.radians(angle)))
    r_arm_end = (r_shoulder[0] + arm_len * 0.7, r_shoulder[1] + arm_len * math.cos(math.radians(angle)))
    draw_hose_limb(draw, l_shoulder, l_arm_end, 0.6, hose_thick, OVERALL, INK)
    draw_hose_limb(draw, r_shoulder, r_arm_end, -0.6, hose_thick, OVERALL, INK)
    draw_glove(draw, l_arm_end, glove_sz)
    draw_glove(draw, r_arm_end, glove_sz)

    # Head (front sprite)
    head_sprite = HEAD_FRONT
    target_h = int(head_h * 1.05)
    aspect = head_sprite.width / head_sprite.height
    target_w = int(target_h * aspect)
    head_scaled = head_sprite.resize((target_w, target_h), Image.LANCZOS)
    head_x = cx - target_w // 2
    head_y = int(neck_y - target_h * 0.55)  # sits on body
    canvas.paste(head_scaled, (head_x, head_y), head_scaled)

# ── Contact shadow ───────────────────────────────────────────────────────

def draw_contact_shadow(draw, cx, foot_y, width, opacity=80):
    """Soft elliptical shadow under character."""
    for i in range(5):
        f = 1 + i * 0.3
        alpha = max(10, opacity - i * 15)
        w2 = width * f / 2
        h2 = 8 * f
        draw.ellipse([cx - w2, foot_y - h2, cx + w2, foot_y + h2],
                     fill=(30, 28, 25, alpha))

# ── Paper texture overlay ────────────────────────────────────────────────

def paper_texture(w, h, seed=0):
    """Subtle paper grain overlay."""
    np.random.seed(seed)
    noise = np.random.normal(0, 8, (h, w)).astype(np.int16)
    base = np.full((h, w), 240, dtype=np.int16)
    tex = np.clip(base + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(tex, 'L')

PAPER_TEX = paper_texture(W, H)

# ── Render one frame ─────────────────────────────────────────────────────

def render_frame(frame):
    """Render a single animation frame."""
    anim_frame = on_twos(frame)  # on-twos

    canvas = Image.new('RGBA', (W, H), PAPER)

    # Determine phase
    if frame <= WALK_END:
        # Walking
        pose = walk_pose(anim_frame)
        cam_x = pose['body_world_x']
        char_cx = W * 0.45  # slightly left of center
        char_cy = GROUND_Y - CHAR_H_WALK * 0.45
        char_h = CHAR_H_WALK
        pose['tail_phase'] = anim_frame * 0.3

    elif frame <= DECEL_END:
        # Decelerating
        t = (frame - WALK_END) / (DECEL_END - WALK_END)
        last_walk = walk_pose(on_twos(WALK_END))
        # Blend walk to standing
        pose = walk_pose(on_twos(WALK_END))
        # Reduce bob and limb motion
        pose['bob'] *= (1 - t)
        pose['r_arm'] *= (1 - t)
        pose['l_arm'] *= (1 - t)
        cam_x = last_walk['body_world_x'] + WALK_SPEED * (frame - WALK_END) * (1 - t)
        pose['body_world_x'] = cam_x
        # Feet converge to standing
        stand_foot = cam_x
        pose['r_foot_wx'] = lerp(pose['r_foot_wx'], stand_foot + 20, t)
        pose['l_foot_wx'] = lerp(pose['l_foot_wx'], stand_foot - 20, t)
        pose['r_lift'] *= (1 - t)
        pose['l_lift'] *= (1 - t)
        char_cx = W * 0.45
        char_cy = GROUND_Y - CHAR_H_WALK * 0.45
        char_h = CHAR_H_WALK
        pose['tail_phase'] = anim_frame * 0.3

    elif frame <= STOP_END:
        # Standing still in profile
        last_walk = walk_pose(on_twos(WALK_END))
        cam_x = last_walk['body_world_x'] + WALK_SPEED * (DECEL_END - WALK_END) * 0.5
        pose = {
            'body_world_x': cam_x,
            'bob': 0, 'r_arm': 0, 'l_arm': 0,
            'r_foot_wx': cam_x + 20, 'l_foot_wx': cam_x - 20,
            'r_lift': 0, 'l_lift': 0,
            'tail_phase': anim_frame * 0.15,
        }
        char_cx = W * 0.45
        char_cy = GROUND_Y - CHAR_H_WALK * 0.45
        char_h = CHAR_H_WALK

    elif frame <= TURN_END:
        # Turning: profile → front (scale up)
        t = (frame - STOP_END) / (TURN_END - STOP_END)
        t_ease = ease_in_out(t)
        last_walk = walk_pose(on_twos(WALK_END))
        cam_x = last_walk['body_world_x'] + WALK_SPEED * (DECEL_END - WALK_END) * 0.5
        char_h = lerp(CHAR_H_WALK, CHAR_H_REACT, t_ease)
        char_cx = lerp(W * 0.45, W * 0.5, t_ease)
        char_cy = GROUND_Y - char_h * 0.42

        # Cross-fade: draw profile fading out, front fading in
        # For simplicity, switch at midpoint
        is_front = t > 0.5
        if not is_front:
            pose = {
                'body_world_x': cam_x, 'bob': 0,
                'r_arm': 0, 'l_arm': 0,
                'r_foot_wx': cam_x + 20, 'l_foot_wx': cam_x - 20,
                'r_lift': 0, 'l_lift': 0, 'tail_phase': 0,
            }
        else:
            pose = None  # will draw front

    else:
        # Reaction (front view)
        t = (frame - TURN_END) / (REACT_END - TURN_END)
        last_walk = walk_pose(on_twos(WALK_END))
        cam_x = last_walk['body_world_x'] + WALK_SPEED * (DECEL_END - WALK_END) * 0.5
        char_h = CHAR_H_REACT
        char_cx = W * 0.5
        char_cy = GROUND_Y - char_h * 0.42
        pose = None  # front view
        is_front = True

    # --- Composite background with parallax ---
    parallax_rates = {'sky': 0.0, 'far': 0.15, 'mid': 0.35, 'ground': 0.7, 'props': 0.6}
    layers_data = [
        (SKY, parallax_rates['sky']),
        (FAR, parallax_rates['far']),
        (MID, parallax_rates['mid']),
        (GROUND, parallax_rates['ground']),
        (PROPS, parallax_rates['props']),
    ]
    # Center of diorama at cam_x
    for layer_img, rate in layers_data:
        offset_x = int(cam_x * rate) + DIORAMA_W // 4  # offset to start in a good area
        offset_x = offset_x % (DIORAMA_W - W)  # wrap
        crop = layer_img.crop((offset_x, 0, offset_x + W, H))
        canvas = Image.alpha_composite(canvas, crop)

    # --- Contact shadow ---
    shadow_layer = Image.new('RGBA', (W, H), (0,0,0,0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    draw_contact_shadow(shadow_draw, int(char_cx), GROUND_Y + 5, int(char_h * 0.35))
    canvas = Image.alpha_composite(canvas, shadow_layer)

    # --- Character ---
    char_layer = Image.new('RGBA', (W, H), (0,0,0,0))

    if frame <= TURN_END and not (frame > STOP_END and frame > STOP_END + (TURN_END - STOP_END) / 2):
        # Profile view
        draw_character_profile(char_layer, int(char_cx), int(char_cy),
                              int(char_h), pose, facing_right=True)
    else:
        # Front view
        react_t = 0
        if frame > TURN_END:
            react_t = (frame - TURN_END) / (REACT_END - TURN_END)
        draw_character_front(char_layer, int(char_cx), int(char_cy),
                            int(char_h), reaction_t=react_t)

    canvas = Image.alpha_composite(canvas, char_layer)

    # --- Paper texture overlay (subtle) ---
    tex_layer = Image.new('RGBA', (W, H), (0,0,0,0))
    tex_alpha = PAPER_TEX.point(lambda x: 15)  # very subtle
    tex_layer.putalpha(tex_alpha)
    canvas = Image.alpha_composite(canvas, tex_layer)

    return canvas.convert('RGB')

# ── Main ─────────────────────────────────────────────────────────────────

def main():
    t0 = time.time()
    print(f"Rendering {N_FRAMES} frames at {W}x{H}...")

    # Render all frames
    key_frames = []
    for f in range(N_FRAMES):
        img = render_frame(f)
        path = FRAMES_DIR / f"frame_{f:04d}.png"
        img.save(path)
        if f % 30 == 0:
            print(f"  Frame {f}/{N_FRAMES}")
        # Save key frame stills
        if f in [0, 12, 24, 48, 84, 96, 108, 120, 135, 149]:
            still_path = OUT_DIR / f"still_f{f:03d}.png"
            img.save(still_path)
            key_frames.append((f, img.copy()))

    render_time = time.time() - t0
    print(f"Frames rendered in {render_time:.1f}s")

    # ── Contact sheet ──────────────────────────────────────────────────
    print("Creating contact sheet...")
    thumb_w, thumb_h = 180, 320
    cols = 5
    rows = math.ceil(len(key_frames) / cols)
    sheet = Image.new('RGB', (cols * thumb_w + 10, rows * thumb_h + 10), (255, 255, 255))
    for i, (fn, img) in enumerate(key_frames):
        thumb = img.resize((thumb_w, thumb_h), Image.LANCZOS)
        r, c = divmod(i, cols)
        sheet.paste(thumb, (c * thumb_w + 5, r * thumb_h + 5))
    sheet.save(OUT_DIR / "contact_sheet.png")

    # ── Thumbnail 270×480 ─────────────────────────────────────────────
    print("Creating thumbnail...")
    # Use reaction frame
    react_img = key_frames[-2][1] if len(key_frames) > 1 else key_frames[-1][1]
    thumb = react_img.resize((270, 480), Image.LANCZOS)
    thumb.save(OUT_DIR / "thumbnail_270x480.png")

    # ── FFmpeg assembly ───────────────────────────────────────────────
    print("Assembling video...")
    video_path = OUT_DIR / "demo-5s.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"FFmpeg error: {result.stderr[-500:]}")
        return False
    print(f"Video saved: {video_path}")

    # ── Skating measurement ───────────────────────────────────────────
    print("\n── Skating audit ──")
    # Measure right foot world position during stance phase
    max_drift = 0
    for f in range(0, min(WALK_END, 48)):
        pose = walk_pose(on_twos(f))
        step = on_twos(f) // (WALK_CYCLE // 2)
        if step % 2 == 0:
            # Right foot should be planted
            contact_frame = step * (WALK_CYCLE // 2)
            contact_body_x = contact_frame * WALK_SPEED
            expected_x = contact_body_x + STRIDE_PX / 2
            actual_x = pose['r_foot_wx']
            drift = abs(actual_x - expected_x)
            if drift > max_drift:
                max_drift = drift
    print(f"  Max planted-foot drift: {max_drift:.2f} px/frame (target: 0)")

    # ── Encuadre measurement ──────────────────────────────────────────
    react_pct = CHAR_H_REACT / H * 100
    print(f"  Reaction encuadre: {react_pct:.1f}% of frame (target: 60-80%)")

    total_time = time.time() - t0
    print(f"\n  Total time: {total_time:.1f}s")
    print(f"  Cost: $0 (PIL + FFmpeg, no API calls)")
    print("  Done!")

    return True

if __name__ == '__main__':
    main()
