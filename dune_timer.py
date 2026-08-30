#!/usr/bin/env python3
"""Dune Imperium — Timer de partie à deux équipes."""

import tkinter as tk
import threading
import time
import subprocess, shutil

# ── Sons (cross-platform) ────────────────────────────────────────────────────

def _beep(freq: int, duration_ms: int):
    """Joue un bip. Utilise winsound sur Windows, beep/paplay sur Linux."""
    try:
        import winsound
        winsound.Beep(freq, duration_ms)
    except ImportError:
        if shutil.which('beep'):
            subprocess.run(['beep', '-f', str(freq), '-l', str(duration_ms)],
                           stderr=subprocess.DEVNULL)

def play_personal_expired():
    def run():
        for _ in range(3):
            _beep(880, 130)
            time.sleep(0.04)
        _beep(1100, 300)
    threading.Thread(target=run, daemon=True).start()

def play_team_expired():
    def run():
        for freq in [660, 550, 440, 330, 220]:
            _beep(freq, 240)
        _beep(150, 900)
    threading.Thread(target=run, daemon=True).start()

# ── Utils ─────────────────────────────────────────────────────────────────────

def fmt(s: float) -> str:
    s = max(0.0, s)
    return f"{int(s) // 60:02d}:{int(s) % 60:02d}"

# ── Palette ───────────────────────────────────────────────────────────────────

BG       = '#0d0600'
T1C      = '#d4920a'   # or (gold)
T2C      = '#3a8adf'   # bleu
T1BG     = '#1a0d00'
T2BG     = '#00101a'
TXT      = '#f0d070'
DIM      = '#555555'
TC       = [T1C, T2C]
TNAMES   = ['Équipe 1', 'Équipe 2']
TBGS     = [T1BG, T2BG]

# ═════════════════════════════════════════════════════════════════════════════
#  ÉCRAN DE CONFIGURATION
# ═════════════════════════════════════════════════════════════════════════════

class ConfigScreen(tk.Frame):
    def __init__(self, master, on_start):
        super().__init__(master, bg=BG)
        self.on_start = on_start
        self.pack(fill='both', expand=True)
        self._build()

    def _build(self):
        tk.Label(self, text='DUNE IMPERIUM', bg=BG, fg=T1C,
                 font=('Georgia', 30, 'bold')).pack(pady=(35, 4))
        tk.Label(self, text='Configuration de la partie', bg=BG, fg=TXT,
                 font=('Georgia', 13)).pack(pady=(0, 25))

        # Temps
        tf = tk.Frame(self, bg=BG)
        tf.pack()
        self.p_var = self._field(tf, 'Temps personnel / tour (sec)', 90, 0)
        self.t_var = self._field(tf, "Temps d'équipe ajouté / manche (sec)", 120, 1)
        self.c_var = self._field(tf, "Temps d'équipe conservé / manche (%)", 50, 2)

        # Joueurs
        nf = tk.Frame(self, bg=BG)
        nf.pack(pady=18, padx=50, fill='x')
        self.names1 = self._team_block(nf, 'Équipe 1', T1C, T1BG,
                                        ['Joueur 1', 'Joueur 2', 'Joueur 3'], 0)
        self.names2 = self._team_block(nf, 'Équipe 2', T2C, T2BG,
                                        ['Joueur 4', 'Joueur 5', 'Joueur 6'], 1)

        tk.Button(self, text='▶   DÉMARRER LA PARTIE', bg=T1C, fg=BG,
                  activebackground='#f0a820', font=('Georgia', 14, 'bold'),
                  relief='flat', padx=28, pady=12, cursor='hand2',
                  command=self._go).pack(pady=28)

    def _field(self, parent, label, default, row):
        tk.Label(parent, text=label, bg=BG, fg=TXT, font=('Georgia', 11),
                 anchor='w').grid(row=row, column=0, sticky='w', pady=7, padx=(0, 18))
        var = tk.IntVar(value=default)
        tk.Entry(parent, textvariable=var, bg='#1a0d00', fg=TXT,
                 insertbackground=TXT, font=('Courier', 13, 'bold'),
                 width=6, relief='flat', bd=6, justify='center').grid(row=row, column=1)
        return var

    def _team_block(self, parent, title, color, bg, defaults, col):
        f = tk.LabelFrame(parent, text=title, bg=BG, fg=color,
                           font=('Georgia', 12, 'bold'), bd=2, relief='groove',
                           padx=12, pady=8)
        f.grid(row=0, column=col, padx=12, sticky='nsew')
        parent.columnconfigure(col, weight=1)
        vars_ = []
        for i, d in enumerate(defaults):
            var = tk.StringVar(value=d)
            vars_.append(var)
            row = tk.Frame(f, bg=BG)
            row.pack(fill='x', pady=2)
            tk.Label(row, text=f'J{i+1}', bg=BG, fg=DIM,
                     font=('Georgia', 10), width=3).pack(side='left')
            tk.Entry(row, textvariable=var, bg=bg, fg=color,
                     insertbackground=color, font=('Georgia', 11),
                     relief='flat', bd=4).pack(side='left', fill='x', expand=True)
        return vars_

    def _go(self):
        try:
            pt = int(self.p_var.get())
            tt = int(self.t_var.get())
            ct = int(self.c_var.get())
            assert pt > 0 and tt > 0 and 0 <= ct <= 100
        except Exception:
            return
        self.on_start({
            'personal': pt,
            'team_round': tt,
            'carry_pct': ct / 100.0,
            'names': [
                [v.get().strip() or f'Joueur {i+1}' for i, v in enumerate(self.names1)],
                [v.get().strip() or f'Joueur {i+4}' for i, v in enumerate(self.names2)],
            ],
        })

# ═════════════════════════════════════════════════════════════════════════════
#  ÉCRAN DE JEU
# ═════════════════════════════════════════════════════════════════════════════

class GameScreen(tk.Frame):
    def __init__(self, master, cfg):
        super().__init__(master, bg=BG)
        self.cfg = cfg
        self.pack(fill='both', expand=True)

        # État du jeu
        self.round_num = 1
        self.team_time = [float(cfg['team_round']), float(cfg['team_round'])]
        self.active_team: int | None = None
        self.active_player: int | None = None

        # État timer
        self.state = 'idle'   # idle | personal | team | expired
        self.personal_rem = 0.0
        self._stop_evt = threading.Event()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

        self._build()

    # ── Construction de l'UI ──────────────────────────────────────────────────

    def _build(self):
        # ── En-tête
        hdr = tk.Frame(self, bg=BG, pady=6)
        hdr.pack(fill='x', padx=15)
        tk.Label(hdr, text='DUNE IMPERIUM', bg=BG, fg=T1C,
                 font=('Georgia', 17, 'bold')).pack(side='left')
        self.round_lbl = tk.Label(hdr, text='Manche 1', bg=BG, fg=TXT,
                                   font=('Georgia', 12))
        self.round_lbl.pack(side='left', padx=22)
        self.new_round_btn = tk.Button(
            hdr, text='+ Nouvelle manche', bg='#1a0d00', fg=T1C,
            activebackground='#2a1a00', font=('Georgia', 10),
            relief='flat', padx=10, pady=3, cursor='hand2',
            command=self._new_round)
        self.new_round_btn.pack(side='right')

        tk.Frame(self, bg='#3a2000', height=1).pack(fill='x')

        # ── Panneaux équipes
        tpanel = tk.Frame(self, bg=BG)
        tpanel.pack(fill='x', padx=10, pady=8)
        self.player_btns: list[list[tk.Button]] = [[], []]
        self.team_time_lbl: list[tk.StringVar] = []
        for t in range(2):
            self._build_team_panel(tpanel, t)

        tk.Frame(self, bg='#222', height=1).pack(fill='x', padx=10)

        # ── Zone tour actif
        self._build_turn_area()

    def _build_team_panel(self, parent, t):
        c, bg = TC[t], TBGS[t]
        f = tk.Frame(parent, bg=bg, bd=1, relief='groove')
        f.pack(side='left', fill='both', expand=True, padx=5)

        tk.Label(f, text=TNAMES[t], bg=bg, fg=c,
                 font=('Georgia', 12, 'bold'), pady=3).pack()

        tv = tk.StringVar(value=fmt(self.team_time[t]))
        self.team_time_lbl.append(tv)
        tk.Label(f, textvariable=tv, bg=bg, fg=c,
                 font=('Courier', 20, 'bold')).pack()

        br = tk.Frame(f, bg=bg)
        br.pack(pady=6)
        for p, name in enumerate(self.cfg['names'][t]):
            btn = tk.Button(br, text=name, bg=BG, fg=c,
                            activebackground=bg, font=('Georgia', 10),
                            relief='flat', padx=8, pady=5, cursor='hand2',
                            command=lambda tt=t, pp=p: self._start_turn(tt, pp))
            btn.pack(side='left', padx=3)
            self.player_btns[t].append(btn)

    def _build_turn_area(self):
        self._area = tk.Frame(self, bg=BG)
        self._area.pack(fill='both', expand=True, padx=25, pady=6)

        self.hint_lbl = tk.Label(self._area,
                                  text='Sélectionne un joueur pour commencer',
                                  bg=BG, fg=DIM, font=('Georgia', 12))
        self.hint_lbl.pack(pady=(4, 0))

        self.state_lbl = tk.Label(self._area, text='', bg=BG, fg='#aaa',
                                   font=('Georgia', 10, 'italic'))
        self.state_lbl.pack()

        # Timers côte à côte
        tf = tk.Frame(self._area, bg=BG)
        tf.pack(pady=10)

        pf = tk.Frame(tf, bg=BG)
        pf.pack(side='left', padx=45)
        tk.Label(pf, text='Temps personnel', bg=BG, fg=DIM,
                 font=('Georgia', 9)).pack()
        self.p_lbl = tk.Label(pf, text=fmt(self.cfg['personal']),
                               bg=BG, fg=TXT, font=('Courier', 44, 'bold'))
        self.p_lbl.pack()
        self.p_bar = tk.Canvas(pf, bg='#111', height=6, width=220,
                                highlightthickness=0)
        self.p_bar.pack(pady=2)

        qf = tk.Frame(tf, bg=BG)
        qf.pack(side='left', padx=45)
        tk.Label(qf, text="Temps d'équipe", bg=BG, fg=DIM,
                 font=('Georgia', 9)).pack()
        self.t_lbl = tk.Label(qf, text='--:--', bg=BG, fg=DIM,
                               font=('Courier', 44, 'bold'))
        self.t_lbl.pack()
        self.t_bar = tk.Canvas(qf, bg='#111', height=6, width=220,
                                highlightthickness=0)
        self.t_bar.pack(pady=2)

        # Boutons d'action
        bf = tk.Frame(self._area, bg=BG)
        bf.pack(pady=10)

        self.end_btn = tk.Button(
            bf, text='■   FIN DE TOUR',
            bg='#3a0808', fg='#ff9090', activebackground='#5a1010',
            font=('Georgia', 12, 'bold'), relief='flat',
            padx=18, pady=10, cursor='hand2', state='disabled',
            command=self._end_turn)
        self.end_btn.pack(side='left', padx=12)

        self.new_btn = tk.Button(
            bf, text='▶   NOUVEAU TIMER  (même équipe)',
            bg='#082a12', fg='#70e090', activebackground='#0f4020',
            font=('Georgia', 12, 'bold'), relief='flat',
            padx=18, pady=10, cursor='hand2', state='disabled',
            command=self._new_timer_same_team)
        self.new_btn.pack(side='left', padx=12)

    # ── Logique ───────────────────────────────────────────────────────────────

    def _start_turn(self, team: int, player: int):
        self._stop_timer()
        self.active_team = team
        self.active_player = player

        name = self.cfg['names'][team][player]
        self.hint_lbl.config(text=f'{name}  ·  {TNAMES[team]}', fg=TC[team])
        self.state_lbl.config(text='Temps personnel en cours…', fg='#aaa')

        self.personal_rem = float(self.cfg['personal'])
        self.state = 'personal'

        self.end_btn.config(state='normal', bg='#3a0808')
        self.new_btn.config(state='disabled')
        self.new_round_btn.config(state='disabled')
        self._set_btn_states()
        self._bar(self.p_bar, 1.0, T1C)
        self._bar(self.t_bar, 0.0, DIM)
        self.p_lbl.config(text=fmt(self.personal_rem), fg=TXT)
        self.t_lbl.config(text='--:--', fg=DIM)

        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _end_turn(self):
        self._stop_timer()
        self.state = 'idle'
        self.hint_lbl.config(text='Sélectionne un joueur pour commencer', fg=DIM)
        self.state_lbl.config(text='', fg='#aaa')
        self.p_lbl.config(text=fmt(self.cfg['personal']), fg=TXT)
        self.t_lbl.config(text='--:--', fg=DIM)
        self._bar(self.p_bar, 1.0, '#555')
        self._bar(self.t_bar, 0.0, '#555')
        self.end_btn.config(state='disabled', bg='#3a0808')
        self.new_btn.config(state='disabled')
        self.new_round_btn.config(state='normal')
        self._set_btn_states()
        self._update_team_labels()
        self._area.config(bg=BG)

    def _new_timer_same_team(self):
        """Arrête le timer, invite à choisir un joueur de la même équipe."""
        if self.active_team is None:
            return
        t = self.active_team
        self._stop_timer()
        self.state = 'idle'
        self.active_player = None
        self.hint_lbl.config(
            text=f'Sélectionne un joueur {TNAMES[t]}  ↑', fg=TC[t])
        self.state_lbl.config(text='', fg='#aaa')
        self.p_lbl.config(text=fmt(self.cfg['personal']), fg=TXT)
        self.t_lbl.config(text='--:--', fg=DIM)
        self.end_btn.config(state='disabled', bg='#3a0808')
        self.new_btn.config(state='disabled')
        self.new_round_btn.config(state='normal')
        self._set_btn_states(highlight=t)
        self._update_team_labels()

    def _new_round(self):
        if self.state != 'idle':
            return
        self.round_num += 1
        for i in range(2):
            self.team_time[i] = (self.team_time[i] * self.cfg['carry_pct']
                                  + self.cfg['team_round'])
        self.round_lbl.config(text=f'Manche {self.round_num}')
        self._update_team_labels()

    # ── Thread timer ─────────────────────────────────────────────────────────

    def _loop(self):
        last = time.monotonic()
        while not self._stop_evt.is_set():
            time.sleep(0.05)
            now = time.monotonic()
            dt = now - last
            last = now
            with self._lock:
                if self.state == 'personal':
                    self.personal_rem -= dt
                    if self.personal_rem <= 0:
                        self.personal_rem = 0.0
                        self.state = 'team'
                        self.after(0, self._on_personal_done)
                    else:
                        v = self.personal_rem
                        self.after(0, lambda x=v: self._tick_personal(x))
                elif self.state == 'team':
                    self.team_time[self.active_team] -= dt
                    if self.team_time[self.active_team] <= 0:
                        self.team_time[self.active_team] = 0.0
                        self.state = 'expired'
                        self.after(0, self._on_team_done)
                    else:
                        v = self.team_time[self.active_team]
                        self.after(0, lambda x=v: self._tick_team(x))

    def _stop_timer(self):
        self._stop_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.3)
        self._thread = None

    # ── Callbacks affichage (main thread) ────────────────────────────────────

    def _on_personal_done(self):
        play_personal_expired()
        self.p_lbl.config(text='00:00', fg='#ff6020')
        self._bar(self.p_bar, 0.0, '#ff4000')
        at = self.active_team
        self.state_lbl.config(
            text="⚠  Temps personnel écoulé — temps d'équipe en cours",
            fg='#ff8030')
        self.t_lbl.config(text=fmt(self.team_time[at]), fg=TC[at])
        self.new_btn.config(state='normal')
        self._update_team_labels()

    def _on_team_done(self):
        play_team_expired()
        self.t_lbl.config(text='00:00', fg='#ff2020')
        self._bar(self.t_bar, 0.0, '#ff0000')
        self.state_lbl.config(text="⛔  Temps d'équipe épuisé !", fg='#ff2020')
        self.end_btn.config(bg='#700808')
        self.new_btn.config(state='disabled')
        self._update_team_labels()
        self._flash(5)

    def _tick_personal(self, v: float):
        ratio = v / self.cfg['personal']
        color = TXT if ratio > 0.25 else '#ff8030'
        bar_c = '#c8860a' if ratio > 0.25 else '#ff6020'
        self.p_lbl.config(text=fmt(v), fg=color)
        self._bar(self.p_bar, ratio, bar_c)

    def _tick_team(self, v: float):
        at = self.active_team
        self.t_lbl.config(text=fmt(v), fg=TC[at])
        ref = float(self.cfg['team_round'])
        ratio = min(1.0, v / ref) if ref > 0 else 0.0
        self._bar(self.t_bar, ratio, TC[at])
        self._update_team_labels()

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _update_team_labels(self):
        for i in range(2):
            self.team_time_lbl[i].set(fmt(self.team_time[i]))

    def _set_btn_states(self, highlight: int | None = None):
        """
        En cours de timer: tous désactivés.
        Sinon: tous actifs. Si highlight=t, met en valeur l'équipe t.
        """
        running = self.state in ('personal', 'team', 'expired')
        for t in range(2):
            for p, btn in enumerate(self.player_btns[t]):
                if running:
                    btn.config(state='disabled', relief='flat', bd=0, fg=DIM)
                else:
                    btn.config(state='normal')
                    if highlight is None:
                        btn.config(relief='flat', bd=0, fg=TC[t])
                    elif t == highlight:
                        btn.config(relief='solid', bd=2, fg=TC[t])
                    else:
                        btn.config(relief='flat', bd=0, fg=DIM)

    def _bar(self, canvas: tk.Canvas, ratio: float, color: str):
        canvas.delete('all')
        w = canvas.winfo_width()
        w = w if w > 2 else 220
        if ratio > 0:
            canvas.create_rectangle(0, 0, int(w * ratio), 6,
                                     fill=color, outline='')

    def _flash(self, n: int):
        if n <= 0:
            for w in (self._area, self.hint_lbl, self.state_lbl,
                      self.p_lbl, self.t_lbl):
                w.config(bg=BG)
            return
        flash = '#2a0000' if n % 2 == 1 else BG
        for w in (self._area, self.hint_lbl, self.state_lbl,
                  self.p_lbl, self.t_lbl):
            w.config(bg=flash)
        self.after(320, lambda: self._flash(n - 1))

# ═════════════════════════════════════════════════════════════════════════════
#  APPLICATION
# ═════════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Dune Imperium — Timer')
        self.geometry('880x630')
        self.minsize(760, 560)
        self.configure(bg=BG)
        self._screen: tk.Frame | None = None
        self._show_config()

    def _show_config(self):
        if self._screen:
            self._screen.destroy()
        self._screen = ConfigScreen(self, self._start)

    def _start(self, cfg: dict):
        if self._screen:
            self._screen.destroy()
        self._screen = GameScreen(self, cfg)


if __name__ == '__main__':
    App().mainloop()
