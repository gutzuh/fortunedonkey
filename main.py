import pygame
import random
import os
import json

# --- Configuration ---
VIRTUAL_WIDTH, VIRTUAL_HEIGHT = 600, 1024
FPS = 60

# Colors
BG_COLOR      = (0,   0,   0)
TEXT_COLOR    = (255, 255, 255)
WIN_COLOR     = (255, 215, 0)

# Slot layout
GRID_X      = 75
GRID_Y      = 306
COL_WIDTH   = 140
SLOT_HEIGHT = 400
PADDING_X   = 10

# Sprite slicing
SPRITE_OX = 0;  SPRITE_OY = 0
SPRITE_W  = 133; SPRITE_H  = 124

# HUD positions (virtual pixels)
CREDIT_POS      = (122, 839)
LAST_WIN_POS    = (299, 821)
BET_POS         = (113, 955)
COIN_VAL_POS    = (481, 839)
SPIN_BTN_CENTER = (300, 900)
AUTO_SPIN_CENTER= (445, 900)
SPIN_BTN_RADIUS = 65
LINES_POS       = (535, 925)

# Clickable rectangles
BET_RECT    = pygame.Rect(70,  935, 86,  40)
LINES_RECT  = pygame.Rect(500, 905, 75,  40)
BET_MINUS_RECT = pygame.Rect(20,  920, 60, 70)
BET_PLUS_RECT  = pygame.Rect(150, 920, 60, 70)

# Symbol cache (global, populated in load_sprites)
SYMBOLS_CACHE: list = []


class SlotApp:
    # ------------------------------------------------------------------
    #  INITIALISATION
    # ------------------------------------------------------------------
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((450, 768), pygame.RESIZABLE)
        pygame.display.set_caption("Fortune Tonkey")
        self.virtual_surface = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
        self.clock   = pygame.time.Clock()
        self.is_fullscreen = False

        # Config (loaded from file)
        self.win_percentage = 30.0          # % chance of a winning spin
        self.card_weights   = [10.0] * 15  # relative drop chances per symbol
        self.symbol_count   = 15
        self.load_config()

        # Fonts
        self.font_large = pygame.font.SysFont("arial", 26, bold=True)
        self.font_mid   = pygame.font.SysFont("arial", 18, bold=True)
        self.font_small = pygame.font.SysFont("arial", 16)

        # Assets
        self.machine_bg = None
        bg_path = os.path.join("assets", "machine_new.jpg")
        if os.path.exists(bg_path):
            self.machine_bg = pygame.image.load(bg_path).convert_alpha()
        self.cell_h = SLOT_HEIGHT // 3   # needed by load_sprites fallback
        self.load_sprites()

        # Game state
        self.balance   = 1000.0
        self.bet       = 10.0
        self.bet_min   = 1.0
        self.bet_step  = 1.0               # how much +/- changes the bet
        self.grid      = [[self._rand() for _ in range(3)] for _ in range(3)]
        self.next_symbols = [self._rand() for _ in range(3)]

        self.state          = "IDLE"
        self.force_result   = None         # 'W' | 'L' | 'B' | None
        self.secret_force   = None         # set by hidden hotkeys

        # Hidden hotkeys config
        self.hotkey_win  = "w"
        self.hotkey_lose = "l"
        self.hotkey_bot  = "b"

        # Text-input state
        self.typing_bet        = False
        self.typing_bet_text   = ""
        self.typing_lines      = False
        self.typing_lines_text = ""

        # Live Edit Mode
        self.edit_mode   = False
        self.edit_target = 1

        # Auto-spin state
        self.auto_spin_active = False
        self.auto_spins       = 10         # default rounds to auto-spin

        # Spin animation
        self.spin_timer    = 0
        self.reel_strips   = [[], [], []]
        self.spinning_cols = [False, False, False]
        self.y_offset      = [0.0, 0.0, 0.0]
        self.spin_speed    = 35.0
        self.cell_h        = SLOT_HEIGHT // 3

        # Win info
        self.last_win     = 0.0
        self.winning_lines: list = []
        
        # UI Feedback
        self.save_text_timer = 0

    # ------------------------------------------------------------------
    #  CONFIG + ASSETS
    # ------------------------------------------------------------------
    def load_config(self):
        """Load win_percentage and card_weights from config.json."""
        global AUTO_SPIN_CENTER, LINES_POS, LINES_RECT
        try:
            with open("config.json", "r") as f:
                data = json.load(f)
            self.win_percentage = float(data.get("win_percentage", self.win_percentage))
            weights = data.get("card_weights", [])
            if len(weights) == 15:
                self.card_weights = [float(w) for w in weights]
            
            if "auto_spin_center" in data:
                AUTO_SPIN_CENTER = tuple(data["auto_spin_center"])
            if "lines_pos" in data:
                LINES_POS = tuple(data["lines_pos"])
            if "lines_rect" in data:
                LINES_RECT = pygame.Rect(data["lines_rect"])
            
            if "hotkey_win" in data:  self.hotkey_win  = str(data["hotkey_win"]).lower()
            if "hotkey_lose" in data: self.hotkey_lose = str(data["hotkey_lose"]).lower()
            if "hotkey_bot" in data:  self.hotkey_bot  = str(data["hotkey_bot"]).lower()
            
        except Exception:
            pass

    def save_config(self):
        """Save UI overrides back to config.json"""
        try:
            with open("config.json", "r") as f:
                data = json.load(f)
            data["auto_spin_center"] = AUTO_SPIN_CENTER
            data["lines_pos"] = LINES_POS
            data["lines_rect"] = [LINES_RECT.x, LINES_RECT.y, LINES_RECT.w, LINES_RECT.h]
            with open("config.json", "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def load_sprites(self):
        global SYMBOLS_CACHE
        SYMBOLS_CACHE.clear()
        path = os.path.join("assets", "cards_new.png")
        if os.path.exists(path):
            sheet = pygame.image.load(path).convert_alpha()
            sw, sh = sheet.get_size()
            for row in range(3):
                for col in range(5):
                    rx = SPRITE_OX + col * SPRITE_W
                    ry = SPRITE_OY + row * SPRITE_H
                    rw = min(SPRITE_W, sw - rx)
                    rh = min(SPRITE_H, sh - ry)
                    if rw <= 0 or rh <= 0:
                        continue
                    try:
                        img    = sheet.subsurface(pygame.Rect(rx, ry, rw, rh)).copy()
                        scaled = pygame.transform.smoothscale(img, (COL_WIDTH, self.cell_h))
                        SYMBOLS_CACHE.append(scaled)
                    except Exception:
                        pass
        # Fallback red blocks
        while len(SYMBOLS_CACHE) < 15:
            surf = pygame.Surface((COL_WIDTH, self.cell_h), pygame.SRCALPHA)
            surf.fill((200, 0, 0, 120))
            SYMBOLS_CACHE.append(surf)

    # ------------------------------------------------------------------
    #  HELPERS
    # ------------------------------------------------------------------
    def _rand(self) -> int:
        return random.choices(range(self.symbol_count), weights=self.card_weights, k=1)[0]

    def _translate_mouse(self, pos):
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)
        sw = int(VIRTUAL_WIDTH  * scale)
        sh = int(VIRTUAL_HEIGHT * scale)
        ox = (win_w - sw) // 2
        oy = (win_h - sh) // 2
        return ((pos[0] - ox) / scale, (pos[1] - oy) / scale)

    def _commit_bet(self):
        """Validate and apply the typed bet string."""
        try:
            v = float(self.typing_bet_text)
            v = max(self.bet_min, min(v, self.balance))   # clamp to [min, balance]
            self.bet = round(v, 2)
        except (ValueError, TypeError):
            pass
        self.typing_bet      = False
        self.typing_bet_text = ""

    def _commit_lines(self):
        """Validate and apply the typed lines string."""
        try:
            v = int(self.typing_lines_text)
            self.auto_spins = max(1, v)
        except (ValueError, TypeError):
            pass
        self.typing_lines      = False
        self.typing_lines_text = ""

    # ------------------------------------------------------------------
    #  WIN CHECKING
    # ------------------------------------------------------------------
    def check_wins(self):
        WIN_LINES = [
            [(0,0),(1,0),(2,0)],   # row 0
            [(0,1),(1,1),(2,1)],   # row 1
            [(0,2),(1,2),(2,2)],   # row 2
            [(0,0),(1,1),(2,2)],   # diagonal \
            [(0,2),(1,1),(2,0)],   # diagonal /
        ]
        total_win   = 0.0
        won_lines   = []

        # Check full-grid jackpot (all 9 cells identical)
        first = self.grid[0][0]
        is_full_grid = all(self.grid[c][r] == first for c in range(3) for r in range(3))

        for line in WIN_LINES:
            syms = [self.grid[c][r] for c, r in line]
            if syms[0] == syms[1] == syms[2]:
                base   = syms[0]
                val    = (base + 1) * 5
                amount = (val / 10.0) * self.bet
                total_win += amount
                won_lines.append(line)

        if won_lines and (is_full_grid or len(won_lines) == 5):
            total_win *= 10          # jackpot multiplier

        return total_win, won_lines

    # ------------------------------------------------------------------
    #  FORCED OUTCOME GENERATION
    # ------------------------------------------------------------------
    def _generate_forced_outcome(self):
        if self.force_result == 'W':
            # Guarantee a win on a random valid line
            sym = self._rand()
            win_lines = [
                [(0,0),(1,0),(2,0)], [(0,1),(1,1),(2,1)], [(0,2),(1,2),(2,2)],
                [(0,0),(1,1),(2,2)], [(0,2),(1,1),(2,0)]
            ]
            chosen_line = random.choice(win_lines)
            
            # Pre-fill with randoms
            for c in range(3):
                for r in range(3):
                    self.grid[c][r] = self._rand()
                    
            # Overwrite the chosen winning line
            for c, r in chosen_line:
                self.grid[c][r] = sym
        elif self.force_result == 'B':
            sym = self._rand()
            for c in range(3):
                for r in range(3):
                    self.grid[c][r] = sym
        else:
            # Guarantee a total loss – reroll until no winning lines
            attempts = 0
            while True:
                for c in range(3):
                    for r in range(3):
                        self.grid[c][r] = self._rand()
                w, _ = self.check_wins()
                if w == 0:
                    break
                attempts += 1
                if attempts > 200:   # safety valve – rare symbols may be hard to avoid
                    break
        self.force_result = None

    # ------------------------------------------------------------------
    #  SPIN
    # ------------------------------------------------------------------
    def start_spin(self):
        # Reload config so host can change RTP mid-session without restarting
        self.load_config()

        # Decide result
        if self.secret_force:
            self.force_result  = self.secret_force
            self.secret_force  = None
        elif random.uniform(0.0, 100.0) <= self.win_percentage:
            self.force_result = 'W'
        else:
            self.force_result = 'L'

        self._generate_forced_outcome()

        # Build reel strips (smooth scrolling queue)
        lengths = [20 + random.randint(0,5), 35 + random.randint(0,5), 50 + random.randint(0,5)]
        self.reel_strips = [[], [], []]
        for c in range(3):
            for _ in range(lengths[c]):
                self.reel_strips[c].append(self._rand())
            # The last 3 must land exactly on target (bottom-to-top order)
            self.reel_strips[c] += [self.grid[c][2], self.grid[c][1], self.grid[c][0]]
            self.next_symbols[c]  = self.reel_strips[c].pop(0)

        self.state          = "SPINNING"
        self.spinning_cols  = [True, True, True]
        self.last_win       = 0.0
        self.winning_lines  = []

    # ------------------------------------------------------------------
    #  EVENTS
    # ------------------------------------------------------------------
    def handle_events(self) -> bool:
        vmp = self._translate_mouse(pygame.mouse.get_pos())

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            # ── Keyboard ──────────────────────────────────────────────
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.is_fullscreen = not self.is_fullscreen
                    if self.is_fullscreen:
                        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        self.screen = pygame.display.set_mode((450, 768), pygame.RESIZABLE)
                        
                elif event.key == pygame.K_F1:
                    self.edit_mode = not self.edit_mode
                    
                if self.edit_mode:
                    if event.key == pygame.K_1: self.edit_target = 1
                    if event.key == pygame.K_2: self.edit_target = 2
                    
                    dx, dy = 0, 0
                    if event.key == pygame.K_UP:    dy = -1
                    if event.key == pygame.K_DOWN:  dy = 1
                    if event.key == pygame.K_LEFT:  dx = -1
                    if event.key == pygame.K_RIGHT: dx = 1
                    
                    if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                        dx *= 10; dy *= 10
                        
                    if dx != 0 or dy != 0:
                        global AUTO_SPIN_CENTER, LINES_POS, LINES_RECT
                        if self.edit_target == 1:
                            AUTO_SPIN_CENTER = (AUTO_SPIN_CENTER[0]+dx, AUTO_SPIN_CENTER[1]+dy)
                        elif self.edit_target == 2:
                            LINES_POS = (LINES_POS[0]+dx, LINES_POS[1]+dy)
                            LINES_RECT.x += dx; LINES_RECT.y += dy
                            
                    if event.key == pygame.K_s:
                        self.save_config()
                        self.save_text_timer = 90 # Show for 1.5 seconds

                elif self.typing_bet:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        self._commit_bet()
                    elif event.key == pygame.K_BACKSPACE:
                        self.typing_bet_text = self.typing_bet_text[:-1]
                    elif event.unicode in "0123456789.":
                        # Allow only one decimal point
                        if event.unicode != '.' or '.' not in self.typing_bet_text:
                            self.typing_bet_text += event.unicode

                elif self.typing_lines:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        self._commit_lines()
                    elif event.key == pygame.K_BACKSPACE:
                        self.typing_lines_text = self.typing_lines_text[:-1]
                    elif event.unicode.isdigit():
                        self.typing_lines_text += event.unicode

                elif self.state == "IDLE":
                    # ── Hidden cheat hotkeys ──────────────────────────
                    char = event.unicode.lower()
                    if char == self.hotkey_win:  self.secret_force = 'W'
                    if char == self.hotkey_lose: self.secret_force = 'L'
                    if char == self.hotkey_bot:  self.secret_force = 'B'

            # ── Mouse ─────────────────────────────────────────────────
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Commit text inputs if user clicked somewhere else
                if self.typing_bet and not BET_RECT.collidepoint(vmp):
                    self._commit_bet()
                if self.typing_lines and not LINES_RECT.collidepoint(vmp):
                    self._commit_lines()

                # Only act on UI clicks when the machine is idle
                if self.state in ("IDLE", "AUTO_WAIT") and not self.typing_bet and not self.typing_lines:
                    # Bet value input
                    if BET_RECT.collidepoint(vmp):
                        self.typing_bet      = True
                        self.typing_bet_text = f"{self.bet:.0f}" if self.bet.is_integer() else str(self.bet)
                        self.auto_spin_active = False

                    # Lines / rounds input
                    elif LINES_RECT.collidepoint(vmp):
                        self.typing_lines      = True
                        self.typing_lines_text = str(self.auto_spins)
                        self.auto_spin_active  = False

                    # ── Auto-spin toggle ─────────────────────────────
                    else:
                        dx2 = vmp[0] - AUTO_SPIN_CENTER[0]
                        dy2 = vmp[1] - AUTO_SPIN_CENTER[1]
                        if dx2*dx2 + dy2*dy2 <= 55**2:
                            self._toggle_auto_spin()

                        # ── Manual spin ──────────────────────────────
                        dx = vmp[0] - SPIN_BTN_CENTER[0]
                        dy = vmp[1] - SPIN_BTN_CENTER[1]
                        if dx*dx + dy*dy <= SPIN_BTN_RADIUS**2:
                            self.auto_spin_active = False
                            if self.balance >= self.bet > 0:
                                self.balance -= self.bet
                                self.start_spin()

                        # ── Bet -/+ ──────────────────────────────────
                        elif BET_MINUS_RECT.collidepoint(vmp):
                            self.bet = max(self.bet_min, self.bet - self.bet_step)
                            self.auto_spin_active = False
                        elif BET_PLUS_RECT.collidepoint(vmp):
                            new_bet = self.bet + self.bet_step
                            if new_bet <= self.balance:   # can't bet more than you have
                                self.bet = new_bet
                            self.auto_spin_active = False

        return True

    def _toggle_auto_spin(self):
        """Start or pause the auto-spin sequence."""
        if self.auto_spins <= 0:
            return  # nothing to spin
        self.auto_spin_active = not self.auto_spin_active
        # If just activated and we're idle, kick off the first spin
        if self.auto_spin_active and self.state == "IDLE" and self.balance >= self.bet:
            self.auto_spins -= 1
            self.balance    -= self.bet
            self.start_spin()

    # ------------------------------------------------------------------
    #  UPDATE
    # ------------------------------------------------------------------
    def update(self):
        if self.state == "SPINNING":
            all_done = True
            for c in range(3):
                if not self.spinning_cols[c]:
                    continue
                all_done = False
                self.y_offset[c] += self.spin_speed
                if self.y_offset[c] >= self.cell_h:
                    self.y_offset[c] -= self.cell_h
                    self.grid[c].insert(0, self.next_symbols[c])
                    self.grid[c].pop()
                    if self.reel_strips[c]:
                        self.next_symbols[c] = self.reel_strips[c].pop(0)
                    else:
                        self.y_offset[c]      = 0.0
                        self.spinning_cols[c] = False

            if all_done:
                self.state      = "EVALUATING"
                self.spin_timer = 60   # ~1 second display

        elif self.state == "EVALUATING":
            if self.spin_timer == 60:           # first frame → calc wins
                w, lines = self.check_wins()
                self.last_win      = w
                self.winning_lines = lines
                self.balance      += w

            self.spin_timer -= 1
            if self.spin_timer <= 0:
                if self.auto_spin_active and self.auto_spins > 0 and self.balance >= self.bet:
                    self.spin_timer = 90        # pause so user can see result
                    self.state      = "AUTO_WAIT"
                else:
                    self.auto_spin_active = False
                    self.state            = "IDLE"

        elif self.state == "AUTO_WAIT":
            self.spin_timer -= 1
            if self.spin_timer <= 0:
                if self.balance >= self.bet and self.auto_spins > 0:
                    self.auto_spins -= 1
                    self.balance    -= self.bet
                    self.start_spin()
                else:
                    self.auto_spin_active = False
                    self.state            = "IDLE"
                    
        # Fade out save text
        if self.save_text_timer > 0:
            self.save_text_timer -= 1

    # ------------------------------------------------------------------
    #  DRAW
    # ------------------------------------------------------------------
    def _draw_symbol(self, surface, sym_idx: int, rect, is_winning: bool = False):
        if 0 <= sym_idx < len(SYMBOLS_CACHE):
            surface.blit(SYMBOLS_CACHE[sym_idx], rect)
        if is_winning:
            pygame.draw.rect(surface, WIN_COLOR, rect, width=4)
            if pygame.time.get_ticks() % 500 < 250:
                pygame.draw.rect(surface, (255, 255, 255), rect, width=7)

    def draw(self):
        vs = self.virtual_surface
        vs.fill(BG_COLOR)

        # Background
        if self.machine_bg:
            vs.blit(self.machine_bg, (0, 0))

        # Slot reels
        grid_rect = pygame.Rect(GRID_X, GRID_Y, 3 * (COL_WIDTH + PADDING_X), SLOT_HEIGHT)
        old_clip  = vs.get_clip()
        vs.set_clip(grid_rect)

        for c in range(3):
            for r in range(4):
                sym_r = r - 1
                sym   = (self.next_symbols[c] if self.spinning_cols[c] else self.grid[c][0]) if sym_r < 0 else self.grid[c][sym_r]
                x     = GRID_X + c * (COL_WIDTH + PADDING_X)
                y     = GRID_Y + r * self.cell_h - self.cell_h + self.y_offset[c]
                rect  = pygame.Rect(x, y, COL_WIDTH, self.cell_h)
                is_win = (
                    sym_r >= 0 and
                    self.state in ("EVALUATING", "AUTO_WAIT", "IDLE") and
                    any((c, sym_r) in line for line in self.winning_lines)
                )
                self._draw_symbol(vs, sym, rect, is_win)

        vs.set_clip(old_clip)

        # HUD texts
        def txt(font, text, color, center):
            s = font.render(text, True, color)
            vs.blit(s, s.get_rect(center=center))

        txt(self.font_mid, f"R$ {self.balance:.2f}",  (255, 215, 0), CREDIT_POS)
        txt(self.font_mid, "1.00",                    (255, 215, 0), COIN_VAL_POS)

        win_c = (0, 255, 0) if self.last_win > 0 else (255, 215, 0)
        txt(self.font_mid, f"R$ {self.last_win:.2f}", win_c,         LAST_WIN_POS)

        # Bet display / typing
        if self.typing_bet:
            pygame.draw.rect(vs, (80, 0, 0), BET_RECT)
            txt(self.font_mid, f"R$ {self.typing_bet_text}_", TEXT_COLOR, BET_POS)
        else:
            txt(self.font_mid, f"R$ {self.bet:.2f}", TEXT_COLOR, BET_POS)

        # Lines / auto-spin counter
        if self.typing_lines:
            pygame.draw.rect(vs, (80, 0, 0), LINES_RECT)
            txt(self.font_mid, f"{self.typing_lines_text}_", TEXT_COLOR, LINES_POS)
        elif self.auto_spin_active:
            txt(self.font_mid, f"{self.auto_spins}...", (0, 255, 180), LINES_POS)
        else:
            txt(self.font_mid, str(self.auto_spins), TEXT_COLOR, LINES_POS)

        # Auto-spin active glow ring
        if self.auto_spin_active:
            pygame.draw.circle(vs, (0, 255, 0), AUTO_SPIN_CENTER, 36, width=4)

        # Big win banner (only during evaluation window)
        if self.last_win > 0 and self.state in ("EVALUATING", "AUTO_WAIT"):
            cx, cy = VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT // 2 - 50
            shadow = self.font_large.render(f"GANHOU: R${self.last_win:.2f}!", True, (0, 0, 0))
            banner = self.font_large.render(f"GANHOU: R${self.last_win:.2f}!", True, (0, 255, 0))
            vs.blit(shadow, shadow.get_rect(center=(cx+2, cy+2)))
            vs.blit(banner, banner.get_rect(center=(cx,   cy  )))

        # State indicator (tiny, top-left corner)
        state_map = {"IDLE": ("PRONTO",   TEXT_COLOR),
                     "SPINNING":  ("GIRANDO", (255, 200, 0)),
                     "EVALUATING":("AVALIANDO", (200, 200, 255)),
                     "AUTO_WAIT": ("AUTO...", (0, 255, 180))}
        slabel, scolor = state_map.get(self.state, (self.state, TEXT_COLOR))
        txt(self.font_small, slabel, scolor, (50, 20))

        # Saldo insuficiente warning
        if self.balance < self.bet:
            txt(self.font_mid, "SALDO INSUFICIENTE!", (255, 50, 50), (VIRTUAL_WIDTH//2, 285))
            
        # Live Edit Mode Highlights
        if self.edit_mode:
            target_name = ""
            if self.edit_target == 1:
                pygame.draw.circle(vs, (255,0,0), AUTO_SPIN_CENTER, 36, 2)
                target_name = "AUTO-RODAR BOTÃO"
            elif self.edit_target == 2:
                pygame.draw.rect(vs, (255,0,0), LINES_RECT, 2)
                target_name = "AUTO-RODAR TEXTO"
                
            txt(self.font_mid, f"MODO EDICAO: {target_name}", (255,50,50), (VIRTUAL_WIDTH//2, 260))
            txt(self.font_small, "Use Setas p/ mover. Shift=Rapido. [1][2] Troca. [S] Salva", (200,200,200), (VIRTUAL_WIDTH//2, 240))
            
            if self.save_text_timer > 0:
                txt(self.font_large, "SALVO COM SUCESSO!", (0,255,0), (VIRTUAL_WIDTH//2, 200))

        # Aspect-ratio letterbox scaling
        win_w, win_h = self.screen.get_size()
        scale    = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)
        sw, sh   = int(VIRTUAL_WIDTH * scale), int(VIRTUAL_HEIGHT * scale)
        ox, oy   = (win_w - sw) // 2, (win_h - sh) // 2
        scaled   = pygame.transform.smoothscale(vs, (sw, sh))
        self.screen.fill((0, 0, 0))
        self.screen.blit(scaled, (ox, oy))
        pygame.display.flip()

    # ------------------------------------------------------------------
    #  MAIN LOOP
    # ------------------------------------------------------------------
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()


if __name__ == "__main__":
    SlotApp().run()
