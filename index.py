"""
Thanos Sort - Gabriel's Version
Par/Ímpar decide quem morre. Perfeita destruição equilibrada.

Dependências: pip install pygame
"""

import pygame
import random
import math
import sys
import time

# ── Config ──────────────────────────────────────────────────────────────────
WIDTH, HEIGHT    = 900, 600
FPS              = 60
ARRAY_SIZE       = 18
BAR_AREA_TOP     = 80
BAR_AREA_BOTTOM  = 480
STEP_DELAY_MS    = 700   # ms entre cada "snap" de elemento

# Paleta Thanos
BG_COLOR         = (15, 10, 25)
BAR_COLOR        = (200, 200, 220)
BAR_SORTED_COLOR = (80, 220, 120)
BAR_DYING_LEFT   = (255, 80,  50)   # par  → elimina esquerda
BAR_DYING_RIGHT  = (255, 180, 40)   # ímpar → elimina direita
TEXT_COLOR       = (230, 220, 255)
SUBTITLE_COLOR   = (140, 120, 180)
GOLD_COLOR       = (255, 215, 0)

# ── Som (gerado via pygame.sndarray) ────────────────────────────────────────
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

def make_tone(freq, duration_ms, volume=0.4, decay=True):
    sample_rate = 44100
    n = int(sample_rate * duration_ms / 1000)
    buf = []
    for i in range(n):
        t = i / sample_rate
        wave = math.sin(2 * math.pi * freq * t)
        if decay:
            env = max(0, 1 - i / n)
        else:
            env = min(1, i / (n * 0.1)) * max(0, 1 - (i - n * 0.9) / (n * 0.1 + 1))
        buf.append(int(max(-32767, min(32767, wave * env * volume * 32767))))
    import array as arr
    sound_arr = arr.array('h', buf)
    sound = pygame.sndarray.make_sound(sound_arr)
    return sound

def make_snap_sound():
    """Som grave de eliminação — "thanos snap" """
    sample_rate = 44100
    duration_ms = 300
    n = int(sample_rate * duration_ms / 1000)
    buf = []
    for i in range(n):
        t = i / sample_rate
        # ruído com pitch descendente
        freq = 120 * math.exp(-t * 8)
        noise = random.uniform(-1, 1) * 0.3
        wave = math.sin(2 * math.pi * freq * t) * 0.7 + noise
        env = math.exp(-t * 12)
        buf.append(int(max(-32767, min(32767, wave * env * 0.5 * 32767))))
    import array as arr
    sound_arr = arr.array('h', buf)
    return pygame.sndarray.make_sound(sound_arr)

def make_compare_sound(pitch=440):
    return make_tone(pitch, 80, volume=0.2)

def make_victory_sound():
    """Acorde épico de vitória"""
    sample_rate = 44100
    duration_ms = 800
    n = int(sample_rate * duration_ms / 1000)
    freqs = [261.63, 329.63, 392.00, 523.25]  # C major
    buf = []
    for i in range(n):
        t = i / sample_rate
        wave = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        attack = min(1.0, i / max(1, n * 0.05))
        release = max(0.0, 1.0 - max(0.0, i - n * 0.7) / max(1, n * 0.3))
        env = attack * release
        sample = int(max(-32767, min(32767, wave * env * 0.4 * 32767)))
        buf.append(sample)
    import array as arr
    sound_arr = arr.array('h', buf)
    return pygame.sndarray.make_sound(sound_arr)

# ── Partículas ───────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 8)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - random.uniform(1, 4)
        self.life = 1.0
        self.decay = random.uniform(0.02, 0.05)
        self.size = random.randint(3, 8)
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2  # gravidade
        self.life -= self.decay
        self.vx *= 0.98

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = max(0, int(self.life * 255))
        r, g, b = self.color
        color = (min(255, r), min(255, g), min(255, b))
        size = max(1, int(self.size * self.life))
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), size)

# ── Lógica do sort ────────────────────────────────────────────────────────────
def is_sorted(arr):
    return all(arr[i] <= arr[i+1] for i in range(len(arr) - 1))

class ThanosSort:
    """
    Gabriel's version:
    Percorre o array comparando pares adjacentes.
    Se par[i] > par[i+1]:
      - gera random 1-10
      - par  → elimina o da ESQUERDA
      - ímpar → elimina o da DIREITA
    Repete até ordenado.
    """
    def __init__(self, array):
        self.array     = list(array)
        self.step      = 0          # índice atual de comparação
        self.done      = False
        self.snap_idx  = None       # índice que vai ser eliminado
        self.snap_side = None       # 'left' ou 'right'
        self.roll      = None       # número rolado (1-10)
        self.rounds    = 0
        self.snaps     = 0
        self.phase     = 'compare'  # 'compare' | 'snap' | 'victory'

    def advance(self):
        """Retorna evento: ('compare', i) | ('snap', idx, side, roll) | ('victory',) | ('next_round',)"""
        arr = self.array

        if self.done:
            return ('victory',)

        if is_sorted(arr):
            self.done  = True
            self.phase = 'victory'
            return ('victory',)

        # Fim de uma passagem — começa de novo
        if self.step >= len(arr) - 1:
            self.step = 0
            self.rounds += 1
            return ('next_round',)

        i = self.step
        # Compara arr[i] e arr[i+1]
        if arr[i] > arr[i+1]:
            roll = random.randint(1, 10)
            if roll % 2 == 0:
                victim = i       # par → esquerda
                side   = 'left'
            else:
                victim = i + 1   # ímpar → direita
                side   = 'right'
            self.snap_idx  = victim
            self.snap_side = side
            self.roll      = roll
            self.snaps    += 1
            arr.pop(victim)
            # Não avança step porque o array encolheu
            self.phase = 'snap'
            return ('snap', victim, side, roll)
        else:
            self.step += 1
            self.phase = 'compare'
            return ('compare', i)

# ── Renderer ──────────────────────────────────────────────────────────────────
class Renderer:
    def __init__(self):
        self.screen    = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Thanos Sort — Gabriel's Version")
        self.clock     = pygame.time.Clock()
        self.font_big  = pygame.font.SysFont('monospace', 36, bold=True)
        self.font_med  = pygame.font.SysFont('monospace', 22)
        self.font_sm   = pygame.font.SysFont('monospace', 16)
        self.particles = []

        # Sons
        self.snd_compare = make_compare_sound(300)
        self.snd_snap    = make_snap_sound()
        self.snd_victory = make_victory_sound()
        self.snd_low     = make_compare_sound(150)

    def spawn_particles(self, x, y, color, count=40):
        for _ in range(count):
            self.particles.append(Particle(x, y, color))

    def draw_bars(self, sorter, highlight_idx=None, dying_idx=None, dying_color=None):
        arr    = sorter.array
        n      = len(arr)
        if n == 0:
            return
        max_v  = ARRAY_SIZE  # valor máximo original
        area_h = BAR_AREA_BOTTOM - BAR_AREA_TOP
        total_w = WIDTH - 100
        bar_w  = max(4, total_w // n - 2)
        gap    = max(1, (total_w - bar_w * n) // (n + 1))
        x_start = 50 + gap

        rects = []
        for i, val in enumerate(arr):
            bh    = int(area_h * val / max_v)
            bx    = x_start + i * (bar_w + gap)
            by    = BAR_AREA_BOTTOM - bh

            if dying_idx is not None and i == dying_idx:
                color = dying_color
            elif highlight_idx is not None and i in highlight_idx:
                color = GOLD_COLOR
            elif sorter.done:
                color = BAR_SORTED_COLOR
            else:
                color = BAR_COLOR

            pygame.draw.rect(self.screen, color, (bx, by, bar_w, bh), border_radius=3)
            rects.append((bx + bar_w // 2, by))  # topo central

        return rects

    def draw_ui(self, sorter, event=None):
        # Título
        title = self.font_big.render("THANOS SORT", True, GOLD_COLOR)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 12))

        # Subtítulo
        sub = self.font_sm.render(
            "par → elimina esquerda  |  ímpar → elimina direita",
            True, SUBTITLE_COLOR)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 52))

        # Stats
        stats = f"elementos: {len(sorter.array)}   snaps: {sorter.snaps}   rodadas: {sorter.rounds}"
        st = self.font_sm.render(stats, True, TEXT_COLOR)
        self.screen.blit(st, (20, HEIGHT - 60))

        # Evento atual
        if event:
            ev_str = ""
            if event[0] == 'snap':
                _, idx, side, roll = event
                parity = "PAR" if roll % 2 == 0 else "ÍMPAR"
                color  = BAR_DYING_LEFT if side == 'left' else BAR_DYING_RIGHT
                ev_str = f"rolou {roll} ({parity}) → elimina {'esquerda' if side == 'left' else 'direita'}"
                ev_surf = self.font_med.render(ev_str, True, color)
            elif event[0] == 'victory':
                ev_str  = "✓ PERFECTLY BALANCED"
                ev_surf = self.font_med.render(ev_str, True, BAR_SORTED_COLOR)
            elif event[0] == 'next_round':
                ev_str  = "— nova passagem —"
                ev_surf = self.font_sm.render(ev_str, True, SUBTITLE_COLOR)
            else:
                ev_surf = None

            if ev_surf:
                self.screen.blit(ev_surf, (WIDTH // 2 - ev_surf.get_width() // 2, HEIGHT - 35))

        # Instrução reiniciar
        hint = self.font_sm.render("R = reiniciar   Q = sair", True, (80, 70, 100))
        self.screen.blit(hint, (WIDTH - hint.get_width() - 20, HEIGHT - 25))

    def draw_victory(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 10, 25, 180))
        self.screen.blit(overlay, (0, 0))
        msg  = self.font_big.render("PERFECTLY BALANCED", True, GOLD_COLOR)
        msg2 = self.font_med.render("as all things should be", True, BAR_SORTED_COLOR)
        self.screen.blit(msg,  (WIDTH // 2 - msg.get_width()  // 2, HEIGHT // 2 - 40))
        self.screen.blit(msg2, (WIDTH // 2 - msg2.get_width() // 2, HEIGHT // 2 + 10))

    def run(self):
        base_array = list(range(1, ARRAY_SIZE + 1))
        random.shuffle(base_array)
        sorter     = ThanosSort(base_array)

        last_step  = pygame.time.get_ticks()
        cur_event  = None
        dying_info = None   # (idx, color) para frame de snap
        victory_shown = False

        running = True
        while running:
            now = pygame.time.get_ticks()

            # Eventos pygame
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_q:
                        running = False
                    elif ev.key == pygame.K_r:
                        random.shuffle(base_array)
                        arr = list(range(1, ARRAY_SIZE + 1))
                        random.shuffle(arr)
                        sorter        = ThanosSort(arr)
                        self.particles = []
                        cur_event     = None
                        dying_info    = None
                        victory_shown = False
                        last_step     = now

            # Avança sort
            if not sorter.done and now - last_step >= STEP_DELAY_MS:
                cur_event = sorter.advance()
                last_step = now

                if cur_event[0] == 'snap':
                    _, idx, side, roll = cur_event
                    dying_color = BAR_DYING_LEFT if side == 'left' else BAR_DYING_RIGHT
                    dying_info  = None   # array já removeu; marca visual antes
                    self.snd_snap.play()
                elif cur_event[0] == 'compare':
                    self.snd_compare.play()
                elif cur_event[0] == 'victory':
                    if not victory_shown:
                        self.snd_victory.play()
                        victory_shown = True
                elif cur_event[0] == 'next_round':
                    self.snd_low.play()

            # Atualiza partículas
            self.particles = [p for p in self.particles if p.life > 0]
            for p in self.particles:
                p.update()

            # ── Draw ──────────────────────────────────────────────────────
            self.screen.fill(BG_COLOR)

            # Grade de fundo sutil
            for gx in range(0, WIDTH, 40):
                pygame.draw.line(self.screen, (25, 20, 40), (gx, 0), (gx, HEIGHT))
            for gy in range(0, HEIGHT, 40):
                pygame.draw.line(self.screen, (25, 20, 40), (0, gy), (WIDTH, gy))

            # Highlight: par atual sendo comparado
            hi = None
            if cur_event and cur_event[0] == 'compare':
                hi = {cur_event[1], cur_event[1] + 1}

            rects = self.draw_bars(sorter, highlight_idx=hi)

            # Partículas
            for p in self.particles:
                p.draw(self.screen)

            # Spawn partículas no snap
            if cur_event and cur_event[0] == 'snap' and rects:
                _, idx, side, roll = cur_event
                dying_color = BAR_DYING_LEFT if side == 'left' else BAR_DYING_RIGHT
                # idx pode estar fora de rects se array encolheu muito
                snap_x = min(idx, len(rects) - 1)
                tx, ty = rects[snap_x]
                self.spawn_particles(tx, ty, dying_color, count=50)
                cur_event = ('snap_done',)   # evita re-spawn

            self.draw_ui(sorter, cur_event)

            if sorter.done:
                self.draw_victory()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()

if __name__ == '__main__':
    Renderer().run()