from customtkinter import *
from tkinter import filedialog
import webbrowser
import threading
import subprocess
import json
import sys
import os

################## Main atributes of the window ##################
app = CTk()
app._set_appearance_mode("dark")

#Screen-aware window size so it fits smaller displays
sw = app.winfo_screenwidth()
sh = app.winfo_screenheight()
w = min(840, max(720, sw - 80))
h = min(910, max(650, sh - 80))
app.geometry(f"{w}x{h}")
app.eval('tk::PlaceWindow . center')
app.title("Battleship Playground")

#Icon is optional (avoid crashing if the file is missing)
try:
    app.iconbitmap("app_images/ship.ico")
except Exception:
    pass

app.resizable(True, True)
app.minsize(720, 650)

################## App Layout ##################
#Root grid
app.grid_rowconfigure(0, weight=1)
app.grid_columnconfigure(0, weight=1)

#Outer padding wrapper
content_frame = CTkScrollableFrame(app, fg_color="transparent")
content_frame.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)

#Inside wrapper: top bar + main area
content_frame.grid_rowconfigure(0, weight=0)
content_frame.grid_rowconfigure(1, weight=1)

#Fixed widths inside wrapper
content_frame.grid_columnconfigure(0, weight=1, minsize=420)
content_frame.grid_columnconfigure(1, weight=1, minsize=280)

#Top bar
top_frame = CTkFrame(content_frame, height=60, fg_color="#1f1f1f")
top_frame.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
top_frame.grid_propagate(False)

#Left panel
left_frame = CTkFrame(content_frame, fg_color="#303030")
left_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
left_frame.grid_propagate(True)

#Right panel
right_frame = CTkFrame(content_frame, fg_color="#202020")
right_frame.grid(row=1, column=1, sticky="nsew")
right_frame.grid_propagate(True)

################# Top Bar (Title + Version + Status) #################
#One inner container so alignment is predictable
top_inner = CTkFrame(top_frame, fg_color="transparent")
top_inner.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)

top_frame.grid_rowconfigure(0, weight=1)
top_frame.grid_columnconfigure(0, weight=1)

#Inner grid
top_inner.grid_columnconfigure(0, weight=1)
top_inner.grid_columnconfigure(1, weight=0)
top_inner.grid_rowconfigure(0, weight=1)

#LEFT: Title + Version on same line
title_row = CTkFrame(top_inner, fg_color="transparent")
title_row.grid(row=0, column=0, sticky="w")

title_lbl = CTkLabel(title_row, text="Battleship Playground", font=("Segoe UI", 24, "bold"), text_color="white")
title_lbl.grid(row=0, column=0, sticky="w")

version_lbl = CTkLabel(title_row, text="v1.0", font=("Segoe UI", 13), text_color="#a9a9a9")
version_lbl.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(6, 0))

#RIGHT: Status pill
status_pill = CTkLabel(top_inner, text="● Ready", font=("Segoe UI", 13, "bold"), text_color="#6CFF4D", fg_color="#202020", corner_radius=18, padx=0, pady=7)
status_pill.grid(row=0, column=1, sticky="e", padx=50, pady=(6, 0))

#Subtle divider line at bottom of top bar
divider = CTkFrame(top_frame, height=1, fg_color="#2a2a2a")
divider.grid(row=1, column=0, sticky="ew")

################# Left Panel: Card Boxes #################
left_frame.grid_rowconfigure(0, weight=0)
left_frame.grid_rowconfigure(1, weight=0)
left_frame.grid_rowconfigure(2, weight=0)
left_frame.grid_rowconfigure(3, weight=0)
left_frame.grid_rowconfigure(4, weight=1)
left_frame.grid_rowconfigure(5, weight=0)
left_frame.grid_columnconfigure(0, weight=1)

CARD_BG = "#262626"
CARD_BORDER = "#3a3a3a"
TEXT_MUTED = "#a9a9a9"

AI_LABELS = [
    "Random Move AI",
    "Constraint-Aware AI",
    "No-Adjacency Rule AI",
    "No-Singleton Ships AI",
    "Probabilistic Sampling AI",
    "Bayesian Belief Sampling AI",
    "Heuristic Bayesian Sampling AI",
    "Probabilistic-Bayesian Hybrid AI",
    "Probabilistic-Heuristic Bayesian Hybrid AI",
]

BATCH_AI_LABELS = ["All available models"] + AI_LABELS


# ========== Card 1: Human vs AI ==========
card_human = CTkFrame(left_frame, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color=CARD_BORDER)
card_human.grid(row=1, column=0, sticky="ew", padx=12, pady=5)
card_human.grid_columnconfigure(1, weight=1)

CTkLabel(card_human, text="Human vs AI", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 8))
CTkLabel(card_human, text="Who starts:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=1, column=0, sticky="w", padx=12, pady=4)
who_starts = CTkOptionMenu(card_human, values=["You start", "AI starts"], fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
who_starts.grid(row=1, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_human, text="Opponent AI:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=2, column=0, sticky="w", padx=12, pady=4)
ai_vs_menu = CTkOptionMenu(card_human, values=AI_LABELS, fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
ai_vs_menu.grid(row=2, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_human, text="AI delay (ms):", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=12, pady=4)
ai_delay = CTkEntry(card_human)
ai_delay.insert(0, "300")
ai_delay.grid(row=3, column=1, sticky="ew", padx=12, pady=4)

btn_play = CTkButton(card_human, text="Play Now", height=34, fg_color="#1C5149")
btn_play.grid(row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 12))

# ========== Card 2: Batch Simulation ==========
card_batch = CTkFrame(left_frame, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color=CARD_BORDER)
card_batch.grid(row=2, column=0, sticky="ew", padx=12, pady=0)
card_batch.grid_columnconfigure(1, weight=1)

CTkLabel(card_batch, text="Batch Simulation", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 8))

CTkLabel(card_batch, text="Sim count:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=1, column=0, sticky="w", padx=12, pady=4)
batch_count = CTkEntry(card_batch)
batch_count.insert(0, "1000")
batch_count.grid(row=1, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_batch, text="Sim type:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=2, column=0, sticky="w", padx=12, pady=4)
batch_type = CTkOptionMenu(card_batch, values=["random", "reproducible", "academic"], fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
batch_type.set("reproducible")
batch_type.grid(row=2, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_batch, text="Seed:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=12, pady=4)
batch_seed = CTkEntry(card_batch)
batch_seed.insert(0, "42")
batch_seed.grid(row=3, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_batch, text="AI type:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=4, column=0, sticky="w", padx=12, pady=4)
batch_ai_menu = CTkOptionMenu(card_batch, values=BATCH_AI_LABELS, fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
batch_ai_menu.grid(row=4, column=1, sticky="ew", padx=12, pady=4)

batch_report = CTkCheckBox(card_batch, text="Save stats report")
batch_report.select()
batch_report.grid(row=5, column=0, columnspan=2, sticky="w", padx=12, pady=(6, 2))

btn_batch = CTkButton(card_batch, text="Start Batch Simulation", height=34, fg_color="#1C5149")
btn_batch.grid(row=6, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 12))

# ========== Card 3: Self-Play ==========
card_self = CTkFrame(left_frame, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color=CARD_BORDER)
card_self.grid(row=3, column=0, sticky="ew", padx=12, pady=5)
card_self.grid_columnconfigure(1, weight=1)

CTkLabel(card_self, text="AI vs AI Simulation", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 8))

CTkLabel(card_self, text="Sim count:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=1, column=0, sticky="w", padx=12, pady=4)
self_count = CTkEntry(card_self)
self_count.insert(0, "1000")
self_count.grid(row=1, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_self, text="Sim type:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=2, column=0, sticky="w", padx=12, pady=4)
self_type = CTkOptionMenu(card_self, values=["random", "reproducible", "academic"], fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
self_type.set("reproducible")
self_type.grid(row=2, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_self, text="Seed:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=12, pady=4)
self_seed = CTkEntry(card_self)
self_seed.insert(0, "42")
self_seed.grid(row=3, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_self, text="AI Player 1:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=4, column=0, sticky="w", padx=12, pady=4)
self_ai1 = CTkOptionMenu(card_self, values=AI_LABELS, fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
self_ai1.grid(row=4, column=1, sticky="ew", padx=12, pady=4)

CTkLabel(card_self, text="AI Player 2:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=5, column=0, sticky="w", padx=12, pady=4)
self_ai2 = CTkOptionMenu(card_self, values=AI_LABELS, fg_color="#343638", button_color="#1C5149", text_color="#9e9e9e")
self_ai2.grid(row=5, column=1, sticky="ew", padx=12, pady=4)

self_ai_report = CTkCheckBox(card_self, text="Save stats report")
self_ai_report.select()
self_ai_report.grid(row=6, column=0, columnspan=2, sticky="w", padx=12, pady=(6, 2))

btn_self = CTkButton(card_self, text="Start Self-Play Simulation", height=34, fg_color="#1C5149")
btn_self.grid(row=7, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 12))

################# Right Panel #################
right_frame.grid_rowconfigure(0, weight=0)
right_frame.grid_rowconfigure(1, weight=1)
right_frame.grid_rowconfigure(2, weight=0)
right_frame.grid_columnconfigure(0, weight=1)

CARD_BG_R = "#1f1f1f"
CARD_BORDER_R = "#3a3a3a"
TEXT_MUTED_R = "#a9a9a9"

# ========== Card 1: Output Folder ==========
card_out = CTkFrame(right_frame, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color=CARD_BORDER)
card_out.grid(row=0, column=0, sticky="ew", padx=6, pady=(12, 8))
card_out.grid_columnconfigure(1, weight=1)

CTkLabel(card_out, text="Stat Report Output Folder", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, columnspan=3, sticky="w", padx=12, pady=(10, 8))

CTkLabel(card_out, text="Save to:", font=("Segoe UI", 12), text_color=TEXT_MUTED).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))

out_folder_right = CTkEntry(card_out)
out_folder_right.insert(0, "./reports")
out_folder_right.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(0, 12))

def browse_out_folder():
    path = filedialog.askdirectory()
    if path:
        out_folder_right.delete(0, "end")
        out_folder_right.insert(0, path)

btn_browse = CTkButton(card_out, text="Browse", width=80, fg_color="#1C5149", command=browse_out_folder)
btn_browse.grid(row=1, column=2, sticky="e", padx=(0, 12), pady=(0, 12))

card_log = CTkFrame(right_frame, fg_color=CARD_BG_R, corner_radius=14, border_width=1, border_color=CARD_BORDER_R)
card_log.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)
card_log.grid_rowconfigure(2, weight=1)
card_log.grid_columnconfigure(0, weight=1)

CTkLabel(card_log, text="Live Log", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))

# ========== Card 2: Live Log ==========
summary_frame = CTkFrame(card_log, fg_color="transparent")
summary_frame.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
summary_frame.grid_columnconfigure(1, weight=1)

CTkLabel(summary_frame, text="Mode:", font=("Segoe UI", 12), text_color=TEXT_MUTED_R).grid(row=0, column=0, sticky="w", pady=2)
lbl_mode = CTkLabel(summary_frame, text="—", font=("Segoe UI", 12), text_color="white")
lbl_mode.grid(row=0, column=1, sticky="w", pady=2)

CTkLabel(summary_frame, text="AI:", font=("Segoe UI", 12), text_color=TEXT_MUTED_R).grid(row=1, column=0, sticky="w", pady=2)
lbl_ai = CTkLabel(summary_frame, text="—", font=("Segoe UI", 12), text_color="white")
lbl_ai.grid(row=1, column=1, sticky="w", pady=2)

CTkLabel(summary_frame, text="Sim:", font=("Segoe UI", 12), text_color=TEXT_MUTED_R).grid(row=2, column=0, sticky="w", pady=2)
lbl_sim = CTkLabel(summary_frame, text="—", font=("Segoe UI", 12), text_color="white")
lbl_sim.grid(row=2, column=1, sticky="w", pady=2)

log_box = CTkTextbox(card_log, corner_radius=10)
log_box.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
log_box.configure(state="disabled")

def log_line(text: str):
    log_box.configure(state="normal")
    log_box.insert("end", text + "\n")
    log_box.see("end")
    log_box.configure(state="disabled")

def set_run_header(mode=None, ai=None, sim=None):
    if mode is not None:
        lbl_mode.configure(text=str(mode))
    if ai is not None:
        lbl_ai.configure(text=str(ai))
    if sim is not None:
        lbl_sim.configure(text=str(sim))

set_run_header(mode="-----------", ai="-----------", sim="-----------")
log_line("[Ready] Waiting to start...")

# ========== Card 3: Quick Links ==========
card_links = CTkFrame(right_frame, fg_color=CARD_BG_R, corner_radius=14, border_width=1, border_color=CARD_BORDER_R)
card_links.grid(row=2, column=0, sticky="ew", padx=12, pady=(8, 12))
card_links.grid_columnconfigure((0, 1), weight=1)

CTkLabel(card_links, text="Useful Links", font=("Segoe UI", 14, "bold"), text_color="white").grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 8))

LINK_1 = "https://example.com"
LINK_2 = "https://github.com/StepanTitanyan/Battleship-AI-Lab.git"

btn_link1 = CTkButton(card_links, text="Research Work", fg_color="#1C5149", command=lambda: webbrowser.open(LINK_1))
btn_link2 = CTkButton(card_links, text="User Manual", fg_color="#1C5149", command=lambda: webbrowser.open(LINK_2))

btn_link1.grid(row=1, column=0, sticky="ew", padx=(12, 6), pady=(0, 12))
btn_link2.grid(row=1, column=1, sticky="ew", padx=(6, 12), pady=(0, 12))

#############################################################################################

AI_LABEL_TO_TYPE = {
    "All available models": "all",
    "Random Move AI": None,
    "Constraint-Aware AI": 0,
    "No-Adjacency Rule AI": 1,
    "No-Singleton Ships AI": 2,
    "Probabilistic Sampling AI": 3,
    "Bayesian Belief Sampling AI": 4,
    "Heuristic Bayesian Sampling AI": 4.1,
    "Probabilistic-Bayesian Hybrid AI": 5,
    "Probabilistic-Heuristic Bayesian Hybrid AI": 5.1
}

START_TO_NUM = {
    "You start": 1,
    "AI starts": 2
}

def _set_status(text: str, color: str):
    app.after(0, lambda: status_pill.configure(text=text, text_color=color))

def _ui_log(text: str):
    app.after(0, lambda: log_line(text))

def _clear_log():
    log_box.configure(state="normal")
    log_box.delete("1.0", "end")
    log_box.configure(state="disabled")

def _ui_header(mode=None, ai=None, sim=None):
    app.after(0, lambda: set_run_header(mode=mode, ai=ai, sim=sim))

def _ui_done_ok():
    _set_status("● Ready", "#6CFF4D")

def _ui_running():
    _set_status("● Running", "#FFB020")

def _ui_error():
    _set_status("● Error", "#FF4D4D")

def _run_model_subprocess(config_kwargs: dict):
    def _runner():
        try:
            lab_dir = os.path.dirname(os.path.abspath(__file__))
            code = (
                "import multiprocessing\n"
                "try:\n"
                "    multiprocessing.set_start_method('spawn', force=True)\n"
                "except RuntimeError:\n"
                "    pass\n"
                "import json, sys, Model_GUI\n"
                "kw = json.loads(sys.argv[1])\n"
                "def emit(tag, *args):\n"
                "    print(f'__IPC__{tag}__' + json.dumps(args), flush=True)\n"
                "cfg = Model_GUI.GameConfig(\n"
                "    **kw,\n"
                "    on_log=lambda msg: emit('LOG', msg),\n"
                "    on_header=lambda mode=None, ai=None, sim=None: emit('HDR', {'mode': mode, 'ai': ai, 'sim': sim}),\n"
                "    on_done=lambda: emit('DONE'),\n"
                "    on_error=lambda: emit('ERR')\n"
                ")\n"
                "Model_GUI.run_game(cfg)\n"
            )
            proc = subprocess.Popen(
                [sys.executable, "-c", code, json.dumps(config_kwargs)],
                cwd=lab_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            saw_terminal_state = False
            for line in proc.stdout:
                line = line.rstrip("\r\n")
                if line.startswith("__IPC__LOG__"):
                    _ui_log(json.loads(line[12:])[0])
                elif line.startswith("__IPC__HDR__"):
                    _ui_header(**json.loads(line[12:])[0])
                elif line.startswith("__IPC__DONE__"):
                    saw_terminal_state = True
                    _ui_done_ok()
                elif line.startswith("__IPC__ERR__"):
                    saw_terminal_state = True
                    _ui_error()
                elif line and "pygame" not in line.lower():
                    _ui_log(line)
            rc = proc.wait()
            if not saw_terminal_state:
                if rc == 0:
                    _ui_done_ok()
                else:
                    _ui_log(f"[Error] Simulation exited with code {rc}")
                    _ui_error()
        except Exception as e:
            _ui_log(f"[Error] Simulation crashed: {e}")
            _ui_error()

    threading.Thread(target=_runner, daemon=True).start()

######################################### Human vs AI #########################################
def start_humanAI():
    try:
        start_label = who_starts.get().strip()
        ai_label = ai_vs_menu.get().strip()

        start = START_TO_NUM.get(start_label, None)
        ai_en = AI_LABEL_TO_TYPE.get(ai_label, None)
        ai_delay_ms = int(ai_delay.get().strip())
    except Exception as e:
        _ui_log(f"[Error] Invalid inputs: {e}")
        _ui_error()
        return

    _ui_running()
    _clear_log()
    _ui_header(mode="AI vs Human", ai=ai_label, sim="___")
    _ui_log(f"[Start] AI vs Human\n~ Enemy AI={ai_label}\n~ Who starts={start_label}\n~ Delay={ai_delay_ms}ms")

    def _runner():
        try:
            lab_dir = os.path.dirname(os.path.abspath(__file__))
            code = (
                "import multiprocessing\n"
                "try:\n"
                "    multiprocessing.set_start_method('spawn', force=True)\n"
                "except RuntimeError:\n"
                "    pass\n"
                f"import Human_GUI\n"
                f"Human_GUI.start_human_game(AI_enabled=True, AI_type={repr(ai_en)}, "
                f"AI_delay_ms={ai_delay_ms}, show_ship_covers=True, start_turn={repr(start)}, SEED=None)\n"
            )
            res = subprocess.run(
                [sys.executable, "-c", code],
                cwd=lab_dir,
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                _ui_log(f"[Error] Game crashed:\n{res.stderr or res.stdout}")
                _ui_error()
            else:
                _ui_done_ok()
        except Exception as e:
            _ui_log(f"[Error] Simulation crashed: {e}")
            _ui_error()

    threading.Thread(target=_runner, daemon=True).start()

######################################### Batch Sim #########################################
def start_batch_simulation():
    try:
        sim_num = int(batch_count.get().strip())
        sim_type = batch_type.get().strip()
        seed = int(batch_seed.get().strip())
        ai_label = batch_ai_menu.get().strip()
        ai_type = AI_LABEL_TO_TYPE.get(ai_label, "all")
        save_report = bool(batch_report.get())
        out_base_dir = out_folder_right.get().strip() or "./reports"
    except Exception as e:
        _ui_log(f"[Error] Invalid inputs: {e}")
        _ui_error()
        return

    _ui_running()
    _clear_log()
    _ui_header(mode="Batch Simulation", ai=ai_label, sim=f"0/{sim_num}")
    _ui_log(f"[Start] Batch Simulation \n~ sims={sim_num} \n~ type={sim_type} \n~ seed={seed} \n~ AI={ai_label} \n~ report={save_report}")
    if save_report:
        _ui_log(f"[Output] Reports folder: {out_base_dir}")

    _run_model_subprocess({
        "sim_num": sim_num,
        "sim_type": sim_type,
        "ai_type": ai_type,
        "ai_move_speed": 0,
        "stat_report": save_report,
        "compet_selfplay": False,
        "ai_type_1": 3,
        "ai_type_2": 5.1,
        "start_seed": seed,
        "report_base_dir": out_base_dir,
    })

######################################### AIvsAI Sim #########################################
def start_selfplay_simulation():
    try:
        sim_num = int(self_count.get().strip())
        sim_type = self_type.get().strip()
        seed = int(self_seed.get().strip())
        ai1_label = self_ai1.get().strip()
        ai2_label = self_ai2.get().strip()
        ai_type1 = AI_LABEL_TO_TYPE.get(ai1_label, None)
        ai_type2 = AI_LABEL_TO_TYPE.get(ai2_label, None)

        save_report = bool(self_ai_report.get())
        out_base_dir = out_folder_right.get().strip() or "./reports"
    except Exception as e:
        _ui_log(f"[Error] Invalid inputs: {e}")
        _ui_error()
        return

    _ui_running()
    _clear_log()
    _ui_header(mode="AI vs AI Simulation", ai="{} vs {}".format(self_ai1.get().strip(), self_ai2.get().strip()), sim=f"0/{sim_num}")
    _ui_log(f"[Start] AI vs AI Simulation \n~ sims={sim_num} \n~ type={sim_type} \n~ seed={seed} \n~ AI-1={ai1_label} \n VS \n~ AI-2={ai2_label} \n~ report={save_report}")
    if save_report:
        _ui_log(f"[Output] Reports folder: {out_base_dir}")

    _run_model_subprocess({
        "sim_num": sim_num,
        "sim_type": sim_type,
        "ai_type": None,
        "ai_move_speed": 0,
        "stat_report": save_report,
        "compet_selfplay": True,
        "ai_type_1": ai_type1,
        "ai_type_2": ai_type2,
        "start_seed": seed,
        "report_base_dir": out_base_dir,
    })

######################################### Start Buttons #########################################
btn_play.configure(command=start_humanAI)
btn_batch.configure(command=start_batch_simulation)
btn_self.configure(command=start_selfplay_simulation)
#################################################################################################
app.mainloop()
